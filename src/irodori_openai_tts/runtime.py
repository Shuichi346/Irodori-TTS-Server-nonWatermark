from __future__ import annotations

import logging
import threading
import time
from dataclasses import fields
from pathlib import Path

import torch

from irodori_tts.inference_runtime import (
    InferenceRuntime,
    RuntimeKey,
    SamplingRequest,
    default_runtime_device,
    download_hf_checkpoint,
)

from .config import Settings

logger = logging.getLogger(__name__)


def require_v5_runtime() -> None:
    """Reject a stale inference installation before accepting v5 API requests."""
    required_fields = {"voice_caption", "style_caption", "continuation_wav", "cfg_scale_tag"}
    if required_fields <= {field.name for field in fields(SamplingRequest)} and callable(
        getattr(InferenceRuntime, "predict_seconds", None)
    ):
        return
    raise RuntimeError(
        "This server requires the v5 nonWatermark inference library. "
        "From this server checkout, install the updated sibling checkout with "
        "`uv pip install --no-deps --editable ../Irodori-TTS-nonWatermark`, "
        "then start with `uv run --no-sync python -m irodori_openai_tts`. "
        "A locked release requires publishing the updated inference fork and updating uv.lock."
    )


class RuntimeLoadTimeoutError(RuntimeError):
    pass


class RuntimeManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._runtime: InferenceRuntime | None = None
        self._checkpoint_path: str | None = None

    def get(self) -> InferenceRuntime:
        if self._runtime is not None:
            return self._runtime

        timeout = float(self.settings.model_load_timeout)
        acquired = self._lock.acquire(timeout=max(timeout, 0.0))
        if not acquired:
            raise RuntimeLoadTimeoutError(
                f"Model is still loading. Retry after a moment. timeout={timeout:.1f}s"
            )

        try:
            if self._runtime is None:
                logger.info("loading runtime")
                t0 = time.perf_counter()
                self._checkpoint_path = self._resolve_checkpoint_path()
                logger.info("checkpoint resolved: %s", self._checkpoint_path)
                runtime = InferenceRuntime.from_key(
                    RuntimeKey(
                        checkpoint=self._checkpoint_path,
                        model_device=self._resolve_device(self.settings.model_device),
                        codec_repo=str(self.settings.codec_repo),
                        model_precision=str(self.settings.model_precision),
                        codec_device=self._resolve_device(self.settings.codec_device),
                        codec_precision=str(self.settings.codec_precision),
                        codec_deterministic_encode=bool(self.settings.codec_deterministic_encode),
                        codec_deterministic_decode=bool(self.settings.codec_deterministic_decode),
                    )
                )
                _release_load_cache(runtime)
                self._runtime = runtime
                elapsed = time.perf_counter() - t0
                logger.info("runtime loaded in %.2fs", elapsed)
            return self._runtime
        finally:
            self._lock.release()

    @property
    def checkpoint_path(self) -> str | None:
        return self._checkpoint_path

    @property
    def is_loaded(self) -> bool:
        return self._runtime is not None

    @property
    def is_loading(self) -> bool:
        return self._runtime is None and self._lock.locked()

    def _resolve_checkpoint_path(self) -> str:
        if self.settings.checkpoint is not None and str(self.settings.checkpoint).strip() != "":
            path = Path(str(self.settings.checkpoint)).expanduser()
            if not path.is_file():
                raise FileNotFoundError(f"Checkpoint not found: {path}")
            return str(path)

        repo_id = str(self.settings.hf_checkpoint).strip()
        if repo_id == "":
            raise ValueError("Set IRODORI_CHECKPOINT or IRODORI_HF_CHECKPOINT.")
        logger.info("downloading checkpoint assets from hf://%s", repo_id)
        t0 = time.perf_counter()
        path = download_hf_checkpoint(repo_id)
        elapsed = time.perf_counter() - t0
        logger.info("checkpoint download/cache lookup completed in %.2fs", elapsed)
        return path

    @staticmethod
    def _resolve_device(value: str) -> str:
        raw = str(value).strip().lower()
        if raw in {"", "auto"}:
            return default_runtime_device()
        return str(value)


def _release_load_cache(runtime: InferenceRuntime) -> None:
    # Casting model weights after loading can leave large unused allocations.
    # Release them before the first request, even when periodic release is off.
    device_types = {
        getattr(getattr(runtime, "model_device", None), "type", None),
        getattr(getattr(runtime, "codec_device", None), "type", None),
    } - {None, "cpu"}
    if not device_types:
        return

    accelerator = torch.accelerator.current_accelerator(check_available=True)
    if accelerator is None or accelerator.type not in device_types:
        return

    if accelerator.type == "mps":
        torch.mps.empty_cache()
    else:
        torch.accelerator.empty_cache()
    logger.info("released %s load cache", accelerator.type)

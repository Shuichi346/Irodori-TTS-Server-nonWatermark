# AGENTS.md

Repository-specific maintenance instructions for this server fork.

- Use `Shuichi346/Irodori-TTS-nonWatermark` as the `irodori-tts` Git dependency in `pyproject.toml`; preserve the fork's removal of audio watermark processing. Do not reintroduce `silentcipher` or watermark post-processing during an upstream sync.
- Regenerate `uv.lock` after changing dependency declarations and verify it with `uv lock --check`. Docker builds install dependencies with `uv sync --locked`.
- Preserve Python 3.13 as the minimum and default: `requires-python = ">=3.13"` in `pyproject.toml`, `3.13` in `.python-version`, and `python:3.13-slim` in `Dockerfile`. Keep both READMEs aligned; do not lower or raise this baseline during an upstream sync without a requested Python support change.
- Keep the `irodori_tts` import namespace. The Hugging Face model and codec repository identifiers are separate from the Git dependency and must not be renamed merely to match this fork.
- See `NOTES.md` for the migration rationale and verification limits.
- Preserve the inference library batching API (`batch_compatibility_key` and `InferenceRuntime.synthesize_batch`) when updating the locked nonWatermark revision. Keep server PyTorch/torchaudio constraints compatible with that revision; route Linux/Windows `torchcodec` wheels through the CPU index regardless of the model backend.
- Preserve the dependency ranges in `pyproject.toml`: `torch>=2.11.0,<2.16.0`, `torchaudio>=2.11.0,<2.12.0`, and `torchcodec>=1.0.0,<1.1.0`; keep `torchao>=0.18.0,<0.19.0` in backend extras. Apply the PyTorch and TorchAudio ranges consistently to the base dependencies and all backend extras. Change these ranges only for a requested dependency update with compatibility evidence, not as a side effect of syncing upstream.
- Keep uv as the installation and execution workflow. Document `uv sync --locked` with one backend extra, add `--extra dev` for development tools, and use `uv run --no-sync` after syncing to preserve the selected backend.
- Preserve the `cpu`, `cu128`, and `rocm` backend source mappings. Do not force their locked PyTorch versions to match: the selected indexes provide different releases. TorchAudio 2.11 and torchcodec 1.0 support PyTorch >=2.11; do not narrow PyTorch to the TorchAudio minor version.
- After dependency updates, verify the locked inference source/revision and absence of `silentcipher`, run the server tests and lint checks, and check locked sync plans for affected backend/platform combinations. Keep verification limits in `NOTES.md`.
- Maintain `README.md` and `README_ja.md` together, including language links, setup commands, dependency ranges, configuration, and API behavior. Describe the current project; keep migration history and maintenance rationale in `CHANGELOG.md` and `NOTES.md`.
- Target the v5 inference contract: keep separate Voice/Style captions, continuation inputs, and `InferenceRuntime.predict_seconds`. Preserve the early API compatibility check in `src/irodori_openai_tts/runtime.py`.
- Preserve tag-aware chunking and the `POST /v1/audio/speech/duration` contract in `src/irodori_openai_tts/app.py`; cover changes in `tests/test_api.py`.
- Preserve post-load MPS/accelerator cache release in `src/irodori_openai_tts/runtime.py` and its regression coverage in `tests/test_runtime.py`.
- Verify that a release lock names a published v5 nonWatermark core revision before documenting locked or Docker deployment as ready. A local editable override does not update the Git lock; see the 2026-12-11 release-order notes.
- Keep the direct PEFT requirement compatible with TorchAO 0.18 (minimum PEFT 0.21.0); the published inference revision can have an older minimum. Check actual adapter loading as well as mocked API tests when changing this pair. See the 2026-12-11 notes.

# AGENTS.md

Repository-specific maintenance instructions for this server fork.

- Use `Shuichi346/Irodori-TTS-nonWatermark` as the `irodori-tts` Git dependency in `pyproject.toml`; preserve the fork's removal of audio watermark processing.
- Regenerate `uv.lock` after changing dependency declarations and verify it with `uv lock --check`. Docker builds install dependencies with `uv sync --locked`.
- Keep the minimum Python version in `pyproject.toml`, the default in `.python-version`, the Dockerfile base image, and the README requirements aligned when updating Python support.
- Keep the `irodori_tts` import namespace. The Hugging Face model and codec repository identifiers are separate from the Git dependency and must not be renamed merely to match this fork.
- See `NOTES.md` for the migration rationale and verification limits.
- Preserve the inference library batching API (`batch_compatibility_key` and `InferenceRuntime.synthesize_batch`) when updating the locked nonWatermark revision. Keep server PyTorch/torchaudio constraints compatible with that revision; route Linux/Windows `torchcodec` wheels through the CPU index regardless of the model backend.

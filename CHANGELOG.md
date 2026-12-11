# Changelog

## 2026-12-11

### Changed

- Integrated upstream server `274f55f` for Irodori-TTS v5: separate Voice/Style captions, tag guidance, continuation, checkpoint-based duration bounds, and tag-aware text splitting.
- Set the default checkpoint to v5 Small and the default chunk threshold to 150 characters; removed compile options and rejected obsolete v4 request options.
- Preserved watermark-free inference, Python 3.13, existing dependency ranges/backend sources, batching, and MPS cache release.
- Added an explicit startup check for the v5 inference API with a standard locked-sync recovery command.
- Locked the inference dependency to published nonWatermark v5 revision `68f0ff6`, preserving every other package version. Removed the required local editable workaround from both READMEs.

### Fixed

- Declared the PEFT 0.21-series requirement directly and locked 0.21.0, restoring adapter compatibility with TorchAO 0.18 without changing the inference Git revision or other package versions.

### Added

- Added `POST /v1/audio/speech/duration` for length prediction without synthesis.

## 2026-12-03

### Added

- Synced upstream server revision `b3c34e1`, adding opt-in batching for compatible concurrent speech requests and non-streaming text chunks, queue timeouts, and isolated retries after batch failures.
- Exposed batch size and wait settings through environment variables and the health endpoint; retained sequential chunk delivery for SSE responses.
- Added a complete Japanese README and language navigation.

### Changed

- Updated the nonWatermark inference dependency to revision `968a3c7`, widened PyTorch to `>=2.11.0,<2.16.0`, and explicitly declared torchcodec `>=1.0.0,<1.1.0`. Retained TorchAudio `>=2.11.0,<2.12.0` and torchao `>=0.18.0,<0.19.0`.
- Locked PyTorch 2.15.0 for macOS/CPU, 2.11.0 for CUDA 12.8, and 2.13.0 for ROCm 7.1, respecting each existing backend index.
- Selected CPU torchcodec wheels on Linux/Windows for audio I/O and removed the obsolete `pytorch-triton-rocm` dependency.
- Retained Python 3.13, locked uv installation, the nonWatermark inference source, and accelerator cache release after runtime loading.
- Recorded upstream-sync maintenance constraints and aligned README setup, development commands, authentication, and API limits with the current implementation.

## 2026-11-11

### Added

- Synced upstream funding metadata for Aratako.

### Changed

- Raised the minimum Python version to 3.13 and switched the default Docker image to Python 3.13.
- Updated the Irodori-TTS inference dependency to nonWatermark fork revision `0d742c1`.
- Documented the locked Python 3.13 setup, macOS MPS configuration, and a text-only speech request.

### Fixed

- Released unused accelerator memory after loading the inference runtime, before serving the first request.

## 2026-10-23

### Added

- Added macOS metadata and filesystem management exclusions to `.gitignore`.
- Added a README explanation of the server and inference forks, their upstream repositories, and the scope of watermark removal.
- Added repository maintenance guidance and technical notes for the inference dependency migration.

### Changed

- Switched the `irodori-tts` Git dependency to `Shuichi346/Irodori-TTS-nonWatermark` and regenerated `uv.lock` at commit `0e984c21294ab699476c4b78e2f117b07a485163`, removing `silentcipher` and its unused dependencies.
- Updated the README to describe the fork without audio watermark processing and clone this server fork. Retained the `irodori_tts` Python imports and existing Hugging Face model and codec repositories.

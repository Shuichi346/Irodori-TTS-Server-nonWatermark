# Notes

## 2026-12-11 — v5 integration and release order

Integrated official server revision `274f55f` against the locally updated nonWatermark
inference checkout. The public inference import names stay the same, but request fields
and model formats are v5-only. Separate Voice/Style captions, scoped and free-form tags,
continuation, and the length prediction endpoint follow the official v5 server. The fork's
MPS/accelerator load-cache release and concurrent-request batching regression test remain.
The app checks the installed request fields and `predict_seconds` at startup so a stale
v4 library produces an actionable setup error before requests are accepted.

The inference fork is published as `68f0ff6aa959e7eb2165b301243f44b56d4946f5`.
`uv.lock` now pins that v5 revision from
`Shuichi346/Irodori-TTS-nonWatermark`; the subsequent PEFT update is the only other package version change.
Standard `uv sync --locked --python 3.13 --extra cpu` installs the published Git
distribution, including `irodori_tts.training`, without a sibling checkout or an editable
override. Docker also consumes this updated lock; an image build itself has not been tested.
The startup guard recommends the same locked sync if an old installation remains.

PEFT 0.21.0 is now locked with the preserved TorchAO 0.18.0. Older PEFT dispatchers
imported tensor classes removed by TorchAO 0.18, breaking LoRA setup and loading.
The server explicitly declares `peft>=0.21.0,<0.22.0` so the fixed version is required
even with published core revision `68f0ff6`, whose PEFT minimum predates this correction.
The Git source/revision and all other locked package records remain unchanged; standard
locked sync installs the compatible PEFT release without an editable override. The
server's mocked API tests are supplemented by a real tiny-model adapter check when
validating this dependency pair.

After normal locked sync, all 155 server tests and Ruff lint/format passed with PEFT
0.21.0 (Python 3.13.11, PyTorch 2.15.0, Transformers 5.12.1). A real tiny model under the
installed published Git core saved and dynamically loaded a nonzero adapter, synthesized
with it on CPU and MPS, reused it from cache, and restored the original base output when
disabled. The codec boundary was substituted; no adapter-loading or sampling boundaries
were mocked. Native sync required no additional changes. Locked sync dry-runs passed for
Linux CPU/cu128/ROCm and Windows CPU/cu128; these are install plans, not platform
execution. No released-model speech, full-scale training or Docker image build was run.

To update the inference dependency again, publish the core revision first, run
`uv lock --upgrade-package irodori-tts --python 3.13`, verify its nonWatermark origin and
revision, review unrelated package churn, then run locked sync, tests and lint before the
user publishes the server lock. A local editable override is not release verification.

Locked-install verification after this refresh used Python 3.13.11 and PyTorch 2.15.0.
The installed distribution's `direct_url.json` identifies the published v5 Git revision,
rather than a local editable directory. The v5 request/batch/duration APIs, training
subpackage, DACVAE mono passthrough and absence of SilentCipher were checked. All 155 server
tests and Ruff lint/format passed with that installed Git distribution. Normal localhost
startup returned HTTP 200 for health and OpenAPI, with the v5 duration endpoint present.
The native macOS locked sync plan required no further changes. Locked sync dry-runs also
passed for Linux CPU/cu128/ROCm and Windows CPU/cu128. These are install plans, not
execution on those systems. A generic `aarch64-apple-darwin` simulation defaults to macOS
13 and rejects PyTorch's macOS 14+ wheel; the actual macOS 26 environment installed and
validated successfully.

The initial integration verification used a fresh locked CPU install with Python 3.13.11, PyTorch 2.15.0,
TorchAudio 2.11.1, TorchCodec 1.0.0, and the local v5 core installed editable afterward.
All 155 server tests passed, including v5 fields, removed-option errors, tag-safe chunking,
continuation, duration predictions, batching and MPS allocator mocks. Ruff lint/format,
bytecode compilation, and the unchanged lock consistency check passed. A real local server
startup returned HTTP 200 from `/health` and `/openapi.json`; the schema exposed the v5
request fields and duration route. Model/codec downloads,
pretrained speech generation, Docker builds and non-macOS execution were not performed.

## 2026-12-03 — Current compatible PyTorch dependency ranges

The earlier server-side `torch<2.12.0` cap was unnecessarily restrictive: [TorchAudio 2.11 uses PyTorch's stable ABI and supports later PyTorch releases](https://docs.pytorch.org/audio/stable/installation.html), and [torchcodec 1.0 supports PyTorch >=2.11](https://github.com/meta-pytorch/torchcodec#compatibility-with-torch-versions). PyPI and the existing backend indexes were checked on 2026-12-03. Stable releases were PyTorch 2.15.0, TorchAudio 2.11.1, and torchcodec 1.0.0. Matching minor versions between PyTorch and TorchAudio are no longer required for this combination.

The server now follows inference fork revision `968a3c705dbba68d7d16aa73826e3eea666aa716`: `torch>=2.11.0,<2.16.0`, `torchaudio>=2.11.0,<2.12.0`, and an explicit `torchcodec>=1.0.0,<1.1.0` dependency. The TorchAudio and torchcodec upper bounds cover their current stable release lines; widening them would permit unverified future releases. torchao stays at 0.18. Backend index selection remains intact. `uv.lock` selects PyTorch 2.15.0 on macOS/CPU, 2.11.0 on cu128, and 2.13.0 on ROCm 7.1. TorchAudio is 2.11.1 on macOS/CPU and 2.11.0 on the existing GPU indexes; torchcodec is 1.0.0 (CPU builds on Linux/Windows).

A clean locked install on Python 3.13.15/macOS arm64 passed all 133 server tests and Ruff lint/format checks. Native TorchAudio save/load/resampling, TorchCodec decoding, all six server audio output formats, and the inference fork's INT8 quantization with a CPU forward pass succeeded. A small MPS linear inference and allocator cache release also succeeded with PyTorch 2.15.0. Locked sync dry-runs passed for Linux CPU/cu128/ROCm and Windows CPU/cu128. The nonWatermark Git origin/revision and absence of `silentcipher` were checked. Full TTS model synthesis, GPU quantization, Docker image builds, and Linux/Windows execution were not run.

## 2026-12-03 — Upstream batching with the updated inference fork

The server incorporates upstream revision `b3c34e1`. Batching stays opt-in (`IRODORI_MAX_BATCH_SIZE=1` by default). Compatible concurrent requests and non-streaming text chunks share a runtime call; SSE submits chunks sequentially. Failed batches retry requests individually, and the synthesis wait timeout covers the wait until the first chunk starts. The existing post-load MPS/accelerator cache release remains intact; periodic cache release counts a batch as one synthesis.

`uv.lock` pins the updated nonWatermark inference revision `159b3adc4fc246965f3cc95290c87df5915b0abe`, which supplies `batch_compatibility_key` and `InferenceRuntime.synthesize_batch`. Its dependency requirements supersede the server's previous PyTorch 2.10 constraints. The server now uses the compatible PyTorch/torchaudio 2.11 series and torchao 0.18. Linux/Windows torchcodec uses the CPU index for audio I/O across all model backends. The obsolete `pytorch-triton-rocm` requirement was removed in line with the inference fork's backend declarations.

Verification on macOS arm64 used Python 3.13.15 and uv 0.13.12 with a separate temporary environment. Locked CPU/macOS installation, `uv lock --check`, all 133 server tests, Ruff lint/format checks, and Linux x86-64 locked sync dry-runs for CPU, cu128, and ROCm passed. The installed inference origin/revision, batching API, codec watermark bypass, and absence of `silentcipher` from both the lock and environment were checked. Tests include concurrent HTTP requests sharing a batch, per-batch cache release, queue timeouts, cancellation, retry isolation, and SSE delivery. All three Docker Compose configurations validated with service env-file resolution disabled; the Docker daemon was unavailable, so image builds were not run. Actual model synthesis and Linux accelerator execution were not run.

## 2026-11-11 — Upstream sync and Python 3.13

The server sync incorporates upstream revision `ce06beb`. Runtime loading releases the allocator cache before making the runtime available. On Apple Silicon it uses the MPS allocator API. On other active accelerators it uses PyTorch's shared accelerator API. CPU-only loads skip cache release. The periodic post-synthesis release remains independent.

Verification used Python 3.13.15 on macOS arm64. A clean locked install confirmed that the Git dependency resolved to the published nonWatermark commit `0d742c1` and that `silentcipher` was absent. The server suite passed all 115 tests, including mocked allocator checks. Requests to `/v1/audio/speech` using Irodori-TTS v4.1-Small-MF returned 48 kHz mono WAV on both CPU and MPS model devices with the CPU codec. The MPS run confirmed cache release before synthesis. Docker Compose configuration and Linux x86-64 lock sync dry-runs passed for the CPU, cu128, and ROCm extras. Docker builds and Linux accelerator execution were unavailable on the test host.

## 2026-10-23 — Inference fork dependency

The inference dependency is `Shuichi346/Irodori-TTS-nonWatermark`. Its distribution name (`irodori-tts`) and Python namespace (`irodori_tts`) match upstream, so the server's imports and runtime integration require no changes. `Aratako/...` identifiers in `src/irodori_openai_tts/config.py` and `.env.example` identify Hugging Face model and codec assets, not the Git library source.

`uv.lock` pins the fork commit and is consumed by Docker's `uv sync --locked` steps. Changing only `pyproject.toml` would leave those builds inconsistent. Regeneration removed `silentcipher`, `blinker`, `flask`, `itsdangerous`, and `pyaml` without changing the versions of retained packages. uv 0.13.5 also updated the lockfile format and normalized dependency markers.

Migration verification passed: 109 tests, Ruff checks, bytecode compilation, and `uv lock --check --offline`. The installed distribution's Git origin and commit, required runtime symbols, absence of the `silentcipher` package, and absence of watermark references in the installed inference runtime were checked. Actual model synthesis and performance benchmarks were not run.

<table>
  <thead>
    <tr>
      <th style="text-align:center"><a href="README_ja.md">日本語</a></th>
      <th style="text-align:center"><a href="README.md">English</a></th>
    </tr>
  </thead>
</table>

# Irodori OpenAI TTS Server

OpenAI Text-to-Speech API compatible server using [Irodori-TTS-nonWatermark](https://github.com/Shuichi346/Irodori-TTS-nonWatermark), a fork of [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) with audio watermark processing removed.

This server targets [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small). It supports voice cloning, Voice and Style captions, inline tags, continuation, OpenAI-style response formats, and automatic long text chunking.

Only v5 checkpoints are supported. Existing clients must use the v5 request fields below.

Standard requests return one complete audio response. Chunk-level Server-Sent Events are also available for long text.

## About this fork

[Irodori-TTS-Server-nonWatermark](https://github.com/Shuichi346/Irodori-TTS-Server-nonWatermark) is a fork of [Aratako/Irodori-TTS-Server](https://github.com/Aratako/Irodori-TTS-Server). It uses [Irodori-TTS-nonWatermark](https://github.com/Shuichi346/Irodori-TTS-nonWatermark) for inference, without audio watermark processing or the `silentcipher` dependency.

The Python distribution and import names are `irodori-tts` and `irodori_tts`. Model weights, tokenizer assets, and codec assets use the Hugging Face repositories listed in the configuration.

Dependency versions:

| Package | Allowed range | Locked macOS / CPU version |
| --- | --- | --- |
| PyTorch | `>=2.11.0,<2.16.0` | `2.15.0` |
| TorchAudio | `>=2.11.0,<2.12.0` | `2.11.1` |
| torchcodec | `>=1.0.0,<1.1.0` | `1.0.0` |

[TorchAudio 2.11 uses PyTorch's stable ABI](https://docs.pytorch.org/audio/stable/installation.html) and supports PyTorch 2.11 and later; it does not need to match PyTorch's minor version. [torchcodec 1.0 also supports PyTorch 2.11 and later](https://github.com/meta-pytorch/torchcodec#compatibility-with-torch-versions). torchao uses the `>=0.18.0,<0.19.0` range for backend extras.

The GPU backend indexes provide different PyTorch releases: the locked `cu128` backend uses `2.11.0`, and `rocm` (ROCm 7.1) uses `2.13.0`. Their TorchAudio wheels use `2.11.0`; CPU/macOS uses `2.11.1`. Linux/Windows audio I/O uses CPU torchcodec wheels for every model backend. Use the locked `uv sync` command below to install the selected combination.

## Features

- OpenAI-compatible `POST /v1/audio/speech`
- Reference voices from files, multiple waveform or latent clips, `voices.json`, or HTTP upload
- Voice design from a Voice caption, Style captions, and Speaker Inversion
- Inline free-form and scoped tags, and continuation of existing audio
- Length prediction without synthesis: `POST /v1/audio/speech/duration`
- Up to 120 seconds of combined reference audio with v5 Small
- Response formats: `wav`, `mp3`, `flac`, `opus`, `aac`, `pcm`
- Automatic long text chunking
- Per-request dynamic LoRA adapter loading
- Optional batching of compatible concurrent requests and non-streaming text chunks
- Optional bearer token auth

## Requirements

For local Python:

- Python 3.13 or later
- uv
- FFmpeg with shared libraries for TorchCodec audio I/O, and the `ffmpeg` executable for compressed-format fallback

For Docker:

- Docker Engine with Docker Compose, or Docker Desktop
- NVIDIA Container Toolkit or Docker Desktop GPU support for CUDA inference
- ROCm-capable Docker host for AMD GPU inference

For local inference on Apple Silicon, use the macOS PyTorch wheels via the `cpu` extra.

## Installation

**Current v5 setup:** the lock still selects the pre-v5 inference library. Keep the updated `Irodori-TTS-nonWatermark` checkout beside this repository and complete the [local inference setup](#using-the-local-v5-inference-checkout) after syncing. A locked install by itself cannot start this v5 server.

Install the locked CPU/macOS dependencies:

```bash
git clone https://github.com/Shuichi346/Irodori-TTS-Server-nonWatermark.git
cd Irodori-TTS-Server-nonWatermark
uv sync --locked --python 3.13 --extra cpu
cp .env.example .env
```

For an existing checkout, sync again after updating with one PyTorch backend extra.

```bash
uv sync --locked --extra cu128  # NVIDIA CUDA 12.8
uv sync --locked --extra rocm   # AMD ROCm on Linux
uv sync --locked --extra cpu    # CPU or macOS MPS
```

The PyTorch backend extras are mutually exclusive. The `cu128` extra uses the PyTorch CUDA 12.8 index, the `rocm` extra uses the PyTorch ROCm index on Linux, and the `cpu` extra uses the CPU PyTorch index on Linux/Windows.

After syncing with a backend extra, use `uv run --no-sync ...` for the commands
below to avoid re-syncing the environment without the selected PyTorch backend
extra.

By default, the server downloads [`Aratako/Irodori-TTS-v5-Small`](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) and its bundled tokenizer from Hugging Face when the model is first loaded. To use a local checkpoint, set:

```bash
IRODORI_CHECKPOINT=/path/to/model.safetensors
```

`IRODORI_HF_CHECKPOINT` also accepts a checkpoint subfolder inside a Hugging Face repo:

```bash
IRODORI_HF_CHECKPOINT=Aratako/Irodori-TTS-v5-Small-Quantized/int8-weight-only
```

For local checkpoints, keep the exported `tokenizer/` next to `model.safetensors`, or in the parent directory of a variant subfolder.

For MeanFlow inference, set:

```bash
IRODORI_HF_CHECKPOINT=Aratako/Irodori-TTS-v5-Small-MF
```

The runtime selects the MeanFlow sampler automatically. Leave
`IRODORI_DEFAULT_NUM_STEPS` unset to use the model default (RF: 40, MeanFlow: 4).
Request-level `num_steps` overrides the server default.
Inference-time CFG and Sway Sampling settings are ignored for MeanFlow checkpoints. The released MeanFlow model does not accept a Voice caption.

### Using the local v5 inference checkout

The committed lock currently resolves the published inference fork before v5. After any
`uv sync --locked`, install the updated sibling checkout into the same environment:

```bash
uv pip install --no-deps --editable ../Irodori-TTS-nonWatermark
uv run --no-sync python -m irodori_openai_tts --host 0.0.0.0 --port 8088
```

Keep both checkouts side by side and use the updated inference checkout. A later sync
restores the locked Git dependency, so repeat the editable install afterward. The server
stops with an explicit setup message if the installed library still has the old API.
A reproducible v5 locked release and Docker build require publishing the inference update
and refreshing this server's lock first; see [NOTES.md](NOTES.md#2026-12-11--v5-integration-and-release-order).

**LoRA limitation:** the server lock contains PEFT 0.19.1 with TorchAO 0.18.0. The editable install above uses `--no-deps` and leaves that combination unchanged; a compatible PEFT dependency is required for dynamic adapters. Use the current local setup without a LoRA adapter; see [NOTES.md](NOTES.md#2026-12-11--v5-integration-and-release-order).

## Running

```bash
uv run --no-sync python -m irodori_openai_tts --host 0.0.0.0 --port 8088
```

This uses the PyTorch backend selected during `uv sync`. For an explicit Apple Silicon setup, set these values in `.env` before starting the server.

```dotenv
IRODORI_MODEL_DEVICE=mps
IRODORI_CODEC_DEVICE=cpu
```

Open the health endpoint:

```bash
curl http://localhost:8088/health
```

## Docker

Docker deployment requires the v5 inference publication and lock update described above. The current lock does not provide a runnable v5 image.

The Dockerfile defaults to `python:3.13-slim` and installs the locked dependencies.

Create `.env` first:

```bash
cp .env.example .env
```

Set the backend used when the image is built:

```env
IRODORI_TTS_BACKEND=cu128
```

Supported values are `cu128`, `rocm`, and `cpu`.

On the first run, or after updating the server code, build and recreate the container:

```bash
docker compose up --build --force-recreate
```

After that, start the existing image normally:

```bash
docker compose up
```

For NVIDIA GPU settings, build and recreate with both Compose files:

```bash
docker compose -f compose.yaml -f compose.gpu.yaml up --build --force-recreate
```

Then use this for normal GPU startup:

```bash
docker compose -f compose.yaml -f compose.gpu.yaml up
```

For AMD ROCm, set `IRODORI_TTS_BACKEND=rocm` in `.env`, then build and recreate with the ROCm Compose file:

```bash
docker compose -f compose.yaml -f compose.rocm.yaml up --build --force-recreate
```

Then use this for normal ROCm startup:

```bash
docker compose -f compose.yaml -f compose.rocm.yaml up
```

For CPU-only Docker images, set `IRODORI_TTS_BACKEND=cpu` in `.env` before building.

Reference voices placed in `./voices` are available inside the container. Downloaded Hugging Face files are kept in a Docker volume so they are reused across container recreations.

## Quick Usage

### Text-only synthesis

With the default voice settings, send a text-only request using the built-in `none` voice. The first speech request loads the model.

```bash
curl --fail http://localhost:8088/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"irodori-tts","input":"こんにちは。音声合成のテストです。","voice":"none","response_format":"wav"}' \
  --output speech.wav
```

### Synthesis with a reference voice

Put a reference voice in `voices/`. Files can be added before or after the server starts; the directory is scanned when a request resolves a voice.

```text
voices/
  sample.wav
```

Then call the speech endpoint:

```bash
curl http://localhost:8088/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{
    "model": "irodori-tts",
    "input": "こんにちは。これはIrodori-TTSのAPIテストです。",
    "voice": "sample",
    "response_format": "wav"
  }' \
  --output speech.wav
```

Using the OpenAI Python SDK:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8088/v1",
    api_key="not-used",
)

with client.audio.speech.with_streaming_response.create(
    model="irodori-tts",
    voice="sample",
    input="こんにちは。これはIrodori-TTSのAPIテストです。",
    response_format="wav",
) as response:
    response.stream_to_file("speech.wav")
```

This SDK example receives a complete audio response. Use `stream_format: "sse"` for chunk-level events.

### Captions and Tags

Irodori-TTS v5 takes two captions. A **Voice caption** describes who speaks and is a
speaker source of its own; a **Style caption** describes how the text is spoken and
works with any speaker source. Captions can be written in Japanese or English.

For voice design without reference audio, use the built-in `none` voice and
describe the voice with `irodori.voice_caption`:

```bash
curl http://localhost:8088/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{
    "model": "irodori-tts",
    "input": "本日はお越しいただき、ありがとうございます。",
    "voice": "none",
    "response_format": "wav",
    "irodori": {
      "voice_caption": "落ち着いた低めの女性の声。",
      "style_caption": "丁寧で穏やかな話し方。"
    }
  }' \
  --output voice_design.wav
```

A request takes its voice from one source, so a Voice caption cannot be combined
with a reference voice. When a request has a Voice caption and no `voice`, the
caption is used instead of `IRODORI_DEFAULT_VOICE`.

To control the delivery of a cloned voice, combine a registered reference voice
with a Style caption:

```bash
curl http://localhost:8088/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{
    "model": "irodori-tts",
    "input": "[cheerful, animated]それでは、元気よく始めましょう！",
    "voice": "alice",
    "response_format": "wav",
    "irodori": {
      "style_caption": "明るく元気で、楽しそうな話し方。"
    }
  }' \
  --output styled_clone.wav
```

Tags are written inside `input`: free-form tags such as `[soft breathy giggle]` or
`[calm, matter-of-fact]` describe delivery and non-verbal sounds in English, and
scoped tags (`<whisper>`, `<emphasis>`, `<soft>`, `<fast>`, `<slow>`, `<stress>`,
`<forceful>`) apply up to their closing tag. Text without any tags tends to be
read flatly. See the
[inference and control guide](https://github.com/Aratako/Irodori-TTS/blob/main/docs/inference.md)
of Irodori-TTS for how to write tags and captions.

### Continuation

To generate the speech that follows existing audio, give the audio and its
transcript. `input` is only what is spoken next, and the response contains that
new part only. The path refers to a file visible to the server process:

```json
{
  "model": "irodori-tts",
  "input": "[pause]駅のホームで、彼女は何も言わずに手を振っていました。",
  "voice": "none",
  "irodori": {
    "original_text": "[calm, reflective]あの日のことは、今でもよく覚えています。",
    "continuation_wav": "voices/previous.wav"
  }
}
```

A continuation request is not split into chunks.

The `none` voice is available when `IRODORI_ALLOW_NO_REF_VOICE=true`, which is
enabled by default.

## API

### Authentication

Set `IRODORI_API_KEY` in `.env` to require `Authorization: Bearer <key>` on `/v1` endpoints. Leave it unset to disable authentication. `/health` is available without a token. When using the OpenAI SDK, set `api_key` to the configured value.

### `GET /health`

Returns server status and current configuration. This endpoint does not load the model.

### `GET /v1/models`

Returns the model ID accepted by the speech endpoint.

Example response:

```json
{
  "object": "list",
  "data": [
    {
      "id": "irodori-tts",
      "object": "model",
      "created": 0,
      "owned_by": "irodori-tts"
    }
  ]
}
```

### `POST /v1/audio/speech`

Synthesizes speech and returns audio bytes.

Request fields:

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `model` | string | yes | Use `irodori-tts` unless you changed `IRODORI_MODEL_NAME`. |
| `input` | string | yes | Text to synthesize, from 1 to 4096 characters. |
| `voice` | string or object | no | Voice ID, or `{ "id": "voice_id" }`. Uses `IRODORI_DEFAULT_VOICE` if omitted. |
| `response_format` | string | no | `wav`, `mp3`, `flac`, `opus`, `aac`, or `pcm`. |
| `speed` | number | no | Speaking speed, from `0.25` to `4.0`. Higher is faster; internally this is converted to an inverse duration scale. |
| `stream_format` | string | no | Set to `sse` to receive chunk-level Server-Sent Events. |
| `irodori` | object | no | Irodori-specific inference options. |

When `stream_format: "sse"` is set, the response is `text/event-stream`.
The server synthesizes each text chunk sequentially, even with request batching enabled,
and emits one `audio_chunk` event per chunk, followed by a final `done` event:

For consistent voice tone across chunks, specify a reference voice with `voice`,
`irodori.ref_wav`, or `irodori.ref_wavs`. Without a reference, each chunk is synthesized
independently and the perceived voice tone may vary between chunks.

```bash
curl -N http://localhost:8088/v1/audio/speech \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "model": "irodori-tts",
    "input": "最初の文です。次の文です。",
    "voice": "sample",
    "response_format": "wav",
    "stream_format": "sse",
    "irodori": {
      "chunking_enabled": true,
      "chunk_min_chars": 1
    }
  }'
```

```text
event: audio_chunk
data: {"index":0,"text":"最初の文です。","format":"wav","media_type":"audio/wav","audio_base64":"...","seed":123,"total_to_decode":0.1}

event: audio_chunk
data: {"index":1,"text":"次の文です。","format":"wav","media_type":"audio/wav","audio_base64":"...","seed":123,"total_to_decode":0.1}

event: done
data: {"chunks":2}
```

Each `audio_base64` value contains a complete audio file for that chunk, so
clients can decode and enqueue chunks while later chunks are still generating.

Irodori-specific options:

```json
{
  "model": "irodori-tts",
  "input": "こんにちは。",
  "voice": "sample",
  "response_format": "wav",
  "speed": 1.1,
  "irodori": {
    "num_steps": 24,
    "cfg_scale_text": 3.0,
    "cfg_scale_speaker": 5.0,
    "cfg_scale_tag": 5.0,
    "lora_adapter": "/models/adapters/speaker-a",
    "seed": 1234,
    "t_schedule_mode": "sway",
    "sway_coeff": -1.0
  }
}
```

Common `irodori` options:

| Field | Notes |
| --- | --- |
| `num_steps` | Sampling steps. Overrides `IRODORI_DEFAULT_NUM_STEPS`; if neither is set, uses the model default (RF: 40, MeanFlow: 4). |
| `seed` | Fixed random seed for reproducible output. |
| `cfg_scale_text` | Strength of text guidance. |
| `cfg_scale_speaker` | Strength of speaker/reference-voice guidance. |
| `cfg_scale_voice` / `cfg_scale_style` | Strength of Voice caption and Style caption guidance. |
| `cfg_scale_tag` | Strength of the tags written in the text. |
| `cfg_guidance_mode` | `independent` (every guided input at every step) or `alternating` (one input per step). |
| `lora_adapter` | PEFT LoRA adapter directory to load dynamically for this request. The adapter is not merged into the base checkpoint. |
| `t_schedule_mode` | Sampling schedule, usually `linear` or `sway`. |
| `sway_coeff` | Sway schedule coefficient when using `t_schedule_mode: "sway"`. |
| `chunking_enabled` | Enable or disable automatic long text chunking for this request. |
| `chunk_min_chars` | Minimum non-space characters before a chunk split point is used. |
| `first_sentence_chunk_min_chars` | Optional minimum non-space characters used only for splitting the first sentence. |
| `ref_wav` / `ref_latent` | One reference waveform or precomputed latent path. |
| `ref_wavs` / `ref_latents` | Ordered arrays of reference paths. The runtime concatenates them and applies the reference-duration limit. Do not combine singular and plural reference fields. |
| `max_ref_seconds` | Override the reference-duration limit. When omitted, the checkpoint value is used (120 seconds for v5 Small). |
| `voice_caption` | Description of the speaker. A speaker source of its own: not combined with a reference voice. |
| `style_caption` | Description of the delivery. Works with any speaker source. |
| `original_text` / `continuation_wav` | Transcript and audio of existing speech to continue; `continuation_latent` takes a precomputed latent instead of the audio. |
| `max_seconds` | Upper bound of the generated length. When omitted, the checkpoint limit is used (60 seconds for v5 Small). |
| `max_voice_len` / `max_style_len` | Optional maximum caption token lengths. |

Options of earlier versions that v5 no longer has (`caption`, `cfg_scale_caption`, `max_caption_len`, `cfg_scale`, and the `joint` guidance mode) are rejected with an error that names the replacement.

Dynamic LoRA requires resolution of the [current dependency limitation](#using-the-local-v5-inference-checkout). Loading is per runtime process. The first request for an adapter loads it into memory; later requests for the same adapter reuse the cached adapter. To run the base model after an adapter has been loaded, omit `lora_adapter` or set it to `null`, `"none"`, or `"base"`.

### `POST /v1/audio/speech/duration`

Returns the length that the same request to `/v1/audio/speech` would generate, without
generating it. The body is the same as for `/v1/audio/speech` (`response_format` and
`stream_format` are ignored). Only the Duration Predictor of the model runs, so the answer
comes quickly; use it to fit a text to a wanted length before synthesizing.

```bash
curl http://localhost:8088/v1/audio/speech/duration \
  -H "Content-Type: application/json" \
  -d '{
    "model": "irodori-tts",
    "input": "[calm, measured narration]本日は、ご来店いただき、ありがとうございます。",
    "voice": "sample",
    "irodori": {"style_caption": "落ち着いた店内アナウンス。"}
  }'
```

```json
{
  "object": "audio.speech.duration",
  "seconds": 5.52,
  "chunks": [
    {"text": "[calm, measured narration]本日は、ご来店いただき、ありがとうございます。", "seconds": 5.52}
  ]
}
```

`seconds` is the total and `chunks` lists the pieces the text is split into for synthesis
(see [Long Text Chunking](#long-text-chunking)), each with its own prediction. The
prediction follows the text, the captions, the reference voice, `speed` and
`irodori.duration_scale`. For a continuation it is the length of the new part. The
synthesized audio can be slightly shorter when its trailing silence is trimmed.

### Voice Management

The server scans `IRODORI_VOICES_DIR` for voice files. File stems become voice IDs.

Supported audio extensions:

- `.wav`
- `.flac`
- `.mp3`
- `.m4a`
- `.ogg`
- `.opus`
- `.aac`
- `.webm`

Latent references and Speaker Inversion are also supported:

- `.pt`
- `.pth`
- `.speaker.safetensors`

Examples:

```text
voices/
  alice.wav      -> voice: "alice"
  bob.flac       -> voice: "bob"
  cached.pt      -> voice: "cached"
```

Each file discovered this way becomes a separate voice. The server does not infer
that similarly named files belong to the same speaker.

Reference voices can be supplied in four ways:

| Method | Single reference | Multiple references | Lifetime |
| --- | --- | --- | --- |
| Place a file in `voices/` | yes | no | Persistent; the filename stem becomes the voice ID. |
| Voice upload API | yes | no | Persistent; each upload creates or replaces one voice file. |
| `voices/voices.json` alias | yes | yes | Persistent; use `ref_wavs` or `ref_latents` to group multiple files under one voice ID. |
| Request-level `irodori.ref_wav` / `irodori.ref_wavs` | yes | yes | One request only; no voice is registered. |

Paths passed directly in a request are resolved on the server, not on the client
machine. They must be local paths visible to the server process; HTTP URLs are not
accepted. With Docker, use paths visible inside the container. A remote client
that cannot provide a server-side path can upload a single reference and use the
resulting voice ID. Reusable multi-file groups still require a server-side
`voices.json` definition.

To register multiple clips as one persistent voice, create `voices/voices.json`:

```json
{
  "alice": "alice.wav",
  "bob": "bob_reference.flac",
  "cached": "cached.pt",
  "alice_long": {
    "ref_wavs": ["alice_01.wav", "alice_02.wav", "alice_03.wav"]
  }
}
```

Paths in `voices.json` are resolved relative to `IRODORI_VOICES_DIR`. Array entries
are processed in the order shown. The example above registers the three clips as
one voice named `alice_long`, which can then be used like any other voice:

```json
{
  "model": "irodori-tts",
  "input": "登録済みの複数参照音声を使用します。",
  "voice": "alice_long",
  "response_format": "wav"
}
```

The upload API accepts one file at a time and does not append clips to an existing
voice group. To create a reusable multi-clip voice, place or upload the individual
files and define their grouping in `voices.json`. For a one-off request that does
not need registration, pass the paths directly with `irodori.ref_wavs` or
`irodori.ref_latents` as described below.

Text-only inference is available with `voice: "none"` when `IRODORI_ALLOW_NO_REF_VOICE=true`.

Voice file endpoints:

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/v1/audio/voices` | List resolved voices. |
| `POST` | `/v1/audio/voices` | Upload voice file with multipart `file` and optional `voice_id`. |
| `GET` | `/v1/audio/voices/{voice_id}` | Get uploaded voice file metadata. |
| `PUT` | `/v1/audio/voices/{voice_id}` | Replace uploaded voice file. |
| `DELETE` | `/v1/audio/voices/{voice_id}` | Delete uploaded voice file. |

Upload example:

```bash
curl http://localhost:8088/v1/audio/voices \
  -F voice_id=sample \
  -F file=@sample.wav
```

## Long Reference Audio

Irodori-TTS-v5-Small accepts up to 120 seconds of combined reference audio. Pass
multiple clips in input order with `irodori.ref_wavs`. These paths refer to files
visible to the server process, or to the container when running with Docker:

```json
{
  "model": "irodori-tts",
  "input": "複数の参照音声を使った音声合成です。",
  "irodori": {
    "ref_wavs": [
      "voices/speaker_01.wav",
      "voices/speaker_02.wav",
      "voices/speaker_03.wav"
    ]
  }
}
```

The clips are encoded separately, concatenated in the supplied order, and cut at
the checkpoint-specific reference limit. v5 Small was trained using concatenated
short clips, so multiple representative clips from the same speaker are the
recommended way to use the extended context. A single long recording is accepted,
but its behavior is less established because it does not match the primary
training construction.

`ref_latents` provides the equivalent ordered input for precomputed latent files.
Do not mix waveform and latent references, or singular and plural forms in the
same request. Set `irodori.max_ref_seconds` only when an explicit override is
needed; omitting it uses the limit stored in the checkpoint.

## Long Text Chunking

Long text chunking is enabled by default.

When enabled, the server splits text only when both conditions are met:

- the current chunk has at least `chunk_min_chars` non-space characters
- the current character is punctuation or a line break

Tags are handled as follows: the text is not split inside a free-form `[...]` tag,
a scoped tag that is open where the text is split is closed at the end of the
chunk and opened again in the next one, and tags do not count towards
`chunk_min_chars`. Each chunk is synthesized on its own, so a delivery tag at the
beginning of the text does not carry over to later chunks; repeat it where needed,
or disable chunking (a single generation covers up to 60 seconds).

Set `irodori.first_sentence_chunk_min_chars` to use a smaller threshold only
for the first sentence. Later sentences keep the normal `chunk_min_chars`
threshold.

Chunks are synthesized, then concatenated into one audio response; with
[request batching](#request-batching) on, the chunks of a non-stream request are
submitted together.

Per-request override:

```json
{
  "model": "irodori-tts",
  "input": "長い本文...",
  "voice": "sample",
  "response_format": "wav",
  "irodori": {
    "chunking_enabled": true,
    "chunk_min_chars": 150,
    "first_sentence_chunk_min_chars": 1
  }
}
```

If `irodori.seconds` is set, chunking is skipped because that fixed duration applies to the whole request. Continuation requests are not chunked either.

## Request Queue

Only one synthesis request runs at a time by default. Additional requests wait for an available slot.

You can tune the queue with:

```env
IRODORI_MAX_CONCURRENT_SYNTHESIS=1
IRODORI_SYNTHESIS_WAIT_TIMEOUT=300
```

Model loading uses `IRODORI_MODEL_LOAD_TIMEOUT`; waiting for synthesis uses `IRODORI_SYNTHESIS_WAIT_TIMEOUT`. A timeout returns HTTP 503 for a standard request, or an `error` event after an SSE response has started.

### Request Batching

Concurrent requests, and the chunks of one long non-stream request, can share one model call:

```env
IRODORI_MAX_BATCH_SIZE=4
IRODORI_BATCH_WAIT_MS=20
```

When `IRODORI_MAX_BATCH_SIZE` is above `1`, queued requests with compatible sampling options (same steps, CFG, LoRA adapter, speaker kind, and similar settings) run together, up to that many per batch. The server waits at most `IRODORI_BATCH_WAIT_MS` after the oldest queued request for more requests to join. One batch runs at a time, so `IRODORI_MAX_CONCURRENT_SYNTHESIS` is ignored in this mode. `IRODORI_SYNTHESIS_WAIT_TIMEOUT` applies until the first chunk of a request starts. If a batch fails, each request in it is retried alone so that one bad request does not fail the others.

## Configuration

Server defaults are configured with environment variables. For local runs and Docker Compose, copy `.env.example` to `.env` and edit it as needed.

Environment variables use the `IRODORI_` prefix. Common settings are listed below. Request fields override the corresponding inference defaults.

| Variable | Default | Notes |
| --- | --- | --- |
| `IRODORI_HOST` | `0.0.0.0` | Server host. |
| `IRODORI_PORT` | `8088` | Server port. |
| `IRODORI_TTS_BACKEND` | `cu128` | Docker build backend: `cu128`, `rocm`, or `cpu`. |
| `IRODORI_API_KEY` | unset | Optional bearer token. |
| `IRODORI_MODEL_NAME` | `irodori-tts` | Model ID used in requests. |
| `IRODORI_HF_CHECKPOINT` | `Aratako/Irodori-TTS-v5-Small` | Hugging Face repo or `repo/subfolder` containing `model.safetensors` and optional bundled tokenizer assets. |
| `IRODORI_CHECKPOINT` | unset | Local checkpoint path. Takes precedence over `IRODORI_HF_CHECKPOINT`; keep a bundled `tokenizer/` beside the checkpoint or above its variant subfolder. |
| `IRODORI_CODEC_REPO` | `Aratako/Semantic-DACVAE-Japanese-32dim` | DACVAE codec repo or path. |
| `IRODORI_MODEL_DEVICE` | `auto` | `auto`, `cuda`, `mps`, or `cpu`. |
| `IRODORI_CODEC_DEVICE` | `auto` | `auto`, `cuda`, `mps`, or `cpu`. |
| `IRODORI_MODEL_PRECISION` | `fp32` | `fp32` or `bf16`. |
| `IRODORI_CODEC_PRECISION` | `fp32` | `fp32` or `bf16`. |
| `IRODORI_PRELOAD` | `false` | Load the model during startup. |
| `IRODORI_MODEL_LOAD_TIMEOUT` | `300` | Seconds to wait for model loading. |
| `IRODORI_MAX_CONCURRENT_SYNTHESIS` | `1` | Maximum simultaneous synthesis jobs. |
| `IRODORI_SYNTHESIS_WAIT_TIMEOUT` | `300` | Seconds to wait for a synthesis slot. |
| `IRODORI_MAX_BATCH_SIZE` | `1` | Maximum requests or chunks per synthesis batch. `1` disables batching; above `1`, `IRODORI_MAX_CONCURRENT_SYNTHESIS` is ignored. |
| `IRODORI_BATCH_WAIT_MS` | `20` | Milliseconds to wait for more compatible requests before a batch starts. |
| `IRODORI_SDPA_CUDNN` | unset | `0` drops cuDNN from masked attention. cuDNN builds an execution plan for each new input length, so variable-length serving on CUDA runs faster with `0`. |
| `IRODORI_EMPTY_CACHE_INTERVAL` | `10` | Release the accelerator allocator cache every N syntheses. A batch counts as one synthesis. `0` disables it, `1` releases after every synthesis. |
| `IRODORI_VOICES_DIR` | `voices` | Directory scanned for reference voices. |
| `IRODORI_DEFAULT_VOICE` | unset | Used when request omits `voice`. |
| `IRODORI_ALLOW_NO_REF_VOICE` | `true` | Allow `voice: "none"` text-only inference. |
| `IRODORI_DEFAULT_RESPONSE_FORMAT` | `wav` | Default response format. |
| `IRODORI_DEFAULT_NUM_STEPS` | unset | Default sampling steps. When unset, uses the model default (RF: 40, MeanFlow: 4). |
| `IRODORI_DEFAULT_T_SCHEDULE_MODE` | `linear` | Default timestep schedule. |
| `IRODORI_DEFAULT_SWAY_COEFF` | `-1.0` | Default sway coefficient. Used only when `t_schedule_mode` is `sway`. |
| `IRODORI_DEFAULT_DURATION_SCALE` | `1.0` | Default duration scale. |
| `IRODORI_DEFAULT_CFG_SCALE_TEXT` | `3.0` | Default text CFG scale. |
| `IRODORI_DEFAULT_CFG_SCALE_SPEAKER` | `5.0` | Default speaker CFG scale. |
| `IRODORI_DEFAULT_CFG_SCALE_VOICE` | `3.0` | Default Voice caption CFG scale. |
| `IRODORI_DEFAULT_CFG_SCALE_STYLE` | `5.0` | Default Style caption CFG scale. |
| `IRODORI_DEFAULT_CFG_SCALE_TAG` | `5.0` | Default CFG scale of the tags in the text. |
| `IRODORI_DEFAULT_CFG_GUIDANCE_MODE` | `independent` | Default CFG guidance mode: `independent` or `alternating`. |
| `IRODORI_DEFAULT_MAX_SECONDS` | unset | Upper bound of the generated length. Unset uses the checkpoint limit (60 seconds for v5 Small). |
| `IRODORI_DEFAULT_MAX_REF_SECONDS` | unset | Reference-duration override. Unset uses the checkpoint value (120 seconds for v5 Small). |
| `IRODORI_DEFAULT_CHUNKING_ENABLED` | `true` | Enable punctuation-aware chunking by default. |
| `IRODORI_DEFAULT_CHUNK_MIN_CHARS` | `150` | Minimum non-space characters before a split point is used. |
| `IRODORI_DEFAULT_FIRST_SENTENCE_CHUNK_MIN_CHARS` | unset | Minimum non-space characters before the first sentence split point is used. Unset keeps normal `chunk_min_chars` behavior. |

## Development

Install development tools with one backend extra (`cpu` for CPU or macOS MPS):

```bash
uv sync --locked --extra cpu --extra dev
```

Run checks using that environment:

```bash
uv run --no-sync pytest
uv run --no-sync ruff check src tests
uv run --no-sync ruff format --check src tests
uv run --no-sync python -m compileall src tests
```

## License

This server code is released under the MIT License. See [LICENSE](LICENSE).

Model weights and codec assets are distributed separately. Check the Hugging Face model cards for their licenses and usage terms:

- [Aratako/Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)
- [Aratako/Semantic-DACVAE-Japanese-32dim](https://huggingface.co/Aratako/Semantic-DACVAE-Japanese-32dim)

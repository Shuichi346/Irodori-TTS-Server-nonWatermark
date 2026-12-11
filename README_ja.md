<table>
  <thead>
    <tr>
      <th style="text-align:center"><a href="README_ja.md">日本語</a></th>
      <th style="text-align:center"><a href="README.md">English</a></th>
    </tr>
  </thead>
</table>

# Irodori OpenAI TTS Server

音声ウォーターマーク処理を除いた [Irodori-TTS-nonWatermark](https://github.com/Shuichi346/Irodori-TTS-nonWatermark) を使用する、OpenAI Text-to-Speech API互換サーバーです。推論ライブラリのフォーク元は [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) です。

[Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) を対象とし、ボイスクローニング、Voice／Styleキャプション、インラインタグ、継続生成、OpenAI形式の音声レスポンス、長文の自動分割に対応しています。

v5のチェックポイントのみ対応しています。既存クライアントは、以下のv5用リクエストフィールドを使用してください。

通常のリクエストは、全体をまとめた音声を返します。長文では、チャンク単位のServer-Sent Events（SSE）も利用できます。

## このフォークについて

[Irodori-TTS-Server-nonWatermark](https://github.com/Shuichi346/Irodori-TTS-Server-nonWatermark) は [Aratako/Irodori-TTS-Server](https://github.com/Aratako/Irodori-TTS-Server) のフォークです。推論には [Irodori-TTS-nonWatermark](https://github.com/Shuichi346/Irodori-TTS-nonWatermark) を使用し、音声ウォーターマーク処理と `silentcipher` への依存を含みません。

Pythonの配布パッケージ名は `irodori-tts`、インポート名は `irodori_tts` です。モデルの重み、トークナイザー、コーデックは、設定に記載されたHugging Faceリポジトリのアセットを使用します。

依存パッケージのバージョンは次のとおりです。

| パッケージ | 許可範囲 | macOS／CPUのロック済みバージョン |
| --- | --- | --- |
| PyTorch | `>=2.11.0,<2.16.0` | `2.15.0` |
| TorchAudio | `>=2.11.0,<2.12.0` | `2.11.1` |
| torchcodec | `>=1.0.0,<1.1.0` | `1.0.0` |

[TorchAudio 2.11はPyTorchの安定ABIを使用](https://docs.pytorch.org/audio/stable/installation.html)し、PyTorch 2.11以降に対応しています。PyTorchのマイナーバージョンにそろえる必要はありません。[torchcodec 1.0もPyTorch 2.11以降に対応](https://github.com/meta-pytorch/torchcodec#compatibility-with-torch-versions)しています。バックエンドのextraでは、torchaoに `>=0.18.0,<0.19.0` を指定しています。

GPUバックエンドの配布先によって、使用するPyTorchのバージョンが異なります。ロック済みの `cu128` は `2.11.0`、`rocm`（ROCm 7.1）は `2.13.0` です。これらのTorchAudioは `2.11.0`、CPU／macOSは `2.11.1` を使用します。Linux／Windowsの音声入出力には、モデルのバックエンドにかかわらずCPU版torchcodecを使用します。以下の `uv sync --locked` コマンドで、選択した組み合わせをインストールできます。

## 主な機能

- OpenAI互換の `POST /v1/audio/speech`
- ファイル、複数の音声・潜在表現クリップ、`voices.json`、HTTPアップロードによる参照音声の指定
- VoiceキャプションによるVoice Design、Styleキャプション、Speaker Inversion
- 自由形式・範囲指定タグと既存音声からの継続生成
- 音声を生成しない長さ予測：`POST /v1/audio/speech/duration`
- v5 Smallで合計120秒までの参照音声
- 出力形式：`wav`、`mp3`、`flac`、`opus`、`aac`、`pcm`
- 長文の自動分割
- リクエストごとのLoRAアダプターの動的ロード
- 互換性のある同時リクエストと非ストリーミングのテキストチャンクのバッチ処理（任意）
- Bearerトークン認証（任意）

## 必要環境

ローカルのPython環境：

- Python 3.13以降
- uv
- TorchCodecの音声入出力に必要な共有ライブラリ付きFFmpegと、圧縮形式の代替エンコードに使う `ffmpeg` コマンド

Docker環境：

- Docker Composeを利用できるDocker Engine、またはDocker Desktop
- CUDA推論にはNVIDIA Container Toolkit、またはDocker DesktopのGPUサポート
- AMD GPU推論にはROCm対応のDockerホスト

Apple Siliconでローカル推論を行う場合は、`cpu` extraを指定してmacOS用PyTorchホイールを使用します。

## インストール

**現在のv5セットアップ:** ロックはv5更新前の推論ライブラリを参照しています。更新済みの `Irodori-TTS-nonWatermark` を隣に置き、同期後に [ローカル推論のセットアップ](#ローカルのv5推論チェックアウトを使う場合) も実行してください。lockedインストールだけでは、このv5サーバーは起動できません。

ロック済みのCPU／macOS用依存パッケージをインストールします。

```bash
git clone https://github.com/Shuichi346/Irodori-TTS-Server-nonWatermark.git
cd Irodori-TTS-Server-nonWatermark
uv sync --locked --python 3.13 --extra cpu
cp .env.example .env
```

既存のチェックアウトを更新した場合も、PyTorchバックエンドのextraを1つ指定して同期してください。

```bash
uv sync --locked --extra cu128  # NVIDIA CUDA 12.8
uv sync --locked --extra rocm   # AMD ROCm on Linux
uv sync --locked --extra cpu    # CPU or macOS MPS
```

PyTorchバックエンドのextraは同時に複数指定できません。`cu128` はPyTorchのCUDA 12.8配布先、`rocm` はLinux上でROCm配布先、`cpu` はLinux／Windows上でCPU配布先を使用します。

バックエンドのextraを指定して同期した後は、以下の実行コマンドで `uv run --no-sync ...` を使用します。選択したバックエンドを指定せずに環境を再同期するのを防げます。

モデルを初めてロードするとき、既定では [`Aratako/Irodori-TTS-v5-Small`](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) と同梱のトークナイザーをHugging Faceからダウンロードします。ローカルのチェックポイントを使用する場合は、次を設定します。

```bash
IRODORI_CHECKPOINT=/path/to/model.safetensors
```

`IRODORI_HF_CHECKPOINT` には、Hugging Faceリポジトリ内のチェックポイントのサブフォルダーも指定できます。

```bash
IRODORI_HF_CHECKPOINT=Aratako/Irodori-TTS-v5-Small-Quantized/int8-weight-only
```

ローカルのチェックポイントでは、エクスポートした `tokenizer/` を `model.safetensors` の隣に置きます。バリアントのサブフォルダーを使う場合は、その親にも置けます。

MeanFlow推論を使用する場合は、次を設定します。

```bash
IRODORI_HF_CHECKPOINT=Aratako/Irodori-TTS-v5-Small-MF
```

ランタイムはMeanFlowサンプラーを自動選択します。`IRODORI_DEFAULT_NUM_STEPS` を未設定にすると、モデルの既定値（RF：40、MeanFlow：4）を使用します。リクエストの `num_steps` はサーバーの既定値より優先されます。MeanFlowチェックポイントでは、推論時のCFGとSway Samplingの設定は無視されます。公開済みのMeanFlowモデルはVoiceキャプションを受け付けません。

### ローカルのv5推論チェックアウトを使う場合

現在のロックは、公開済みのv5更新前の推論フォークを参照しています。`uv sync --locked` の後に、隣接する更新済みチェックアウトを同じ環境へインストールしてください。

```bash
uv pip install --no-deps --editable ../Irodori-TTS-nonWatermark
uv run --no-sync python -m irodori_openai_tts --host 0.0.0.0 --port 8088
```

両リポジトリを隣に配置します。再同期するとロックされたGit版に戻るため、上記のeditableインストールを再実行します。旧APIのライブラリが入っている場合は、起動時に具体的な手順を表示して停止します。v5対応の再現可能なロック済み配布とDockerビルドには、推論フォークの更新を公開してからサーバーのロックを更新する必要があります。[NOTES.md](NOTES.md#2026-12-11--v5-integration-and-release-order) に手順を記載しています。

**LoRAの制限:** サーバーのロックはPEFT 0.19.1とTorchAO 0.18.0を含みます。上記のeditableインストールは `--no-deps` のため、この組み合わせを変更しません。動的アダプターには互換性のあるPEFTが必要なため、現在のローカル構成ではLoRAアダプターを指定せず使用してください。詳細は [NOTES.md](NOTES.md#2026-12-11--v5-integration-and-release-order) を参照してください。

## 起動

```bash
uv run --no-sync python -m irodori_openai_tts --host 0.0.0.0 --port 8088
```

`uv sync` で選択したPyTorchバックエンドを使用します。Apple Siliconのデバイスを明示する場合は、起動前に `.env` に次の値を設定します。

```dotenv
IRODORI_MODEL_DEVICE=mps
IRODORI_CODEC_DEVICE=cpu
```

ヘルスチェックを呼び出します。

```bash
curl http://localhost:8088/health
```

## Docker

Dockerでの利用には、前述のv5推論フォークの公開とロック更新が必要です。現在のロックでは、起動可能なv5イメージになりません。

Dockerfileの既定イメージは `python:3.13-slim` です。ロック済みの依存パッケージをインストールします。

最初に `.env` を作成します。

```bash
cp .env.example .env
```

イメージのビルドに使うバックエンドを設定します。

```env
IRODORI_TTS_BACKEND=cu128
```

指定できる値は `cu128`、`rocm`、`cpu` です。

初回起動時とサーバーコード更新時には、イメージをビルドしてコンテナを再作成します。

```bash
docker compose up --build --force-recreate
```

ビルド済みのイメージで通常起動する場合は、次を実行します。

```bash
docker compose up
```

NVIDIA GPUの設定を適用する場合は、2つのComposeファイルを指定してビルド・再作成します。

```bash
docker compose -f compose.yaml -f compose.gpu.yaml up --build --force-recreate
```

通常のGPU起動には、次を使用します。

```bash
docker compose -f compose.yaml -f compose.gpu.yaml up
```

AMD ROCmを使用する場合は、`.env` に `IRODORI_TTS_BACKEND=rocm` を設定し、ROCm用Composeファイルを指定してビルド・再作成します。

```bash
docker compose -f compose.yaml -f compose.rocm.yaml up --build --force-recreate
```

通常のROCm起動には、次を使用します。

```bash
docker compose -f compose.yaml -f compose.rocm.yaml up
```

CPU専用のDockerイメージを作成する場合は、ビルド前に `.env` に `IRODORI_TTS_BACKEND=cpu` を設定します。

`./voices` に置いた参照音声はコンテナ内から利用できます。Hugging FaceからダウンロードしたファイルはDockerボリュームに保存され、コンテナを再作成しても再利用できます。

## 使い方

### テキストのみの音声合成

既定の音声設定では、組み込みの `none` を指定して、参照音声なしで合成できます。最初の音声合成リクエストでモデルをロードします。

```bash
curl --fail http://localhost:8088/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"irodori-tts","input":"こんにちは。音声合成のテストです。","voice":"none","response_format":"wav"}' \
  --output speech.wav
```

### 参照音声を使う音声合成

`voices/` に参照音声を置きます。サーバー起動前でも起動後でも追加できます。音声IDを解決するときにディレクトリを走査します。

```text
voices/
  sample.wav
```

音声合成エンドポイントを呼び出します。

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

OpenAI Python SDKを使用する場合：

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

このSDKの例は、全体をまとめた音声レスポンスを受け取ります。チャンク単位のイベントを受け取るには、`stream_format: "sse"` を指定します。

### キャプションとタグ

v5では2つのキャプションを使います。**Voiceキャプション**は話者の声質を、**Styleキャプション**は話し方を指定します。Styleキャプションはどの話者入力にも併用でき、どちらも日本語・英語で記述できます。

参照音声なしのVoice Designでは `voice: "none"` と `irodori.voice_caption` を指定します。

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

Voiceキャプションは参照音声と併用できません。Voiceキャプションを指定し `voice` を省略した場合は、`IRODORI_DEFAULT_VOICE` の代わりにキャプションを使います。

クローンした声の話し方を制御する場合は、登録済み音声とStyleキャプションを組み合わせます。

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

タグは `input` に記述します。`[soft breathy giggle]`、`[calm, matter-of-fact]` などの自由形式タグは英語で話し方や非言語音を指定します。`<whisper>`、`<emphasis>`、`<soft>`、`<fast>`、`<slow>`、`<stress>`、`<forceful>` は閉じタグまで適用されます。タグなしでは平坦な読みになりやすいため、詳細は [推論・制御ガイド](https://github.com/Aratako/Irodori-TTS/blob/main/docs/inference.md) を参照してください。

### 継続生成

既存音声の続きを生成する場合は、その音声と書き起こしを指定します。`input` には続きの本文だけを入れ、レスポンスも新しく生成した部分だけを返します。音声パスはサーバーから参照できるファイルを指定します。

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

継続生成リクエストはチャンクに分割しません。

`none` は `IRODORI_ALLOW_NO_REF_VOICE=true` のとき利用でき、既定で有効です。

## API

### 認証

`.env` に `IRODORI_API_KEY` を設定すると、`/v1` エンドポイントで `Authorization: Bearer <key>` が必要になります。未設定の場合は認証を行いません。`/health` はトークンなしで利用できます。OpenAI SDKでは、`api_key` に設定した値を指定してください。

### `GET /health`

サーバーの状態と現在の設定を返します。このエンドポイントはモデルをロードしません。

### `GET /v1/models`

音声合成エンドポイントが受け付けるモデルIDを返します。

レスポンス例：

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

音声を合成し、音声データを返します。

リクエストフィールド：

| フィールド | 型 | 必須 | 説明 |
| --- | --- | --- | --- |
| `model` | string | はい | `IRODORI_MODEL_NAME` を変更していなければ `irodori-tts` を指定します。 |
| `input` | string | はい | 合成するテキスト。1〜4096文字です。 |
| `voice` | stringまたはobject | いいえ | 音声ID、または `{ "id": "voice_id" }`。省略時は `IRODORI_DEFAULT_VOICE` を使用します。 |
| `response_format` | string | いいえ | `wav`、`mp3`、`flac`、`opus`、`aac`、`pcm`。 |
| `speed` | number | いいえ | `0.25`〜`4.0` の話速。値が大きいほど速くなり、内部では長さの倍率の逆数に変換します。 |
| `stream_format` | string | いいえ | チャンク単位のSSEを受け取るには `sse` を指定します。 |
| `irodori` | object | いいえ | Irodori固有の推論オプション。 |

`stream_format: "sse"` を指定すると、レスポンスは `text/event-stream` になります。バッチ処理が有効でも、テキストチャンクを順番に合成します。チャンクごとに `audio_chunk` イベントを返し、最後に `done` イベントを返します。

チャンク間の声の調子をそろえるには、`voice`、`irodori.ref_wav`、`irodori.ref_wavs` で参照音声を指定します。参照音声を指定しない場合は各チャンクを独立して合成するため、声の調子が変わることがあります。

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

各 `audio_base64` には、そのチャンクの完全な音声ファイルが含まれます。クライアントは、後続チャンクの生成中に、受信済みチャンクをデコードして再生キューに追加できます。

Irodori固有のオプションの例：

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

主な `irodori` オプション：

| フィールド | 説明 |
| --- | --- |
| `num_steps` | サンプリングステップ数。`IRODORI_DEFAULT_NUM_STEPS` より優先します。どちらも未設定の場合はモデルの既定値（RF：40、MeanFlow：4）を使用します。 |
| `seed` | 出力を再現するための固定乱数シード。 |
| `cfg_scale_text` | テキストによるガイダンスの強さ。 |
| `cfg_scale_speaker` | 話者・参照音声によるガイダンスの強さ。 |
| `cfg_scale_voice` / `cfg_scale_style` | Voice／Styleキャプションのガイダンスの強さ。 |
| `cfg_scale_tag` | テキスト中のタグのガイダンスの強さ。 |
| `cfg_guidance_mode` | `independent` または `alternating`。 |
| `lora_adapter` | このリクエスト用に動的ロードするPEFT LoRAアダプターのディレクトリ。ベースチェックポイントにはマージしません。 |
| `t_schedule_mode` | サンプリングスケジュール。通常は `linear` または `sway`。 |
| `sway_coeff` | `t_schedule_mode: "sway"` の場合のSwayスケジュール係数。 |
| `chunking_enabled` | このリクエストの長文自動分割を有効・無効にします。 |
| `chunk_min_chars` | 分割位置として採用するために必要な、空白以外の最小文字数。 |
| `first_sentence_chunk_min_chars` | 最初の文の分割にのみ使用する、空白以外の最小文字数（任意）。 |
| `ref_wav` / `ref_latent` | 1つの参照音声、または計算済み潜在表現のパス。 |
| `ref_wavs` / `ref_latents` | 参照ファイルのパスを順番に指定する配列。ランタイムが連結し、参照音声の長さ制限を適用します。単数形と複数形のフィールドは併用できません。 |
| `max_ref_seconds` | 参照音声の長さ制限。省略時はチェックポイントの値（v5 Smallは120秒）を使用します。 |
| `voice_caption` | 話者の声質。参照音声とは併用できません。 |
| `style_caption` | 話し方。どの話者入力にも併用できます。 |
| `original_text` / `continuation_wav` | 継続元の書き起こしと音声。音声の代わりに `continuation_latent` も指定できます。 |
| `max_seconds` | 生成する長さの上限。省略時はチェックポイントの値（v5 Smallは60秒）を使用します。 |
| `max_voice_len` / `max_style_len` | キャプションの最大トークン長。 |

`caption`、`cfg_scale_caption`、`max_caption_len`、`cfg_scale`、`joint` ガイダンスは受け付けません。v5用フィールドを使用してください。

動的LoRAには [現在の依存関係の制限](#ローカルのv5推論チェックアウトを使う場合) の解消が必要です。ランタイムのプロセスごとにロードし、同じアダプターを再利用します。ベースモデルを使う場合は `lora_adapter` を省略するか、`null`、`"none"`、`"base"` を指定します。

### `POST /v1/audio/speech/duration`

音声を生成せず、同じ `/v1/audio/speech` リクエストが生成する長さを予測します。本文は音声合成と同じです。`response_format` と `stream_format` は無視します。

```bash
curl http://localhost:8088/v1/audio/speech/duration \
  -H "Content-Type: application/json" \
  -d '{"model":"irodori-tts","input":"[calm, measured narration]本日は、ご来店いただき、ありがとうございます。","voice":"none"}'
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

`seconds` は合計秒数、`chunks` は[長文の分割](#長文の分割)と同じ各チャンクの予測です。テキスト、キャプション、参照音声、`speed`、`duration_scale` に従います。継続生成では新しい部分の長さです。合成音声は末尾の無音を除くため、予測より短くなることがあります。

### 音声の管理

サーバーは `IRODORI_VOICES_DIR` 内の音声ファイルを走査します。拡張子を除いたファイル名が音声IDになります。

対応する音声ファイルの拡張子：

- `.wav`
- `.flac`
- `.mp3`
- `.m4a`
- `.ogg`
- `.opus`
- `.aac`
- `.webm`

潜在表現による参照とSpeaker Inversionにも対応しています。

- `.pt`
- `.pth`
- `.speaker.safetensors`

例：

```text
voices/
  alice.wav      -> voice: "alice"
  bob.flac       -> voice: "bob"
  cached.pt      -> voice: "cached"
```

この方法で見つかったファイルは、それぞれ別の音声として扱います。ファイル名が似ていても、同じ話者とは判断しません。

参照音声は、次の4つの方法で指定できます。

| 方法 | 単一の参照 | 複数の参照 | 有効期間 |
| --- | --- | --- | --- |
| `voices/` にファイルを配置 | はい | いいえ | 永続。拡張子を除いたファイル名が音声IDになります。 |
| 音声アップロードAPI | はい | いいえ | 永続。1回のアップロードで1つの音声ファイルを作成・置換します。 |
| `voices/voices.json` のエイリアス | はい | はい | 永続。`ref_wavs` または `ref_latents` で複数のファイルを1つの音声IDにまとめます。 |
| リクエストの `irodori.ref_wav` / `irodori.ref_wavs` | はい | はい | そのリクエストのみ。音声は登録しません。 |

リクエストに直接指定するパスは、クライアントではなくサーバー上で解決します。サーバープロセスから参照できるローカルパスが必要で、HTTP URLは受け付けません。Dockerではコンテナ内から参照できるパスを使用します。サーバー側のパスを指定できないリモートクライアントは、単一の参照音声をアップロードし、その音声IDを利用できます。再利用する複数ファイルのグループは、サーバー側の `voices.json` で定義します。

複数のクリップを1つの音声として永続的に登録するには、`voices/voices.json` を作成します。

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

`voices.json` 内のパスは `IRODORI_VOICES_DIR` からの相対パスです。配列の順に処理します。上の例では3つのクリップを `alice_long` という1つの音声として登録し、他の音声と同じように使用できます。

```json
{
  "model": "irodori-tts",
  "input": "登録済みの複数参照音声を使用します。",
  "voice": "alice_long",
  "response_format": "wav"
}
```

アップロードAPIは1回に1ファイルを受け付け、既存の音声グループにはクリップを追加しません。再利用できる複数クリップの音声を作成するには、各ファイルを配置またはアップロードし、`voices.json` でグループを定義します。登録が不要な単発のリクエストでは、後述する `irodori.ref_wavs` または `irodori.ref_latents` でパスを直接指定できます。

`IRODORI_ALLOW_NO_REF_VOICE=true` の場合は、`voice: "none"` でテキストのみの推論を実行できます。

音声ファイルのエンドポイント：

| メソッド | パス | 説明 |
| --- | --- | --- |
| `GET` | `/v1/audio/voices` | 解決済みの音声一覧を取得します。 |
| `POST` | `/v1/audio/voices` | multipartの `file` と任意の `voice_id` で音声ファイルをアップロードします。 |
| `GET` | `/v1/audio/voices/{voice_id}` | アップロードした音声ファイルのメタデータを取得します。 |
| `PUT` | `/v1/audio/voices/{voice_id}` | アップロードした音声ファイルを置換します。 |
| `DELETE` | `/v1/audio/voices/{voice_id}` | アップロードした音声ファイルを削除します。 |

アップロード例：

```bash
curl http://localhost:8088/v1/audio/voices \
  -F voice_id=sample \
  -F file=@sample.wav
```

## 長い参照音声

Irodori-TTS-v5-Smallは、合計120秒までの参照音声を受け付けます。`irodori.ref_wavs` に複数のクリップを使用する順に指定します。パスはサーバープロセスから参照できるファイルを指定し、Dockerではコンテナ内のパスを使用します。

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

各クリップを個別にエンコードし、指定順に連結して、チェックポイントの参照音声の長さ制限で切り詰めます。v5 Smallは短いクリップを連結して学習しているため、長い参照音声を使う場合は、同じ話者を代表する複数のクリップを指定する方法が推奨されます。1本の長い録音も受け付けますが、主な学習データの構成とは異なるため、その動作は十分に確立されていません。

`ref_latents` でも、計算済み潜在表現ファイルを同じように順番に指定できます。同じリクエスト内で、音声と潜在表現の参照、または単数形と複数形のフィールドを混在させないでください。`irodori.max_ref_seconds` は、長さ制限を明示的に上書きする場合に設定します。省略時はチェックポイントに記録された上限を使用します。

## 長文の分割

長文の分割は既定で有効です。

有効な場合、次の両方を満たした位置でのみテキストを分割します。

- 現在のチャンクに、空白以外の文字が `chunk_min_chars` 以上ある
- 現在の文字が句読点または改行である

`[...]` 内では分割しません。範囲指定タグが分割位置をまたぐ場合は、各チャンクの末尾で閉じて次の先頭で開き直します。タグは文字数に数えません。先頭の自由形式タグは後続チャンクに引き継がれないため、必要な位置で繰り返すか、分割を無効にしてください（1回最大60秒）。

`irodori.first_sentence_chunk_min_chars` を指定すると、最初の文だけ小さな閾値で分割できます。2文目以降は通常の `chunk_min_chars` を使用します。

各チャンクを合成し、1つの音声レスポンスに連結します。[リクエストのバッチ処理](#リクエストのバッチ処理)が有効な場合、非ストリーミングリクエストのチャンクをまとめて投入します。

リクエストごとの上書き例：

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

`irodori.seconds` を指定すると、その固定の長さがリクエスト全体に適用されるため、分割を行いません。継続生成リクエストも分割しません。

## リクエストキュー

既定では、音声合成リクエストを1つずつ実行します。追加のリクエストは、空きができるまで待機します。

次の設定でキューを調整できます。

```env
IRODORI_MAX_CONCURRENT_SYNTHESIS=1
IRODORI_SYNTHESIS_WAIT_TIMEOUT=300
```

モデルのロード待機時間には `IRODORI_MODEL_LOAD_TIMEOUT`、合成の待機時間には `IRODORI_SYNTHESIS_WAIT_TIMEOUT` を使用します。タイムアウトすると、通常のリクエストではHTTP 503を返し、SSEレスポンスの開始後は `error` イベントを返します。

### リクエストのバッチ処理

同時リクエストや、1つの長い非ストリーミングリクエストのチャンクを、1回のモデル呼び出しにまとめられます。

```env
IRODORI_MAX_BATCH_SIZE=4
IRODORI_BATCH_WAIT_MS=20
```

`IRODORI_MAX_BATCH_SIZE` を `1` より大きくすると、キュー内のサンプリング条件に互換性があるリクエスト（ステップ数、CFG、LoRAアダプター、話者の種類などが同じもの）を、その数を上限にまとめて実行します。キュー内の最も古いリクエストを基準に、最大 `IRODORI_BATCH_WAIT_MS` ミリ秒まで追加のリクエストを待ちます。一度に実行するバッチは1つのため、このモードでは `IRODORI_MAX_CONCURRENT_SYNTHESIS` を使用しません。`IRODORI_SYNTHESIS_WAIT_TIMEOUT` は、リクエストの最初のチャンクの実行が始まるまでの待機時間に適用します。バッチが失敗した場合は各リクエストを単独で再試行し、1つの不正なリクエストが他のリクエストまで失敗させるのを防ぎます。

## 設定

サーバーの既定値は環境変数で設定します。ローカル実行でもDocker Composeでも、`.env.example` を `.env` にコピーし、必要に応じて編集してください。

環境変数の接頭辞は `IRODORI_` です。主な設定を以下に示します。対応する推論オプションをリクエストで指定すると、既定値より優先されます。

| 変数 | 既定値 | 説明 |
| --- | --- | --- |
| `IRODORI_HOST` | `0.0.0.0` | サーバーのホスト。 |
| `IRODORI_PORT` | `8088` | サーバーのポート。 |
| `IRODORI_TTS_BACKEND` | `cu128` | Dockerビルドのバックエンド：`cu128`、`rocm`、`cpu`。 |
| `IRODORI_API_KEY` | 未設定 | 任意のBearerトークン。 |
| `IRODORI_MODEL_NAME` | `irodori-tts` | リクエストで使用するモデルID。 |
| `IRODORI_HF_CHECKPOINT` | `Aratako/Irodori-TTS-v5-Small` | `model.safetensors` と、任意で同梱のトークナイザーを含むHugging Faceリポジトリ、または `repo/subfolder`。 |
| `IRODORI_CHECKPOINT` | 未設定 | ローカルのチェックポイントのパス。`IRODORI_HF_CHECKPOINT` より優先します。同梱の `tokenizer/` はチェックポイントの隣、またはバリアントのサブフォルダーの親に置きます。 |
| `IRODORI_CODEC_REPO` | `Aratako/Semantic-DACVAE-Japanese-32dim` | DACVAEコーデックのリポジトリまたはパス。 |
| `IRODORI_MODEL_DEVICE` | `auto` | `auto`、`cuda`、`mps`、`cpu`。 |
| `IRODORI_CODEC_DEVICE` | `auto` | `auto`、`cuda`、`mps`、`cpu`。 |
| `IRODORI_MODEL_PRECISION` | `fp32` | `fp32` または `bf16`。 |
| `IRODORI_CODEC_PRECISION` | `fp32` | `fp32` または `bf16`。 |
| `IRODORI_PRELOAD` | `false` | サーバー起動時にモデルをロードします。 |
| `IRODORI_MODEL_LOAD_TIMEOUT` | `300` | モデルのロードを待つ秒数。 |
| `IRODORI_MAX_CONCURRENT_SYNTHESIS` | `1` | 同時に実行する音声合成ジョブの上限。 |
| `IRODORI_SYNTHESIS_WAIT_TIMEOUT` | `300` | 合成の空きを待つ秒数。 |
| `IRODORI_MAX_BATCH_SIZE` | `1` | 1回のバッチで処理するリクエストまたはチャンクの上限。`1` でバッチ処理を無効にします。`1` より大きい場合、`IRODORI_MAX_CONCURRENT_SYNTHESIS` は使用しません。 |
| `IRODORI_BATCH_WAIT_MS` | `20` | バッチ開始前に、互換性のある追加リクエストを待つミリ秒数。 |
| `IRODORI_SDPA_CUDNN` | 未設定 | `0` でマスク付きAttentionからcuDNNを除きます。cuDNNは入力長ごとに実行プランを構築するため、入力長が変動するCUDAサービングでは `0` の方が速くなります。 |
| `IRODORI_EMPTY_CACHE_INTERVAL` | `10` | N回の合成ごとにアクセラレーターのアロケーターキャッシュを解放します。1バッチを1回と数えます。`0` で無効、`1` で毎回解放します。 |
| `IRODORI_VOICES_DIR` | `voices` | 参照音声を走査するディレクトリ。 |
| `IRODORI_DEFAULT_VOICE` | 未設定 | リクエストで `voice` を省略した場合に使用します。 |
| `IRODORI_ALLOW_NO_REF_VOICE` | `true` | `voice: "none"` によるテキストのみの推論を許可します。 |
| `IRODORI_DEFAULT_RESPONSE_FORMAT` | `wav` | 既定の出力形式。 |
| `IRODORI_DEFAULT_NUM_STEPS` | 未設定 | 既定のサンプリングステップ数。未設定時はモデルの既定値（RF：40、MeanFlow：4）を使用します。 |
| `IRODORI_DEFAULT_T_SCHEDULE_MODE` | `linear` | 既定のタイムステップスケジュール。 |
| `IRODORI_DEFAULT_SWAY_COEFF` | `-1.0` | 既定のSway係数。`t_schedule_mode` が `sway` の場合のみ使用します。 |
| `IRODORI_DEFAULT_DURATION_SCALE` | `1.0` | 既定の長さの倍率。 |
| `IRODORI_DEFAULT_CFG_SCALE_TEXT` | `3.0` | 既定のテキストCFGスケール。 |
| `IRODORI_DEFAULT_CFG_SCALE_SPEAKER` | `5.0` | 既定の話者CFGスケール。 |
| `IRODORI_DEFAULT_CFG_SCALE_VOICE` | `3.0` | VoiceキャプションのCFGスケール。 |
| `IRODORI_DEFAULT_CFG_SCALE_STYLE` | `5.0` | StyleキャプションのCFGスケール。 |
| `IRODORI_DEFAULT_CFG_SCALE_TAG` | `5.0` | テキスト中のタグのCFGスケール。 |
| `IRODORI_DEFAULT_CFG_GUIDANCE_MODE` | `independent` | `independent` または `alternating`。 |
| `IRODORI_DEFAULT_MAX_SECONDS` | 未設定 | 生成の最大秒数。未設定時はチェックポイントの上限（v5 Smallは60秒）。 |
| `IRODORI_DEFAULT_MAX_REF_SECONDS` | 未設定 | 参照音声の長さ制限の上書き。未設定時はチェックポイントの上限（v5 Smallは120秒）を使用します。 |
| `IRODORI_DEFAULT_CHUNKING_ENABLED` | `true` | 句読点を考慮した分割を既定で有効にします。 |
| `IRODORI_DEFAULT_CHUNK_MIN_CHARS` | `150` | 分割位置として採用するために必要な、空白以外の最小文字数。 |
| `IRODORI_DEFAULT_FIRST_SENTENCE_CHUNK_MIN_CHARS` | 未設定 | 最初の文の分割に必要な、空白以外の最小文字数。未設定時は通常の `chunk_min_chars` の動作を使用します。 |

## 開発

バックエンドのextraを1つ指定し、開発ツールをインストールします（CPUまたはmacOS MPSでは `cpu`）。

```bash
uv sync --locked --extra cpu --extra dev
```

その環境でチェックを実行します。

```bash
uv run --no-sync pytest
uv run --no-sync ruff check src tests
uv run --no-sync ruff format --check src tests
uv run --no-sync python -m compileall src tests
```

## ライセンス

サーバーのコードはMITライセンスで公開しています。[LICENSE](LICENSE) を参照してください。

モデルの重みとコーデックのアセットは別途配布されています。ライセンスと利用条件は、Hugging Faceのモデルカードを確認してください。

- [Aratako/Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)
- [Aratako/Semantic-DACVAE-Japanese-32dim](https://huggingface.co/Aratako/Semantic-DACVAE-Japanese-32dim)

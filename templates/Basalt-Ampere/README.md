# Basalt-Ampere

[Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere) is the NVIDIA Ampere (`sm_86`, RTX 30-series) fork of the [Basalt](https://github.com/jesdga95/basalt) inference engine, which itself runs only on Blackwell cards. It serves the same `.basalt` model packs on port 8080 with OpenAI and Anthropic compatible APIs and a built-in chat web UI. Mixture-of-experts models can keep the experts that do not fit on the card in system RAM.

Use this template for an RTX 3090. For an RTX 4090, use [Basalt-Ada](../Basalt-Ada/README.md). For an RTX 5090 or RTX PRO 6000, use [Basalt](../Basalt/README.md).

## Details

- **Image**: [`docker.io/djmbritt/basalt-ampere:v0.11.0-b85f4f1`](https://hub.docker.com/r/djmbritt/basalt-ampere), about 2.2 GB. Basalt-Ampere publishes no image of its own, so this one is compiled from commit [`b85f4f1`](https://github.com/dunkman/Basalt-Ampere/commit/b85f4f1) with [`dockerfiles/Dockerfile.basalt-ampere`](../../dockerfiles/Dockerfile.basalt-ampere).
- **Port**: `8080`: API (`/v1`), web UI (`/`), `/health`, API docs at `/docs`
- **GPU**: tested on the RTX 3090 (24 GB). The image holds kernels for `sm_86` Ampere cards only, so it does not run on an A100 (`sm_80`). The host needs driver R580 or newer (`cuda_driver_version: "13.0"`).
- **RAM**: 30 GB for Qwen4 and Muse Glimmer. Mistral 5 Nano holds its experts in system RAM and needs a host with 64 GB (`ram_gb: 60`).
- **Boot time**: 11 to 17 minutes on hosts that had to download everything. The endpoint shows "Service Initializing" until `/health` returns 200.

### Why not the release archive

The newest release when this template was made, v0.11.0-ampere.2, misreads Mistral 5 Nano prompts of about 8,200 to 12,300 tokens on a single `sm_86` card. The fix ([#120](https://github.com/dunkman/Basalt-Ampere/pull/120)) came after it. The same commits also read Muse Glimmer prompts about 2.7 times as fast ([#121](https://github.com/dunkman/Basalt-Ampere/pull/121)). Move to a release once one includes both.

## Variants

| Variant | Pack | Size | KV cache | Context | Parallel slots | Input |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen4 35B A3B | [`jesdga/Qwen4-35B-A3B-Basalt`](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) NVFP4 | 34 GB | int8 | 131,072 | 4 | text, images, video |
| Mistral 5 Nano | [`jesdga/Mistral-5-Nano-Basalt`](https://huggingface.co/jesdga/Mistral-5-Nano-Basalt) MXFP4 | 59 GB | int8 | 131,072 | 1 | text, images |
| Muse Glimmer 1.5 30B | [`jesdga/Muse-Glimmer-1.5-Basalt`](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt) NVFP4 | 19 GB | int8 | 131,072 | 4 | text, images, video |

- **Qwen4 35B A3B** fits a 24 GB card whole: every expert stays in VRAM (19.1 GiB used, 2.2 GiB free at start), and the n-gram table is read from disk.
- **Mistral 5 Nano** is a 95B model with about 7B parameters active per token. Its 512 experts per layer sit in 46 GiB of page-locked system RAM, and the card caches copies of the ones in use. It runs one request at a time; others queue.
- **Muse Glimmer 1.5 30B** is dense and fits the card with its DFlash 2 drafter (16.3 GiB of weights).

The image is compiled for these three model families only. For another one, rebuild it with, for example, `--build-arg BASALT_MODELS="qwen4exp;qwen35"`, or `all`.

## How it runs

The image's entrypoint is the `basalt` binary, so each variant passes its settings as `basalt serve` flags with no config file or shell script:

```json
"cmd": [
  "serve",
  "--model", "/models/Qwen4-35B-A3B-NVFP4.basalt",
  "--alias", "%%global.variables.MODEL_ALIAS%%",
  "--kv", "%%global.variables.KV_CACHE%%",
  "--max-context", "%%global.variables.MAX_CONTEXT%%",
  "--max-running", "%%global.variables.MAX_RUNNING%%",
  "--vision", "dynamic",
  "--fit-max-tokens",
  "--host", "0.0.0.0", "--port", "8080",
  "--allowed-host", "*",
  "--health-loading", "503",
  "--api-key", "%%global.variables.API_KEY%%"
]
```

The pack comes from the job's `HF` resource and is mounted at `/models`. `--health-loading 503` makes `/health` return 503 until the weights are loaded, so Nosana's health check waits for the model. The settings are global variables:

| Variable | Meaning |
| --- | --- |
| `API_KEY` | Key clients must send on `/v1/*`. **Change it before you deploy** |
| `MODEL_ALIAS` | The model name the API reports |
| `MAX_CONTEXT` | Longest context in tokens. Every slot can reach it |
| `MAX_RUNNING` | Requests that run at once. Not available on Mistral 5 Nano |
| `KV_CACHE` | KV cache type. Qwen4: `fp16`, `int8`, `nvfp4`. Mistral 5 Nano: `fp8`, `int8`. Muse Glimmer: `fp16`, `int8`, `fp8`, `nvfp4`. Only `int8` was tested here |

Any other [Basalt flag](https://github.com/dunkman/Basalt-Ampere/blob/ampere-sm86/docs/configuration/index.md) can be added to `cmd`.

## Usage

```bash
curl https://<port-8080-url>/v1/chat/completions \
  -H "Authorization: Bearer <your API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen4-35b-a3b",
    "messages": [{"role": "user", "content": "Hello!"}],
    "reasoning_effort": "low"
  }'
```

- `/health` is open. Everything under `/v1` returns 401 without the key.
- `reasoning_effort`: Qwen4 takes `none`, `low`, `high`, `max`. Mistral 5 Nano and Muse Glimmer always reason first, and `none` means `low` there.
- Images go in a message as `image_url` parts. Qwen4 and Muse Glimmer also read video (not tested here).
- The Anthropic Messages API is at `/v1/messages`, with the key in `x-api-key`.

## Tested on Nosana

Each variant was deployed once on an RTX 3090 ($0.192 per hour) on 2026-12-27, with `reasoning_effort: low` and 500 new tokens per request. Output speed was measured from a client over the internet. Prompt speed is from the server's log, because uploading a long prompt to a host with a slow connection takes longer than reading it. Cost is the hourly price divided by throughput, so it assumes the endpoint is kept busy.

| Variant | Ready after | 1 request | Parallel | Prompt read (8K / 31K / 103K tokens) | Per 1M output | Per 1M input |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen4 35B A3B | 17 min | 174 to 248 tok/s | 322 to 325 tok/s over 4 | 4,749 / 7,558 / 8,331 tok/s | $0.22 to $0.31, $0.17 over 4 | $0.01 |
| Mistral 5 Nano | 11 min | 140 to 189 tok/s | 1 slot | 2,261 / 3,833 / 3,944 tok/s | $0.28 to $0.38 | $0.01 to $0.02 |
| Muse Glimmer 1.5 30B | 11 min | 62 to 126 tok/s | 97 to 157 tok/s over 4 | 2,592 / 2,372 / 1,795 tok/s | $0.42 to $0.86, $0.34 to $0.55 over 4 | $0.02 to $0.03 |

All three answered an image question, returned an OpenAI tool call, answered on `/v1/messages`, refused a request without the key, and found a number hidden in each long prompt. Mistral 5 Nano also found it at 9,414 and 11,353 tokens, inside the range the release misreads.

- Hosts: Qwen4 on a Ryzen 7 5800X with 47 GB RAM (driver 580.196.07), Mistral 5 Nano on a Xeon E5-2699 v3 with 63 GB RAM (driver 580.82.09), Muse Glimmer on a Ryzen 5 3500X with 31 GB RAM (driver 615.71.09).
- Speed varies with the text, because drafting guesses predictable text such as code more often.
- Host driver 595.91.07 has stopped the Blackwell build of Basalt at start on Nosana. It was avoided in these tests, so it is untested here.

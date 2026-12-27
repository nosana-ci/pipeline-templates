# Basalt-Ada

[Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) is the NVIDIA Ada Lovelace (`sm_89`, RTX 40-series) fork of the [Basalt](https://github.com/jesdga95/basalt) inference engine, which itself runs only on Blackwell cards. It serves the same `.basalt` model packs on port 8080 with OpenAI and Anthropic compatible APIs and a built-in chat web UI. Mixture-of-experts models can keep the experts that do not fit on the card in system RAM.

Use this template for an RTX 4090. For an RTX 3090, use [Basalt-Ampere](../Basalt-Ampere/README.md). For an RTX 5090 or RTX PRO 6000, use [Basalt](../Basalt/README.md).

## Details

- **Image**: [`docker.io/djmbritt/basalt-ada:v0.10.0-ada.2`](https://hub.docker.com/r/djmbritt/basalt-ada), about 2.2 GB. Basalt-Ada publishes no image of its own, so this one is built from [`dockerfiles/Dockerfile.basalt-ada`](../../dockerfiles/Dockerfile.basalt-ada): the project's [v0.10.0-ada.2 Linux release archive](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.10.0-ada.2) on a CUDA 13.4.3 runtime.
- **Port**: `8080`: API (`/v1`), web UI (`/`), `/health`, API docs at `/docs`
- **GPU**: **Ada Lovelace only**: RTX 4090 (24 GB). The host needs driver R580 or newer.
- **RAM**: 30 GB for Qwen4 and Muse Glimmer. Mistral 5 Nano holds its experts in system RAM and needs a host with 64 GB (`ram_gb: 60`).
- **Boot time**: the model pack downloads before the container starts, then loading takes under a minute. The endpoint shows "Service Initializing" until `/health` returns 200.

## Variants

| Variant | Pack | Size | KV cache | Context | Parallel slots | Input |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen4 35B A3B | [`jesdga/Qwen4-35B-A3B-Basalt`](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) NVFP4 | 34 GB | nvfp4 | 131,072 | 4 | text, images, video |
| Mistral 5 Nano | [`jesdga/Mistral-5-Nano-Basalt`](https://huggingface.co/jesdga/Mistral-5-Nano-Basalt) MXFP4 | 59 GB | int8 | 131,072 | 1 | text, images |
| Muse Glimmer 1.5 30B | [`jesdga/Muse-Glimmer-1.5-Basalt`](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt) NVFP4 | 19 GB | nvfp4 | 131,072 | 4 | text, images, video |

- **Qwen4 35B A3B** fits a 24 GB card whole: every expert stays in VRAM (19.1 GiB used, about 2.5 GiB free at start), and the n-gram table is read from disk.
- **Mistral 5 Nano** is a 95B model with about 7B parameters active per token. Its 512 experts per layer sit in 46 GiB of page-locked system RAM, and the card caches copies of the ones in use. It runs one request at a time; others queue.
- **Muse Glimmer 1.5 30B** is dense and fits the card with its DFlash 2 drafter (16.3 GiB of weights).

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

To move to a newer Basalt-Ada release, rebuild the image with `--build-arg BASALT_RELEASE=<tag> --build-arg BASALT_SHA256=<sha256 of the Linux archive>`.

The pack comes from the job's `HF` resource and is mounted at `/models`. `--health-loading 503` makes `/health` return 503 until the weights are loaded, so Nosana's health check waits for the model. The settings are global variables:

| Variable | Meaning |
| --- | --- |
| `API_KEY` | Key clients must send on `/v1/*`. **Change it before you deploy** |
| `MODEL_ALIAS` | The model name the API reports |
| `MAX_CONTEXT` | Longest context in tokens. Every slot can reach it |
| `MAX_RUNNING` | Requests that run at once. Not available on Mistral 5 Nano |
| `KV_CACHE` | KV cache type. Qwen4: `fp16`, `int8`, `nvfp4`. Mistral 5 Nano: `fp8`, `int8`. Muse Glimmer: `fp16`, `int8`, `fp8`, `nvfp4` |

Any other [Basalt-Ada flag](https://github.com/KurrynDev13/Basalt-Ada/blob/main/docs/configuration/index.md) can be added to `cmd`.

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
- Images go in a message as `image_url` parts. Qwen4 and Muse Glimmer also read video.
- The Anthropic Messages API is at `/v1/messages`, with the key in `x-api-key`.

## Tested on Nosana

Each variant was deployed on the NVIDIA 4090 market ($0.40 per hour) on 2026-12-21 and measured from a client over the internet, with `reasoning_effort: low` and 500 new tokens per request. Cost is the hourly price divided by throughput, so it assumes the endpoint is kept busy.

| Variant | Ready after | 1 request | Parallel | Prompt read (8K / 30K / 100K tokens) | Per 1M output | Per 1M input |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen4 35B A3B | about 7 min | 239 to 283 tok/s | 560 to 611 tok/s over 4 | 2,637 / 7,327 / 10,552 tok/s | $0.39 to $0.46, $0.18 to $0.20 over 4 | $0.01 to $0.04 |
| Mistral 5 Nano | 23 min | 115 to 132 tok/s | 1 slot | 2,115 / 4,278 / 5,621 tok/s | $0.84 to $0.97 | $0.02 to $0.05 |
| Muse Glimmer 1.5 30B | 4 min | 93 to 108 tok/s | 186 to 192 tok/s over 4 | 1,312 / 1,539 / 1,345 tok/s | $1.03 to $1.19, $0.58 to $0.60 over 4 | $0.07 to $0.08 |

All three answered an image question, returned an OpenAI tool call, answered on `/v1/messages` and refused requests without the key.

- Hosts: Qwen4 on an EPYC 7402 with 31 GB RAM (driver 595.99.02), Mistral 5 Nano on a Ryzen 9 5950X with 63 GB RAM (driver 615.71.09), Muse Glimmer on a Ryzen 5 7600 with 31 GB RAM (driver 580.196.07).
- Ready times depend on the host's download speed and on whether it already holds the pack. Mistral's 59 GB pack took about 20 minutes to download.
- Speed varies by host. One 4090 host decoded Qwen4 at only 79 to 82 tok/s with the same placement (every expert in VRAM); that host's own Nosana benchmark scores are about a third of the other hosts' at 115 W, so its card is power-limited.
- Muse Glimmer reads long prompts slowly on Ada: a 93K-token prompt took 69 seconds.
- Qwen4 and Muse Glimmer were run on this image. Mistral 5 Nano was measured with the same release archive installed at container start on the stock CUDA image, before the image existed, and has not been rerun on it.

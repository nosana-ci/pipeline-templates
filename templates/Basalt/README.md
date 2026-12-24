# Basalt

[Basalt](https://github.com/jesdga95/basalt) ([basaltllm.com](https://basaltllm.com)) is an LLM inference engine written for NVIDIA Blackwell GPUs. It runs each model from a single `.basalt` pack (NVFP4 and FP8 weights, the tokenizer, chat template, a drafter for speculative decoding and the vision encoder) and serves it on port 8080 with OpenAI and Anthropic compatible APIs, plus a built-in chat web UI. Mixture-of-experts models can keep the experts that do not fit on the card in system RAM.

## Details

- **Image**: [`docker.io/iphands/basalt-blackwell:cu1343-sm120-bb70ebe`](https://hub.docker.com/r/iphands/basalt-blackwell), about 2.2 GB. A community build of Basalt commit `bb70ebe` on CUDA 13.4.3. Basalt does not publish an image of its own.
- **Port**: `8080`: API (`/v1`), web UI (`/`), `/health`, API docs at `/docs`
- **GPU**: **Blackwell sm_120 only**: RTX 5090, RTX PRO 6000. The host needs driver R580 or newer. Basalt does not run on Ampere, Ada or Hopper cards (3090, 4090, A6000, H100), even though they have enough VRAM, so pick a 5090 or Pro 6000 market when you deploy.
- **VRAM**: the Qwen, Inkling and Gemma variants are sized for a 32 GB RTX 5090; DeepSeek V4.1 Flash needs a 96 GB RTX PRO 6000.
- **Boot time**: the model pack downloads before the container starts, which takes about 8 to 10 minutes for a 34 GB pack on an uncached host. Loading takes under a minute after that. The endpoint shows "Service Initializing" until `/health` returns 200.

## Variants

| Variant | Pack | Size | KV cache | Context | Parallel slots | Input |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen4 35B A3B | [`jesdga/Qwen4-35B-A3B-Basalt`](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) NVFP4 | 34 GB | int8 | 131,072 | 4 | text, images, video |
| Qwen3.8 27B | [`jesdga/Qwen3.8-27B-Basalt`](https://huggingface.co/jesdga/Qwen3.8-27B-Basalt) QUASAR NVFP4 | 21 GB | int8 | 131,072 | 4 | text, images, video |
| Qwen3.6 35B A3B | [`jesdga/Qwen3.6-35B-A3B-Basalt`](https://huggingface.co/jesdga/Qwen3.6-35B-A3B-Basalt) NVFP4 | 23 GB | int8 | 131,072 | 4 | text, images, video |
| Inkling 2 Mini | [`jesdga/Inkling-2-Mini-Basalt`](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt) NVFP4-MX8 | 20 GB | int8 | 131,072 | 1 | text, images |
| Gemma 4 26B A4B | [`jesdga/Gemma-4-Basalt`](https://huggingface.co/jesdga/Gemma-4-Basalt) NVFP4-F8 | 18 GB | fp8 | 131,072 | 1 | text, images |
| Gemma 4 31B | [`jesdga/Gemma-4-Basalt`](https://huggingface.co/jesdga/Gemma-4-Basalt) NVFP4-F8 | 26 GB | fp8 | 131,072 | 1 | text, images |
| Gemma 4 12B | [`jesdga/Gemma-4-Basalt`](https://huggingface.co/jesdga/Gemma-4-Basalt) F8 | 14 GB | fp8 | 131,072 | 1 | text |
| Mistral 5 Nano (Preview) | [`jesdga/Mistral-5-Nano-Basalt`](https://huggingface.co/jesdga/Mistral-5-Nano-Basalt) MXFP4 | 59 GB | int8 | 131,072 | 4 | text, images |
| DeepSeek V4.1 Flash | [`jesdga/DeepSeek-V4.1-Flash-1214-Basalt`](https://huggingface.co/jesdga/DeepSeek-V4.1-Flash-1214-Basalt) 1214 UD-IQ1_M | 260 GB | fp8 | 262,144 | 4 | text, images |

### Mistral 5 Nano (Preview)

Mistral 5 Nano Preview (NemoChonk Nano: 95B parameters, about 7B active a token, 512 experts a layer) needs Basalt 0.9.0, so this variant runs `docker.io/iphands/basalt-blackwell:cu1343-sm120-e013a79`, a build of the `v0.9.0` tag, instead of the image the other variants use. Its pack is 59 GB, which does not fit on a 32 GB RTX 5090: the card holds the projections, the caches and part of the experts, and the other experts sit in page-locked system RAM, where the CPU computes them. The job definition therefore asks for at least **64 GB of RAM** and **70 GB of free disk** (`ram_gb` and `disk_gb` under `meta.system_requirements`), on top of the 5090.

`--expert-cache 6000` (the `EXPERT_CACHE` variable) caps the experts kept on the card at 6,000 of 14,848. Basalt 0.9.0 otherwise fills the card with experts and then cannot find room to read a long prompt: every prompt longer than a few thousand tokens failed with `no room on the card for the prompt path` and restarted the engine ([jesdga95/basalt#3203](https://github.com/jesdga95/basalt/issues/3203)). Raising `--vram-reserve-mib` to 2048 did not help. The cap leaves about 3.7 GB for the prompt path and costs no measurable decode speed. When an image with the upstream fix ([05e044f](https://github.com/jesdga95/basalt/commit/05e044f4f57c6ac43843684d2e05becad81762dd)) is published, the cap can go.

The model always thinks first. Reasoning effort is `low`, `high` (the default) or `max`, and the thinking comes back as `reasoning_content`. Mistral recommends `temperature=1.0`, `top_p=1.0` and `min_p=0.005`. The release's MTP block drafts tokens (`--spec 4` is Basalt's default for this model).

### DeepSeek V4.1 Flash

DeepSeek V4.1 Flash (1214 release) is a 384-expert mixture-of-experts model with a 1M-token context. Its pack is 260 GB, so the variant needs a 96 GB **RTX PRO 6000** (`vram_total_mb` is 90 GB). Basalt keeps the most-used experts on the card and the rest in system RAM. Experts that fit in neither are read from the pack on disk, which works but slows decoding, so the host's RAM sets the speed. The host also needs about 270 GB of free disk for the pack.

The first start on a host downloads the whole 260 GB pack, which takes the longest of any variant. Give the deployment a timeout of at least 3 hours.

Basalt also supports Qwen3.8-Flash-Next, Hy4-flash and ERNIE-5.5-Flash. Their packs are 70 to 170 GB and need the same 96 GB card and large RAM, and they are not part of this template yet. GLM-5.3-Flash has no published pack.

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
  "--health-loading", "503"
]
```

The pack comes from the job's `HF` resource and is mounted at `/models`. `--health-loading 503` makes `/health` return 503 until the weights are loaded, so Nosana's health check waits for the model. The other flags are set by global variables:

| Variable | Meaning |
| --- | --- |
| `MODEL_ALIAS` | The model name the API reports, and what clients send as `model` |
| `MAX_CONTEXT` | Longest context in tokens. Every slot can reach it |
| `MAX_RUNNING` | Requests that run at once (1 to 64). Slots share one KV pool that grows with the conversations |
| `KV_CACHE` | KV cache type. Qwen models: `fp16`, `int8`, `nvfp4`. Gemma 4: `fp16`, `fp8`. Inkling: `fp16`, `fp8`, `int8`, `nvfp4` |

Any other [Basalt flag](https://github.com/jesdga95/basalt/blob/main/docs/configuration/index.md) can be added to `cmd`.

## Usage

The endpoint is open to anyone with the URL. To require a key, add `"--api-key", "<your key>"` to `cmd` and send it as `Authorization: Bearer <your key>`.

```bash
curl https://<port-8080-url>/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen4-35b-a3b",
    "messages": [{"role": "user", "content": "Hello!"}],
    "reasoning_effort": "none"
  }'
```

- `GET /v1/models` lists the model and its settings.
- `reasoning_effort` turns thinking on or off: `none` is off; the other values depend on the model.
- Images go in a message as `image_url` parts, the OpenAI way. Video works the same way on the Qwen variants.
- The Anthropic Messages API is at `/v1/messages`.
- Inkling 2 Mini can still think on image requests sent with `reasoning_effort: none`, and its reasoning counts against `max_tokens`. Leave it a few hundred tokens of room.

## Test runs

Each variant was deployed on an NVIDIA 5090 market on Nosana. The decode speed is for one request with `reasoning_effort: none`.

| Variant | Boot (uncached host) | Decode, 1 request | Parallel | Images |
| --- | --- | --- | --- | --- |
| Qwen4 35B A3B | 8 to 10 min | 366 to 417 tok/s | 805 tok/s over 4 requests | yes |
| Qwen3.8 27B | about 5 min | 191 tok/s | 505 tok/s over 4 requests | yes |
| Qwen3.6 35B A3B | about 5 min | 547 tok/s | 1,262 tok/s over 4 requests | yes |
| Inkling 2 Mini | about 3 min | 253 tok/s | 1 slot | yes |
| Gemma 4 26B A4B | about 5 min | 336 tok/s | 1 slot | yes |
| Gemma 4 31B | about 6 min | 122 tok/s | 1 slot | yes |
| Gemma 4 12B | about 6 min | 194 tok/s | 1 slot | text only |
| Mistral 5 Nano (Preview) | 11 to 13 min | 157 to 234 tok/s (`reasoning_effort: low`) | 276 tok/s over 4 requests | yes |

Mistral 5 Nano was also checked on long prompts: Basalt read 12K tokens at about 10,900 tok/s and 50K at about 13,000 tok/s, and a passphrase hidden in the middle of a 112K-token prompt came back exactly. Tool calls came back as `tool_calls`. Its decode speed depends on the host's RAM and PCIe, because about 60% of the experts are computed from system RAM: a second 5090 host decoded at 45 to 154 tok/s.

One host failed to pull the image (`image not known`) and the job ended before the container started. Redeploying put it on another host. If a deployment stops within a few minutes, check the job's errors for that message.

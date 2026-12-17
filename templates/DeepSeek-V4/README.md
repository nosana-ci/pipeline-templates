# DeepSeek V4 Flash

DeepSeek V4 Flash served by [llama.cpp](https://github.com/ggml-org/llama.cpp) `llama-server`, with an OpenAI-compatible API on port 8080.

## Variants

### Flash UD-IQ2_M (llama.cpp)

- **Model**: [`unsloth/DeepSeek-V4-Flash-0731-GGUF`](https://huggingface.co/unsloth/DeepSeek-V4-Flash-0731-GGUF), `UD-IQ2_M` quant in three GGUF parts (about 91 GB)
- **VRAM required**: 96 GB or more
- **Context**: 32,768 tokens by default
- **Image**: `ghcr.io/ggml-org/llama.cpp:server-cuda`, pinned by digest

Nosana downloads the GGUF files before the container starts. On a host without them cached this takes a while: expect the deployment to need well over an hour before the health check passes. On a host that has them cached it is online in about 2 minutes.

## Performance

Measured on an NVIDIA RTX Pro 6000 (96 GB) with llama.cpp build b13409 and the default settings above (32K context, 4 parallel slots), through the Nosana endpoint.

**Single request**: about 72.6 tokens/s output, first token after about 1.1 s.

| Prompt tokens | Prompt processing | Time to first token | Output speed |
| --- | --- | --- | --- |
| 476 | 1,780 tok/s | 1.3 s | 70.5 tok/s |
| 1,865 | 2,159 tok/s | 2.0 s | 70.4 tok/s |
| 7,423 | 2,395 tok/s | 4.6 s | 68.3 tok/s |
| 14,834 | 2,373 tok/s | 7.9 s | 68.0 tok/s |
| 27,802 | 2,191 tok/s | 16.1 s | 68.5 tok/s |

| Concurrent requests | Total output | Output per request | Slowest first token |
| --- | --- | --- | --- |
| 1 | 56 tok/s | 73.5 tok/s | 1.1 s |
| 2 | 93 tok/s | 63.2 tok/s | 1.4 s |
| 4 | 161 tok/s | 50.3 tok/s | 1.3 s |
| 8 | 175 tok/s | 50.1 tok/s | 6.8 s |

The server has 4 slots, so beyond 4 concurrent requests the extra ones wait for a free slot: total throughput levels off and their first token arrives later.

The model reasons before it answers, so even short questions use some tokens: "17 × 23" took 33 output tokens to answer 391.

## Settings

Set these in the job definition's `global.variables` before deploying:

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLAMA_API_KEY` | `change-me-deepseek` | API key required on every request. Change it. |
| `CONTEXT_SIZE` | `32768` | Context window passed to `--ctx-size`. A larger value needs more VRAM. |

Sampling defaults follow the model's recommendations: temperature 1.0, top-p 1.0, min-p 0.01. The chat template from the GGUF is used (`--jinja`).

## Usage

The model is served as `deepseek-v4-flash`.

- **Chat completions**: `POST /v1/chat/completions`
- **Models**: `GET /v1/models`
- **Health**: `GET /health`
- **Web UI**: open the deployment URL in a browser

```bash
curl https://<your-deployment-url>/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer change-me-deepseek" \
  -d '{
    "model": "deepseek-v4-flash",
    "messages": [{ "role": "user", "content": "Hello!" }]
  }'
```

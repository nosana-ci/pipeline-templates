# DeepSeek V4 Flash

DeepSeek V4 Flash served by [llama.cpp](https://github.com/ggml-org/llama.cpp) `llama-server`, with an OpenAI-compatible API on port 8080.

## Variants

### Flash UD-IQ2_M (llama.cpp)

- **Model**: [`unsloth/DeepSeek-V4-Flash-0731-GGUF`](https://huggingface.co/unsloth/DeepSeek-V4-Flash-0731-GGUF), `UD-IQ2_M` quant in three GGUF parts (about 91 GB)
- **VRAM required**: 96 GB or more
- **Context**: 32,768 tokens by default
- **Image**: `ghcr.io/ggml-org/llama.cpp:server-cuda`, pinned by digest

Nosana downloads the GGUF files before the container starts. On a host without them cached this takes a while: expect the deployment to need well over an hour before the health check passes.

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

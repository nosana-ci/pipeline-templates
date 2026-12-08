# SGLang

OpenAI-compatible LLM inference with [SGLang](https://github.com/sgl-project/sglang), the
high-throughput serving engine from LMSYS: RadixAttention prefix caching, continuous
batching, and structured output, tool calling and reasoning parsers built in.

The template runs the official `lmsysorg/sglang:v1.0.0-runtime` image and serves one model
from Hugging Face on port 30000.

## Available Models

### Qwen 3.5 9B
- **Model**: [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), Apache 2.0, BF16 weights (19.3 GB)
- **Context**: 64K tokens (`CONTEXT_LENGTH`); the model supports 262K
- **Modalities**: Text, Image
- **Served as**: `qwen3.5-9b`
- **VRAM Required**: ~28 GB, for 32 GB GPUs such as the RTX 5090

## Configuration

The settings are global variables at the top of the job definition:

| Variable | Default | Meaning |
| --- | --- | --- |
| `SERVED_MODEL_NAME` | `qwen3.5-9b` | The `model` name clients send |
| `CONTEXT_LENGTH` | `65536` | Longest prompt plus answer, in tokens |
| `MEM_FRACTION_STATIC` | `0.85` | Share of GPU memory for weights and the KV cache; the rest is left for activations and CUDA graphs |
| `MAX_RUNNING_REQUESTS` | `16` | Requests decoded at the same time; more are queued |

## Sizing

The BF16 weights take 19.3 GB. With `--mem-fraction-static 0.85` on a 32 GB card about
8 GB is left for the cache. Qwen 3.5 is a hybrid model: only 8 of its 32 layers use full
attention, the others use linear attention with a fixed-size state, so the KV cache costs
only 32 KiB per token and 8 GB holds well over 200K tokens across all requests.

A 24 GB card does not fit the BF16 weights plus a cache; use the Qwen template's Ollama
variant there.

The weights are fetched as a Nosana `HF` resource, so a host that has served the template
before starts without downloading them again, and the server runs with
`HF_HUB_OFFLINE=1`.

## Features

- OpenAI-compatible `/v1/chat/completions`, `/v1/completions` and `/v1/models`
- Reasoning output: the `qwen3` reasoning parser moves the `<think>` block into `reasoning_content`
- Tool calling with the `qwen3_coder` parser, the format Qwen 3.5 emits
- RadixAttention reuses the KV cache of shared prompt prefixes across requests
- Continuous health check on `GET /health`

## Usage

```bash
curl https://your-deployment-url/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3.5-9b",
    "messages": [{"role": "user", "content": "What is the capital of France?"}],
    "max_tokens": 1024
  }'
```

The answer is in `choices[0].message.content` and the model's reasoning in
`choices[0].message.reasoning_content`. To skip the reasoning, add
`"chat_template_kwargs": {"enable_thinking": false}` to the request.

## Notes

The image is built on CUDA 13.0 and needs an NVIDIA driver of 580 or newer on the host.

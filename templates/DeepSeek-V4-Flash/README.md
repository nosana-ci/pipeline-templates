# DeepSeek V4 Flash

DeepSeek V4 Flash is DeepSeek's fast mixture-of-experts model: 284B parameters with 13B active per token, a 1M-token context window, and three modes (non-thinking, Think High and Think Max). This template serves the official 0731 release through the llama.cpp server, using an Unsloth Dynamic GGUF small enough for one 96 GB GPU.

## Included Model

### V4 Flash 0731 UD-IQ2_M
- **Weights**: [`unsloth/DeepSeek-V4-Flash-0731-GGUF`](https://huggingface.co/unsloth/DeepSeek-V4-Flash-0731-GGUF), `UD-IQ2_M` (91 GB in three files)
- **Server**: llama.cpp `server-cuda12-v1.1.1`
- **Context Length**: 32K tokens served (the model supports 1M)
- **Modalities**: Text
- **VRAM Required**: 96 GB GPUs such as the RTX PRO 6000
- **Use Case**: a frontier-class open model for chat, coding and agentic tool use on a single GPU

## Why this quant

The full model is 160 GB, and Unsloth's lossless `UD-Q8_K_XL` is 162 GB, so neither fits one GPU. `UD-IQ2_M` is the largest quant that fits beside the KV cache on a 96 GB card. It trades some quality for that: Unsloth recommends 3-bit (`UD-IQ3_XXS`, 103 GB) or more when memory allows. llama.cpp's `--fit` option, on by default, keeps the context you ask for and moves expert weights to system memory if the GPU runs short, which slows generation but avoids an out-of-memory crash.

## Configuration

Global variables at the top of the job definition:

| Variable | Default | Meaning |
| --- | --- | --- |
| `MODEL_NAME` | `deepseek-v4-flash` | The model name the API reports and clients send |
| `CONTEXT_LENGTH` | `32768` | Context size in tokens |

Sampling defaults follow DeepSeek's recommendation: `temperature 1.0`, `top_p 1.0`. For agentic work DeepSeek suggests `top_p 0.95`, which a client can send per request.

## First start

The host downloads the llama.cpp image and the 91 GB of weights before the server starts, then loads the weights into the GPU. On the test host, which had not run this template before, `/health` answered about 5 minutes after the job started, download included. Slower hosts can take 30 minutes or more to pull 91 GB, so use a timeout well above that.

## Usage

The server exposes an OpenAI-compatible API on port 8080.

```bash
curl https://<your-deployment-url>/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-v4-flash",
    "messages": [{"role": "user", "content": "Write a haiku about GPUs."}]
  }'
```

Thinking (Think High) is on by default and the reasoning arrives in `message.reasoning_content`. Per request:

- Turn thinking off: `"chat_template_kwargs": {"enable_thinking": false}`
- Think Max: `"chat_template_kwargs": {"reasoning_effort": "max"}` (DeepSeek recommends a context of at least 384K for it, which does not fit this GPU)

Tool calling works through the standard `tools` field.

The API has no authentication. Add `--api-key <key>` to the `cmd` list if the endpoint should be private.

## Test results

Deployed on an NVIDIA RTX PRO 6000 (96 GB) on 2026-12-09, with the job definition as committed:

- `/health` answered 288 seconds after the job started; `/v1/models` lists `deepseek-v4-flash` with a 32768-token context and 4 slots
- Thinking on: "What is 17*23? Answer with just the number." returned `391`, with the reasoning in `reasoning_content`
- Thinking off (`enable_thinking: false`): "Name the capital of France in one word." returned `Paris` with no reasoning
- Tool calling: a `get_weather` tool and "What is the weather in Paris right now?" returned `get_weather({"city": "Paris"})` with `finish_reason: tool_calls`
- Generation ran at about 68 tokens per second for a single request

## Resources

- [DeepSeek V4 Flash 0731 model card](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731)
- [Unsloth DeepSeek V4 guide](https://unsloth.ai/docs/models/deepseek-v4)
- [llama.cpp server documentation](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)

# Muse Glimmer

Muse Glimmer is a 30-billion-parameter causal language model with a dedicated perception encoder, distilled from Muse Spark and built for autonomous agentic tasks on consumer hardware. It combines multi-step reasoning, tool use, multimodal understanding and failure recovery in a single model. Served through Ollama, this template deploys `muse-glimmer:30b` with an OpenAI-compatible API. A second variant runs Muse Glimmer 1.5 on llama.cpp.

## Included Models

### 30B
- **Model Tag**: `muse-glimmer:30b` (27.9B parameters, Q4_K_M)
- **Model Size**: 18.2 GB
- **Context Length**: 128K tokens
- **Modalities**: Text, Image
- **VRAM Required**: ~18 GB at 32K context (24 GB-class GPUs and up)
- **Use Case**: Agentic workflows, tool calling, coding assistants, screenshot and document understanding

NVIDIA support for this architecture landed in Ollama 0.32.8, so the template needs at least that version. The `30b-mlx` tag is an Apple Silicon build and is not applicable to Nosana GPU nodes.

### 1.5 30B (llama.cpp)

[Muse Glimmer 1.5](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) keeps the 30B size and adds video input and a 1M-token context. This variant serves it with [llama.cpp](https://github.com/ggml-org/llama.cpp) on port 8080 instead of Ollama, sized for a 24 GB card such as the RTX 4090.

- **Image**: `ghcr.io/ggml-org/llama.cpp:server-cuda`, pinned by digest to build `b13559`. Muse Glimmer 1.5 images and video need a build from 2026-12-18 or later.
- **Model**: [`unsloth/Muse-Glimmer-1.5-30B-GGUF`](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF) `UD-Q4_K_XL` (15.7 GB), the `Q4_K_M` vision projector (1.7 GB) and the `Q4_K_M` DFlash-2 drafter (1.9 GB) for speculative decoding
- **Context Length**: 131,072 tokens shared by 4 parallel slots, so 32,768 per request. Set `PARALLEL` to `1` to give one request the full 131,072.
- **Modalities**: Text, Image, Video
- **Model name**: `muse-glimmer-1.5-30b`
- **Sampling**: `temperature` 1.0, `top_p` 0.95, `top_k` 64, as Meta recommends

| Variable | Meaning |
| --- | --- |
| `LLAMA_API_KEY` | The key clients must send as `Authorization: Bearer <key>`. `change-me-muse-glimmer` is a placeholder: set your own before you deploy. |
| `CONTEXT_SIZE` | Total context in tokens, divided over the slots |
| `PARALLEL` | Requests answered at the same time |

The model reasons at `xhigh` effort unless a request says otherwise. Send `"reasoning_effort": "low"` (or `medium`, `high`) for shorter answers.

```bash
curl https://<your-nosana-endpoint>/v1/chat/completions \
  -H "Authorization: Bearer $LLAMA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "muse-glimmer-1.5-30b",
    "reasoning_effort": "low",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

#### Tested on Nosana

On an RTX 4090 (NVIDIA 4090 market, $0.40 an hour), 2026-12-21: the endpoint answered about 8.5 minutes after the job started on a host without the files. Measured from a laptop over the endpoint, at `low` reasoning effort and 500 new tokens a request:

| Load | Output | Cost per million output tokens |
| --- | --- | --- |
| 1 request | 113 tok/s | $0.99 |
| 4 requests at once | 224 tok/s in total (64 each) | $0.50 |

A 7.6K-token prompt was read at 1,950 tok/s and a 26K-token one at 2,580 tok/s, which is $0.04 to $0.06 per million input tokens. These costs are the hourly price divided by the measured throughput, so they hold for an endpoint that is busy all the time. The drafter's guesses were accepted about two thirds of the time. Image input and tool calls answered, and requests without the key got 401. Job: [HgQ5h621NseJyvyCVE7cUSiP473K6ozVgcXRUthYdoR2](https://explore.nosana.com/jobs/HgQ5h621NseJyvyCVE7cUSiP473K6ozVgcXRUthYdoR2).

## Highlights

- **End-to-end agentic task completion**: strong results on DeepSearch QA, MCP-Atlas, 𝛕3-Bench and SWE-Bench
- **Reliable tool use**: precise function-call schemas across extended workflows
- **Multi-step reasoning**: coherent plans over long horizons
- **Failure recovery**: diagnoses failed or unexpected tool results and retries instead of halting
- **Multimodal input**: interleaved text and images through a dedicated perception encoder
- **Scaffold compatibility**: works with OpenClaw, Hermes Agent and similar orchestration patterns
- **Controllable effort**: selectable reasoning strengths to trade quality against speed
- **Multilingual**: trained on data from more than 100 languages
- **Automatic model download**: the model is pulled automatically on startup

## Benchmarks

Reported by Meta, compared with Gemma4-31B and Qwen3.6-27B (thinking mode):

| Category | Benchmark | Muse Glimmer-30B | Gemma4-31B | Qwen3.6-27B |
| --- | --- | --- | --- | --- |
| General Agentic | MCP Atlas (Public) | 75.5 | 54.2 | 62.5 |
| | DeepSearch QA | 74.6 | 61.7 | 71.1 |
| | 𝛕3-Banking | 23.5 | 15.1 | 16.7 |
| | WildClawBench | 47.6 | 37.6 | 43.2 |
| | GDPVal-AA v2 | 953 | 811 | 1141 |
| | Gaia2 | 43.3 | 36.4 | 40.0 |
| | SkillsBench (with skills) | 44.3 | 32.4 | 46.6 |
| | OSWorld-Verified | 65.9 | 58.5 | 75.6 |
| Agentic Coding | SWE-Bench Pro | 51.2 | 36.9 | 50.2 |
| | SWE-Bench Verified | 76.0 | 66.6 | 77.2 |
| | TerminalBench 2.1 (with terminus2) | 51.7 | 43.4 | 60.7 |
| | SciCode | 43.6 | 43.4 | 39.8 |
| Multimodal | Charxiv Reasoning | 78.8 | 77.7 | 78.4 |
| | ScreenSpot Pro | 75.4 | 75.9 | 76.1 |
| | OmniDocBench v1.5 | 75.8 | 72.5 | 77.8 |
| | MMMU Pro | 74 | 73 | 75 |
| General Reasoning | IFBench | 77.0 | 76.0 | 70.8 |
| | AIME 2026 | 94.7 | 89.2 | 94.1 |
| | GPQA Diamond (AA) | 83.5 | 85.7 | 84.2 |
| | HLE Text (AA) | 22.0 | 23.6 | 23.1 |
| | AA-LCR | 80.0 | 68.3 | 73.3 |
| | Beam128K | 65.1 | 58.2 | 63.0 |

## Usage

The Ollama variant is served on port 11434 with OpenAI-compatible endpoints:

- **Chat Completions**: `POST /v1/chat/completions`
- **Generate**: `POST /api/generate`
- **Model Info**: `GET /api/tags`

### Example Request

```bash
curl http://your-deployment-url:11434/api/chat \
  -d '{
    "model": "muse-glimmer:30b",
    "messages": [{"role": "user", "content": "Plan and run a three-step research task."}]
  }'
```

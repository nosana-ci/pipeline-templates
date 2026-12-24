# Strata

[Strata](https://github.com/Niko1221/Strata) is an open-source engine (MIT) that runs large mixture-of-experts LLMs on consumer GPUs. It keeps the shared layers and the most-used experts on the card and the rest in system RAM, and serves the model on port 8080 with OpenAI and Anthropic compatible APIs, so it works with Claude Code, Codex CLI, OpenCode and other tools.

## Details

- **Image**: [`ghcr.io/niko1221/strata`](https://github.com/Niko1221/Strata/pkgs/container/strata), the official image: `0.2.36-cuda13` for Qwen4 and Mistral 5 Nano (about 0.7 GB to download) and `0.2.41-cuda13` for DeepSeek, which needs 0.2.39 or newer. It bundles all of Strata's engines and is set up entirely by environment variables.
- **Port**: `8080`: OpenAI API at `/v1`, Anthropic API at `/`, and `/health`.
- **GPU**: NVIDIA RTX 20, 30, 40 and 50 series and the matching RTX A cards. The `cuda13` image needs host driver 580 or newer.
- **Boot time**: For Qwen4 and Mistral 5 Nano, Strata downloads its own pinned model files on the first start, inside the container, then prepares and loads them. For DeepSeek, Nosana downloads the files before the container starts and mounts them at `/models`. The endpoint shows "Service Initializing" until the server answers `/health`.

## Variants

| Variant | `FAMILY` / `MODEL` | Pack size | Made for | Input |
| --- | --- | --- | --- | --- |
| Qwen4 35B A3B Balanced | `qwen4-35b-a3b` / `Balanced` | 22.6 GB | 24 GB card | text, images |
| Mistral 5 Nano Compact | `nemochonk` / `Compact` | 38.2 GB | 24 GB card and 48 GB of RAM | text, images |
| DeepSeek V4.1 Flash 1214 IQ1_S | `deepseek41` / `GSQ-RCO-IQ1_S` | 104 GB, plus a 111 GB lookup table on disk | 96 GB card, 64 GB of RAM, 250 GB of disk | text, images |

### Mistral 5 Nano Compact

[Mistral 5 Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (NemoChonk Nano) is a mixture-of-experts model with 95B parameters, about 7B of them active for each token. Strata's [Compact pack](https://huggingface.co/strata-engine/NemoChonk-Nano-95B-A7B-Preview-Strata) is 38.2 GB, more than a 24 GB card holds, so Strata keeps the most-used experts on the card and the rest in system RAM. The job definition therefore asks for **46 GB of RAM** and **60 GB of free disk** next to the card (`ram_gb` and `disk_gb` under `meta.system_requirements`); about two thirds of the hosts on the NVIDIA 4090 market have that much. Strata's own minimum for Compact is 32 GB of RAM, which is not tested here.

The variant sets `DRAFTING` to `mtp`, which downloads the 1.1 GB MTP drafter, and `VISION` to `on`, which downloads the 1.7 GB image reader. With both, a first start downloads 39.9 GB. Strata answers one request at a time for this model: requests sent together wait their turn.

Mistral releases the model under its Mistral 5 Ecosystem Open-Weight License. A company that runs a model-as-a-service business, or with more than 1 billion US dollars of yearly revenue, needs a commercial licence from Mistral.

### DeepSeek V4.1 Flash 1214 IQ1_S

DeepSeek V4.1 Flash has 763B parameters, 6 of 384 experts active per layer. This is the 1.5-bit build from [ISTA-DASLab](https://huggingface.co/ISTA-DASLab/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF). Strata keeps the most-used experts on the card and the rest in RAM, and reads the lookup table (Engram) from disk a row at a time.

### Tested on Nosana

Qwen4 and Mistral 5 Nano ran on the NVIDIA 4090 market ($0.40 an hour) on 2026-12-21 with image `0.2.36-cuda13`. Speeds are measured from a laptop over the endpoint, at `low` reasoning effort and 500 new tokens a request. The cost columns are the hourly price divided by the measured throughput, so they hold for an endpoint that is busy all the time.

| Variant | Host RAM | First boot | Output | Prompt read (8K to 100K tokens) | Cost per million output tokens | Cost per million input tokens |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen4 35B A3B Balanced | 30 GB | 34 min | 86 tok/s | 2,000 to 4,570 tok/s | $1.30 | $0.02 to $0.06 |
| Mistral 5 Nano Compact | 63 GB | 18 min | 108 tok/s | 2,790 to 5,190 tok/s | $1.02 | $0.02 to $0.04 |

- **First boot** runs from the job starting on a host without the files to `/health` reporting the model loaded. Most of it is the download, which depends on the host: the Qwen4 host fetched its 25.8 GB at about 25 MB/s.
- **Parallel requests** add no throughput on a 24 GB card. Two Qwen4 requests at once gave 88 tok/s in total, and four gave 72. Mistral 5 Nano stayed at about 105 tok/s in total with two or four.
- Both loaded with a 131,072-token context, answered image input and tool calls, and returned 401 without the key. Qwen4 also answered on the Anthropic `/v1/messages` endpoint.
- Jobs: Qwen4 [D1pqtrf3QA6wYHQCeFf2DXQyoTrMJzo2BZ8AJYA5xQXJ](https://explore.nosana.com/jobs/D1pqtrf3QA6wYHQCeFf2DXQyoTrMJzo2BZ8AJYA5xQXJ), Mistral 5 Nano `7oEQzfXnbpyFqyUfMEJDB1v4scyafWdJBt5WdrCjpVu8` (a confidential deployment, so it has no public page).

An earlier run of Qwen4 Balanced on an RTX 3090 (image `0.2.33-cuda13`, 2026-12-17) booted in about 16 minutes and decoded at 64 tok/s. Job: [8q6naUKKmpUPGqKeeHuCKN5eUWT7imdtVCTD2JVDmQCB](https://explore.nosana.com/jobs/8q6naUKKmpUPGqKeeHuCKN5eUWT7imdtVCTD2JVDmQCB).

DeepSeek V4.1 Flash 1214 IQ1_S on an RTX PRO 6000, 2026-12-23, with a 500,000-token context and four requests at once: one request ran at 71 to 116 tok/s and four together at 138 tok/s. Prompts were read at 950 to 3,300 tok/s, faster for longer ones, so a 439K-token prompt took 144 seconds to the first token. Chat, tools, JSON schema, images and `/v1/messages` all answered. These numbers are from the [gateway job](../LLM-Gateway-DeepSeek/), which runs the same image and settings; its README has the full tables.

This variant's own job, a few hours later on another host, was ready in about 10 minutes, download included, and ran at similar speeds: 71 to 117 tok/s for one request, 126 tok/s for four together, and 38 seconds to the first token of a 112K-token prompt. The same API checks answered, and requests without the key got 401. It read a number and named two shapes correctly from images, but called a plain red square orange. Job: [AMBDYVfBqdEp5CyqNjSVt3SshUeCn2AUgPYLPWuDT8Ye](https://explore.nosana.com/jobs/AMBDYVfBqdEp5CyqNjSVt3SshUeCn2AUgPYLPWuDT8Ye).

## The API key

Strata will not serve beyond localhost without a key, and every request except `GET /health` must send `Authorization: Bearer <key>`. Set `API_KEY` to your own value of 16 characters or more (`openssl rand -hex 24` makes one) before you deploy. The template's `change-me-strata-api-key` is a placeholder: anyone who reads this README knows it.

## Settings

| Variable | Meaning |
| --- | --- |
| `API_KEY` | The key clients must send |
| `MODEL` | The pack to run (see Variants) |
| `VISION` | `on` reads images, `off` skips the image reader (0.9 GB for Qwen4, 1.7 GB for Mistral 5 Nano, 0.5 GB for DeepSeek) |
| `KV` | Qwen4 only. Conversation memory format: `int8`, `q4_0` (half the memory), `k8v4`, `fp16` |
| `DRAFTING` | Mistral 5 Nano only. The drafter that guesses tokens ahead: `mtp` or `off` |

For Qwen4 and Mistral 5 Nano, Strata picks the context length and the number of parallel requests that fit the card. The DeepSeek variant sets them through the `CONTEXT` (500000) and `PARALLEL` (4) variables. To set them yourself on the other two, add `CONTEXT` (`32k`, `64k`, `128k`, `256k` or a number) or `PARALLEL` (1 to 8) to the container's `env`. The full list is in Strata's [Docker guide](https://github.com/Niko1221/Strata/blob/main/docs/DOCKER.md#settings).

## Usage

The model name comes from `GET /v1/models`.

```bash
curl https://<your-nosana-endpoint>/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "<model from /v1/models>",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

For Claude Code, set `ANTHROPIC_BASE_URL=https://<your-nosana-endpoint>` and `ANTHROPIC_AUTH_TOKEN=$API_KEY`.

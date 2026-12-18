# Strata

[Strata](https://github.com/Niko1221/Strata) is an open-source engine (MIT) that runs large mixture-of-experts LLMs on consumer GPUs. It keeps the shared layers and the most-used experts on the card and the rest in system RAM, and serves the model on port 8080 with OpenAI and Anthropic compatible APIs, so it works with Claude Code, Codex CLI, OpenCode and other tools.

## Details

- **Image**: [`ghcr.io/niko1221/strata:0.2.33-cuda13`](https://github.com/Niko1221/Strata/pkgs/container/strata), the official image (about 0.7 GB to download). It bundles all of Strata's engines and is set up entirely by environment variables.
- **Port**: `8080`: OpenAI API at `/v1`, Anthropic API at `/`, and `/health`.
- **GPU**: NVIDIA RTX 20, 30, 40 and 50 series and the matching RTX A cards. The `cuda13` image needs host driver 580 or newer.
- **Boot time**: Strata downloads its own pinned model files on the first start, inside the container, then prepares and loads them. The endpoint shows "Service Initializing" until the server answers `/health`.

## Variants

| Variant | `FAMILY` / `MODEL` | Pack size | Made for | Input |
| --- | --- | --- | --- | --- |
| Qwen4 35B A3B Balanced | `qwen4-35b-a3b` / `Balanced` | 22.6 GB | 24 GB card | text, images |

### Tested on Nosana

Qwen4 35B A3B Balanced on an RTX 3090, 2026-12-17: first boot on an uncached host took about 16 minutes (image pull, model download and preparation), after which `/health` reported the model loaded with a 131,072-token context and images on. Decode ran at 64 tok/s for a single request, with the drafter accepting about half its guesses. Chat completions, image input and the Anthropic `/v1/messages` endpoint all answered; requests without the key got 401. Job: [8q6naUKKmpUPGqKeeHuCKN5eUWT7imdtVCTD2JVDmQCB](https://explore.nosana.com/jobs/8q6naUKKmpUPGqKeeHuCKN5eUWT7imdtVCTD2JVDmQCB).

## The API key

Strata will not serve beyond localhost without a key, and every request except `GET /health` must send `Authorization: Bearer <key>`. Set `API_KEY` to your own value of 16 characters or more (`openssl rand -hex 24` makes one) before you deploy. The template's `change-me-strata-api-key` is a placeholder: anyone who reads this README knows it.

## Settings

| Variable | Meaning |
| --- | --- |
| `API_KEY` | The key clients must send |
| `MODEL` | The pack to run (see Variants) |
| `VISION` | `on` reads images, `off` skips the 0.9 GB image reader |
| `KV` | Conversation memory format: `int8`, `q4_0` (half the memory), `k8v4`, `fp16` |

Strata picks the context length and the number of parallel requests that fit the card. To set them yourself, add `CONTEXT` (`32k`, `64k`, `128k`, `256k` or a number) or `PARALLEL` (1 to 8) to the container's `env`. The full list is in Strata's [Docker guide](https://github.com/Niko1221/Strata/blob/main/docs/DOCKER.md#settings).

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

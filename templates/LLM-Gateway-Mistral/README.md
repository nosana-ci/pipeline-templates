# Managed Mistral inference

Internal gateway template serving Mistral 5 Nano on [Basalt-Ada](../Basalt-Ada/) for RTX 4090
markets and on vLLM for 96 GB cards. Like the other gateway templates, importing it does not
start a deployment: an administrator enables a priced model on an approved market and
client-manager injects the shared `VLLM_API_KEY` and creates the deployment.

## Mistral 5 Nano Basalt-Ada

Mistral 5 Nano Preview (95B parameters, about 7B active per token, text and images) served as
`mistralai/mistral-5-nano` from Basalt's MXFP4 pack (`jesdga/Mistral-5-Nano-Basalt`, 59 GB).
The job is the public Basalt-Ada template's Mistral 5 Nano variant with three changes for the
gateway: the op is `server`, the alias is the catalog's model name, and the key comes from
`VLLM_API_KEY`.

**Hardware.** Basalt-Ada runs **only on Ada Lovelace sm_89** (RTX 40-series), driver R580 or
newer. `vram_total_mb` is 23552, which 3090, A5000 and 5090 cards also meet, and Basalt-Ada
will not start on any of them. Enable this variant only on 4090 markets.

**Memory.** The card holds the projections and copies of the experts in use; all 512 experts
per layer sit in 46 GiB of page-locked system RAM. `ram_gb` is 60, which selects hosts with
64 GB. The job also needs 80 GB of disk for the pack.

**API key.** Basalt takes its key only as a command-line flag. The entrypoint is a one-line
`/bin/sh` wrapper that runs `basalt` with the flags in `cmd` plus `--api-key "$VLLM_API_KEY"`.
If the variable is unset or empty, the wrapper exits before Basalt starts. `/health` stays
open for the health check; `/v1/*` needs the key.

**Port.** Basalt serves on 8080, not 8000 like the vLLM gateway templates.

**Capacity.** This job runs one request at a time; the others queue. That request can use the whole
500,000-token context, whose cache takes about 3 GiB of the card. On a 4090 it decodes at about 115
to 132 tokens/s and reads prompts at 2,100 to 5,600 tokens/s, so a 500K-token prompt takes about 90
seconds or more before the first token, and the queue waits behind it. Clients should stream long
prompts. The model
always reasons before it answers: `reasoning_effort` takes `low`, `high` (the default) and
`max`, and `none` means `low`.

**Boot.** The 59 GB pack took about 20 minutes to download on an uncached host, then loaded in
30 seconds. `--health-loading 503` keeps `/health` at 503 until then.

The measurements are from the public template's run on the NVIDIA 4090 market on 2026-12-21
with a 131,072-token context; the 500,000-token setting has not been measured.
This gateway job itself has not been deployed.

## Mistral 5 Nano MXFP4

The same model, listed separately as `mistralai/mistral-5-nano-mxfp4` because the dashboard approves
each model name only once. vLLM serves it from Mistral's official checkpoint
(`mistralai/NemoChonk-Nano-95B-A7B-Preview`, 63.3 GB) with the whole model on the card.

**Text only.** `--language-model-only` skips the vision encoder, so this model does not accept
images. The Basalt-Ada variant does.

**Image.** Mistral 5 support is not in a numbered vLLM release yet; vLLM's recipe asks for 0.37.0
or a nightly. The template pins the nightly built from commit `c389fd6` (2026-12-23). Move to a
numbered release once one includes the model.

**Hardware.** One 96 GB RTX PRO 6000 (Blackwell), or a larger Hopper or Blackwell card such as an
H200. `vram_total_mb` is 96000, which leaves out 80 GB cards. The image is built on CUDA 13.2.
vLLM's recipe asks for driver R595 or newer on RTX Blackwell cards, but with these flags the job
ran on a Pro 6000 Server Edition host with driver 580.196.07.

**Flags.** `--moe-backend humming` replaces vLLM's automatic choice for the experts; in a DGX
Spark test on the vLLM pull request it was faster than the automatic choice, by 22% with 16
requests at once. The speculative decoding flags use the checkpoint's built-in
multi-token-prediction head with three draft tokens. The `--override-generation-config.*` flags
set Mistral's recommended sampling as the default, because vLLM does not apply `min_p` by itself.

Both of those options are passed as dotted keys, never as one JSON value: the node parses any
argument that begins with `{` into an object and podman then refuses the job. The
[Nemotron template](../LLM-Gateway-Nemotron/) describes the error.

**Reasoning.** As above, the model always reasons. vLLM accepts `low`, `high` (the default) and
`max`, and rejects other values.

**Context.** 500,000 tokens, the same as the Basalt-Ada variant; the model supports up to 1M.
`context_length` in `info.json` has to match `MAX_MODEL_LEN`. The weights take 55.6 GiB of the
card and the cache holds 4.46M tokens, about 8.9 full-length conversations.

**Tested.** This job ran on the NVIDIA Pro 6000 SE market on 2026-12-23 with `VLLM_API_KEY` set in
its environment. `/v1/models` returned 401 without the key, and chat and a tool call worked with
it. It was ready about 6 minutes after the job started, on a host with a 3 Gbps connection.
Measured from the client, at `low` effort:

| Requests at once | Total tokens/s | Each, median tokens/s |
| --- | --- | --- |
| 1 | 80 to 115 | 80 to 115 |
| 4 | 323 | 93 |
| 8 | 513 | 75 |
| 16 | 860 | 62 |

With 24 requests, eight waited about 13 seconds for a slot. Prompts are read at about 8,500 to
10,300 tokens/s: the first token took 13 seconds for 134K tokens, 26 for 263K and 57 for 489K. The
model found a code hidden in each of them, with no memory errors.

**Long prompts slow everyone down.** While two 263K-token prompts were being read, a short request
waited 19 seconds for its first token and then ran at 12 tokens/s.

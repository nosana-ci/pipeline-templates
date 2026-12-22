# Managed Mistral inference

Internal gateway template serving Mistral 5 Nano on [Basalt-Ada](../Basalt-Ada/) for RTX 4090
markets. Like the other gateway templates, importing it does not start a deployment: an
administrator enables a priced model on an approved market and client-manager injects the
shared `VLLM_API_KEY` and creates the deployment.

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

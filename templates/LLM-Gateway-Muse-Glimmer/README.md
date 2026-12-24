# Managed Muse Glimmer inference

Internal gateway template serving Muse Glimmer 1.5 30B on [Basalt-Ada](../Basalt-Ada/) for RTX
4090 markets. Like the other gateway templates, importing it does not start a deployment: an
administrator enables a priced model on an approved market and client-manager injects the
shared `VLLM_API_KEY` and creates the deployment.

## Muse Glimmer 1.5 30B Basalt-Ada

Meta's Muse Glimmer 1.5 30B (dense, text, images and video) served as
`meta/muse-glimmer-1.5-30b` from Basalt's NVFP4 pack (`jesdga/Muse-Glimmer-1.5-Basalt`,
19 GB) with its DFlash 2 drafter. The job is the public Basalt-Ada template's Muse Glimmer
variant with three changes for the gateway: the op is `server`, the alias is the catalog's
model name, and the key comes from `VLLM_API_KEY`.

**Hardware.** Basalt-Ada runs **only on Ada Lovelace sm_89** (RTX 40-series), driver R580 or
newer. `vram_total_mb` is 23552, which 3090, A5000 and 5090 cards also meet, and Basalt-Ada
will not start on any of them. Enable this variant only on 4090 markets.

**API key.** Basalt takes its key only as a command-line flag. The entrypoint is a one-line
`/bin/sh` wrapper that runs `basalt` with the flags in `cmd` plus `--api-key "$VLLM_API_KEY"`.
If the variable is unset or empty, the wrapper exits before Basalt starts. `/health` stays
open for the health check; `/v1/*` needs the key.

**Port.** Basalt serves on 8080, not 8000 like the vLLM gateway templates.

**Capacity.** `MAX_RUNNING` is 4: up to four requests run at once and the rest queue. Each can
use the whole 500,000-token context. The KV cache is NVFP4 (3.7 KiB a token, so about 1.8 GiB for
one full conversation) and grows with the conversations. The weights and drafter take 16.3 GiB of
the 24 GB card, so four full conversations do not fit at once. Basalt grants fewer slots when the
card cannot hold them; `engine.batch_slots_granted` in `/metrics` gives the number.

**Speed.** On a 4090 one request decodes at about 93 to 108 tokens/s and four together at about
186 to 192 tokens/s in total. Long prompts are read slowly, at 1,300 to 1,500 tokens/s: a 93K-token
prompt took 69 seconds before the first token, and at that rate a 500K-token prompt takes about 6
minutes or more. Clients should stream long prompts and allow long timeouts. The model always
reasons before it answers, and `none` means `low`.

**Boot.** The 19 GB pack downloads first, then loads in under a minute. `--health-loading 503`
keeps `/health` at 503 until then.

The measurements are from the public template's run on the NVIDIA 4090 market on 2026-12-21
with a 131,072-token context; the 500,000-token setting has not been measured.
This gateway job itself has not been deployed.

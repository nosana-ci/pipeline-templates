# Managed Qwen inference

Internal gateway template serving Qwen3.8-27B and Qwen4-35B-A3B on vLLM, and Qwen4-35B-A3B on
Basalt for RTX 5090 markets and on Basalt-Ada for RTX 4090 markets. Client-manager injects the shared
`VLLM_API_KEY` and creates a confidential INFINITE deployment only after an administrator
enables a priced model on an approved market. Importing this template does not start a
deployment.

## Sizing

The template runs on a 96 GB card, the RTX Pro 6000, to serve a 131,072-token context:
assistants that use tools send their tool definitions and every tool result on each step,
so their prompts pass 32K tokens after a few steps.

The AWQ INT4 weights are 19.6 GiB. `--gpu-memory-utilization` is what is left for the KV
cache after the weights, and vLLM refuses to start when the cache cannot hold a single
sequence of `--max-model-len`. At fp8 this model spends 128 KiB per token, so 131,072
tokens is 16 GiB for one sequence:

    0.90 x ~95.6 GiB - 19.6 GiB weights - activations  ~= 62 GiB of cache

That holds about four full-length conversations at once, and many more short ones. The
model's own limit is 262,144 tokens, which also fits, at two full-length conversations. The
node must have the card to itself, because vLLM compares the utilization against *free*
VRAM, not total.

Cache is paged, so `--max-num-seqs 16` is a scheduler cap rather than a reservation:
sixteen short conversations fit comfortably, while sixteen full-length ones do not and are
queued.

## Parsers

`qwen3` splits the `<think>` block into `reasoning_content`; it handles the missing opening
tag, which the chat template supplies rather than the model. `qwen3_xml` parses tool calls,
and `--enable-auto-tool-choice` is required for the model to emit them.

The model is multimodal. `--mm-encoder-attn-backend TORCH_SDPA` selects the encoder
attention backend that its own model card specifies.

The declared `vram_total_mb` is 96000 rather than 98304: a card reports less than its
nominal size once the firmware reserve is taken off, so the declared figure has to sit
below every 96 GB card it is meant to match.

The image may be newer than the `vllm-openai` build a market pre-pulls, so the first
start on a node includes the image download.

## Qwen4 35B A3B

Served from Qwen's official FP8 checkpoint as `qwen/qwen4-35b-a3b`, following vLLM's
Qwen4-35B-A3B recipe.

**Image.** Qwen4 support is not in a numbered vLLM release yet, only in the dedicated
`vllm/vllm-openai:qwen4` build. That tag moves, so the template pins it by digest; move to a
numbered release once one includes the model. The image is built on CUDA 13.2: its
`NVIDIA_REQUIRE_CUDA` exempts driver branches 570, 580 and 590, so it starts on a 580
driver and runs through CUDA minor-version compatibility.

**Memory.** The checkpoint is 60 GB, of which 39.7 GB of weights sit on the GPU. The other
20.5 GB is the N-gram embedding table, which vLLM keeps in host memory, so the node needs
that much free system RAM on top of the usual. The KV cache is the model's native NVFP4,
with an FP8 cache for the sparse-attention indexer; both are what the model was trained
for, not a lossy override. On a 96 GB card that leaves about 46 GiB for cache at 0.90
utilization, far more than one 262,144-token sequence needs.

**Hardware.** NVFP4 KV and the FP8 weights need Hopper or Blackwell: H100, H200, B200 or
the RTX Pro 6000. `vram_total_mb` is 80000 so an H100 qualifies, which also admits an A100
80GB; deploy only to markets with one of the supported cards.

**Flags.** `--trust-remote-code` loads the tokenizer and processor code shipped with the
checkpoint, which is why the `.py` files are in the resource list. `qwen4` is both the tool
call and the reasoning parser. `--speculative-config` uses the checkpoint's built-in
multi-token-prediction head with three draft tokens. `--disable-flashinfer-autotune` skips
a tuning pass at startup that the recipe turns off on Hopper and Blackwell.

## Qwen4 35B A3B Basalt

The same model, listed separately as `qwen/qwen4-35b-a3b-basalt` and served by
[Basalt](../Basalt/) from its NVFP4 pack (`jesdga/Qwen4-35B-A3B-Basalt`, 34 GB) so that it fits a
32 GB RTX 5090. The job is the public
Basalt template's Qwen4 variant with three changes for the gateway: the op is `server`, the alias
is the catalog's model name, and the API key is required.

**Hardware.** Basalt runs **only on Blackwell sm_120**: RTX 5090 or RTX PRO 6000, driver R580 or
newer. `vram_total_mb` is 30720, which A6000, L40S, A100 and H100 cards also meet, and Basalt
will not start on any of them. Enable this variant only on 5090 or Pro 6000 markets. The job also
asks for 30 GB of RAM, because long conversations can push experts off the card into system RAM,
and 50 GB of free disk for the pack and the image.

**API key.** vLLM reads `VLLM_API_KEY` from the environment by itself; Basalt does not, and takes
its key only as a command-line flag. The entrypoint is therefore a one-line `/bin/sh` wrapper that
runs the image's `/opt/basalt/bin/basalt` with the flags in `cmd` plus `--api-key "$VLLM_API_KEY"`.
If the variable is unset or empty, the wrapper exits before Basalt starts, so the server never
comes up without a key. `/health` stays open for the health check; `/v1/*` needs the key.

**Port.** Basalt serves on 8080, not 8000 like the vLLM variants; the catalog entry says so.

**Capacity.** `MAX_RUNNING` is 4, not vLLM's 16: up to four requests run at once and the rest
queue. Each can use the whole 500,000-token context. The KV cache is int8 (about 11.8 KB a
token, so about 5.9 GB for one full conversation) and grows with the conversations. Four full
ones would need about 24 GB, which a 5090 does not have beside the weights. Basalt grants fewer
slots when the card cannot hold them; `engine.batch_slots_granted` in `/metrics` gives the number.

At the earlier 131,072-token limit, all four slots were granted on a 5090, one request decoded
at about 370 to 420 tokens/s and four together at about 800 tokens/s in total. The 500,000-token
setting has not been measured.

**Boot.** The 34 GB pack takes about 8 to 10 minutes to download on an uncached host, then
loads in under a minute. `--health-loading 503` keeps `/health` at 503 until then.

## Qwen4 35B A3B Basalt-Ada

The same model and NVFP4 pack as the Basalt variant above, listed separately as
`qwen/qwen4-35b-a3b-basalt-ada` because the dashboard approves each model name only once. It is
served by [Basalt-Ada](../Basalt-Ada/), the fork of Basalt for Ada Lovelace cards, so that it runs
on a 24 GB RTX 4090. The op is `server`, the alias is the catalog's model name, and the key comes
from `VLLM_API_KEY` through the same one-line entrypoint wrapper.

**Hardware.** Basalt-Ada runs **only on Ada Lovelace sm_89** (RTX 40-series), driver R580 or
newer. `vram_total_mb` is 23552, which 3090, A5000 and 5090 cards also meet, and Basalt-Ada
will not start on any of them. Enable this variant only on 4090 markets, and the Basalt
variant only on 5090 or Pro 6000 markets.

**Image.** `docker.io/djmbritt/basalt-ada:v0.10.0-ada.2`, built from
`dockerfiles/Dockerfile.basalt-ada`: the project publishes release archives but no image.

**Capacity.** `MAX_RUNNING` is 4, and each request can use the whole 500,000-token context. The
KV cache is NVFP4 (about 7 KB a token, so about 3.5 GB for one full conversation). The model
takes 19.1 GiB of the card with every expert on it, which leaves room for about one full
conversation; four would need about 14 GB. The job asks for 30 GB of RAM, because long
conversations can push experts off the card into system RAM, and 50 GB of free disk for the
pack and the image.

At the earlier 131,072-token limit, one request decoded at about 240 to 340 tokens/s on a 4090
and four together at about 560 to 660 tokens/s in total. The 500,000-token setting has not been
measured.

**Boot.** As the Basalt variant: the 34 GB pack downloads first, then loads in under a minute.

**Tested.** This job ran at the 131,072-token limit on the NVIDIA 4090 market on 2026-12-21 with `VLLM_API_KEY` set in its
environment: `/v1/*` returned 401 without the key, and chat, an image, a tool call and
`/v1/messages` worked with it. That host was a power-limited one (its Nosana benchmark scores
are about a third of other 4090 hosts') and decoded at 79 to 82 tokens/s, 190 over four; the
figures above are from two other hosts running the public template.

## Qwen3 Embedding 0.6B

Vectors for retrieval and semantic search, 1024 dimensions, L2 normalised. It generates
nothing, so `max_output_tokens` is 1 only because the catalog requires a positive number.

The weights declare `Qwen3ForCausalLM`, which vLLM resolves to a text generator unless
told otherwise, so `--runner pooling` is required: without it this serves chat and exposes
no embeddings endpoint at all. `--convert embed` is implied by the runner and passed
explicitly.

The resource lists its files rather than leaving them out. An HF resource without `files`
is sent to the fetcher with an empty revision instead of `main`, and the job then fails
with no operation state to explain it. `1_Pooling/config.json` and `modules.json` are part
of that list because they are what selects last-token pooling and normalisation; without
them the vectors are wrong rather than absent.

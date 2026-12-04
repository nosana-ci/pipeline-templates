# Managed Qwen inference

Internal gateway template serving Qwen3.8-27B and Qwen4-35B-A3B on vLLM. Client-manager injects the shared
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

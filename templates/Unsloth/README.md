# Unsloth Studio

[Unsloth](https://github.com/unslothai/unsloth) fine-tunes LLMs, vision, audio, TTS and embedding models about 2x faster with up to 70% less VRAM, with no loss in accuracy. This template runs the official [`unsloth/unsloth`](https://hub.docker.com/r/unsloth/unsloth) image on a Nosana GPU and starts **Unsloth Studio** on port 8000: a browser app to chat with models, build datasets, fine-tune with LoRA, QLoRA, full fine-tuning or RL (GRPO, DPO), and export to GGUF, safetensors or the Hugging Face Hub. It also serves loaded models through an OpenAI-compatible API. The image also carries the full training stack (PyTorch 2.11, CUDA 12.8, Unsloth, TRL, PEFT, bitsandbytes, xformers), which you can use from the SSH shell.

![Unsloth Studio](https://raw.githubusercontent.com/unslothai/unsloth/main/images/unsloth-desktop-qwen4.png)

## Details

- **Image**: `docker.io/unsloth/unsloth:v0.1.930-beta` (about 13 GB, pinned release)
- **Port**: `8000` Unsloth Studio
- **GPU**: NVIDIA Turing (RTX 20) through Blackwell (RTX 50, RTX PRO 6000, B200). The host needs driver 570.26 or newer.
- **VRAM**: 16 GB is enough to QLoRA fine-tune models up to about 14B and to chat with small GGUF models. Use 24 GB (3090, 4090) for headroom, or 48 to 96 GB for 30B+ models and full fine-tuning.
- **Boot time**: about 3 minutes on a host that has the image and model cached, and 8 to 22 minutes on one that has to download them first. Almost all of it is the download; Studio is up and the model loaded within a minute once the container starts. The endpoints show "Service Initializing" until Studio answers its health check.

## Variants

| Variant | Model loaded at start | Quant (size) | GPU |
| --- | --- | --- | --- |
| Studio (no model) | none, pick one in the UI | | 16 GB+ |
| DeepSeek V4 Flash | [`unsloth/DeepSeek-V4-Flash-0731-GGUF`](https://huggingface.co/unsloth/DeepSeek-V4-Flash-0731-GGUF) | UD-IQ2_M (91 GB) | 96 GB (RTX PRO 6000) |
| Mistral 5 Nano (Preview) | [`unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF`](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF) | UD-Q4_K_XL (53 GB) | 80 GB (A100, H100) or 96 GB (RTX PRO 6000) |
| Qwen4 35B A3B | [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | UD-Q4_K_XL (36 GB) | 48 GB (A6000, A40) or larger |
| Qwen3.8 27B | [`unsloth/Qwen3.8-27B-GGUF`](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) | UD-Q4_K_XL (17.7 GB) | 24 GB (3090, 4090) |
| Gemma 4 26B A4B | [`unsloth/gemma-4-26B-A4B-it-GGUF`](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF) | UD-Q4_K_XL (17 GB) | 24 GB (3090, 4090) |
| GPT-OSS 20B | [`unsloth/gpt-oss-20b-GGUF`](https://huggingface.co/unsloth/gpt-oss-20b-GGUF) | UD-Q4_K_XL (12 GB) | 16 GB (4080, 5080) |

These are among the most downloaded Unsloth GGUF models. Every variant runs the full Unsloth Studio, so you can still chat, train and export in the browser. The Studio variant starts it with `unsloth studio`; the model variants start it with `unsloth studio run`, which also loads their model and serves it on Studio's OpenAI-compatible API, so the deployment works as a model server with no clicks. JupyterLab is not started.

## Serving a model

The model variants run:

```json
"cmd": ["unsloth", "studio", "run", "--model", "%%global.variables.UNSLOTH_SERVE_MODEL%%",
        "-H", "0.0.0.0", "-p", "8000", "-c", "%%global.variables.UNSLOTH_SERVE_CONTEXT%%"]
```

Studio starts and loads the model given by `--model` with the context length given by `-c`. The GGUF files come from the job's `HF` resource, which Nosana downloads before the container starts.

First start on a host that has not run this template before is slow: the host pulls the Unsloth image (about 13 GB compressed) and the model files before the container starts, so the endpoint took 11 to 22 minutes to come online in our tests, and can take 30 minutes or more on a slow host. A host that already has both cached is online in about 3 minutes. Give the deployment a timeout well above the download time. Until then, `/v1/models` lists no loaded model.

The model is set by global variables at the top of each variant's job definition:

| Variable | Meaning |
| --- | --- |
| `UNSLOTH_SERVE_MODEL` | Hugging Face repo to load, such as `unsloth/Qwen3.8-27B-GGUF` or your own fine-tune, or the path of a GGUF mounted by an `HF` resource. Nosana mounts resource files flat in `target`, without their repo subfolder: `UD-Q4_K_XL/model.gguf` lands at `<target>/model.gguf` |
| `UNSLOTH_SERVE_CONTEXT` | Context length in tokens. `0` lets Studio fit the largest context the GPU has room for |

To serve another model, change these in any model variant, and pick a GPU with a few GB more VRAM than the quant's file size. For a model you fine-tuned, push it to the Hugging Face Hub from Studio's export page (as GGUF for the lowest VRAM use), then put that repo in `UNSLOTH_SERVE_MODEL`. Gated or private repos also need `HF_TOKEN` in `env`.

Calling the model:

1. Sign in to Studio and create an API key under **Settings > API keys**.
2. Call the port 8000 URL with any OpenAI client. `GET /v1/models` shows the loaded model's id.

```bash
curl https://<port-8000-url>/v1/chat/completions \
  -H "Authorization: Bearer $UNSLOTH_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "unsloth/Qwen3.8-27B-GGUF",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

With the OpenAI SDKs, set the base URL to `https://<port-8000-url>/v1` and the API key to your Studio key.

The model is loaded once, when the job starts. If you unload it or load a different one in the UI, it stays that way until the next deployment.

### Mistral 5 Nano (Preview)

Mistral 5 Nano Preview (NemoChonk Nano, 95B total and 6.7B active parameters) came out on 17 December 2026. Unsloth added preliminary support in Studio v0.1.937-beta and in llama.cpp prebuilt `b13171-mix-8dc11a8`, but the newest Docker image is still `v0.1.935-beta`, and its built-in llama.cpp cannot load the model. Until a newer image is published, this variant runs `v0.1.935-beta` and installs the newer llama.cpp when the container starts:

1. It downloads Unsloth's own `fetch_llama_prebuilt.py` (the script the image is built with), pinned to `v0.1.937-beta`.
2. The script installs the prebuilt named by `UNSLOTH_LLAMA_PREBUILT_TAG` into `/opt/unsloth/llama.cpp-<tag>`, checking it against the release's sha256 list.
3. It points `UNSLOTH_LLAMA_CPP_PATH` at that folder and starts `unsloth studio run` as the other variants do.

This adds about a minute to the start and needs GitHub to be reachable from the host. When an Unsloth image of v0.1.937 or newer is published, switch this variant to the plain `cmd` of the other variants.

Mistral recommends `temperature=1.0`, `top_p=1.0` and `min_p=0.005`, and the model takes `reasoning_effort` (`low`, `high` or `max`; the default is `high`). Only the text model is loaded: the vision projector (`mmproj-BF16.gguf`, 3.4 GB) and the MTP draft head are left out.

## Passwords

Studio is password protected. The password is set at the top of each job definition:

```json
"global": {
  "variables": {
    "UNSLOTH_STUDIO_PASSWORD": "change-me-studio"
  }
}
```

| Variable                  | Signs in to                | Username            |
| ------------------------- | -------------------------- | ------------------- |
| `UNSLOTH_STUDIO_PASSWORD` | Unsloth Studio (port 8000) | `unsloth`           |

> [!WARNING]
> **Replace the default password before you deploy.** Anyone who knows it can use your GPU. A job definition can also be read by anyone on the [Nosana explorer](https://explore.nosana.com), so treat the password in it as public and change them again after you sign in (see below). Studio passwords need at least 8 characters.

### Changing the passwords after deploying

Change the password once the deployment is running, so the one in the public job definition no longer works.

**Unsloth Studio**

1. Open the port 8000 URL and sign in as `unsloth`.
2. Open **Settings > General**, and next to **Password** click **Change password**.
3. Enter the current password and a new one (at least 8 characters), then save. Signed-in browsers have to sign in again.

**Opening a shell on the deployment**

The commands below run in a shell inside the container. Open the deployment on [deploy.nosana.com](https://deploy.nosana.com) and connect with its **SSH** feature, then run them there.

**If you are locked out of Studio**

In the SSH shell, run:

```bash
unsloth studio reset-password --username unsloth
```

It prints a new random password. Sign in with it, and Studio asks you to choose your own.

Password changes last until the job ends. A new deployment starts with the passwords from the job definition again.

## Using Unsloth Studio

1. **Chat**: pick a model (GGUF or safetensors from Hugging Face) and chat with it in the browser. Models download into the container on first use.
2. **Train**: choose a base model and a dataset (Hugging Face, or upload CSV, JSONL, PDF or DOCX through Data Recipes), pick LoRA or QLoRA, and start training. Loss and VRAM show live.
3. **Export**: save the result as GGUF, merged 16-bit or LoRA adapters, or push it to the Hugging Face Hub (add `HF_TOKEN` to `env` for private or gated models and for pushing).

### OpenAI-compatible API

Create an API key in Studio under **Settings > API keys**, load a model, then call the port 8000 URL:

```bash
curl https://<port-8000-url>/v1/chat/completions \
  -H "Authorization: Bearer $UNSLOTH_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "<loaded-model>",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

`GET /api/health` answers without signing in and is what the Nosana health check uses.

## Optional environment variables

| Variable                          | Effect                                                                                  |
| --------------------------------- | --------------------------------------------------------------------------------------- |
| `UNSLOTH_STUDIO_PASSWORD`         | Studio password for user `unsloth` (minimum 8 characters); set from the global variable |
| `HF_TOKEN`                        | Hugging Face token, for gated models and pushing to the Hub                             |
| `WANDB_API_KEY`                   | Log training runs to Weights & Biases                                                   |

## Storage

Nosana jobs have no persistent volume: models, datasets, checkpoints and chats live inside the container and are **lost when the job ends**. Before you stop the deployment, push finished models to the Hugging Face Hub or download them from Studio's export page.

## Tested on Nosana

Every variant was deployed from its job definition as it is in this folder, with image `v0.1.930-beta`, in December 2026. On each one the health check passes, Studio accepts the password from the job definition, a wrong password and `/v1/*` without a login both return 401, and the Studio page loads.

| Variant | GPU | Online after | Result |
| --- | --- | --- | --- |
| Studio (no model) | RTX 4080 (16 GB) | 8 min | No model loaded at start; `unsloth/Qwen3-0.6B-GGUF` (Q4_K_M) loaded through the API in 17 s and answered |
| DeepSeek V4 Flash | RTX PRO 6000 (96 GB) | not recorded | Loaded at start with 32K context (Studio reports up to 60K fits in VRAM); about 61 tokens/s |
| Mistral 5 Nano (Preview) | RTX PRO 6000 (96 GB) | 5 min | Loaded at start with 32K context, with llama.cpp `b13171-mix-8dc11a8` installed at start; 51 GB, all on the GPU; about 136 tokens/s, 2,800 tokens/s prompt processing on a 12K prompt, 272 tokens/s in total over 4 parallel requests |
| Qwen4 35B A3B | RTX A6000 (48 GB) | 11 min | Loaded at start with 32K context; 26 GB on the GPU, 11 GB in system RAM; about 105 tokens/s |
| Qwen3.8 27B | RTX 3090 (24 GB) | 22 min | Loaded at start with 32K context; 19 GB, all on the GPU; about 66 tokens/s |
| Gemma 4 26B A4B | RTX 3090 (24 GB) | 3 min | Loaded at start with 32K context; 18 GB, all on the GPU |
| GPT-OSS 20B | RTX A4000 (16 GB) | 17 min | Loaded at start with 32K context; 12 GB, all on the GPU; about 83 tokens/s |

"Online after" includes the image and model download, so it depends mostly on whether the host had them cached. Speeds are single-request generation through `/v1/chat/completions`.

Training was tested on an earlier version of this template ([explorer](https://explore.nosana.com/jobs/2uCDxb3bfAq7RXhSE3bEp1anc6TFPz7WJ4EzuKLSu3Vq), RTX 3090): a 20-step LoRA run on `unsloth/Qwen3-0.6B-unsloth-bnb-4bit` with an Alpaca dataset slice completed in Studio in about 2 minutes.

## Links

- [Unsloth on GitHub](https://github.com/unslothai/unsloth)
- [Unsloth documentation](https://unsloth.ai/docs)
- [Docker image](https://hub.docker.com/r/unsloth/unsloth)

Unsloth is Apache-2.0; Unsloth Studio's code is AGPL-3.0.

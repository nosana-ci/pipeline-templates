# Unsloth Studio

[Unsloth](https://github.com/unslothai/unsloth) fine-tunes LLMs, vision, audio, TTS and embedding models about 2x faster with up to 70% less VRAM, with no loss in accuracy. This template runs the official [`unsloth/unsloth`](https://hub.docker.com/r/unsloth/unsloth) image on a Nosana GPU. It gives you two web apps:

- **Unsloth Studio** (port 8000): a browser app to chat with models, build datasets, fine-tune with LoRA, QLoRA, full fine-tuning or RL (GRPO, DPO), and export to GGUF, safetensors or the Hugging Face Hub. It also serves loaded models through an OpenAI-compatible API.
- **JupyterLab** (port 8888): the full training stack (PyTorch 2.11, CUDA 12.8, Unsloth, TRL, PEFT, bitsandbytes, xformers) with the official [Unsloth notebooks](https://github.com/unslothai/notebooks) already in `/workspace/Unsloth Notebooks`.

![Unsloth Studio](https://raw.githubusercontent.com/unslothai/unsloth/main/images/unsloth-desktop-qwen4.png)

## Details

- **Image**: `docker.io/unsloth/unsloth:v0.1.930-beta` (about 13 GB, pinned release)
- **Ports**: `8000` Unsloth Studio, `8888` JupyterLab
- **GPU**: NVIDIA Turing (RTX 20) through Blackwell (RTX 50, RTX PRO 6000, B200). The host needs driver 570.26 or newer.
- **VRAM**: 16 GB is enough to QLoRA fine-tune models up to about 14B and to chat with small GGUF models. Use 24 GB (3090, 4090) for headroom, or 48 to 96 GB for 30B+ models and full fine-tuning.
- **Boot time**: about 6 to 12 minutes on a host that has not pulled the image before. Almost all of it is the image download; the services are up within seconds once the container starts. The endpoints show "Service Initializing" until both apps answer their health checks.

## Variants

| Variant | Model loaded at start | Quant (size) | GPU |
| --- | --- | --- | --- |
| Studio (no model) | none, pick one in the UI | | 16 GB+ |
| Qwen4 35B A3B | [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | UD-Q4_K_XL (36 GB) | 48 GB (A6000, A40) or larger |
| Qwen3.8 27B | [`unsloth/Qwen3.8-27B-GGUF`](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) | UD-Q4_K_XL (17.7 GB) | 24 GB (3090, 4090) |
| Gemma 4 26B A4B | [`unsloth/gemma-4-26B-A4B-it-GGUF`](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF) | UD-Q4_K_XL (17 GB) | 24 GB (3090, 4090) |
| GPT-OSS 20B | [`unsloth/gpt-oss-20b-GGUF`](https://huggingface.co/unsloth/gpt-oss-20b-GGUF) | UD-Q4_K_XL (12 GB) | 16 GB (4080, 5080) |

These are among the most downloaded Unsloth GGUF models. Every variant runs the full Unsloth Studio, so you can still chat, train and export in the browser, and all but GPT-OSS 20B also run JupyterLab. The GPT-OSS 20B variant starts Studio alone with `unsloth studio run`, which loads the model itself, and exposes only port 8000. The model variants also load their model at start and serve it on Studio's OpenAI-compatible API, so the deployment works as a model server with no clicks.

## Serving a model

In the model variants, a small loader runs next to Studio. Once Studio answers, the loader signs in with `UNSLOTH_STUDIO_PASSWORD` and asks Studio to load the model. On first start Studio downloads the weights from Hugging Face, so the model is ready a few minutes after the endpoint comes online, depending on its size. The job logs show `[nosana-loader] model loaded and serving on /v1` when it is ready.

First start on a host that has not run this template before is slow: the host pulls the Unsloth image (about 13 GB compressed) and the model files before the container starts, so the endpoint can take 30 minutes or more to come online with a 36 GB model. A host that already has both cached is online in about 5 minutes. Give the deployment a timeout well above the download time. Until then, `/v1/models` lists no loaded model.

The model is set by global variables at the top of each variant's job definition:

| Variable | Meaning |
| --- | --- |
| `UNSLOTH_SERVE_MODEL` | Hugging Face repo to load, such as `unsloth/Qwen3.8-27B-GGUF` or your own fine-tune, or the path of a GGUF mounted by an `HF` resource. Nosana mounts resource files flat in `target`, without their repo subfolder: `UD-Q4_K_XL/model.gguf` lands at `<target>/model.gguf` |
| `UNSLOTH_SERVE_GGUF_VARIANT` | Optional. Quant to load from a GGUF repo, such as `UD-Q4_K_XL`. Add it to both `global.variables` and `env` only when needed: Nosana fails the job on a variable set to an empty string |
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

The loader runs once, when the job starts. If you unload the model or load a different one in the UI, it stays that way until the next deployment.

## Passwords

Both apps are password protected. The passwords are set at the top of `job-definition.json`:

```json
"global": {
  "variables": {
    "UNSLOTH_STUDIO_PASSWORD": "change-me-studio",
    "JUPYTER_PASSWORD": "change-me-jupyter"
  }
}
```

| Variable                  | Signs in to                | Username            |
| ------------------------- | -------------------------- | ------------------- |
| `UNSLOTH_STUDIO_PASSWORD` | Unsloth Studio (port 8000) | `unsloth`           |
| `JUPYTER_PASSWORD`        | JupyterLab (port 8888)     | none, password only |

> [!WARNING]
> **Replace both default passwords before you deploy.** Anyone who knows them can use your GPU, and JupyterLab gives a root shell on the machine. A job definition can also be read by anyone on the [Nosana explorer](https://explore.nosana.com), so treat the passwords in it as public and change them again after you sign in (see below). Studio passwords need at least 8 characters.

### Changing the passwords after deploying

Change both passwords once the deployment is running, so the ones in the public job definition no longer work.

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

**JupyterLab**

JupyterLab has no password setting in its web page, so change it from the SSH shell. Put your new password in place of `my-new-password`:

```bash
NEW_HASH=$(python -c "from jupyter_server.auth import passwd; print(passwd('my-new-password'))")
sed -i "s|^c.PasswordIdentityProvider.hashed_password = .*|c.PasswordIdentityProvider.hashed_password = \"$NEW_HASH\"|" /root/.jupyter/jupyter_lab_config.py
supervisorctl restart jupyter
```

JupyterLab restarts in a few seconds. Reload the port 8888 page and sign in with the new password. Notebook files are kept, but running kernels stop.

Password changes last until the job ends. A new deployment starts with the passwords from the job definition again.

### Leaving the passwords unset

This only suits the **Studio (no model)** variant: the model variants need `UNSLOTH_STUDIO_PASSWORD` to load their model.

If you remove both entries from `env`, the container makes a random password for each app at start and prints them in the job logs on [deploy.nosana.com](https://deploy.nosana.com), where only you can read them:

```
Unsloth container ready
  Unsloth     http://localhost:8000   username: unsloth   password: <generated>
  JupyterLab  http://localhost:8888   generated password: <generated>
```

Studio then asks for a new password at first sign-in, and **shuts itself down after one hour if it is never changed**. The `localhost` links in the log are the container's view; use the Nosana URLs of ports 8000 and 8888 instead.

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

## Using the notebooks

Open `Unsloth Notebooks` in JupyterLab and run any notebook, for example a Qwen, Llama, Gemma or GPT-OSS fine-tune. They are the same notebooks as on Colab, with the install cells already handled by the image. Work is saved under `/workspace`.

## Optional environment variables

| Variable                          | Effect                                                                                  |
| --------------------------------- | --------------------------------------------------------------------------------------- |
| `UNSLOTH_STUDIO_PASSWORD`         | Studio password for user `unsloth` (minimum 8 characters); set from the global variable |
| `JUPYTER_PASSWORD`                | JupyterLab password; set from the global variable                                       |
| `HF_TOKEN`                        | Hugging Face token, for gated models and pushing to the Hub                             |
| `WANDB_API_KEY`                   | Log training runs to Weights & Biases                                                   |
| `UNSLOTH_SKIP_NOTEBOOK_REFRESH=1` | Use the notebooks baked into the image instead of refreshing them from GitHub on start  |

## Storage

Nosana jobs have no persistent volume: models, datasets, checkpoints and chats live inside the container and are **lost when the job ends**. Before you stop the deployment, push finished models to the Hugging Face Hub or download them from Studio's export page or JupyterLab.

## Tested on Nosana

Tested on an NVIDIA RTX 3090 (24 GB) with image `v0.1.930-beta`. Example run: [explorer](https://explore.nosana.com/jobs/2uCDxb3bfAq7RXhSE3bEp1anc6TFPz7WJ4EzuKLSu3Vq).

- Both health checks pass, and the Studio UI and JupyterLab load through the Nosana URLs.
- With passwords set in the job definition, both apps accept them and refuse wrong ones. With none set, the generated ones appear in the job logs and Studio asks for a new password on first sign-in.
- Without a login, `/v1/*` returns 401 and the Jupyter API returns 403.
- Unsloth Studio chat: `unsloth/Qwen3-0.6B-GGUF` (Q4_K_M) loaded in 15 s and answered through `/v1/chat/completions`, both streaming and non-streaming.
- Unsloth Studio training: a 20-step LoRA run on `unsloth/Qwen3-0.6B-unsloth-bnb-4bit` with an Alpaca dataset slice completed in about 2 minutes.
- JupyterLab: torch 2.11 sees the GPU, and a 30-step QLoRA fine-tune of Qwen3-0.6B ran in 67 s using 1.7 GB of VRAM, then saved its adapters.

## Links

- [Unsloth on GitHub](https://github.com/unslothai/unsloth)
- [Unsloth documentation](https://unsloth.ai/docs)
- [Docker image](https://hub.docker.com/r/unsloth/unsloth)

Unsloth is Apache-2.0; Unsloth Studio's code is AGPL-3.0.

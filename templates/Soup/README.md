# Soup

[Soup](https://github.com/MakazhanAlpamys/Soup) fine-tunes and post-trains LLMs from one YAML file: SFT, DPO, GRPO, KTO, ORPO and more, with LoRA or QLoRA, automatic batch sizing and GPU detection, on any text model that loads with `AutoModelForCausalLM`. This template runs the official [`ghcr.io/makazhanalpamys/soup`](https://github.com/MakazhanAlpamys/Soup/pkgs/container/soup) image on a Nosana GPU, in one of two ways:

- **Web UI** (port 7860): Soup's browser dashboard. Start fine-tunes from a YAML config, a template or one of 188 recipes, watch the log, loss, learning rate and GPU memory live, compare runs, and browse datasets.
- **Train and serve** (port 8000): put a Soup config in the `SOUP_CONFIG` variable. The job fine-tunes from it as soon as it starts, then serves the result on an OpenAI-compatible API.

![Soup Web UI](https://raw.githubusercontent.com/MakazhanAlpamys/Soup/v0.78.0/docs/assets/web-ui-new-training.png)

## Details

- **Image**: `ghcr.io/makazhanalpamys/soup:0.78.0` (about 5.5 GB, pinned release; CUDA 12.8 base, PyTorch 2.15 for CUDA 13, Soup with the `train`, `serve`, `data` and `eval` extras)
- **Ports**: `7860` Web UI, or `8000` API (Train and serve)
- **GPU**: any NVIDIA GPU with 8 GB or more. The example config (QLoRA on Qwen2.5 0.5B) peaks at 1.5 GB of VRAM. As a guide for QLoRA: 8 GB fits models up to about 7B, 16 GB about 14B, 24 GB about 34B.
- **Boot time**: about 3 minutes on a host that has not pulled the image before, plus about 4 minutes on a host with an older driver (see below).
- **Driver**: the image's PyTorch 2.15 is built for CUDA 13 and needs NVIDIA driver 580 or newer. On a host with an older driver, the job installs PyTorch 2.14.1 for CUDA 12.6 at start, from the official PyTorch index, and prints `[nosana] the host driver is older than CUDA 13` in the logs. That build has no kernels for Blackwell cards (RTX 50 series), so on those the host needs driver 580 or newer.

## Variants

| Variant | What it runs | Port |
| --- | --- | --- |
| Web UI | `soup ui`, with the example config and dataset in `/workspace` | 7860 |
| Train and serve | `soup train` on `SOUP_CONFIG`, then `soup serve` on the result | 8000 |

## The config

Both variants read a Soup config from the `SOUP_CONFIG` global variable and write it to `/workspace/soup.yaml`. The default is a short QLoRA run on a 10-row sample dataset ([`alpaca_tiny.jsonl`](https://github.com/MakazhanAlpamys/Soup/blob/v0.78.0/examples/data/alpaca_tiny.jsonl), downloaded to `/workspace/data/train.jsonl` at start):

```yaml
base: Qwen/Qwen2.5-0.5B-Instruct
task: sft

data:
  train: ./data/train.jsonl
  format: alpaca
  max_length: 512

training:
  epochs: 3
  lr: 2e-4
  batch_size: 4
  quantization: 4bit
  logging_steps: 1
  lora:
    r: 16
    alpha: 32

output: ./output
```

The sample data only checks that everything works; it does not teach the model anything useful. For a real run, change `base` to the model you want and point `data.train` at your data:

- A Hugging Face dataset name, such as `yahma/alpaca-cleaned`. Soup trains on the whole dataset, so pick one whose size fits your timeout.
- A JSONL, JSON, CSV or Parquet file at an `s3://`, `gs://` or `az://` URI.

Soup detects the format (Alpaca, ShareGPT, ChatML, preference pairs and more) on its own. In the job definition the config is one JSON string, so write each line break as `\n`. Unknown keys are refused, so a typo stops the run with a message naming the key. See the [configuration reference](https://github.com/MakazhanAlpamys/Soup#configuration) and the [training guide](https://github.com/MakazhanAlpamys/Soup/blob/main/docs/training.md) for every option.

Gated models (Llama, Gemma) need a Hugging Face token: add `"HF_TOKEN": "hf_..."` to `env`.

## Web UI

The UI is protected by a token, set at the top of `job-definition.json`:

```json
"global": {
  "variables": {
    "SOUP_UI_TOKEN": "change-me-soup-token"
  }
}
```

> [!WARNING]
> **Replace the default token before you deploy.** Anyone who has it can start training on your GPU. A job definition can be read by anyone on the [Nosana explorer](https://explore.nosana.com), so treat the token in it as public, and stop the deployment when you are done. The token must be 16 to 128 characters of `A-Z`, `a-z`, `0-9`, `_` and `-`; `python -c "import secrets; print(secrets.token_urlsafe(32))"` makes one.

Open the port 7860 URL with the token in the query string:

```
https://<port-7860-url>/?token=<SOUP_UI_TOKEN>
```

The page keeps the token in memory only, so a reload or a new tab asks for it again. Then:

1. **New Training**: paste the contents of `/workspace/soup.yaml` (the config above), or start from a template or recipe, then **Validate** and **Start Training**. Paths are relative to `/workspace`, so `./data/train.jsonl` is the sample dataset.
2. **Dashboard**: the live log and progress, then loss, learning rate, gradient norm and GPU memory charts for every run.
3. **Data Explorer**: open `data/train.jsonl` (or any dataset file under `/workspace`) to check its format and rows.

The UI has no file upload. Use a Hugging Face dataset or a remote URI for your own data, or copy files in with the deployment's SSH feature on [deploy.nosana.com](https://deploy.nosana.com). The **Model Chat** page talks to a `soup serve` server, which this variant does not start; use the Train and serve variant to chat with a fine-tune.

Every endpoint except `/` and `/api/health` needs `Authorization: Bearer <SOUP_UI_TOKEN>`, so the same API drives training from a script:

```bash
curl https://<port-7860-url>/api/train/start \
  -H "Authorization: Bearer $SOUP_UI_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"config_yaml\": $(python -c 'import json; print(json.dumps(open("soup.yaml").read()))')}"
curl -H "Authorization: Bearer $SOUP_UI_TOKEN" https://<port-7860-url>/api/train/status
```

## Train and serve

The job writes the config, runs `soup train --config soup.yaml --yes`, and then serves the trained `output` directory with `soup serve` on port 8000. Follow the training in the job logs on [deploy.nosana.com](https://deploy.nosana.com). The endpoint shows "Service Initializing" until training has finished and the server answers `/health`; the logs then show `[nosana] training done, serving ./output on port 8000`. If training fails, the job stops with the error in the logs.

Call the model with any OpenAI client. `GET /v1/models` shows its id:

```bash
curl https://<port-8000-url>/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "output",
    "messages": [{"role": "user", "content": "Translate to Spanish: Good morning"}]
  }'
```

With the OpenAI SDKs, set the base URL to `https://<port-8000-url>/v1`; the API key can be any string. The chat endpoints have no authentication: anyone with the URL can use the model while the deployment runs.

`soup serve` also has routes for code execution, feedback and adapters (`/v1/tools/*`, `/v1/feedback`, `/v1/adapters`). These need a token, which the job generates at random on every start and prints in the logs as `[nosana] token for the tool, feedback and adapter routes`.

The output is a LoRA adapter, served on top of the base model it names. To keep it, open a shell with the deployment's SSH feature and run `soup push --model ./output --repo <you>/<name>` (with `HF_TOKEN` in `env`), or `soup merge` / `soup export --format gguf` first.

## Storage

Nosana jobs have no persistent volume: models, datasets, adapters and run history are **lost when the job ends**. Push what you want to keep to the Hugging Face Hub before you stop the deployment.

## Tested on Nosana

Tested with image `0.78.0` on NVIDIA RTX 3060 (12 GB) and RTX 3060 Ti (8 GB) hosts. Example runs: [Web UI](https://explore.nosana.com/jobs/EpLK4B6wCU21pGMnZJPYAuHUX7XQxnBSy2NGBP8eQB3K), [Train and serve](https://explore.nosana.com/jobs/CVtDcNu7S1EkNo1Nti8cVThLhfguRAQLryXUBjaZZ7Dx).

- **Web UI** (RTX 3060 Ti, driver 580+): the health check passed after 3 minutes and the UI loads through the Nosana URL. Without the token, or with a wrong one, the API answers 401. The Data Explorer reads the sample dataset. The example config, started through the UI's API, ran a 3-epoch QLoRA fine-tune of Qwen2.5 0.5B in about 5 seconds (loss 1.52 to 1.20, 1.5 GB peak VRAM), and the run and its metrics show on the dashboard.
- **Train and serve** (RTX 3060, older driver): the job installed the CUDA 12.6 PyTorch, trained the example config on the GPU (loss 1.51 to 1.20, 1.5 GB peak) and served the adapter; the endpoint came online about 8 minutes after the job started. `/v1/models` lists `output`, and `/v1/chat/completions` answered "Translate to Spanish: Good morning, how are you?" with "Buenos días, ¿cómo estás?", both streaming and non-streaming. `/v1/tools/bash` answers 401 without the token.

## Links

- [Soup on GitHub](https://github.com/MakazhanAlpamys/Soup)
- [Website](https://trysoup.dev)
- [Command reference](https://github.com/MakazhanAlpamys/Soup/blob/main/docs/commands.md)
- [Web UI and serving docs](https://github.com/MakazhanAlpamys/Soup/blob/main/docs/serving-and-export.md)

Soup is Apache-2.0.

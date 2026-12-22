# Mistral Models

Mistral's open-weight models served through Ollama, with an OpenAI-compatible API.

## Included Model

### Mistral 5 Nano (Preview)
- **Model Tag**: `mistral-5-nano:95b-a7b-q4_K_M`
- **Parameters**: 95B mixture-of-experts, 6.7B active per token
- **Model Size**: 53 GB
- **Context Length**: 128K tokens in this template; the model supports up to 1M
- **Modalities**: Text
- **GPU**: 80 GB (A100, H100) or 96 GB (RTX PRO 6000)
- **Disk**: 70 GB free
- **Use Case**: Coding, tool calling and agentic workflows

Mistral released this model as a preview on 17 December 2026, and it needs a recent Ollama. The template uses 0.40.25. Older versions may not load it.

The model itself reads images, but the Ollama weights leave out the vision encoder, so this template is text only. For image input, or to run on a smaller GPU with the experts in system RAM, use the Mistral 5 Nano variant of [Basalt](../Basalt/) (RTX 5090) or [Basalt-Ada](../Basalt-Ada/) (RTX 4090).

## Settings

Both are under `global.variables` in the job definition:

| Variable | Meaning |
| --- | --- |
| `MODEL` | Ollama model tag to download and serve |
| `CONTEXT_LENGTH` | Context window in tokens. Raising it uses more GPU memory |

## Usage

The model is downloaded before the server starts and is served on port 11434:

- **Chat Completions**: `POST /v1/chat/completions`
- **Ollama Chat**: `POST /api/chat`
- **List Models**: `GET /api/tags`

Ollama has no API key, so anyone with the endpoint URL can use it.

### Example Request

```bash
curl https://<port-11434-url>/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "mistral-5-nano:95b-a7b-q4_K_M",
    "messages": [{"role": "user", "content": "Write a Python function that merges two sorted lists."}],
    "reasoning_effort": "low"
  }'
```

The model thinks before it answers. Reasoning effort is `low`, `high` (the default) or `max`. The first request also loads the model onto the GPU, so it takes longer than later ones. The Ollama model already sets Mistral's recommended sampling (`temperature=1.0`, `top_p=1.0`, `min_p=0.005`).

## License

Mistral 5 Nano uses the Mistral 5 Ecosystem Open-Weight License, a modified MIT license. Companies with more than $1 billion in annual revenue, and businesses that offer the model as a hosted service, need a separate agreement with Mistral.

## Links

- [Mistral 5 Nano on Ollama](https://ollama.com/library/mistral-5-nano)

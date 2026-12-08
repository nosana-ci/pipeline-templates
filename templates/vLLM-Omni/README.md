# vLLM-Omni

[vLLM-Omni](https://github.com/vllm-project/vllm-omni) is the vLLM project's framework for omni-modality models: models that take text, images, audio and video in and can answer in text and speech. It runs a model as a pipeline of stages behind one OpenAI-compatible server. This template serves Qwen2.5-Omni with the official `vllm/vllm-omni:v0.34.0` image.

## Variants

### Qwen2.5-Omni 3B
- **Model**: [Qwen/Qwen2.5-Omni-3B](https://huggingface.co/Qwen/Qwen2.5-Omni-3B), BF16, 12 GB of weights
- **Input**: text, image, audio, video
- **Output**: text, speech (24 kHz mono WAV)
- **Context**: 16K tokens; spoken answers need prompt plus answer under 8K
- **VRAM Required**: ~22 GB, for 24 GB GPUs such as the RTX 4090, and up

### Qwen2.5-Omni 7B
- **Model**: [Qwen/Qwen2.5-Omni-7B](https://huggingface.co/Qwen/Qwen2.5-Omni-7B), BF16, 22 GB of weights
- **Input**: text, image, audio, video
- **Output**: text, speech (24 kHz mono WAV)
- **Context**: 8K tokens
- **VRAM Required**: ~30 GB, for 32 GB GPUs such as the RTX 5090, and up

## How it runs

Qwen2.5-Omni is served as three stages: the Thinker (the multimodal LLM that reads the input and writes the text answer), the Talker (turns the answer into speech codec tokens) and Code2Wav (turns those tokens into a waveform). vLLM-Omni's default layout for this model needs two GPUs. Nosana jobs get one, so the job definition puts all three stages on GPU 0 with `--stage-overrides` and splits its memory between them:

| Stage | 3B variant | 7B variant |
| --- | --- | --- |
| 0 Thinker | 60% of the GPU, 16K context | 65%, 8K context |
| 1 Talker | 20%, 8K context | 19%, 8K context, eager mode |
| 2 Code2Wav | 12% | 10% |

These are fractions of the card, so a larger GPU gives every stage more room. On a 32 GB card the 7B weights leave little over: the Thinker needs 16.8 GiB of weights plus the activations of one full-size video, which is why its context is 8K and the Talker runs without CUDA graphs.

`--stage-overrides` is passed as a single `--stage-overrides={...}` argument: a command argument that is a JSON object on its own is not passed through to the container as a string.

The weights are fetched as a Hugging Face resource before the container starts, and the server runs with `HF_HUB_OFFLINE=1`. Expect 10 to 15 minutes from start to a ready server: the image is 12 GB.

### Driver requirement

The `v0.34.0` image is built on CUDA 13.0 and needs an NVIDIA driver from the 580 branch or later. On a host with an older driver the server stops at startup with `Error 804: forward compatibility was attempted on non supported HW`; deploy again to land on another host.

## Usage

The server listens on port 8091 with an OpenAI-compatible API. Use `"model": "Qwen/Qwen2.5-Omni-3B"` or `"Qwen/Qwen2.5-Omni-7B"`.

The `modalities` field picks the output. `["text"]` skips the speech stages and is the fastest; leave it out, or pass `["text", "audio"]`, to get speech as well.

### Text in, text out

```bash
curl https://your-deployment-url/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-Omni-3B",
    "messages": [{"role": "user", "content": "What is the capital of France? Answer in one sentence."}],
    "modalities": ["text"]
  }'
```

### Image in, text out

```bash
curl https://your-deployment-url/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-Omni-3B",
    "messages": [{
      "role": "user",
      "content": [
        {"type": "image_url", "image_url": {"url": "https://vllm-public-assets.s3.us-west-2.amazonaws.com/vision_model_images/cherry_blossom.jpg"}},
        {"type": "text", "text": "Describe this picture in one sentence."}
      ]
    }],
    "modalities": ["text"]
  }'
```

Audio and video go in the same way, as `audio_url` and `video_url` parts; a URL or a `data:audio/wav;base64,...` URL both work.

### Spoken answer

Qwen2.5-Omni is trained to speak with its own system prompt. Send it as below; without it the 7B model can produce speech that does not match the text.

```bash
curl https://your-deployment-url/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-Omni-3B",
    "messages": [
      {"role": "system", "content": "You are Qwen, a virtual human developed by the Qwen Team, Alibaba Group, capable of perceiving auditory and visual inputs, as well as generating text and speech."},
      {"role": "user", "content": "Say hello to the Nosana community in one short sentence."}
    ],
    "modalities": ["text", "audio"]
  }' > reply.json

jq -r '.choices[] | select(.message.audio) | .message.audio.data' reply.json | base64 -d > reply.wav
```

The response holds one choice with the text and one with `message.audio.data`, a base64-encoded WAV file.

## Resources

- [vLLM-Omni documentation](https://vllm-omni.readthedocs.io/en/latest/)
- [Qwen2.5-Omni online serving example](https://github.com/vllm-project/vllm-omni/tree/main/examples/online_serving/qwen2_5_omni)
- [Supported models](https://vllm-omni.readthedocs.io/en/latest/models/supported_models/)

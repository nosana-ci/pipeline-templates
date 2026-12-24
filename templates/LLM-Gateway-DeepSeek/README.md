# Managed DeepSeek inference

Internal gateway template serving DeepSeek V4.1 Flash on [Strata](../Strata/) for 96 GB cards.
Like the other gateway templates, importing it does not start a deployment: an administrator
enables a priced model on an approved market and client-manager injects the shared `VLLM_API_KEY`
and creates the deployment.

## DeepSeek V4.1 Flash 1214 Strata

DeepSeek V4.1 Flash, the 1214 release (763B parameters, 6 of 384 experts active per layer, text and
images), served as `deepseek/deepseek-v4.1-flash-1214`. The weights are the 1.5-bit `IQ1_S` build
from [ISTA-DASLab](https://huggingface.co/ISTA-DASLab/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF), whose
model card reports 98.9% of the original model's average score over AIME25, GPQA-Diamond and
LiveCodeBench v6. The job is the public Strata template's DeepSeek variant with three changes for
the gateway: the op is `server`, the catalog's model name is an alias, and the key comes from
`VLLM_API_KEY`.

**Hardware.** One 96 GB RTX PRO 6000. `vram_total_mb` is 96000, which leaves out 80 GB cards. The
`cuda13` image needs driver 580 or newer.

**Memory.** The build is 97 GiB, a little more than the card holds beside the drafter and the
caches, so Strata keeps the most-used experts on the card and the rest in system RAM. `ram_gb` is
64; the Pro 6000 hosts have about 86 GB. The 103 GiB Engram lookup table stays on disk and is read
a row at a time.

**Disk.** The job downloads 224 GB: the five model shards, the Engram table, the DSpark drafter and
the image reader. `disk_gb` is 250. They are listed as a Nosana resource, not left for Strata to
download, so a host that already has them does not fetch them again.

**API key and model name.** Strata takes its settings from environment variables, not flags. The
entrypoint is a `/bin/sh` wrapper that adds `--api-key "$VLLM_API_KEY"` to the flags in `cmd`, then
turns `--alias`, `--max-context`, `--parallel` and `--api-key` into the settings Strata reads. The
flags are there because client-manager checks them when it imports the templates: the model name and
context length have to match `info.json`, and the entrypoint has to pass the key. If the key is
unset or empty, the wrapper exits before Strata starts. `/health` stays open for the health check;
everything else needs the key.

`/v1/models` lists two names, Strata's own (`deepseek-v4.1-flash-gsq-rco-iq1_s`) and the catalog's
alias. Both work.

**Port.** Strata serves on 8080, not 8000 like the vLLM gateway templates.

**Capacity.** `PARALLEL` is 4: up to four requests run at once and the rest queue. Each can use the
whole 500,000-token context; the model supports up to 1M. `context_length` in `info.json` has to
match `MAX_CONTEXT`.

**Reasoning.** The model reasons before it answers. `reasoning_effort` takes `none`, `low`,
`medium`, `high` (the default) and `max`. Reasoning counts towards `max_tokens`, so a small limit
can end the answer before it starts.

**Tested.** This job ran twice on the NVIDIA Pro 6000 SE market with `VLLM_API_KEY` set in its
environment. The tables are from the first run, on 2026-12-23, which used an earlier version of the
entrypoint. The second run, a few hours later on the same host, used the job as it is here.
`/health` answered about 9 minutes after the first job started, download included, and after 74
seconds in the second, with the files already on the host. In both runs, `/v1/*` returned 401
without the key; chat, a tool call, a JSON schema, images and `/v1/messages` worked with it. In the
first run the card was full, with 97,477 of 97,887 MiB in use, and the host used 30 GB of RAM.
Measured from the client, at `low` effort:

| Requests at once | Total tokens/s | Each, median tokens/s | First token, median |
| --- | --- | --- | --- |
| 1 | 71 to 116 | 71 to 116 | 1.1 s |
| 2 | 110 | 63 | 1.3 s |
| 4 | 138 | 41 | 1.8 s |
| 8 | 133 | 39 | 6.9 s |

One request ran at 89 to 102 tokens/s on code, 71 to 79 on prose and 99 to 116 on JSON. With eight,
four wait for a slot, up to 21 seconds.

| Prompt tokens | First token | Prompt tokens/s |
| --- | --- | --- |
| 7,528 | 8 s | 948 |
| 29,928 | 19 s | 1,561 |
| 112,063 | 43 s | 2,613 |
| 233,397 | 71 s | 3,277 |
| 438,731 | 144 s | 3,054 |

The model found a code hidden in each of these prompts. A second turn in a 28K-token conversation
reused all but 13 of its tokens and answered in 2 seconds.

**Long prompts block everyone.** While a 112K-token prompt was being read, a short request waited 31
seconds for its first token. Four 93K-token prompts sent together all got their first token after 105
seconds, with no memory errors. Clients should stream and allow long timeouts.

**Second run.** Speeds were close to the first: 68 to 147 tokens/s for one request, and 103, 132 and
130 in total for two, four and eight. A 112K-token prompt took 44 seconds to its first token. The
233K and 439K prompts, the second turn, the mixed load and the four 93K prompts were not repeated.

Jobs: [first run](https://explore.nosana.com/jobs/G9rYySTHxzxdheqSmhzsft4Z7QLj1YkkYsfPm2eQgcBr),
[second run](https://explore.nosana.com/jobs/5iT9dr53gF61fAHJbQfjVRZkkNctSp7H8QSDQmub4ec9).

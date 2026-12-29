# SCDO DiLoCo Worker

## Description

[SCDO Autoresearch Pool](https://github.com/SCDO-MEL/scdo-autoresearch-pool) coordinates DiLoCo collaborative training across consumer GPUs. This template runs one DiLoCo worker on a Nosana GPU, modelled on the long-running GPU worker style of the Folding@Home template.

The job starts the public PyTorch CUDA runtime image, clones [SCDO-MEL/scdo-autoresearch-pool](https://github.com/SCDO-MEL/scdo-autoresearch-pool) at tag `v1.1.0`, and runs:

```bash
python worker/diloco_worker.py --coord-url "$COORD_URL" --watch --device auto
```

The worker polls the public coordinator, trains each new open round on its assigned shard, and submits a compressed pseudo-gradient. It does not expose a web UI.

Public dashboard: https://scdo.com.au/autoresearch-pool/

The published image `ghcr.io/scdo-mel/scdo-autoresearch-worker-gpu` is built for Nosana TRAIN/VERIFY jobs. It does not include the `coordinator/` modules imported by `worker/diloco_worker.py`, so this template uses `pytorch/pytorch` and a shallow clone of the public repository.

## Variables

Set these before posting a job. Do not commit a real token or payout address.

| Variable | Required | Meaning |
| --- | --- | --- |
| `COORD_URL` | yes | Default `https://scdo.com.au/autoresearch-pool` |
| `WORKER_TOKEN` | yes | Worker token from the operator or SCDO Wallet. Mapped to `COORD_WORKER_TOKEN`. |
| `WORKER_ID` | no | Default `nosana-diloco-worker` |
| `PAYOUT_ADDRESS` | no | Optional public SCDO payout address, `0x` plus 40 hex characters. Mapped to `WORKER_PAYOUT_ADDRESS`. |

## Hardware

The job asks for at least 8 GB of GPU memory, 16 GB of RAM, and 30 GB of free disk, which covers the PyTorch runtime image and the repository checkout. `diloco-gpt-mini-v1` is intended for 8–12 GB consumer GPUs.

## Logs

Completed and failed rounds print one line starting with `SCDO_DILOCO:`. Idle polls use `"event":"idle"`.

## Links

- Source: https://github.com/SCDO-MEL/scdo-autoresearch-pool
- DiLoCo notes: https://github.com/SCDO-MEL/scdo-autoresearch-pool/blob/main/docs/DILOCO_TRAINING.md
- Public status: https://scdo.com.au/autoresearch-pool/api/v1/diloco/status

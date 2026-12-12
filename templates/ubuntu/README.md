# Ubuntu

Ubuntu 24.04 LTS containers for interactive development on the Nosana Network,
using Nosana's built-in SSH access. Choose a minimal Ubuntu environment or one
with the CUDA toolkit preinstalled. Neither variant needs a custom image build.

## Variants

| Variant | Image | Job definition |
| --- | --- | --- |
| Ubuntu 24.04 LTS | `docker.io/library/ubuntu:24.04` | [job-definition.json](./job-definition.json) |
| Ubuntu 24.04 LTS + CUDA 12.9.2 | `docker.io/nvidia/cuda:12.9.2-devel-ubuntu24.04` | [job-definition-cuda.json](./job-definition-cuda.json) |

The plain Ubuntu image has no CUDA toolkit. The CUDA variant uses NVIDIA's
official [`devel` image](https://hub.docker.com/r/nvidia/cuda), which includes
CUDA runtime libraries, development headers, tools, and the `nvcc` compiler.
Install any additional ML frameworks or application dependencies you need.

## Deploy

In the Nosana dashboard, select the Ubuntu template, choose a variant, select a
market and duration, and start the deployment. Both variants have GPU access
enabled. For the CUDA variant, choose a node whose NVIDIA driver supports the
selected CUDA version; see NVIDIA's
[CUDA compatibility guide](https://docs.nvidia.com/deploy/cuda-compatibility/minor-version-compatibility.html).

## Connect over SSH

Use the SSH controls in the Nosana UI to connect to the running environment.
Follow the [Nosana SSH access guide](https://learn.nosana.com/kit/ssh-access.html)
for connection and key management instructions.

## Session lifetime

- Disconnecting SSH leaves the job running. Stop the job or deployment when you
  have finished to release its resources.
- Treat the container filesystem as temporary. Files and installed packages are
  lost when the container is replaced; keep important data in external storage.
- This is a container environment. It does not boot a full Ubuntu VM or systemd.

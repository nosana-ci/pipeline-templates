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

Select a variant in the dashboard, or use its job definition when creating a
Nosana job or deployment. Select a market and duration, and start it. Both
variants request GPU access with `gpu: true`. For the CUDA variant, choose a
node whose NVIDIA driver supports the selected CUDA version; see NVIDIA's
[CUDA compatibility guide](https://docs.nvidia.com/deploy/cuda-compatibility/minor-version-compatibility.html).
The node provides the GPU driver.

After connecting to the CUDA variant, check the installed toolkit and GPU:

```bash
nvcc --version
nvidia-smi
```

The container waits until the job stops or its allocated duration ends. Its
startup command handles termination signals so stopping the job exits promptly.
It does not publish an HTTP endpoint or run an SSH server inside Ubuntu: Nosana
provides SSH through the operation's runtime sidecar. Use a node with support for
Nosana's built-in SSH access.

## Connect over SSH

Create a local SSH key if you do not already have one, and keep the private key
on your machine. For example, choose an unused filename:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/nosana_ubuntu
```

With an authenticated [Nosana Kit client](https://learn.nosana.com/kit/quick-start.html),
authorize the contents of the corresponding `.pub` file for the running job and
print the connection command:

```javascript
const publicKey = 'ssh-ed25519 AAAA... your-key-comment'; // Your complete public key.
const job = await client.api.jobs.get('JOB_ADDRESS');

await job.ssh.add(publicKey);
console.log(
  job.ssh.command({ identityFile: '~/.ssh/nosana_ubuntu' }).formattedCommand
);
```

Run the printed command in your local terminal. The generated command includes
Nosana's connection proxy and selects this template's single operation. SSH keys
are authorized separately from the template; do not put private keys or passwords
in the job definition.

For a deployment, manage keys with `deployment.ssh.add(publicKey)` so replacement
jobs also receive them. See the [SSH access guide](https://learn.nosana.com/kit/ssh-access.html)
and [deployment key management](https://learn.nosana.com/api/manage-deployments.html#manage-ssh-keys).

## Session lifetime

- Disconnecting SSH leaves the job running. Stop the job or deployment when you
  have finished to release its resources.
- Treat the container filesystem as temporary. Files and installed packages are
  lost when the container is replaced; keep important data in external storage.
- Nosana's built-in SSH supports interactive terminal sessions. Remote SSH
  commands, SCP/SFTP, and port forwarding are not supported.
- This is a container environment. It does not boot a full Ubuntu VM or systemd.

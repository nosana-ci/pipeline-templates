# Set hardware requirements for a job template

To request **at least 50 GB of free disk space**, add `"disk_gb": 50` to
`meta.system_requirements` in the job definition. The dashboard uses these
settings as editable defaults when someone creates a deployment.

## Choose the right file

- **Single template** — Edit `templates/<template>/job-definition.json`.
  See the [PyTorch notebook job definition](./templates/Pytorch-jupyter-notebook/job-definition.json).
- **Template with variants** — Open `info.json` and follow each variant's
  `job_definition` path. Set the requirements in each file that needs them.
  For example, [Basalt's variant list](./templates/Basalt/info.json) points
  to a [separate job definition for Qwen4](./templates/Basalt/job-definition-qwen4-35b-a3b.json).

## Add the minimums

This example adds disk and RAM requirements to a job that already requests
8 GB of GPU memory. Merge the fields into the existing top-level `meta`
object. Keep the rest of the job definition, including `ops`, unchanged.

```json
{
  "meta": {
    "trigger": "dashboard",
    "system_requirements": {
      "vram_total_mb": 8192,
      "disk_gb": 50,
      "ram_gb": 16
    }
  }
}
```

Set only the constraints the workload needs. For disk space, account for
the unpacked image, downloaded weights and temporary files that coexist
during startup. A disk requirement filters hosts by free space. It does
not create a persistent volume.

## Supported fields

| Key | JSON example | Meaning |
| --- | --- | --- |
| `disk_gb` | `50` | At least 50 GB of free disk space |
| `ram_gb` | `16` | At least 16 GB of system RAM |
| `logical_cores` | `8` | At least 8 logical CPU cores |
| `cuda_driver_version` | `"12.8"` | Minimum CUDA driver version, in major.minor format |
| `download_mbps` | `100` | At least 100 Mbps download speed |
| `upload_mbps` | `20` | At least 20 Mbps upload speed |
| `country` | `"NL"` | Host in the specified country, using a two-letter code |
| `vram_total_mb` | `8192` | GPU memory in MB. The dashboard uses 1,024 MB per GB |

Use positive JSON numbers for quantities. Write `"disk_gb": 50` without
quotes around the number or a unit suffix. The dashboard ignores unknown
keys such as `disk` and invalid host values such as `"50 GB"`. Quote CUDA
versions so a value like `"12.10"` keeps its trailing zero.

**GPU selection works separately.** The dashboard uses `vram_total_mb` to
filter and recommend GPU models. Older definitions may use `required_vram`
in GB. When migrating, replace `"required_vram": 8` with
`"vram_total_mb": 8192`. Use only one of these keys.

## Look up metric names

Open the [requirements API](https://dashboard.k8s.prd.nosana.com/api/reservations/requirements)
in a browser or run this command with `curl` and `jq` to list the metric names.
The GET request needs no API key.

```sh
curl -fsS 'https://dashboard.k8s.prd.nosana.com/api/reservations/requirements' \
  | jq -r '.metrics[].key'
```

To inspect specific metrics, pass a comma-separated list in `?metrics=`.
For example, [look up disk and RAM](https://dashboard.k8s.prd.nosana.com/api/reservations/requirements?metrics=disk_gb,ram_gb).
Each entry has a `key` to copy, a value `type` and a `match` rule. For
`disk_gb`, the rule is `minimum`, so a value of `50` also matches hosts
with more than 50 GB free.

The API lists more metrics than the dashboard reads from template metadata.
Use the [supported fields](#supported-fields) above when setting
`meta.system_requirements`.

## Look up GPU model names

Open the [GPU catalogue API](https://dashboard.k8s.prd.nosana.com/api/reservations/gpus)
or run this command to list exact model names. The GET request needs no API key.

```sh
curl -fsS 'https://dashboard.k8s.prd.nosana.com/api/reservations/gpus' \
  | jq -r '.gpus[].name'
```

If a workload requires specific GPUs, list the exact names in the template's
README so users can select them under **Compute**. For example,
`NVIDIA GeForce RTX 5090` and `NVIDIA RTX PRO 6000 Blackwell Server Edition`
are distinct entries in the catalogue.

The deployment API accepts a list of GPU models in `requirements.name`.
The dashboard currently ignores `meta.system_requirements.name` in templates.
A VRAM minimum alone cannot restrict a workload to a GPU architecture.

## Verify before submitting

1. From the repository root, run `npm ci`, `npm run validate` and `npm test`.
   The validator checks job structure. A misspelled metric can still pass.
2. Connect the [Nosana MCP server](https://learn.nosana.com/mcp/intro.html)
   to your AI assistant. In Claude Code, run this command, then use `/mcp` to
   sign in:

   ```sh
   claude mcp add --transport http nosana https://api.nosana.com/mcp
   ```

3. Ask the assistant to validate the job definition, for example:

   > Use the Nosana MCP to validate
   > `templates/<template>/job-definition.json`. Don't create a deployment.

   It should call `postDeploymentsValidate` and report `"valid": true`. This
   checks the job against the live API without creating anything. It does not
   check the names under `system_requirements`.
4. Check the metric names and count matching hosts with the requirements API,
   which the MCP server does not cover. It needs no API key:

   ```sh
   jq '{requirements: .meta.system_requirements}' templates/<template>/job-definition.json \
     | curl -sS 'https://dashboard.k8s.prd.nosana.com/api/reservations/requirements' \
         -H 'Content-Type: application/json' -d @- \
     | jq '.nodes // .message'
   ```

   The result is the number of matching hosts. A misspelled key returns
   `Unknown metric`. Zero means no host satisfies all the settings together.
5. Repeat steps 3 and 4 for each variant's job definition. Once the template
   is in the catalog, ask the assistant to fetch it with `getTemplatesById`
   and check that every variant is listed. For templates with variants, the
   response names each job definition file but leaves out its minimums.

When you deploy through the MCP server, pass the minimums in the deployment's
`requirements` field as well. It is separate from `meta.system_requirements`,
which supplies the dashboard's defaults.

The dashboard sends the user's final selections with the deployment.
Updating a template leaves existing deployments unchanged.

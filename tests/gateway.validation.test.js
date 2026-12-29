import { test } from "node:test";
import assert from "node:assert/strict";
import { gatewayDefinitionError } from "../validation/gateway.validation.js";

const inference = { model: "example/model", context_length: 8192, op: "server", port: 8080 };
const entrypoint = ["/bin/sh", "-c", 'exec basalt "$@" --api-key "$VLLM_API_KEY"', "basalt"];
const basaltCmd = ["--alias", "%%global.variables.NAME%%", "--max-context", "8192"];

const errorFor = (args) =>
  gatewayDefinitionError(inference, {
    global: { variables: { NAME: "example/model" } },
    ops: [{ id: "server", type: "container/run", args: { expose: [{ port: 8080 }], ...args } }],
  });

test("accepts a vLLM command", () => {
  const cmd = ["--served-model-name", "example/model", "--max-model-len", "8192"];
  assert.equal(errorFor({ cmd }), null);
});

test("accepts a Basalt command whose entrypoint passes the key", () => {
  assert.equal(errorFor({ cmd: basaltCmd, entrypoint }), null);
});

test("rejects a Basalt command that would serve without a key", () => {
  assert.match(errorFor({ cmd: basaltCmd }), /open to anyone/);
});

test("rejects a key written into the template", () => {
  const cmd = [...basaltCmd, "--api-key", "literal"];
  assert.match(errorFor({ cmd, entrypoint }), /remove it/);
});

test("rejects a model, context or port that differs from the metadata", () => {
  const other = ["--alias", "example/other", "--max-context", "8192"];
  const shorter = ["--alias", "example/model", "--max-context", "4096"];
  assert.match(errorFor({ cmd: other, entrypoint }), /--alias/);
  assert.match(errorFor({ cmd: shorter, entrypoint }), /--max-context/);
  assert.match(errorFor({ cmd: basaltCmd, entrypoint, expose: 9000 }), /port 8080/);
});

test("rejects an engine the importer does not know", () => {
  assert.match(errorFor({ cmd: ["serve"] }), /needs one of/);
});

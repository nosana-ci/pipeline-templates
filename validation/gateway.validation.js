// The serving contract client-manager enforces when it imports an LLM Gateway definition.
// It imports every template or none, so one definition that breaks this contract keeps all
// templates in the dashboard from updating. Keep it in step with client-manager's
// `validateInferenceDefinition`.

// How each serving engine is told its model name and context, and where it gets its key.
const SERVING_ENGINES = [
  { modelFlag: "--served-model-name", contextFlag: "--max-model-len", readsKeyFromEnv: true },
  { modelFlag: "--alias", contextFlag: "--max-context", readsKeyFromEnv: false },
];
// How an entrypoint passes the injected key to an engine that takes it only as a flag.
const KEY_ARGUMENT = '--api-key "$VLLM_API_KEY"';

/** Returns what is wrong with a gateway job definition, or null when it can be imported. */
export function gatewayDefinitionError(inference, definition) {
  const op = definition.ops.find((op) => op.id === inference.op && op.type === "container/run");
  if (!op) return `no container/run op '${inference.op}'`;

  const { cmd = [], entrypoint = [], env = {}, expose } = op.args;
  const ports = [expose].flat().map((entry) => Number(entry?.port ?? entry));
  if (!ports.includes(inference.port)) return `op '${op.id}' does not expose port ${inference.port}`;

  const engine = SERVING_ENGINES.find(({ modelFlag }) => cmd.includes(modelFlag));
  if (!engine) return `cmd needs one of ${SERVING_ENGINES.map((e) => e.modelFlag).join(", ")}`;

  const variables = definition.global?.variables ?? {};
  const model = optionValue(cmd, engine.modelFlag, variables);
  if (model !== inference.model) return `${engine.modelFlag} is '${model}', not '${inference.model}'`;
  const context = optionValue(cmd, engine.contextFlag, variables);
  if (Number(context) !== inference.context_length)
    return `${engine.contextFlag} is '${context}', not ${inference.context_length}`;

  if (cmd.includes("--api-key") || env.VLLM_API_KEY)
    return "the API key is injected at deployment; remove it from cmd and env";
  if (!engine.readsKeyFromEnv && ![entrypoint].flat().some((part) => part.includes(KEY_ARGUMENT)))
    return `entrypoint must pass ${KEY_ARGUMENT}, or the server is open to anyone`;
  return null;
}

function optionValue(cmd, flag, variables) {
  const value = cmd.includes(flag) ? cmd[cmd.indexOf(flag) + 1] : undefined;
  const variable = value?.match(/^%%global\.variables\.([a-zA-Z0-9_]+)%%$/)?.[1];
  return variable ? variables[variable] : value;
}

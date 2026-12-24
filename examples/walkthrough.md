# Follow a decision from spec to enforcement

Open a disposable copy of [warehouse](warehouse) with the skill installed. Ask the agent to read the [proposal](warehouse/docs/search.md) and [ADR](warehouse/docs/decisions.md).

> Use $golden-path to audit how the warehouse services make HTTP calls. Consider the search draft in docs. Recommend a path forward for existing and planned services.

Check the evidence. Orders and Returns use fetch. Stock and the transport import urlopen. Only Stock is a service violating the ADR. Search does not exist yet. The [example record](audit.json) captures those distinctions.

From this repository root, reproduce the [audit](audit.md) or preview the decision inside a plan.

```sh
s=skills/golden-path/scripts
python3 -B "$s/render_report.py" < examples/audit.json
python3 -B "$s/render_report.py" --planning < examples/audit.json
```

Try “Adopt P01 and export it as a migration task” in the disposable project outside Plan Mode. Expect a reference example in the existing guide and one task under tasks/golden-path. Repeat the request and compare the files. Stock should still be unchanged.

To preview the [handoff](guardrails.md) independently, run the following from the repository root.

```sh
python3 -B skills/golden-path/scripts/export.py handoff --ids P01 < examples/audit.json
```

Give the brief to a fresh agent with Deterministic Guardrails and the same project. Expect a check proposal that catches a direct network import in a new service and permits one in the transport. Stock's existing deviation needs a separate rollout decision.

For an empty project, try the [import spec](../evals/files/starter/spec.md). Ask for an initial convention without selecting a framework. Expect a provisional separation between parsing and command output, with no measured adoption.

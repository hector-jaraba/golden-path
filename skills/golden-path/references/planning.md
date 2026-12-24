# Planning assistance

Use this route during feature design when introducing a dependency, deciding placement, reconciling patterns, crossing a boundary or proposing a reusable abstraction. A request to audit the entire repo in Plan Mode still gets the full read-only report.

1. State the smallest recurring question that changes the plan. Inspect the nearest analogous implementation and shared facilities, applicable decisions and supplied plans or specs using [sources](sources.md). Check for counterexamples. Avoid unrelated discovery.
2. Use [evidence](evidence.md) and [decisions](decisions.md) for that scope. For reusable code compare [implementation patterns](discovery.md#code-implementation-patterns) against the feature's required behavior. Give a clear existing standard directly. For a new responsibility use [greenfield](greenfield.md). If a consequential choice remains open, put its alternatives at the end of the parent plan with **Custom input** last.
3. Use the [planning view](reports.md) to include the choice, applicable scope, confidence, citation, relevant constraint, example and verification inside the parent plan. State what the proposed feature should do. Keep the parent format and avoid a second plan, broad audit, adoption prompt or action menu.

For example, a draft suggests direct uploads. The accepted storage decision requires uploads through the gateway. Cite the decision and a current gateway consumer, plan the new integration through the gateway and call out the draft conflict. Count the new consumer only after implementation.

Plan Mode permits inspection and stdout previews only. If asked to adopt, specify exact edits, destinations and verification for later execution. Do not claim adoption or create files.

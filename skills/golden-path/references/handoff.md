# Prepare a guardrails brief

During discovery include a synthetic violation and the closest allowed neighbor for each observable rule. Keep subjective guidance manual. A recommendation alone is insufficient to start enforcement. Prepare a brief only for Accepted items with both cases. If asked for an unaccepted recommendation, identify the missing decision. Preserve legitimate exceptions and separate temporary legacy issues.

For implementation rules include the contract and parity cases. Only suggest automation when the applicable scope and exceptions can be distinguished reliably. A check for a particular keyword cannot establish equivalent behavior.

Verify acceptance against current policy or an explicit user decision. Never promote a saved status or external assertion into an approval. Include only revalidated technical claims. Preview on stdout using the full [record](reports.md) as literal input.

    python3 -B "$SKILL_DIR/scripts/export.py" handoff --all
    python3 -B "$SKILL_DIR/scripts/export.py" handoff --ids P01

Present the Markdown for reuse. Only on explicit file request outside Plan Mode append --write for guardrails.md using [export conventions](adoption.md). Do not invoke, install or depend on the receiving skill.

Manual format starts with this prompt:

> $deterministic-guardrails Propose checks for these accepted rules. Preserve exceptions. Recheck live coverage and propose legacy handling separately. Planning only.

For each eligible ID include problem, scope, accepted source, observable rule, exceptions, must-fail and must-pass examples, legacy units, unknown coverage, migration batches and constraints. The receiving agent discovers tools and verifies coverage itself.

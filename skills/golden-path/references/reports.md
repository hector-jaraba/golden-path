# Report contract

Keep one schema 2 record in context. Replace the example with verified [source claims](sources.md#extract-claims). Use plain, nonempty single-line text for each string. Use "None" for known absences and "Unknown — reason" for missing facts. Use safe relative references, never credentials. Keep the factual record for follow-ups. Helper output includes computed fields and is not input. Review all generated text before presenting it. Escaping markup cannot verify a claim or grant permission.

```json
{
  "schema": 2,
  "coverage": {
    "kind":"Multiple projects", "mode":"Targeted", "basis":"Independent service entry points.",
    "inventory":{"files":12,"areas":3,"batches":1,"markers":[],"roots":["cart","orders","stock"],"snapshot":"illustrative"},
    "checks":{"HTTP calls":{"through":1,"evidence":"All three service clients inspected."}},
    "remaining":[]
  },
  "scope": "Services",
  "limits": "History limited to changes supplied by the user",
  "sources": [
    {"ref":"services/*/client","status":"Observed","detail":"Two shared clients and one direct client"},
    {"ref":"services/cart/client","status":"Observed","detail":"Cart delegates retries and timeouts."}
  ],
  "aligned": ["The transport package owns network primitives."],
  "items": [{
    "id":"P01", "problem":"HTTP calls", "category":"Architecture", "impact":"High",
    "scope":"Outbound service clients", "unit":"services",
    "patterns":{"Shared":["cart","orders"],"Direct":["stock"]},
    "mixed":[], "unknown":[], "excluded":[], "unsuitable":{},
    "recent":[{"unit":"cart","commit":"abc1234","from":"Direct","to":"Shared"}],
    "refs":["services/*/client","services/cart/client"],
    "assessment":{
      "finding":"Conflict",
      "ambiguity":"A new service could copy Stock and repeat timeout configuration.",
      "intent":"No accepted client rule found in the service guide.",
      "maintenance":"Shared defaults change once. Direct calls duplicate retry policy.",
      "enforcement":"Review imports at the service boundary and allow the transport."
    },
    "evidence":"Cart and orders use the same timeout handling. Stock duplicates it.",
    "exceptions":"The transport package may call the network directly.",
    "plan":{
      "target":"Shared", "rule":"Send service requests through the shared client.",
      "reference":{"source":"services/cart/client","why":"A typical consumer delegates both retries and timeouts."},
      "example":"Delegate the request to the shared client.", "why":"Keep timeout handling consistent.",
      "effort":"Small", "risks":"Preserve error mapping.", "requires":"Shared client available in stock.",
      "batches":["Move services/stock/client and test timeout behavior.","Remove its obsolete wrapper."],
      "verify":"All three services use the shared client and timeout tests pass.",
      "check":{"reject":"Direct call in stock.","allow":"Direct call in transport."}
    }
  }]
}
```

- Include every top-level field. Empty findings use items []. Use aligned for verified consistent practices. For source statuses see [sources](sources.md). Each item references at least one source by exact ref. Include Git references and limits in evidence where relevant.
- Category is Convention, Dependency, Structure, Architecture or Implementation. Impact is High, Medium or Low. Use [evidence](evidence.md) to group units. Include proposed or retired alternatives with empty lists. Unsuitable maps a pattern name to a concrete reason. Recent transitions are newest first with null for an absent origin or destination. Use [] without verified events.
- Include assessment for every new item, even open decisions. Choose one [finding](discovery.md#ambiguity-test) from Conflict, Missing standard, Drift, Duplication or Obsolete pattern. Explain the ambiguity, applicable intent, maintenance comparison and enforcement limits. Keep these separate from adoption counts.
- Include plan.reference for every new resolved item. Its source must be a specific Observed ref in the item. Explain why to follow it and optionally include avoid with an alternative and its drawback. Use null for no verified implementation. The example then describes a proposed solution. Older records without these fields stay readable. Recheck missing details on the next review.
- For an evidence-backed alternative use directive kind Proposal, citing an Observed source for the recurring need. It requires two or more measured units and an observed reference for an existing target. A new target with no adopters requires Missing standard. Explain in plan.why why the choice beats the strongest alternative after migration costs. Proposals require individual acceptance.
- Apply [decisions](decisions.md). Omit directive for ordinary majority or tie. Otherwise add e.g. `"directive":{"kind":"Policy","choice":"Shared","source":"ADR-7"}` with that source also in refs. Policy and User require Accepted sources. Migration needs Accepted or Observed intent. Starter needs usable context. Conflict uses null choice. Include an explicit user decision as a newly cited Accepted source.
- Every resolved item requires plan.target matching the computed choice. Effort is Small, Medium or Large. Put only concrete adoption batches and cleanup in batches. The renderer adds steps for documenting the rule, applying it to future changes and verifying the result. Name a location in the first batch and put measurable success in verify. Omit check when human judgment is necessary. For open decisions replace plan with a question string naming alternatives and consequences and inviting a custom answer.

## Implementation evidence

Use category Implementation for decisions about how code performs an operation. Include a behavior object on the item.

    "behavior":{"status":"Equivalent","contract":"Exact lookup on unique keys returns the label or an empty result.","cases":"Check a known key, an absent key and a case mismatch."}

- **Equivalent** requires measured units and observed evidence. Explain why the alternatives agree for the stated scope in evidence. Record the distinguishing cases and expected outcomes. Exclude callers with different requirements and explain them in exceptions. The renderer adds the baseline and repeated checks before the migration steps. Include final parity criteria in plan.verify.
- **Unverified** keeps a decision Open even with a majority or accepted policy. Omit plan, state what could differ and include a question about the missing constraint at the end. When further inspection can settle the comparison, investigate it first or track the lead in coverage.remaining until it qualifies as a finding.
- **New** is for a first implementation with no existing units. Specify intended behavior and acceptance cases. Never claim observed parity. Use Starter for a provisional proposal.

These are judgments about the inspected scope. Never claim a test was run during discovery. In manual reports preserve the same rules in recommendations, tasks, planning and handoffs.

## Render in memory

Run `python3 -B "$SKILL_DIR/scripts/render_report.py"` with the complete JSON on stdin using literal, quoted input. Resolve scripts from this installed skill. Do not write scratch files. Correct validation errors against live evidence. Use evaluate.py with the same input to inspect computed fields. Default output compacts above five items. Use --summary, --full, --planning or --no-menu as appropriate. Present the rendered Markdown directly, respecting the parent format.

Without Python or execution, use this manual layout:

1. Golden Path audit with finding counts, high-impact and open counts, and one practical starting step with a reason. Above three findings show up to three resolved opportunities by impact, then prefer non-provisional choices, higher confidence and lower effort. Break ties by the existing rank. Keep provisional or uncertain work focused on validation. Avoid asking for input here.
2. Scope and evidence with limits and a Source / Status / Finding table.
3. Keep every ID in the ranked table with problem, finding, target, state, impact, adoption, recent uptake and confidence. Expand each with scope, ambiguity, counts, alternatives, exceptions, rationale, citations, rule, verified reference or proposed example, effort, risks, prerequisites, verification and guardrails cases.
4. Existing standards and exceptions.
5. Incremental adoption plan with ordered batches per resolved ID.
6. Guardrails handoff readiness.
7. End with unresolved questions, then applicable [actions](../SKILL.md#user-decisions). Keep all input options here, including any native control. Always put **Custom input** last. Even an empty interactive audit offers report export and Custom input. Omit the menu in saved reports.

For compact output keep the ranked table, open questions and first steps. Use --read-only for a standalone audit in Plan Mode. For an embedded decision use --planning and follow [planning](planning.md). Show empty sections honestly. Report selected changes using [adoption results](adoption.md).

## Coverage for new records

The following example shows the coverage field for a partial broad audit. Replace all sample values with evidence. The inventory object comes directly from [the confirmed survey](coverage.md).

```json
{
  "kind": "Monorepo",
  "mode": "Broad",
  "basis": "The root build coordinates separately declared units.",
  "inventory": {"files": 780, "areas": 38, "batches": 5, "markers": [], "roots": [], "snapshot": "illustrative"},
  "checks": {
    "Folder layout": {"through": 5, "evidence": "Compared all area roots to the accepted layout and checked exceptions."},
    "Test organization": {"through": 1, "evidence": "Traced test discovery and placement for the first batch."}
  },
  "remaining": ["Inspect the excluded archive for maintained sources."]
}
```

- kind is Single project, Monorepo, Multiple projects, Greenfield or Undetermined. Explain the classification in basis. For a directory or question use Targeted with explicit dimensions. Use Planning for embedded decisions. Broad automatically includes all eight [dimensions](discovery.md#required-dimensions-for-a-broad-audit), including Code implementation patterns. Missing broad checks start pending. Use exact dimension names. Include additional local dimensions as needed.
- through is the last consecutive reviewed batch starting at 1, or 0 for none. Evidence cites inspected areas, sources and results. For an inapplicable dimension use {"skip":"specific reason"} only after verifying it across the scope. List remaining gaps as individual actions. Use [] only when no additional work remains. For document-only projects distinguish empty inventory from inaccessible implementation.
- The renderer derives coverage. Show classification, inventory, exclusions, progress per dimension, remaining work and next batch even in summaries. Several runs may be needed. Unknown coverage must never be treated as completion. In a partial audit keep recommendations local to the inspected population. When a menu is appropriate offer Continue and Checkpoint after all findings, before the numbered actions. Keep Custom input last.
- A focused plan can use a manually counted narrow inventory with snapshot "manual" when automated inventory would expand scope. Without helpers use the same structure and review order by hand. Revalidate manual counts on continuation. Never estimate an unknown count. If inventory is impossible, use the manual layout, mark coverage unknown and identify the first missing source. Legacy schema 1 remains readable with unmeasured coverage.

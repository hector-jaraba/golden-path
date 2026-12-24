# Select a standard

Define the problem and scope before comparing solutions. Preserve functionality, compatibility and required performance ahead of every selection rule below. Record reasons for disqualified candidates, preserving their counts. Never promote an incompatible option. When authoritative policy is impossible to apply, surface a conflict.

For code, compare [behavior](discovery.md#code-implementation-patterns) first. Within a compatible scope favor a maintained reusable solution that removes independent change points without unnecessary coupling. When sharing adds cost, prefer one clear local idiom. Explain the maintenance benefit before using adoption or history to break a tie. Neither policy nor popularity establishes behavioral equivalence.

Use the first applicable basis:

1. Current accepted rule or explicit user decision. Resolve supersession and scope first. Conflicting binding requirements remain open. A confirmed migration superseding an older policy makes that older requirement historical.
2. Intentional migration with an identified destination, supported by approved direction or verified migration changes showing intent. Popularity of recent additions alone is insufficient.
3. Without binding intent, a concrete comparison may justify a provisional alternative to a majority or resolve a tie. Use Proposal only when live evidence shows a material benefit such as one tested change point replacing repeated fixes. Cite the strongest competing option, costs of switching and why the benefit outweighs them. If no solution is reusable, a Missing standard proposal can describe the smallest new convention. Keep measured alternatives and zero adopters for a new target. Never elevate a draft, trend, aesthetic preference or ease of linting alone.
4. Otherwise use a compatible strict majority. For 8/10 using A with all recent introductions using B, recommend A with low confidence and surface the shift. A confirmed migration to B changes the outcome.
5. For a new problem with no observed implementations, propose a minimal [starter](greenfield.md). When a consequential tradeoff remains unresolved, ask a focused question with consequences, alternatives and free text.

For every comparison address adoption, recent introductions and replacements, applicable intent, maintenance and enforcement. Use observed counts and the actual history window. Trace who must change what when a requirement changes, whether a common implementation would increase coupling, and whether a reliable check can distinguish the nearest valid exception. Label unknowns. Keep manual guidance useful when automation is impractical. Explain the tradeoff in plain language without a composite score.

## Find the example to follow

Inspect actual implementations and the closest competing example. Prefer an ordinary maintained consumer that demonstrates the entire intended path and relevant checks. Verify its location, current behavior, dependencies and applicable exceptions. Cite a concrete project-relative file or symbol as an Observed source. Explain what to reuse, why this example represents the rule and, where useful, which misleading example to avoid and why. Never present a hypothetical path, documentation claim, wildcard, generated artifact or uninspected search hit as a reference implementation.

When nothing qualifies, give a small proposed example with no claimed live reference. This includes documentation-only projects. Recheck references after resuming and before documenting a standard.

## Rank the findings

Use Accepted for binding choices, Recommended for inferred migrations and majorities, Provisional for starters and proposals and Open for unresolved questions. Record unanimous alignment in aligned unless adoption work remains. Acceptance establishes policy, not completion.

Assign impact High for shared boundaries or broad correctness risks, Medium for recurring local friction and Low for isolated inconsistencies. Explain evidence in context. Rank by impact, then inspected population descending, scope, problem and ID. Assign P01, P02 and so on in that order on the first pass. Preserve IDs on follow-up and allocate above the previous maximum.

Confidence defaults to Medium. Accepted rules are High. An inferred choice becomes High with at least three measured units and unanimously supportive recent uptake. Mark opposing recent majority for an inferred majority, unknown units, single-adopter majorities, provisional choices and open questions Low.

While the audit is partial, keep all Recommended choices at Low confidence and state which population was measured. Preserve the authority of accepted decisions. Recalculate confidence from the cumulative evidence when review finishes. Keep cost separate. See [reports](reports.md) for the exact contract.

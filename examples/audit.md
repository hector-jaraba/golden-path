# Golden Path audit

## Executive summary

**1 finding** · 1 high impact · 0 open

Drift (1)

**Suggested first step · P01** — Revise docs/search.md to follow the Orders example before implementation.

Centralize the five-second timeout and apply ADR 7 to the new search service.

**Example to follow** — services/orders/client.py

## Scope and evidence

**Scope** — Warehouse services

**Declared review finished** · Targeted · Multiple projects — Three service clients use a shared transport.

Inventoried 6 files in 4 areas · 1 batch · Snapshot `illustrative`

| Dimension | Batches reviewed | Evidence or exclusion |
| --- | --- | --- |
| Outbound calls | 1/1 | Compared the three clients, transport, ADR and draft. |

Counts describe the declared scope. Inventory alone does not establish semantic coverage.

**Limits** — Standalone example without Git history. Search exists only in a draft.

| Source | Status | Finding |
| --- | --- | --- |
| docs/decisions.md#ADR-7 | Accepted | Centralize outbound calls and timeouts. |
| docs/search.md | Draft | Suggests a direct call in the planned search service. |
| services/*/client.py | Observed | Orders and returns use fetch. Stock imports urlopen. |
| services/orders/client.py | Observed | Orders forwards the response from fetch. |

## Ranked recommendations

| ID | Problem | Finding | Target | State | Impact | Adoption | Recent | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | Outbound HTTP | Drift | Shared transport | Accepted | High | 2/3 | Unmeasured | High |

### P01 · Outbound HTTP

**Shared transport** · Accepted · Architecture · High impact

- **Scope** — outbound calls from services
- **Evidence** — Two clients share timeout handling. Stock duplicates it. The draft would add another direct call. (docs/decisions.md#ADR-7, docs/search.md, services/*/client.py, services/orders/client.py)
- **Adoption** — 2/3 services · Recent adoption — Unmeasured
- **Confidence** — High · Policy
- **Drift** — A contributor following the Search draft could repeat Stock’s direct call.
- **Intent** — ADR 7 governs Search even while its proposal is under review.
- **Maintenance** — Changing the shared timeout currently leaves Stock behind.
- **Enforcement** — Check direct network imports in services and allow the shared transport.
- **Direct urlopen** (1) — stock
- **Shared transport** (2) — orders, returns
- **Mixed** — None
- **Unknown** — None
- **Excluded** — shared/transport.py
- **Exceptions** — The transport implementation may use urlopen.
- **Rule** — Call shared.transport.fetch from services instead of importing urlopen directly.
- **Follow** — services/orders/client.py · Import fetch from shared.transport and return fetch(url).
- **Why this example** — Orders uses the shared timeout and preserves the response.
- **Avoid copying** — services/stock/client.py hardcodes a separate timeout.
- **Why** — Centralize the five-second timeout and apply ADR 7 to the new search service.
- **Verify** — All three existing clients use fetch and search follows the same rule when added.
- **Effort** — Small · Preserve response handling and timeout behavior.
- **Prerequisites** — Keep shared.transport available to stock.
- **Reject** — A new service imports urllib.request.urlopen directly.
- **Allow** — shared/transport.py imports urllib.request.urlopen.

## Existing standards and exceptions

- Orders and Returns already follow ADR 7.
- P01 — The transport implementation may use urlopen.

## Incremental adoption plan

### P01 · Shared transport

1. Confirm the rule and example in project guidance for outbound calls from services.
2. Apply the rule to future changes. Prepare the guardrails brief.
3. Revise docs/search.md to follow the Orders example before implementation.
4. Switch services/stock/client.py to fetch and verify the response contract.
5. Remove its direct urlopen import.
6. Re-audit. All three existing clients use fetch and search follows the same rule when added.


## Guardrails handoff readiness

- P01 — Ready

## Available actions

- **2** — Export migration tasks.
- **3** — Choose standards to document.
- **4** — Prepare a guardrails brief for accepted rules.
- **5** — Export the audit report.
- **6** — Custom input

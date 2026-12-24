# Golden Path · Accepted standards

$deterministic-guardrails Propose checks for these accepted rules. Preserve exceptions.
Recheck live coverage and propose legacy handling separately. Planning only.

## P01 · Outbound HTTP

- **Scope** — outbound calls from services
- **Rule** — Call shared.transport.fetch from services instead of importing urlopen directly.
- **Source** — docs/decisions.md#ADR-7
- **Follow** — services/orders/client.py · Import fetch from shared.transport and return fetch(url).
- **Why this example** — Orders uses the shared timeout and preserves the response.
- **Avoid copying** — services/stock/client.py hardcodes a separate timeout.
- **Exceptions** — The transport implementation may use urlopen.
- **Must fail** — A new service imports urllib.request.urlopen directly.
- **Must pass** — shared/transport.py imports urllib.request.urlopen.
- **Legacy units** — stock
- **Unverified units** — None
- **Rollout** — Revise docs/search.md to follow the Orders example before implementation. Switch services/stock/client.py to fetch and verify the response contract. Remove its direct urlopen import.
- **Constraints** — Keep shared.transport available to stock. · Preserve response handling and timeout behavior.

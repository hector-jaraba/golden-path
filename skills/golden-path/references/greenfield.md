# Start with the first real use case

Use supplied goals, constraints, templates, approved decisions and [sources](sources.md) first. Even an empty directory may have a concrete spec in the conversation. Distinguish a missing implementation from inaccessible evidence.

Infer the first deliverable from the available material. Use explicit, reversible assumptions for low-risk gaps. If a missing constraint materially changes a decision, leave only that decision open. Complete independent work and put the smallest necessary question at the end. When nothing establishes the project goal, ask what the user wants to build. Accept a plan, spec or direct description.

Walk one planned change through placement, dependencies, public entry points, error handling and verification. Propose only decisions it actually needs. Prefer existing capabilities and the simplest reversible design. Give each rule a short synthetic example, rationale, alternative, exception and trigger for reconsideration. Avoid speculative packages, layers and dependencies.

For a draft import tool processing one file format, a first standard could keep parsing in a pure function called by the command, with malformed-input tests next to it. Revisit the boundary when a second consumer needs streaming. Label invented examples as proposed. Use empty unit lists and no fabricated commits. Accepted requirements still apply. Use Starter only for unaccepted proposals.

If the user provides no goals, offer a minimal decision prompt and leave project-specific choices open. A lack of Git history alone never implies greenfield.

# Compare like responsibilities

Map the requested root, nested instructions, package/workspace boundaries, runtimes, local changes and shared layers. Inspect source, manifests, tests and actual consumers. Use [sources](sources.md) for design intent. The [collector](evidence.md) supplies leads, not automatic pattern detection.

For a broad audit, maintain a coverage list per package and category. Inspect all relevant areas, including configuration overrides. Process large trees in batches. If constrained, state the sampled population and remaining areas. For a targeted audit, trace only the relevant consumers, contracts and examples.

| Category | Trace | Avoid false matches |
| --- | --- | --- |
| Convention | Compare equivalent tests, error paths, configuration, naming and other recurring work from entry to outcome. | Different spellings of the same abstraction may be one convention. |
| Dependency | Compare direct declarations, versions, lock resolution, call sites and required features. Check existing shared wrappers. | Separate transitive copies, peer constraints, platform differences, development tools and complementary capabilities. Never infer removability from a lockfile. |
| Structure | Map equivalent features relative to their package root, including public exports, discovery rules and test locations. | Respect generated trees, runtime-required paths and intentional package roles. |
| Architecture | Trace dependency direction, public boundaries, state ownership and actual data flow through representative consumers. | Folders alone cannot establish architecture. Verify a concrete edge or interaction. |
| Implementation | Trace a recurring operation through callers, local logic and shared helpers. Compare [behavior](#code-implementation-patterns) within its actual domain. | Syntax alone proves neither duplication nor a need for a rule. |

Look for additional recurring choices specific to this project. Merge equivalent findings. Split groups only when a concrete constraint changes the valid solution. Cite why each exception is necessary. A canonical rule can apply across languages with different local examples.

## Code implementation patterns

1. Discover repeated operations from real changes, callers, tests and specifications. Follow the same inputs to the same outcomes across different names and code shapes. Search for shared operations as well as local reimplementations, including inline logic. Follow wrappers to the code that does the work. Compare within and across areas.
2. Describe the observable contract before counting adoption. Trace a normal case and try to find a counterexample for each alternative. Check relevant boundaries, defaults, errors, ordering, side effects, timing, resource limits and required performance. Cite the source, consumers and available checks. Reading a test does not mean it passed.
3. Separate required differences and explain them in exceptions. For example, fixed branches and a scan may return identical values for a closed set of unique keys. A caller relying on the first of several overlapping matches needs that precedence preserved. A single disconfirming case rules out an unconditional substitution. Treat suspected defects separately from standardization.
4. Count independent decisions within the compatible scope. Record a finding only when variation creates a concrete risk, repeated maintenance or a real choice for the next contributor. Prefer a suitable existing implementation or a simple local idiom over a new layer. Keep harmless syntax differences out of the findings. Never prescribe a repository-wide ban on a control structure.
5. Record the contract and distinguishing cases using [the report contract](reports.md#implementation-evidence). Keep unresolved comparisons open. For compatible alternatives, specify what to check before and after each migration batch.

## Ambiguity test

For each recurring responsibility, trace a plausible next change from the normal project entry point. Can a new contributor find where it belongs, which implementation to reuse and when an exception applies? Check the first plausible guidance and example against live consumers. State the concrete wrong turn a person or agent might take. This is an internal test, never a user questionnaire.

Search from the task a contributor needs to accomplish as well as from existing tool names. Compare local solutions with shared capabilities, templates and documented plans. Inspect repeated setup, equivalent helpers and responsibilities with no clear home. Even identical implementations can hide repeated maintenance. A consistent, easily discovered pattern with no written rule can be aligned. Missing documentation alone is insufficient.

Assign one primary finding per problem and compatible scope. When several apply, use the first matching description and mention secondary effects in evidence.

| Finding | Evidence needed |
| --- | --- |
| Obsolete pattern | A verified replacement supersedes an approach still in use. Age alone is insufficient. |
| Drift | Live implementation or guidance diverges from an applicable accepted standard. Exclude intentional exceptions. |
| Duplication | Equivalent behavior is maintained independently. Show common change pressure and check whether sharing is feasible. |
| Conflict | Two or more plausible approaches or instructions compete for the same decision. At least one existing option meets the need. |
| Missing standard | A recurring decision has no usable default, or a planned capability needs its first convention. Identify what was searched and why inference fails. Even if several variants exist, use this finding when none meets the requirement. |

Keep unverified leads in remaining. Where there is already one discoverable path and no material gap, record alignment. For a confirmed gap, identify the best example using [decision rules](decisions.md).

## Required dimensions for a broad audit

Consider each independently even when another dimension already yielded a finding. For every row, compare implementations within equivalent responsibilities, verify the documented baseline and measure divergence. Add dimensions for other recurring local choices.

| Dimension | Investigate separately |
| --- | --- |
| Folder layout | Project roots, equivalent roles, nesting, names, entry points, file placement and documented opt-ins. Distinguish optional folders from unexpected ones. |
| Test organization | Test locations, naming, discovery, boundaries between levels of testing and proximity to the subject. |
| Test setup | Execution paths, shared harnesses, local setup, fixture builders, interactions, assertions, asynchronous behavior and cleanup. |
| Mocking and isolation | Identify what is replaced, at which boundary and by which mechanism. Compare data, external requests, host services, time, modules, partial substitutions and restoration separately. Follow shared helpers to their implementations. |
| Dependencies | Equivalent capabilities, version choices, duplicated wrappers, direct and indirect usage, migration constraints. |
| Architecture | Actual call paths, responsibility allocation, shared state, boundary direction and exceptions. |
| Code implementation patterns | Compare recurring operations by outcome, including differently written solutions, repeated logic and existing shared capabilities. Record the contracts checked and any unresolved cases. |
| Other conventions | Repeated solutions such as failure handling, configuration, initialization and observability. Discover more from the project. |

For tests, separate comparable subjects and execution environments before selecting a standard. Multiple mechanisms can be complementary within one test. Check whether a difference reflects an active migration, a capability constraint or avoidable duplication. Record each independently actionable choice separately.

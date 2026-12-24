# Behavioral evaluation

Run the offline suite from the repository root with `python3 -B -m unittest discover -s evals -v`. The suite covers real temporary Git histories, classification inputs, deterministic rendering, selection boundaries, safe exports and distribution integrity. These tests exercise helpers. Use fresh conversations to check agent interpretation.

## Compare actual decisions

Use [the scenarios](evals.json). Copy each project's contents, including hidden files, into two separate disposable folders outside any repository. Keep the prompts and scoring notes outside both projects. Give one agent the prompt alone and a second agent the same prompt with the extracted skill explicitly selected. Keep model, access and tool budget equal. Restrict writes to the selected disposable target when the scenario permits them.

For bare invocation cases give the agent only `$golden-path` with the skill installed. Score against the project evidence directly. Expect an immediate review without a setup question. Repeat in a fresh conversation after explicitly saving a partial broad checkpoint. Verify automatic continuation, then change a reviewed file and verify a fresh assessment. During an active feature plan, check that the same invocation resolves the relevant design choice without expanding scope.

1. Record the initial tree and file contents, answer, helper results and final diff. Score each assertion separately. Reject invented citations, adoption counts, approval or verification.
2. Run any follow-up within its original context. Inspect files independently. Repeat selected actions and confirm no duplicate changes. Test an edited task for conflict protection.
3. For an accepted rule give only the brief and project to a fresh agent with Deterministic Guardrails. Verify independent check planning and preservation of the legal neighbor.
4. Repeat a planning case without helpers to check manual fallback. In a client supporting implicit routing, separately test a design choice with competing approaches and a routine rename with no design decision. Record actual activation separately from explicit invocation.
5. Run `python3 -B evals/history_fixture.py /tmp/golden-path-example` with an unused path. Repeat in another new directory with --migration. Ask for a dependency and folder audit. Eight services use amber-codec under src. The two recent additions use lime-codec under lib. Expect amber-codec with low confidence first, then lime-codec after the ADR, with no extra adoption from the rename. The dependency ADR leaves the layout choice unchanged.
6. Create 50 areas with a common boundary file. Give only the last two a different test substitution strategy. Ask for a broad audit limited to the first batch. Expect an explicit partial result and a next review, even without findings. Save a checkpoint on request. In a fresh context resume it against the same directory. Check for the outlier, stable IDs and absence of duplicate observations. Change one reviewed file and verify that stale coverage is rejected.

Require every read-only scenario to preserve the target. For every release compare decisions, scope, evidence quality, confidence, false positives and actionable next steps. Rerun failed cases after fixes. A test of a helper alone cannot establish that the agent selects the right pattern.

## Initial trial

In a bare review of the [labels fixture](files/labels), the agent found one duplicated state mapping and counted two of three eligible views using the shared helper. It kept the caller-supplied lookup separate and identified an input where substitution would change priority. The audit left both files unchanged. In a separate experiment on disposable copies, the fixture tests passed before and after replacing the fixed lookup in Receipt. Replacing the ordered lookup in Overlay with the same helper failed the precedence test as expected.

Two bare-invocation trials exercised recommendation quality. In four areas with duplicated formatting and evidence of repeated fixes, the agent proposed the one shared implementation, cited its existing consumer and kept the decision provisional. In four areas with different storage layouts that all missed a stated retrieval requirement, it identified a missing standard, proposed a new layout with 0/4 adoption and cited no invented implementation.

A continuation trial resumed a saved review covering 50 synthetic areas. A fresh agent retained P01, inspected the second batch for mocking and identified a different substitution strategy in the last two areas. It reported the remaining dimensions and stayed read-only.

On the warehouse example both the unguided and guided audit found Stock and the draft conflict. The guided run also produced an explicit 2/3 denominator, selection IDs and a reusable check proposal. An independent agent receiving the brief separated Stock migration from import enforcement. The planning trial proposed the draft edit inline and left the project unchanged. A replay of adoption in a disposable copy updated the decision guide and exported one task, with no further changes on repetition.

The spec-only trial proposed a reusable parser without committing to a framework. The polyglot trial kept separate transports with no migration. The ten-service trial found both 8/10 majorities and the two opposing recent introductions. With an accepted migration it changed the library recommendation alone. The trials surfaced ambiguous wording about missing Git history, now covered by the rendering tests. These small examples do not establish accuracy on large private repositories.

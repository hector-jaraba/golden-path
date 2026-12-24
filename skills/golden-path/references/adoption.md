# Document and migrate incrementally

Give each recommendation a sequence. Document the example, follow it for future changes, introduce prevention where feasible, migrate independent small batches, clean up obsolete alternatives after verifying consumers, then repeat the same measurement. Name actual locations, effort, prerequisites, risks and expected changes to the baseline. For starters use a first implementation and verification milestone.

For code changes, plan characterization checks against current behavior before replacing anything. Reuse existing checks where sufficient. Compare the same cases after each batch, including relevant effects and performance limits. Stop on any unexplained difference. Keep intentional behavior changes in separate work. Never use a structural check as proof of behavioral parity.

## Only after selection outside Plan Mode

Resolve the action and IDs from the complete record. Recheck current instructions, policy, source, paths and local edits. Stop affected work if the choice materially changed or conflicts with binding guidance. Continue independent selections. Never assume a summary is sufficient to recreate missing evidence.

For explicit adoption, record the decision as User with an Accepted source and revalidate the selected choice. Preview the selected rules through the command below. Edit the existing authoritative guide in its original style and language. Merge by problem and scope. Link to authoritative rules instead of duplicating them. When no guide exists, create docs/golden-path.md and add one relative pointer in applicable AGENTS.md, creating that file if needed. Avoid unrelated edits, duplicate links, unstable counts or overwriting conflicting advice. Inspect the diff and verify paths and examples. A repeated adoption should produce no changes.

    python3 -B "$SKILL_DIR/scripts/export.py" guidance --ids P01 P03

For file exports work from the target root. Pass the original [record](reports.md) on stdin as literal JSON. Without --write these commands only preview. Use an established task directory or the default tasks/golden-path/. Supply --directory with a project-relative folder for a requested destination.

    python3 -B "$SKILL_DIR/scripts/export.py" tasks --ids P01 P03 --write
    python3 -B "$SKILL_DIR/scripts/export.py" tasks --all --write
    python3 -B "$SKILL_DIR/scripts/export.py" report --write

Tasks use P01.md etc. and include the full decision and adoption steps. The report is audit.md. Follow [handoff](handoff.md) for accepted rules. Export alone never approves a rule. Preserve conflicting files, offer another location or a narrower selection. Verify any partial writes before retrying. If tools are unavailable, provide inline Markdown using the same structure. Use an editor for requested files only when safe to check paths, symlinks, conflicts and results.

## Adoption results

Return a table listing every selected ID, action, Created / Updated / Unchanged / Blocked / Previewed, destination and verification. Include unresolved decisions and skipped work. Never imply proposed migrations or checks have run.

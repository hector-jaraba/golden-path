# Collect evidence

Run from the target with the installed skill's absolute script path. All helpers require only Python 3.9+ and use stdout. Use -B to avoid caches. Never put free-form evidence into shell syntax.

    python3 -B "$SKILL_DIR/scripts/collect_evidence.py" . --commits 100 --days 90

Pass a narrower directory instead of the root when appropriate. Use --no-history on request. For large targets filter the JSON stream in memory. Inspect the returned limits and exclusions. In Git this lists existing tracked and nonignored untracked regular files. Outside Git it walks ordinary files with conventional exclusions. Inspect ignore rules separately. Check omitted directories for relevant human-authored code when appropriate. Do not inspect secrets or follow links outside the project. Verify nested worktrees and submodules separately.

History uses the latest 100 non-merge commits on HEAD within 90 days of its committer timestamp. For a directory, the cap applies to commits touching its path. Compare quieter areas with focused history when the root sample misses them. The collector detects rename pairs before restricting paths. Deduplicate overlapping windows by commit and unit. Missing objects, shallow boundaries, no commits and unavailable Git limit trend claims. Record the window, HEAD and limitations. Without helpers use safe read-only equivalents and the same counting rules.

For each candidate event inspect the actual parent and commit diff, with external diff drivers and text conversion disabled. Ignore renames without semantic change, formatting, churn, generated files and mass mechanical rewrites as independent choices. Track genuine introductions, replacements and removals. Check for reversions. Never count the initial import of an existing codebase as independent decisions. Record newest first, one net transition per unit per commit. Use stable unit names across moves. Count the latest verified destination per unit for recent adoption. A removal has no destination. Uncommitted changes affect the current snapshot only.

Choose one repeatable unit per problem (service, module, feature, etc.). Count each eligible inspected unit once, regardless of occurrences. Assign units using multiple approaches to mixed. The denominator includes mixed units, excludes unknown and out-of-scope units and excludes plans for future units. Name unknowns and explain exclusions. Distinguish no measured adoption from zero observed adopters. Use [decision rules](decisions.md) after classification.

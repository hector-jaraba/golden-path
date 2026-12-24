"""Render validated evidence as an audit or an embedded planning decision."""
import argparse
from collections import Counter

from evaluate import FINDINGS, IMPACT, progress, read


def markdown_data(value):
    """Keep record text out of HTML, Markdown links, images and code delimiters."""
    if isinstance(value, str):
        return value.translate(MARKDOWN_ESCAPES)
    if isinstance(value, list):
        return [markdown_data(v) for v in value]
    if isinstance(value, dict):
        return {markdown_data(k): markdown_data(v) for k, v in value.items()}
    return value


MARKDOWN_ESCAPES = str.maketrans({"&": "&amp;", "<": "&lt;", "[": "&#91;", "]": "&#93;",
                                "\\": "&#92;", "`": "&#96;"})


def names(items):
    return ", ".join(sorted(items)) or "None"


def bullets(items):
    return ["- " + item for item in items] or ["None recorded."]


def table(head, rows):
    if not rows:
        return ["None recorded."]
    return ["| " + " | ".join(str(value).replace("|", r"\|") for value in row) + " |"
            for row in [head, ["---"] * len(head), *rows]]


def facts(row):
    target = row["choice"]
    count = row["total"]
    trend = row["trend"]
    adoption = f"{row['counts'][target]}/{count}" if target and count else "Unmeasured" if not count else "Open"
    recent = "Unmeasured" if not row["recent"] else "No adoptions" if not trend else "Open"
    if target and trend:
        recent = f"{trend.get(target, 0)}/{sum(trend.values())}"
    return adoption, recent


def evidence(row):
    adoption, recent = facts(row)
    return [f"- **Evidence** — {row['evidence']} ({names(row['refs'])})",
            f"- **Adoption** — {adoption} {row['unit']} · Recent adoption — {recent}",
            f"- **Confidence** — {row['confidence']} · {row['basis']}"]


def reference_lines(plan):
    example = plan["example"]
    if "reference" not in plan:
        return [f"- **Example** — {example}"]
    ref = plan["reference"]
    if ref is None:
        return [f"- **Proposed example** — {example}"]
    lines = [f"- **Follow** — {ref['source']} · {example}",
             f"- **Why this example** — {ref['why']}"]
    if "avoid" in ref:
        lines.append(f"- **Avoid copying** — {ref['avoid']}")
    return lines


def behavior_lines(row):
    if "behavior" not in row:
        return []
    b = row["behavior"]
    return [f"- **Behavior · {b['status']}** — {b['contract']}", f"- **Cases** — {b['cases']}"]


def detail(row, brief=False):
    lines = [f"### {row['id']} · {row['problem']}", "",
             f"**{row['choice'] or 'Decision needed'}** · {row['state']} · {row['category']} · {row['impact']} impact",
             "", f"- **Scope** — {row['scope']}", *evidence(row), *behavior_lines(row)]
    if "assessment" in row:
        a = row["assessment"]
        lines.append(f"- **{a['finding']}** — {a['ambiguity']}")
        if not brief:
            lines.extend([f"- **Intent** — {a['intent']}", f"- **Maintenance** — {a['maintenance']}",
                          f"- **Enforcement** — {a['enforcement']}"])
    if not brief:
        for name, units in sorted(row["patterns"].items()):
            lines.append(f"- **{name}** ({len(units)}) — {names(units)}")
        for group in ("mixed", "unknown", "excluded"):
            lines.append(f"- **{group.title()}** — {names(row[group])}")
        for name, reason in sorted(row["unsuitable"].items()):
            lines.append(f"- **Incompatible** — {name} · {reason}")
        for event in row["recent"]:
            lines.append(f"- **{event['commit']}** — {event['unit']} · "
                         f"{event['from'] or 'New'} → {event['to'] or 'Removed'}")
    lines.append(f"- **Exceptions** — {row['exceptions']}")
    if not row["choice"]:
        return lines
    plan = row["plan"]
    lines.extend([f"- **Rule** — {plan['rule']}", *reference_lines(plan),
                  f"- **Why** — {plan['why']}", f"- **Verify** — {plan['verify']}"])
    if not brief:
        lines.extend([f"- **Effort** — {plan['effort']} · {plan['risks']}",
                      f"- **Prerequisites** — {plan['requires']}"])
        if "check" in plan:
            lines += [f"- **Reject** — {plan['check']['reject']}", f"- **Allow** — {plan['check']['allow']}"]
    return lines


def batches(row):
    steps = row["plan"]["batches"]
    if row.get("behavior", {}).get("status") != "Equivalent":
        return steps
    return ["Capture current behavior and repeat these checks after each batch. Stop on any difference. "
            + row["behavior"]["cases"],
            *steps]


def rollout(row):
    plan = row["plan"]
    prevention = "Review manually."
    if "check" in plan:
        prevention = "Prepare the guardrails brief." if ready(row) else "Prepare the guardrails brief after acceptance."
    steps = batches(row)
    return [f"1. Confirm the rule and example in project guidance for {row['scope']}.",
            f"2. Apply the rule to future changes. {prevention}",
            *[f"{i}. {batch}" for i, batch in enumerate(steps, 3)],
            f"{3+len(steps)}. Re-audit. {plan['verify']}"]


def ready(row):
    return row["state"] == "Accepted" and "check" in row["plan"]


def quantity(count, word):
    return f"{count} {word}" if count == 1 else f"{count} {word}{'es' if word.endswith('ch') else 's'}"


def summary(rows, actions, pending):
    counts = Counter(r["assessment"]["finding"] for r in rows if "assessment" in r)
    lines = [f"**{quantity(len(rows), 'finding')}** · {sum(r['impact'] == 'High' for r in rows)} high impact · "
             f"{sum(not r['choice'] for r in rows)} open"]
    if counts:
        lines += ["", " · ".join(f"{kind} ({counts[kind]})" for kind in FINDINGS if counts[kind])]
    if not actions:
        if pending:
            lines += ["", f"**Next review** — {pending}"]
        elif rows:
            lines += ["", f"**First unresolved decision** — {rows[0]['id']} · {rows[0]['problem']}"]
        return lines

    def priority(row):
        return (IMPACT.index(row["impact"]), row["state"] == "Provisional",
                IMPACT.index(row["confidence"]), ("Small", "Medium", "Large").index(row["plan"]["effort"]))

    # Stable ties preserve the evidence ranking and earlier IDs.
    first = sorted(actions, key=priority)[:3]
    top = first[0]
    if len(rows) > 3:
        lines += ["", "### Where to start", "",
                  *table(["ID", "Opportunity", "Impact", "Effort"],
                         [[r["id"], r["problem"], r["impact"], r["plan"]["effort"]] for r in first])]
    plan = top["plan"]
    if top["state"] == "Provisional":
        step = "Validate the proposal before adoption. " + plan["rule"]
    elif top["confidence"] == "Low":
        step = "Verify the evidence and exceptions before adoption. " + top["evidence"]
    elif top["state"] == "Recommended":
        step = "Agree on the rule for future changes. " + plan["rule"]
    else:
        step = batches(top)[0]
    lines += ["", f"**Suggested first step · {top['id']}** — {step}", "", plan["why"]]
    if plan.get("reference"):
        lines += ["", f"**Example to follow** — {plan['reference']['source']}"]
    return lines


def coverage_lines(data, status, brief=False):
    if status is None:
        return ["**Review coverage** — Unmeasured in this earlier record."] if not brief else []
    review = data["coverage"]
    inv = review["inventory"]
    label = "Partial audit" if status["next"] else (
        "No files inventoried" if not inv["files"] else "Declared review finished")
    lines = [f"**{label}** · {review['mode']} · {review['kind']} — {review['basis']}"]
    if not brief:
        lines += ["", f"Inventoried {quantity(inv['files'], 'file')} in {quantity(inv['areas'], 'area')} · "
                  f"{quantity(inv['batches'], 'batch')} · Snapshot `{inv['snapshot']}`", "",
                  *table(["Dimension", "Batches reviewed", "Evidence or exclusion"], status["rows"]),
                  "", "Counts describe the declared scope. Inventory alone does not establish semantic coverage."]
    if status["next"]:
        lines += ["", f"**Next review** — {status['next']}. Several runs may be needed."]
        if review["remaining"] and not brief:
            lines += ["", "**Outstanding work**", *bullets(review["remaining"])]
    return lines


def closing(rows, compact, menu, planning=False, pending=None, read_only=False):
    questions = [r for r in rows if not r["choice"]]
    lines = []
    if questions:
        lines += ["", "## Decisions requiring input", ""]
        lines.extend(f"- **{r['id']}** — {r['question']}" for r in questions)
    if not menu:
        return lines
    if planning:
        if pending:
            lines.extend(["", f"- **Continue** — {pending}"])
        if questions or pending:
            lines.append("- **Custom input** — Describe another approach in your own words.")
        return lines
    lines += ["", "## Available actions", ""]
    if pending:
        lines += [f"- **Continue** — {pending}", "- **Checkpoint** — Preview a record for another session."]
    if compact and rows:
        lines += ["Use an ID to inspect the details or request the full report.", ""]
    if read_only:
        return lines + ["- **Revise** — Supply more evidence or refine the scope.", "- **6** — Custom input"]
    proposed = [r["id"] for r in rows if r["state"] == "Recommended"]
    if proposed:
        lines.append(f"- **1** — Adopt and document all recommended standards ({names(proposed)}).")
    if any(r["choice"] for r in rows):
        lines += ["- **2** — Export migration tasks.", "- **3** — Choose standards to document."]
    if any(ready(r) for r in rows):
        lines.append("- **4** — Prepare a guardrails brief for accepted rules.")
    lines += ["- **5** — Export the audit report.", "- **6** — Custom input"]
    return lines


def render(data, rows, mode="auto", menu=True, read_only=False):
    data, rows = markdown_data(data), markdown_data(rows)
    status = progress(data)
    pending = status and status["next"]
    if mode == "planning":
        lines = ["## Architectural decisions", "", f"**Limits** — {data['limits']}", ""]
        lines.extend(coverage_lines(data, status, brief=True))
        if data["aligned"]:
            lines.extend(bullets(data["aligned"]))
        for row in rows:
            lines.extend(["", *detail(row, True)])
        if not rows and not data["aligned"]:
            lines.append("No applicable standard identified.")
        lines.extend(closing(rows, False, menu, planning=True, pending=pending))
        return "\n".join(lines).strip() + "\n"
    compact = mode == "summary" or (mode == "auto" and len(rows) > 5)
    actions = [r for r in rows if r["choice"]]
    lines = ["# Golden Path audit", "", "## Executive summary", "",
             *summary(rows, actions, pending),
             "", "## Scope and evidence", "", f"**Scope** — {data['scope']}", "",
             *coverage_lines(data, status), "",
             f"**Limits** — {data['limits']}", "",
             *table(["Source", "Status", "Finding"],
                    [[s["ref"], s["status"], s["detail"]] for s in data["sources"]]),
             "", "## Ranked recommendations", "",
             *table(["ID", "Problem", "Finding", "Target", "State", "Impact", "Adoption", "Recent", "Confidence"],
                    [[r["id"], r["problem"], r.get("assessment", {}).get("finding", "Unclassified"),
                      r["choice"] or "Undecided", r["state"], r["impact"],
                      *facts(r), r["confidence"]] for r in rows])]
    if not compact:
        for row in rows:
            lines.extend(["", *detail(row)])
    exceptions = [f"{r['id']} — {r['exceptions']}" for r in rows if r["exceptions"] != "None"]
    lines.extend(["", "## Existing standards and exceptions", "", *bullets(data["aligned"] + exceptions)])
    lines += ["", "## Incremental adoption plan", ""]
    if not actions:
        lines.append("No changes proposed in the reviewed portion." if pending else "No changes proposed.")
    for row in actions:
        if compact:
            lines.append(f"- {row['id']} — {batches(row)[0]} · {row['plan']['effort']} effort")
        else:
            lines.extend([f"### {row['id']} · {row['choice']}", "", *rollout(row), ""])
    lines += ["", "## Guardrails handoff readiness", "",
              *bullets([f"{r['id']} — " + ("Ready" if ready(r) else "Needs acceptance"
                        if "check" in r["plan"] else "Manual review") for r in actions])]
    lines.extend(closing(rows, compact, menu, pending=pending, read_only=read_only))
    return "\n".join(lines).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    for flag in ("planning", "full", "summary"):
        group.add_argument("--" + flag, dest="mode", action="store_const", const=flag)
    parser.add_argument("--no-menu", action="store_true")
    parser.add_argument("--read-only", action="store_true", help="Offer only read-only actions in Plan Mode")
    args = parser.parse_args()
    try:
        data, rows = read()
        print(render(data, rows, args.mode or "auto", not args.no_menu, args.read_only), end="")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Preview selected Markdown or explicitly create new, project-local export files."""
import argparse
import hashlib
import json
from pathlib import Path
from evaluate import read, require
from render_report import batches, behavior_lines, detail, names, ready, reference_lines, render, rollout


def guidance(row):
    plan = row["plan"]
    return [f"## {row['problem']}", "", plan["rule"], "",
            f"- **Applies to** — {row['scope']}", *behavior_lines(row), *reference_lines(plan),
            f"- **Avoid** — {names(row['patterns'].keys() - {row['choice']})}",
            f"- **Exceptions** — {row['exceptions']}", f"- **Rationale** — {plan['why']}",
            f"- **Sources** — {names(row['refs'])}", f"- **Verify** — {plan['verify']}"]


def brief(rows):
    lines = ["# Golden Path · Accepted standards", "",
             "$deterministic-guardrails Propose checks for these accepted rules. Preserve exceptions.",
             "Recheck live coverage and propose legacy handling separately. Planning only."]
    for row in rows:
        check = row["plan"]["check"]
        others = sorted(u for k, units in row["patterns"].items() if k != row["choice"] for u in units)
        lines.extend(["", f"## {row['id']} · {row['problem']}", "",
                      f"- **Scope** — {row['scope']}", f"- **Rule** — {row['plan']['rule']}",
                      f"- **Source** — {row['directive']['source']}", *behavior_lines(row), *reference_lines(row["plan"]),
                      f"- **Exceptions** — {row['exceptions']}",
                      f"- **Must fail** — {check['reject']}", f"- **Must pass** — {check['allow']}",
                      f"- **Legacy units** — {names(others + row['mixed'])}",
                      f"- **Unverified units** — {names(row['unknown'])}",
                      f"- **Rollout** — {' '.join(batches(row))}",
                      f"- **Constraints** — {row['plan']['requires']} · {row['plan']['risks']}"])
    return "\n".join(lines) + "\n"


def outputs(data, rows, kind, ids):
    if kind == "checkpoint":
        require(data["schema"] == 2 and not ids, "A checkpoint needs a complete schema 2 record")
        body = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        key = hashlib.sha256(body.encode()).hexdigest()[:16]
        return {f"checkpoint-{key}.json": body}
    if kind == "report":
        require(not ids, "A full report takes no selection")
        return {"audit.md": render(data, rows, "full", False)}
    if ids:
        require(len(set(ids)) == len(ids), "Duplicate selection")
        rows = [r for r in rows if r["id"] in ids]
        require(len(rows) == len(ids), "Unknown ID")
    else:
        rows = [r for r in rows if ready(r)] if kind == "handoff" else [r for r in rows if r["choice"]]
    require(rows and all(r["choice"] for r in rows), "Choose resolved items")
    if kind == "handoff":
        require(all(ready(r) for r in rows), "Handoff requires accepted rules with contrasting cases")
        return {"guardrails.md": brief(rows)}
    if kind == "guidance":
        return {"golden-path.md": "# Golden Path\n\n" + "\n\n".join(
            "\n".join(guidance(r)) for r in rows) + "\n"}
    return {r["id"] + ".md": "\n".join([f"# Migration proposal · {r['id']}", "",
            "Recheck the current decision and prerequisites before implementation.",
            f"Audit limits — {data['limits']}", "", *detail(r), "", "## Adoption", "",
            *rollout(r), ""]) + "\n" for r in rows}


def write(files, directory):
    root = Path.cwd().resolve()
    directory = directory if directory.is_absolute() else root / directory
    require(".." not in directory.parts and directory.is_relative_to(root),
            "Use a directory inside the project")
    for parent in (directory, *directory.parents):
        if parent == root:
            break
        require(not parent.is_symlink(), "Refusing a symlink directory")
    pending = {}
    for name, body in files.items():
        path = directory / name
        raw = body.encode("utf-8")
        require(not path.is_symlink() and (not path.exists() or
                (path.is_file() and path.read_bytes() == raw)), f"Export conflict at {path.relative_to(root)}")
        pending[path] = raw
    directory.mkdir(parents=True, exist_ok=True)
    print("## Golden Path export\n")
    for path, raw in pending.items():
        state = "Unchanged"
        if not path.exists():
            with path.open("xb") as dest:
                dest.write(raw)
            state = "Created"
        require(path.read_bytes() == raw, "Verify partial export")
        print(f"- {state} — {path.relative_to(root)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("tasks", "handoff", "report", "guidance", "checkpoint"))
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--ids", nargs="+")
    selection.add_argument("--all", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    try:
        require((args.kind in ("report", "checkpoint")) != bool(args.ids or args.all),
                "Specify --ids or --all only for tasks, guidance or handoff")
        require(args.kind != "checkpoint" or args.directory is None, "Use the default checkpoint directory")
        require(not (args.kind == "guidance" and args.write), "Merge selected guidance through the editor")
        data, rows = read()
        files = outputs(data, rows, args.kind, args.ids)
        if args.write:
            write(files, args.directory or Path("tasks/golden-path"))
        else:
            print("\n".join(files.values()), end="")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

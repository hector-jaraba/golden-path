"""Preview selected Markdown or explicitly create new, project-local export files."""
import argparse
import hashlib
import json
import os
import re
import stat
from contextlib import ExitStack
from pathlib import Path
from evaluate import read, require
from render_report import batches, behavior_lines, detail, markdown_data, names, ready, reference_lines, render, rollout


def guidance(row):
    plan = row["plan"]
    return [f"## {row['problem']}", "", f"- **Rule** — {plan['rule']}",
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
    rows = markdown_data(rows)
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
            f"Audit limits — {markdown_data(data['limits'])}", "", *detail(r), "", "## Adoption", "",
            *rollout(r), ""]) + "\n" for r in rows}


PROTECTED = {"agents", "skills", "hooks", "config", "configuration", "settings",
             "workflows", "automation", "ci", "credentials", "secrets"}
EXPORT_NAME = re.compile(r"(?:audit|guardrails|P(?:0[1-9]|[1-9][0-9]+))\.md|checkpoint-[0-9a-f]{16}\.json")


def export_directory(directory, stack):
    """Check all components before creation. On POSIX pin each directory while descending."""
    require(not directory.anchor, "Use a project-relative directory")
    for part in directory.parts:
        require(not part.startswith(".") and part == part.strip().rstrip(".")
                and not re.search(r"[\\:\x00-\x1f]", part) and part.casefold() not in PROTECTED,
                "Choose an ordinary project documentation directory")
    current = Path.cwd().resolve()
    fd = None
    if os.name == "posix":
        flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
        fd = os.open(current, flags)
        stack.callback(os.close, fd)
    for part in directory.parts:
        current /= part
        if fd is not None:
            try:
                os.mkdir(part, dir_fd=fd)
            except FileExistsError:
                pass
            fd = os.open(part, flags, dir_fd=fd)
            stack.callback(os.close, fd)
        else:
            require(not current.is_symlink() and current.resolve() == current,
                    "Refusing a redirected directory")
            current.mkdir(exist_ok=True)
    return fd


def write(files, directory):
    require(all(EXPORT_NAME.fullmatch(name) for name in files), "Unexpected export filename")
    with ExitStack() as stack:
        fd = export_directory(directory, stack)

        def opener(path, flags):
            if fd is None:
                return os.open(path, flags)
            return os.open(Path(path).name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)

        def matches(path, raw):
            with open(path, "rb", opener=opener) as stream:
                info = os.fstat(stream.fileno())
                return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                        and info.st_size == len(raw) and stream.read(len(raw) + 1) == raw)

        pending = {}
        for name, body in files.items():
            path = directory / name
            raw = body.encode("utf-8")
            try:
                info = os.lstat(path) if fd is None else os.lstat(name, dir_fd=fd)
            except FileNotFoundError:
                pending[path] = raw
                continue
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and matches(path, raw),
                    f"Export conflict at {path}")
            pending[path] = None

        print("## Golden Path export\n")
        for path, raw in pending.items():
            state = "Unchanged"
            if raw is not None:
                with open(path, "xb", opener=opener) as dest:
                    dest.write(raw)
                require(matches(path, raw), "Verify partial export")
                state = "Created"
            print(f"- {state} — {markdown_data(str(path))}")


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

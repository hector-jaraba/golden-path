"""List available paths and recent commit changes without executing repository tasks."""
import argparse
import json
import os
import subprocess
from pathlib import Path

SKIP = {".git", ".hg", ".svn", ".venv", "node_modules", "vendor", "__pycache__",
        "dist", "build", "target", "coverage", ".cache", ".next", ".gradle"}


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(["git", "--no-pager", "-c", "core.fsmonitor=false", "-C", str(root),
                             *args], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            check=True, timeout=30)
    return os.fsdecode(result.stdout)


def eligible(path):
    return not (SKIP.intersection(path.parts) or path.name.startswith(".env")
                or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}
                or path.name in {".npmrc", ".netrc", "id_rsa", "id_ed25519"})


def inventory(root, tracked, limits):
    if tracked:
        names = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        for name in set(names.split("\0")) - {""}:
            path = root / name
            if (eligible(Path(name)) and path.resolve() == path and path.is_file()):
                yield name
        return

    def incomplete(error):
        limits.append("Unreadable directory: " + str(Path(error.filename).relative_to(root)))

    for folder, dirs, names in os.walk(root, onerror=incomplete):
        dirs[:] = sorted(d for d in dirs if eligible(Path(d)) and not (Path(folder) / d).is_symlink())
        for name in names:
            path = Path(folder) / name
            if eligible(path.relative_to(root)) and path.is_file() and not path.is_symlink():
                yield path.relative_to(root).as_posix()


def changes(base, commit, scope):
    # Detect renames across the full tree before restricting either endpoint.
    raw = git(base, "diff-tree", "--root", "--no-commit-id", "-r", "-z", "--name-status",
              "--no-ext-diff", "--no-textconv", "--find-renames", commit)
    parts = iter(raw.split("\0")[:-1])
    for status in parts:
        names = [next(parts)]
        if status[0] in "RC":
            names.append(next(parts))
        paths = []
        for name in names:
            file = Path(name)
            if file.is_relative_to(scope) and eligible(file.relative_to(scope)):
                paths.append(file.relative_to(scope).as_posix())
        if paths:
            yield {"status": status, "paths": paths}


def collect(root, count=100, days=90, history=True):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose a directory")
    limits = []
    data = {"files": [], "head": None, "days": days, "max_commits": count,
            "commits": [], "limits": limits, "excluded_dirs": sorted(SKIP)}
    try:
        base = Path(git(root, "rev-parse", "--show-toplevel").rstrip("\n")).resolve()
    except (OSError, subprocess.SubprocessError):
        base = None
        limits.append("Git unavailable or outside a worktree. Filesystem inventory cannot apply Git ignore rules.")
    data["files"] = sorted(inventory(root, base is not None, limits))
    if not base or not history:
        if not history:
            limits.append("History disabled")
        return data
    try:
        head, timestamp = git(base, "log", "-1", "--format=%H %ct").split()
        data["head"] = head
        shallow = git(base, "rev-parse", "--is-shallow-repository").strip() == "true"
        if shallow:
            limits.append("Shallow history. Boundary commits excluded.")
        cutoff = int(timestamp) - days * 86400
        scope = root.relative_to(base)
        pathspec = ["--", ":(literal)" + scope.as_posix()] if scope.parts else []
        rows = git(base, "log", "--no-merges", "--max-count=" + str(count),
                   "--format=%H %ct %cs %P", head, *pathspec).splitlines()
        for row in rows:
            sha, seconds, date, *parents = row.split()
            if int(seconds) < cutoff or (shallow and not parents):
                continue
            files = list(changes(base, sha, scope))
            if files:
                data["commits"].append({"commit": sha, "date": date, "changes": files})
    except (OSError, subprocess.SubprocessError):
        limits.append("History missing or incomplete. Verify HEAD and object availability.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--commits", type=int, default=100)
    parser.add_argument("--no-history", action="store_true")
    args = parser.parse_args()
    if min(args.days, args.commits) < 1:
        parser.error("Use positive limits")
    try:
        output = collect(args.root, args.commits, args.days, not args.no_history)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(json.dumps(output, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()

"""Profile an inventory, compare layouts and page through deterministic review batches."""
import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path, PurePosixPath

from collect_evidence import collect, git
from evaluate import evaluate, progress, read, require, unique

MAX_FILES = 200
MAX_AREAS = 25
CHECKPOINT = re.compile(r"tasks/golden-path/checkpoint-[0-9a-f]{16}\.json")


def partition(files, markers, roots):
    """Assign each path to its closest confirmed boundary. Keep shared files."""
    boundaries = set(roots)
    found = set()
    for name in files:
        path = PurePosixPath(name)
        if path.name in markers:
            found.add(path.name)
            boundaries.add(str(path.parent))
    require(found == set(markers), "A marker matched no files")
    groups = defaultdict(list)
    for name in sorted(files):
        path = PurePosixPath(name)
        owner = next((str(p) for p in path.parents if str(p) in boundaries), ".")
        groups[owner].append(name)
    require(boundaries <= groups.keys(), "Unknown area or no directly owned files")
    return groups


def batches(groups):
    current = {}
    count = 0
    for area, files in sorted(groups.items()):
        if current and (count + len(files) > MAX_FILES or len(current) == MAX_AREAS):
            yield current
            current, count = {}, 0
        for offset in range(0, len(files), MAX_FILES):
            if offset:
                yield current
                current = {}
            part = files[offset:offset+MAX_FILES]
            current[area] = part
            count = len(part) if offset else count + len(part)
    if current:
        yield current


def distribution(entries, start):
    ordered = sorted(entries, key=lambda k: (-len(entries[k]), k))
    return {"distinct": len(ordered), "offset": start,
            "rows": [{"name": k, "count": len(entries[k]), "examples": sorted(entries[k])[:3]}
                     for k in ordered[start:start+20]]}


def signals(root, groups, include, literals):
    """Count files and independent areas once per literal. Never print file content."""
    hits = {term: [] for term in literals}
    owners = defaultdict(set)
    skipped = []
    scanned = 0
    for area, paths in sorted(groups.items()):
        for name in paths:
            if not any(PurePosixPath(name).match(pattern) for pattern in include):
                continue
            path = root / name
            try:
                if path.resolve() != path or path.stat().st_size > 2_000_000:
                    skipped.append(name)
                    continue
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                skipped.append(name)
                continue
            if "\0" in text:
                skipped.append(name)
                continue
            scanned += 1
            for term in hits:
                if term in text:
                    hits[term].append(name)
                    owners[term].add(area)
    return {"scanned": scanned, "skipped": len(skipped), "skip_examples": skipped[:3],
            "matches": {term: {"files": len(paths), "areas": len(owners[term]), "examples": paths[:3]}
                        for term, paths in hits.items()}}


def profile(root, markers=(), roots=(), under=".", offset=0, batch=None, expected=None,
            include=(), literals=(), initial=False):
    root = root.resolve()
    markers, roots = sorted(set(markers)), sorted(set(roots))
    data = collect(root, history=False)
    files = [p for p in data["files"] if not CHECKPOINT.fullmatch(p)]
    groups = partition(files, markers, roots)
    pages = list(batches(groups))
    try:
        head = git(root, "rev-parse", "--verify", "HEAD").strip()
    except (OSError, subprocess.SubprocessError):
        head = None
    signature = hashlib.sha256()
    signature.update(json.dumps([head, MAX_FILES, MAX_AREAS, markers, roots]).encode())
    names, folders = defaultdict(set), defaultdict(set)
    prefix = PurePosixPath(under).parts
    for area, paths in sorted(groups.items()):
        for name in paths:
            info = (root / name).stat()
            signature.update(json.dumps([name, info.st_size, info.st_mtime_ns]).encode())
            path = PurePosixPath(name)
            names[path.name].add(str(path.parent))
            parts = path.relative_to(area).parts
            if parts[:len(prefix)] == prefix and len(parts) > len(prefix) + 1:
                folders[parts[len(prefix)]].add(area)
    inventory = {"files": len(files), "areas": len(groups), "batches": len(pages),
                 "markers": markers, "roots": roots,
                 "snapshot": signature.hexdigest()[:20]}
    if not files:
        kind = "Empty tree"
    elif len(groups) > 1:
        kind = "Multiple areas"
    elif not markers and not roots and any(len(parents) >= 3 for parents in names.values()):
        kind = "Repeated layout candidate"
    else:
        kind = "Single tree candidate"
    result = {"inventory": inventory, "shape": kind, "head": head,
              "limits": [s for s in data["limits"] if s != "History disabled"],
              "excluded_dirs": data["excluded_dirs"], "excluded_checkpoints": len(data["files"]) - len(files),
              "scope_hint": "Multiple batches" if len(pages) > 1 else "Single pass",
              "marker_candidates": distribution({k: v for k, v in names.items() if len(v) > 1}, offset),
              "child_folders": distribution(folders, offset), "under": under}
    require(expected is None or expected == inventory,
            "Inventory changed. Re-profile and recheck affected coverage before carrying progress forward.")
    if initial:
        result["root_files"] = [p for p in files if "/" not in p][:20]
        if len(pages) == 1:
            batch = 1
    if batch is not None:
        require(1 <= batch <= len(pages), "Batch outside inventory")
        result["batch"] = batch
        result["paths_by_area"] = pages[batch-1]
    if literals:
        result["signals"] = signals(root, result.get("paths_by_area", groups), include, literals)
    return result


def resume(root, record):
    require(record["schema"] == 2, "Resume needs a schema 2 record")
    old = record["coverage"]["inventory"]
    status = progress(record)
    result = profile(root, old["markers"], old["roots"], batch=status["batch"], expected=old)
    result["next"] = status["next"]
    return result


def latest_broad(root):
    """Find a locally exported broad record, without following links or trusting its contents."""
    directory = root / "tasks" / "golden-path"
    if directory.resolve() != directory or not directory.is_dir():
        return None
    candidates = []
    for path in directory.iterdir():
        if CHECKPOINT.fullmatch(path.relative_to(root).as_posix()) and not path.is_symlink() and path.is_file():
            candidates.append((path.stat().st_mtime_ns, path))
    for _, path in sorted(candidates, reverse=True):
        try:
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest()[:16] != path.stem.split("-")[-1]:
                continue
            data = json.loads(raw, object_pairs_hook=unique)
            evaluate(data)
            if data["schema"] == 2 and data["coverage"]["mode"] == "Broad":
                return path.relative_to(root).as_posix(), data
        except (OSError, ValueError, RecursionError):
            continue
    return None


def start(root, fresh=False):
    """Choose the first read-only step. Explicitly scoped surveys bypass saved audits."""
    root = root.resolve()
    reason = None
    if not fresh:
        try:
            checkpoint = latest_broad(root)
            if checkpoint:
                path, data = checkpoint
                if progress(data)["next"]:
                    result = resume(root, data)
                    result.update(action="Resume", checkpoint=path)
                    return result
                reason = "The last broad review finished. Start a new review."
        except (ValueError, OSError, RuntimeError):
            reason = "Saved progress could not be verified. Reassess the live project."
    result = profile(root, initial=True)
    if reason:
        result["limits"].append(reason)
    if not result["inventory"]["files"]:
        result.update(action="Check project intent", next="Inspect supplied plans and confirm whether this is a new project")
    elif result["inventory"]["batches"] > 1 or result["shape"] == "Repeated layout candidate":
        result.update(action="Map areas", next="Verify boundaries from project evidence, then review across batches")
    else:
        result.update(action="Review", next="Inspect local guidance and files for implemented or planned responsibilities")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--marker", action="append", default=[], help="Confirmed boundary filename, repeatable")
    parser.add_argument("--area", action="append", default=[], help="Confirmed relative area root, repeatable")
    parser.add_argument("--under", default=".", help="Compare child folders below this relative directory")
    parser.add_argument("--offset", type=int, default=0, help="Offset in the two distribution tables")
    parser.add_argument("--batch", type=int)
    parser.add_argument("--include", action="append", default=[], help="Select safe text files by path pattern")
    parser.add_argument("--signal", action="append", default=[], help="Literal to count in selected files")
    parser.add_argument("--resume", action="store_true", help="Validate a previous audit on stdin and show next work")
    parser.add_argument("--fresh", action="store_true", help="Ignore saved progress and profile the current tree")
    args = parser.parse_args()
    try:
        require(args.offset >= 0, "Use a nonnegative offset")
        require(bool(args.signal) == bool(args.include) and all(args.signal) and all(args.include),
                "Use --include and --signal together with nonempty values")
        if args.resume:
            require(not (args.fresh or args.marker or args.area or args.batch is not None or args.offset
                         or args.under != "." or args.signal),
                    "Resume uses the original inventory settings")
            result = resume(args.root, read()[0])
        elif not (args.marker or args.area or args.batch is not None or args.offset or args.under != "." or args.signal):
            result = start(args.root, fresh=args.fresh)
        else:
            result = profile(args.root, args.marker, args.area, args.under, args.offset, args.batch,
                             include=args.include, literals=args.signal)
        print(json.dumps(result, sort_keys=True, indent=2))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

"""Validate the agent's semantic observations and derive reproducible decisions."""
import json
import re
import sys
from collections import Counter

IMPACT = ("High", "Medium", "Low")
CATEGORIES = ("Convention", "Dependency", "Structure", "Architecture", "Implementation")
STATUSES = ("Accepted", "Draft", "Proposed", "Superseded", "Unknown", "Observed", "Unavailable")
DIMENSIONS = ("Folder layout", "Test organization", "Test setup", "Mocking and isolation",
              "Dependencies", "Architecture", "Code implementation patterns", "Other conventions")
KINDS = ("Single project", "Monorepo", "Multiple projects", "Greenfield", "Undetermined")
FINDINGS = ("Conflict", "Missing standard", "Drift", "Duplication", "Obsolete pattern")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def string(value, key):
    require(isinstance(value, str) and value.strip() and value.splitlines() == [value]
            and not re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]", value),
            f"{key} must be nonempty single-line text without control sequences")


def fields(obj, names, extra="", optional=""):
    require(isinstance(obj, dict), "Expected an object")
    required = set((names + " " + extra).split())
    missing = required - obj.keys()
    other = obj.keys() - required - set(optional.split())
    require(not missing and not other, f"Missing {sorted(missing)}, unexpected {sorted(other)}")
    for key in names.split():
        string(obj[key], key)


def array(items, key):
    require(isinstance(items, list), f"{key} must be a list")
    return items


def strings(items, key):
    for value in array(items, key):
        string(value, key)
    require(len(items) == len(set(items)), f"Repeated {key}")
    return items


def mapping(obj, key):
    require(isinstance(obj, dict), f"{key} must be a mapping")
    for name in obj:
        string(name, key)
    return obj


def observations(item):
    patterns = mapping(item["patterns"], "patterns")
    counts = {}
    seen = set()
    for name, units in patterns.items():
        counts[name] = len(strings(units, name))
        require(not seen.intersection(units), "Put overlapping units in mixed only")
        seen.update(units)
    total = len(seen)
    for group in ("mixed", "unknown", "excluded"):
        units = strings(item[group], group)
        require(not seen.intersection(units), f"Overlapping units in {group}")
        seen.update(units)
    total += len(item["mixed"])
    for name, why in mapping(item["unsuitable"], "unsuitable").items():
        require(name in patterns, "Unknown unsuitable approach")
        string(why, "reason")
    latest = {}
    for event in array(item["recent"], "recent"):
        fields(event, "unit commit", "from to")
        require(re.fullmatch(r"[a-f0-9]{7,64}", event["commit"]), "Use a Git commit ID")
        old, new = event["from"], event["to"]
        require(old != new and all(x is None or isinstance(x, str) and x in patterns
                                   for x in (old, new)), "Invalid transition")
        latest.setdefault(event["unit"], new)
    recent = Counter(value for value in latest.values() if value is not None)
    return counts, total, recent


def decide(item, sources):
    fields(item, "id problem scope category impact unit evidence exceptions",
           "patterns mixed unknown excluded unsuitable recent refs", "directive plan question assessment behavior")
    require(re.fullmatch(r"P(?:0[1-9]|[1-9][0-9]+)", item["id"]), "Use P01 style IDs")
    require(item["category"] in CATEGORIES and item["impact"] in IMPACT, "Invalid category or impact")
    refs = strings(item["refs"], "refs")
    require(refs and set(refs) <= sources.keys(), "Supply known source references")
    if "assessment" in item:
        assessment = item["assessment"]
        fields(assessment, "finding ambiguity intent maintenance enforcement")
        require(assessment["finding"] in FINDINGS, "Unknown finding type")
    counts, total, recent = observations(item)
    if item["category"] == "Implementation":
        require("assessment" in item, "Classify the implementation finding")
        behavior = item.get("behavior")
        fields(behavior, "status contract cases")
        status = behavior["status"]
        require(status in ("Equivalent", "Unverified", "New"), "Unknown behavior status")
        if status == "Equivalent":
            require(total and any(sources[ref] == "Observed" for ref in refs),
                    "Equivalence needs measured implementations and observed evidence")
        if status == "New":
            require(not total and not item["unknown"],
                    "Use New only for a first implementation")
    else:
        require("behavior" not in item, "Use Implementation for behavior comparisons")
    eligible = counts.keys() - item["unsuitable"].keys()
    winner = next((name for name in eligible if counts[name] * 2 > total), None)
    choice, basis = winner, "Majority" if winner else "No compatible majority"
    if "directive" in item:
        d = item["directive"]
        fields(d, "kind source", "choice")
        basis = d["kind"]
        require(basis in ("Policy", "Migration", "User", "Starter", "Conflict", "Proposal"), "Invalid directive")
        require(d["source"] in refs, "Cite the directive in refs")
        status = sources[d["source"]]
        choice = d["choice"]
        if basis == "Conflict":
            require(choice is None, "Conflicts require a decision")
        else:
            require(isinstance(choice, str) and choice in eligible, "Unknown or unsuitable target")
            if basis in ("Policy", "User"):
                require(status == "Accepted", "Requires an accepted source")
            if basis == "Migration":
                require(status in ("Accepted", "Observed"), "Unconfirmed migration")
            if basis == "Starter":
                require(not total and status not in ("Unavailable", "Superseded"),
                        "Starter requires a new problem and usable context")
            if basis == "Proposal":
                require("assessment" in item and status == "Observed" and total >= 2,
                        "A proposal needs a comparison and evidence of recurring work")
                require(counts[choice] or assessment["finding"] == "Missing standard",
                        "Prefer an observed approach unless a standard is missing")

    # A decision about the preferred rule cannot establish safe substitution.
    if item.get("behavior", {}).get("status") == "Unverified":
        choice, basis = None, "Behavior unverified"
    state, confidence = "Recommended", "Medium"
    reasons = [basis]
    if not choice:
        state, confidence = "Open", "Low"
        require("plan" not in item, "Resolve the question before planning adoption")
        string(item.get("question"), "question")
    else:
        require("question" not in item, "Remove resolved question")
        plan = item.get("plan")
        fields(plan, "target rule example why effort risks requires verify", "batches", "check reference")
        require(plan["target"] == choice, f"Reconcile plan with computed target {choice}")
        if "assessment" in item:
            require("reference" in plan, "Supply a reference or null for a proposed example")
        ref = plan.get("reference")
        if ref is not None:
            fields(ref, "source why", optional="avoid")
            require(ref["source"] in refs and sources[ref["source"]] == "Observed",
                    "Reference must cite a directly observed source in refs")
            require("*" not in ref["source"] and "?" not in ref["source"],
                    "Cite a specific reference implementation, not a search pattern")
            require(counts[choice] > 0, "A proposed approach has no canonical implementation")
            if "avoid" in ref:
                string(ref["avoid"], "avoid")
        if basis == "Proposal" and counts[choice]:
            require(ref is not None, "A proposed existing alternative needs an observed reference")
        require(plan["effort"] in ("Small", "Medium", "Large"), "Invalid effort")
        require(strings(plan["batches"], "batches"), "Supply adoption steps")
        if "check" in plan:
            fields(plan["check"], "reject allow")
            require(plan["check"]["reject"] != plan["check"]["allow"], "Use distinct cases")
        if basis in ("Policy", "User"):
            state, confidence = "Accepted", "High"
        elif basis in ("Starter", "Proposal"):
            state, confidence = "Provisional", "Low"
            if basis == "Proposal" and winner and winner != choice:
                reasons.append(f"majority uses {winner} ({counts[winner]}/{total})")
        elif total >= 3 and recent[choice] and recent[choice] == sum(recent.values()):
            confidence = "High"
        if item["unknown"]:
            reasons.append("Partial coverage")
            confidence = "Low"
        if basis == "Majority" and sum(recent.values()) > 2 * recent[choice]:
            reasons.append("recent adoption favors alternatives")
            confidence = "Low"
        if basis == "Majority" and (total < 2 or counts[choice] == 1):
            reasons.append("limited sample")
            confidence = "Low"
    return dict(item, choice=choice, state=state, confidence=confidence, basis=", ".join(reasons),
                counts=counts, total=total, trend=dict(recent), deviations=total-counts.get(choice, 0))


def progress(data):
    """Derive coverage from consecutive reviewed batches, independently per dimension."""
    if data["schema"] == 1:
        return None
    coverage = data["coverage"]
    fields(coverage, "kind mode basis", "inventory checks remaining")
    require(coverage["kind"] in KINDS, "Unknown project kind")
    require(coverage["mode"] in ("Broad", "Targeted", "Planning"), "Unknown scope mode")
    inv = coverage["inventory"]
    fields(inv, "snapshot", "files areas batches markers roots")
    for key in ("files", "areas", "batches"):
        require(type(inv[key]) is int and 0 <= inv[key] <= inv["files"], "Invalid inventory counts")
    require(bool(inv["files"]) == bool(inv["areas"]) == bool(inv["batches"]), "Inconsistent inventory")
    for key in ("markers", "roots"):
        strings(inv[key], key)
    remaining = strings(coverage["remaining"], "remaining")
    checks = mapping(coverage["checks"], "checks")
    dimensions = list(DIMENSIONS) if coverage["mode"] == "Broad" else []
    dimensions.extend(sorted(checks.keys() - set(dimensions)))
    require(dimensions, "Name at least one scoped review dimension")
    total = inv["batches"]
    pending, rows = [], []
    for index, name in enumerate(dimensions):
        check = checks.get(name)
        if name not in checks:
            count, evidence = 0, "Pending"
        elif isinstance(check, dict) and "skip" in check:
            fields(check, "skip")
            rows.append((name, "N/A", check["skip"]))
            continue
        else:
            fields(check, "evidence", "through")
            count, evidence = check["through"], check["evidence"]
            require(type(count) is int and 0 <= count <= total, f"Invalid batch count for {name}")
        if count < total:
            pending.append((count + 1, index, name))
        rows.append((name, f"{count}/{total}" if total else "No files", evidence))
    require(not total or any(r[1] != "N/A" for r in rows), "Cannot skip the entire review")
    batch, next_work = None, None
    if pending:
        batch, _, name = min(pending)
        # A saved label can contain arbitrary prose. Only built-in dimensions
        # may supply text for the automatic continuation action.
        label = name if name in DIMENSIONS else "Review scoped coverage"
        next_work = f"{label} · batch {batch} of {total}"
    elif remaining:
        next_work = "Verify outstanding evidence against the project"
    elif coverage["kind"] == "Undetermined":
        next_work = "Verify project boundaries"
    elif any(isinstance(item, dict) and item.get("unknown") for item in array(data["items"], "items")):
        next_work = "Resolve unexamined units or document why they are outside scope"
    return {"rows": rows, "next": next_work, "batch": batch}


def evaluate(data):
    require(isinstance(data, dict) and type(data.get("schema")) is int and data["schema"] in (1, 2),
            "Expected schema 1 or 2")
    fields(data, "scope limits", "schema sources aligned items" + (" coverage" if data["schema"] == 2 else ""))
    status = progress(data)
    sources = {}
    for source in array(data["sources"], "sources"):
        fields(source, "ref status detail")
        require(source["status"] in STATUSES and source["ref"] not in sources, "Invalid or repeated source")
        sources[source["ref"]] = source["status"]
    strings(data["aligned"], "aligned")
    rows = [decide(item, sources) for item in array(data["items"], "items")]
    if status and status["next"]:
        for row in rows:
            if row["state"] == "Recommended":
                row.update(confidence="Low", basis=row["basis"] + ", partial audit")
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate ID")
    require(len({(r["scope"], r["problem"]) for r in rows}) == len(rows), "Duplicate problem")
    return sorted(rows, key=lambda r: (IMPACT.index(r["impact"]), -r["total"],
                                       r["scope"], r["problem"], int(r["id"][1:])))


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
    return dict(pairs)


def read():
    data = json.load(sys.stdin, object_pairs_hook=unique)
    return data, evaluate(data)


if __name__ == "__main__":
    try:
        print(json.dumps(read()[1], sort_keys=True, indent=2))
    except ValueError as exc:
        sys.exit(str(exc))

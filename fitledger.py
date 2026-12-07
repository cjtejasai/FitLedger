"""Offline inference procurement acceptance checks (Python 3.10+)."""
import argparse
import json
import math

GIB = 1024 ** 3

def finite(value, name, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(f"{name}: invalid number")
    return value

def integer(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name}: expected positive integer")
    return value

def assess(spec, offers):
    """Compare single memory-pool offers against one exact workload."""
    workload = spec["workload"]
    model = spec["model"]
    keys = ("artifact", "runtime", "context_tokens", "concurrency", "output_tokens", "kv_bytes")
    for key in ("context_tokens", "concurrency", "output_tokens", "kv_bytes"):
        integer(workload[key], key)
    for key in ("artifact", "runtime"):
        if not isinstance(workload[key], str) or not workload[key].strip():
            raise ValueError(f"{key}: expected nonempty identifier")
    for key in ("layers", "kv_heads", "head_dim"):
        integer(model[key], key)
    resident = finite(model["resident_gib"], "resident_gib", True)
    disk = finite(model["disk_gib"], "disk_gib", True)
    kv = 2 * model["layers"] * model["kv_heads"] * model["head_dim"] * workload["kv_bytes"] * workload["context_tokens"] * workload["concurrency"] / GIB
    needed = resident + kv + finite(spec["runtime_reserve_gib"], "runtime reserve")
    min_tps = finite(spec["min_per_user_tps"], "min_per_user_tps", True)
    max_ttft = finite(spec["max_p95_ttft_ms"], "max_p95_ttft_ms", True)
    min_runs = integer(spec["min_runs"], "min_runs")
    results = []
    names = set()
    for offer in offers:
        name = offer["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("offer names must be unique nonempty strings")
        names.add(name)
        memory = finite(offer["usable_pool_gib"], "usable memory", True)
        storage = finite(offer["free_disk_gib"], "free disk")
        price = finite(offer["price"], "price")
        failures, missing = [], []
        if memory < needed:
            failures.append("estimated memory requirement exceeds usable pool")
        if storage < disk:
            failures.append("artifact exceeds free storage")
        evidence = offer.get("benchmark")
        if evidence is None:
            missing.append("no benchmark")
        elif any(evidence.get("workload", {}).get(key) != workload[key] for key in keys):
            missing.append("benchmark workload does not match")
        else:
            if not isinstance(evidence.get("source"), str) or not evidence["source"].strip():
                missing.append("benchmark source absent")
            if integer(evidence["runs"], "runs") < min_runs:
                missing.append("too few measured runs")
            if finite(evidence["per_user_tps"], "per_user_tps") < min_tps:
                failures.append("throughput below target")
            if finite(evidence["p95_ttft_ms"], "p95_ttft_ms") > max_ttft:
                failures.append("latency above target")
            if finite(evidence["peak_pool_gib"], "peak_pool_gib", True) > memory:
                failures.append("measured peak exceeds usable pool")
        status = "reject" if failures else "needs_evidence" if missing else "passes_supplied_evidence"
        results.append(dict(name=name, status=status, estimate_headroom_gib=round(memory-needed, 3), price=price, failures=failures, missing=missing))
    results.sort(key=lambda row: ({"passes_supplied_evidence":0,"needs_evidence":1,"reject":2}[row["status"]],row["price"],row["name"]))
    return dict(currency=spec["currency"], estimated_required_gib=round(needed, 3), estimated_kv_gib=round(kv,3), offers=results,
                warning="Planning estimate, supplied evidence not independently authenticated. Full-context standard attention, one usable memory pool only.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec")
    parser.add_argument("offers")
    args = parser.parse_args()
    try:
        with open(args.spec, encoding="utf-8") as f:
            spec = json.load(f)
        with open(args.offers, encoding="utf-8") as f:
            offers = json.load(f)
        print(json.dumps(assess(spec, offers), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")

if __name__ == "__main__":
    main()

"""Refresh _source/bench-ci.json from a bench.yml e2e run.

Usage: python3 -I _source/import_bench.py <run-id> <path/to/target/bench/results/current.json>

The file comes from the run's `bench-e2e` artifact (`gh run download <run-id> -R grok-rs/snp -n bench-e2e`). Only the
fields the wiki uses are kept: the median wall time and the peak RSS of each tool per scenario, rounded the way the
pages print them. The paired `snp-base` measurements (the base commit's snp) are dropped.
"""

import datetime
import json
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent / "bench-ci.json"
ORDER = ["B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10", "B11", "B12u"]
TOOLS = ["pre-commit", "prek", "snp"]


def main() -> None:
    run_id, current = sys.argv[1], pathlib.Path(sys.argv[2])
    data = json.loads(current.read_text())
    day = datetime.datetime.fromtimestamp(data["unix_time"], datetime.timezone.utc).date().isoformat()
    scenarios = []
    for sid in ORDER:
        row = {"id": sid, "label": ""}
        for tool in TOOLS:
            m = data["scenarios"][sid][tool]
            rss = m.get("rss_mib")
            row[tool] = {"median_ms": round(m["median_ms"], 2), "rss_mib": None if rss is None else round(rss, 1)}
        scenarios.append(row)
    old = json.loads(OUT.read_text())
    out = {
        "source": f"GitHub Actions bench.yml e2e job, run {run_id} (push to main), ubuntu runner "
        f"({data['cpu_count']} CPUs, {data['git_version']}), {data['platform']} {data['variant']}",
        "run_url": f"https://github.com/grok-rs/snp/actions/runs/{run_id}",
        "commit": data["commit"],
        "date": day,
        "method": old["method"],
        "tools": old["tools"],
        "scenarios": scenarios,
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT} for {data['commit'][:10]} ({day})")


if __name__ == "__main__":
    main()

"""Local Python ETL: extract CSV files, validate, clean, integrate and write.

python -m python.transformations.etl data/raw data/processed

Input is the generator's CSV output, not a live SQL Server. Each run is a full
load that replaces the output; incremental loading is not implemented here yet.
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

from python.generators.run import write_csv
from python.validation.rules import KEY, ORDER, classify, read


def run(raw, out):
    started = time.perf_counter()
    raw, out = Path(raw), Path(out)
    source, issues, accepted = classify(raw)
    counts = {}
    for entity in ["PracticeArea", *ORDER]:
        rows = source[entity] + accepted.get(entity, [])
        write_csv(out / f"{entity}.csv", rows)
        counts[entity] = {"source": len(source[entity]),
                          "accepted_inbound": len(accepted.get(entity, [])),
                          "output": len(rows)}

    inbound = {entity: read(raw / "inbound" / f"{entity}.csv") for entity in ORDER}
    rejects = [{"entity": e, "row_number": n, "rule_id": rule,
                "business_key": inbound[e][n - 1][KEY[e]]}
               for e, n, rule in issues if rule not in ("DQ3", "DQ4")]
    rejects_file = out / "rejects.csv"
    if rejects:
        write_csv(rejects_file, rejects)
    else:
        rejects_file.unlink(missing_ok=True)

    summary = {
        "rows": counts,
        "total_output_rows": sum(c["output"] for c in counts.values()),
        "inbound_rows_read": sum(len(rows) for rows in inbound.values()),
        "rejected_rows": len(rejects),
        "issues_by_rule": dict(sorted(Counter(i[2] for i in issues).items())),
        "seconds": round(time.perf_counter() - started, 2),
    }
    (out / "run_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(json.dumps(run(sys.argv[1], sys.argv[2]), indent=2))

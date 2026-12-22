"""Generate the synthetic datasets.

python -m python.generators.run                               # full volume -> data/raw
python -m python.generators.run --scale 0.002 --out data/sample
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from python.generators import clean, config as cfg, inbound


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(out, seed=42, scale=1.0):
    volumes = {e: max(cfg.MINIMUMS[e], round(n * scale)) for e, n in cfg.VOLUMES.items()}
    data = clean.generate(seed, volumes)
    files, manifest = inbound.generate(seed, data)
    out = Path(out)
    for entity, rows in data.items():
        write_csv(out / "source" / f"{entity}.csv", rows)
    for entity, rows in files.items():
        write_csv(out / "inbound" / f"{entity}.csv", rows)
    write_csv(out / "manifest.csv", manifest)
    summary = {
        "seed": seed, "scale": scale,
        "source_rows": {e: len(r) for e, r in data.items()},
        "inbound_rows": {e: len(r) for e, r in files.items()},
        "corrupted_rows_by_rule": dict(sorted(Counter(m["rule_id"] for m in manifest).items())),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/raw")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=float, default=1.0)
    args = parser.parse_args()
    print(json.dumps(build(args.out, args.seed, args.scale), indent=2))

"""Create tidy quarterly tables from the public PhonePe Pulse JSON release.

Usage: python scripts/prepare_data.py --source ../source-pulse/data
The input may be a clone of https://github.com/PhonePe/pulse or its data directory.
"""
import argparse
import csv
import json
from pathlib import Path

KINDS = ("transaction", "user", "merchant")
ROOTS = {kind: Path("map") / kind / "hover" / "country" / "india" for kind in KINDS}
STATE_FIELDS = ("year", "quarter", "state", "transactions", "amount_inr", "registered_users", "registered_merchants", "p2p", "retail", "utility")
DISTRICT_FIELDS = ("year", "quarter", "state", "district", "transactions", "amount_inr", "registered_users", "registered_merchants")


def read_data(path):
    if not path.exists():
        return {}
    envelope = json.loads(path.read_text(encoding="utf-8"))
    if envelope.get("success") is False:
        raise ValueError(f"Source reported failure: {path}")
    return envelope.get("data") or {}


def periods(root):
    return sorted((int(p.parent.name), int(p.stem)) for p in root.glob("20*/*.json") if p.stem in ("1", "2", "3", "4"))


def add_metric(rows, key, year, quarter, name, kind, metric):
    row = rows.setdefault((year, quarter, *key), {"year": year, "quarter": quarter, **dict(zip(("state", "district")[:len(key)], key))})
    if kind == "transaction":
        row["transactions"] = metric.get("count")
        row["amount_inr"] = metric.get("amount")
    elif kind == "user":
        row["registered_users"] = metric.get("registeredCount")
    else:
        row["registered_merchants"] = metric.get("registeredCount")


def build(source):
    base = source / "data" if (source / "data").is_dir() else source
    states, districts = {}, {}
    for kind in KINDS:
        root = base / ROOTS[kind]
        for year, quarter in periods(root):
            country = read_data(root / str(year) / f"{quarter}.json")
            if kind == "transaction":
                entries = ((item["name"], (item.get("metric") or [{}])[0]) for item in country.get("hoverDataList", []))
            else:
                entries = country.get("hoverData", {}).items()
            for state, metric in entries:
                add_metric(states, (state,), year, quarter, state, kind, metric)
            state_root = root / "state"
            for state_dir in sorted(state_root.iterdir()) if state_root.exists() else []:
                document = read_data(state_dir / str(year) / f"{quarter}.json")
                if kind == "transaction":
                    entries = ((item["name"], (item.get("metric") or [{}])[0]) for item in document.get("hoverDataList", []))
                else:
                    entries = document.get("hoverData", {}).items()
                # The slug is the stable join key; normalize it to Pulse country names.
                state = state_dir.name.replace("-", " ").replace(" & ", " & ")
                names = {key[2] for key in states if key[:2] == (year, quarter)}
                if state not in names:
                    state = next((n for n in names if n.replace(" & ", " ").replace(" ", "-") == state_dir.name), state)
                for district, metric in entries:
                    add_metric(districts, (state, district), year, quarter, district, kind, metric)
    # Payment categories are counts only. Never mix category rows into totals.
    aggregated = base / "aggregated" / "transaction" / "country" / "india" / "state"
    for state_dir in sorted(aggregated.iterdir()) if aggregated.exists() else []:
        state = state_dir.name.replace("-", " ")
        for path in state_dir.glob("20*/*.json"):
            year, quarter = int(path.parent.name), int(path.stem)
            row = states.get((year, quarter, state))
            if row is None:
                continue
            for category in read_data(path).get("transactionData") or []:
                label = category["name"].casefold()
                column = {"p2p": "p2p", "retail": "retail", "business": "retail", "utility": "utility", "utilities": "utility"}.get(label)
                if column:
                    row[column] = sum(v.get("count", 0) for v in category.get("paymentInstruments", []) if v.get("type") == "TOTAL")
    if not states:
        raise ValueError(f"No state map data found beneath {base}; check the repository checkout")
    return states, districts


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows[k] for k in sorted(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    args = parser.parse_args()
    states, districts = build(args.source)
    write_csv(args.output / "states.csv", STATE_FIELDS, states)
    write_csv(args.output / "districts.csv", DISTRICT_FIELDS, districts)
    print(f"Wrote {len(states)} state-quarter rows and {len(districts)} district-quarter rows to {args.output}")


if __name__ == "__main__":
    main()

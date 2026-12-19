#!/usr/bin/env python3
"""Incremental integrity and label audit for PhysioNet 2019 patient PSV files."""
import argparse, csv, json, math
from collections import Counter
from pathlib import Path

def audit(root: Path):
    cohorts = {}
    expected = None
    for cohort in ("training_setA", "training_setB"):
        folder = root / cohort
        files = sorted(folder.rglob("*.psv")) if folder.is_dir() else []
        lens, positives = [], 0
        label_hist, invalid, empty, schema_mismatch = Counter(), [], [], []
        missing = Counter(); observed = Counter(); numeric_errors = Counter()
        total_rows = pos_rows = pos_patients = 0
        for path in files:
            try:
                with path.open(newline="") as f:
                    reader = csv.reader(f, delimiter="|")
                    header = next(reader, None)
                    if not header:
                        empty.append(str(path)); continue
                    if expected is None: expected = header
                    if header != expected: schema_mismatch.append(str(path))
                    n = p = 0; last_iculos = None; bad_iculos = False
                    for row in reader:
                        if not row or (len(row)==1 and not row[0]): continue
                        if len(row) != len(header):
                            numeric_errors["row_width"] += 1; continue
                        n += 1
                        vals = dict(zip(header,row))
                        for k,v in vals.items():
                            if v == "" or v.lower() in ("nan","na","null"):
                                missing[k] += 1
                            else:
                                observed[k] += 1
                                try: float(v)
                                except ValueError: numeric_errors[k] += 1
                        try:
                            t = float(vals["ICULOS"])
                            if last_iculos is not None and t <= last_iculos: bad_iculos=True
                            last_iculos=t
                        except (KeyError,ValueError): bad_iculos=True
                        try: y=int(float(vals["SepsisLabel"]))
                        except (KeyError,ValueError): y=-1
                        label_hist[str(y)] += 1
                        if y == 1: p += 1
                    if n == 0: empty.append(str(path))
                    else:
                        lens.append(n); total_rows += n; pos_rows += p
                        if p: pos_patients += 1
                        if bad_iculos: invalid.append({"patient_id":path.stem,"issue":"ICULOS missing, invalid, or non-increasing"})
            except Exception as e:
                invalid.append({"patient_id":path.stem,"issue":f"read error: {e}"})
        cohorts[cohort] = {"files":len(files),"readable_patients":len(lens),"empty_or_no_rows":len(empty),"rows":total_rows,
          "positive_patients":pos_patients,"positive_rows":pos_rows,"label_rows":dict(label_hist),
          "length_hours":{"min":min(lens) if lens else None,"median":sorted(lens)[len(lens)//2] if lens else None,"mean":sum(lens)/len(lens) if lens else None,"max":max(lens) if lens else None},
          "missing":{k:{"count":v,"percent":100*v/(v+observed[k])} for k,v in sorted(missing.items())},
          "schema_mismatch_files":schema_mismatch,"invalid_records":invalid,"numeric_errors":dict(numeric_errors),"empty_files":empty}
    return {"dataset_root":str(root),"schema":expected,"cohorts":cohorts}

if __name__ == "__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("dataset_root",type=Path); ap.add_argument("--json",type=Path)
    a=ap.parse_args(); result=audit(a.dataset_root)
    out=json.dumps(result,indent=2,allow_nan=False)
    print(out)
    if a.json: a.json.write_text(out+"\n")

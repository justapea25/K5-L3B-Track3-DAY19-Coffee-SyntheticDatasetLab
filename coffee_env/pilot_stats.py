"""Tóm tắt các lượt chạy thử theo phiên bản prompt (data/pilot_prompt_v*_runs.jsonl), chấm lại bằng verifier hiện tại."""
import json
from collections import Counter
from pathlib import Path

from verifier import verify

for p in sorted((Path(__file__).parent / "data").glob("pilot_prompt_v*_runs.jsonl")):
    rows = [json.loads(l) for l in p.open()]
    res = [verify(r["completion"], r["expected"]) for r in rows]
    reasons = Counter("PASS" if ok else why.split(":")[0] for ok, why in res)
    print(f"{p.name:32} n={len(rows):3}  " + "  ".join(f"{k}={v}" for k, v in reasons.most_common()))

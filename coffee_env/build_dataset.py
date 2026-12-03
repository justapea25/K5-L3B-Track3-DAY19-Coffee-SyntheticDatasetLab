"""Phần 2b: chấm lại toàn bộ runs.jsonl bằng verifier hiện tại (không tin verdict cũ), lọc, xuất dataset + số liệu.

Đầu ra trong data/:
  kept.jsonl          lượt PASS  -> dataset SFT (system, prompt, completion)
  rejected.jsonl      TẤT CẢ lượt FAIL kèm lý do
  pairs.jsonl         cặp (chosen PASS, rejected FAIL) cùng prompt -> dùng cho DPO
  stats.json          số liệu; ai cũng tính lại được bằng: python build_dataset.py
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from verifier import verify, verify_v1

D = Path(__file__).parent / "data"


def main():
    runs = [json.loads(l) for l in (D / "runs.jsonl").open()]
    kept, rejected = [], []
    by_task = defaultdict(list)
    for r in runs:
        ok, reason = verify(r["completion"], r["expected"])
        r["verdict"], r["reason"] = ("PASS" if ok else "FAIL"), reason
        (kept if ok else rejected).append(r)
        by_task[r["task_id"]].append(r)

    # Bỏ trùng: cùng prompt + cùng completion chỉ giữ một.
    seen, kept_unique = set(), []
    for r in kept:
        key = (r["prompt"], r["completion"].strip())
        if key not in seen:
            seen.add(key)
            kept_unique.append(r)

    pairs = []
    for tid, rs in by_task.items():
        p = [r for r in rs if r["verdict"] == "PASS"]
        f = [r for r in rs if r["verdict"] == "FAIL"]
        for a, b in zip(p, f):
            pairs.append({"task_id": tid, "system": a["system"], "prompt": a["prompt"],
                          "chosen": a["completion"], "rejected": b["completion"], "rejected_reason": b["reason"]})

    def dump(name, rows, keys=None):
        with (D / name).open("w") as fo:
            for r in rows:
                fo.write(json.dumps({k: r[k] for k in keys} if keys else r, ensure_ascii=False) + "\n")

    dump("kept.jsonl", kept_unique, ["task_id", "level", "system", "prompt", "completion", "expected"])
    dump("rejected.jsonl", rejected, ["task_id", "level", "prompt", "completion", "expected", "reason"])
    dump("pairs.jsonl", pairs)

    levels = sorted({r["level"] for r in runs})
    per_level = {}
    for lv in levels:
        rs = [r for r in runs if r["level"] == lv]
        tasks = {t: v for t, v in by_task.items() if v[0]["level"] == lv}
        rates = [sum(x["verdict"] == "PASS" for x in v) / len(v) for v in tasks.values()]
        per_level[f"L{lv}"] = {
            "runs": len(rs),
            "pass": sum(r["verdict"] == "PASS" for r in rs),
            "pass_rate": round(sum(r["verdict"] == "PASS" for r in rs) / len(rs), 3),
            "tasks": len(tasks),
            "tasks_all_pass": sum(x == 1 for x in rates),
            "tasks_all_fail": sum(x == 0 for x in rates),
            "tasks_mixed": sum(0 < x < 1 for x in rates),
        }

    stats = {
        "model": sorted({r["model"] for r in runs}),
        "generated": len(runs),
        "pass": len(kept),
        "fail": len(rejected),
        "pass_if_verifier_v1": sum(verify_v1(r["completion"], r["expected"])[0] for r in runs),
        "kept_after_dedup": len(kept_unique),
        "duplicates_dropped": len(kept) - len(kept_unique),
        "api_errors": sum(bool(r.get("error")) for r in runs),
        "dpo_pairs": len(pairs),
        "fail_reasons": dict(Counter(r["reason"].split(":")[0] for r in rejected).most_common()),
        "per_level": per_level,
    }
    (D / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2))
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

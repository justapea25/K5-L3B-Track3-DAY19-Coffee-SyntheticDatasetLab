"""Phần 2a: cho model chạy trong env nhiều lần, ghi MỌI lượt (cả PASS lẫn FAIL) vào data/runs.jsonl.

Gọi API kiểu OpenAI-compatible, mặc định là Ollama local (miễn phí). Đổi model/nhà cung cấp bằng env var:
  LLM_BASE_URL (mặc định http://localhost:11434/v1), LLM_MODEL (mặc định qwen2.5:1.5b), LLM_API_KEY.

Chạy:  python generate.py --tasks 20 --k 4
Có thể chạy lại: lượt nào đã có trong runs.jsonl thì bỏ qua.
"""
import argparse
import json
import os
import time
import urllib.request
from pathlib import Path

from env import PROMPT_VERSION, CoffeeBillEnv

BASE_URL = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
MODEL = os.environ.get("LLM_MODEL", "qwen2.5:1.5b")
API_KEY = os.environ.get("LLM_API_KEY", "ollama")
OUT = Path(__file__).parent / "data" / "runs.jsonl"


def chat(messages: list, seed: int, temperature: float) -> str:
    body = {
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
        "seed": seed,
        "max_tokens": 700,
    }
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=20, help="số task mỗi mức độ khó")
    ap.add_argument("--k", type=int, default=4, help="số lượt sinh mỗi task")
    ap.add_argument("--levels", default="1,2,3")
    ap.add_argument("--temperature", type=float, default=0.8)
    args = ap.parse_args()

    OUT.parent.mkdir(exist_ok=True)
    done = set()
    if OUT.exists():
        done = {(r["task_id"], r["sample"]) for r in map(json.loads, OUT.open())}

    env = CoffeeBillEnv()
    with OUT.open("a") as f:
        for level in map(int, args.levels.split(",")):
            for seed in range(args.tasks):
                obs = env.reset(seed, level)
                for s in range(args.k):
                    if (obs["task_id"], s) in done:
                        continue
                    t0 = time.time()
                    try:
                        completion, error = chat(obs["messages"], seed=1000 * seed + s, temperature=args.temperature), None
                    except Exception as e:  # lỗi gọi model vẫn ghi lại, không giấu
                        completion, error = "", repr(e)
                    _, reward, _, info = env.step(completion)
                    rec = {
                        "task_id": obs["task_id"], "level": level, "seed": seed, "sample": s,
                        "model": MODEL, "prompt_version": PROMPT_VERSION, "temperature": args.temperature,
                        "system": obs["system"], "prompt": obs["prompt"], "completion": completion,
                        "expected": info["expected"], "verdict": info["verdict"], "reason": info["reason"],
                        "error": error, "seconds": round(time.time() - t0, 2),
                    }
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    f.flush()
                    print(f"{obs['task_id']} #{s} {info['verdict']:4} {info['reason'][:60]} ({rec['seconds']}s)")


if __name__ == "__main__":
    main()

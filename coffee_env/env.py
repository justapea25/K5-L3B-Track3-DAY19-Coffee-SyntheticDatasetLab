"""CoffeeBillEnv: model đóng vai thu ngân, đọc menu + order, trả tổng tiền.

Mỗi episode một bước: reset(seed) -> prompt; step(completion) -> reward 1/0 + lý do.
Đáp án đúng do code tính (compute_total), model không bao giờ thấy.
"""
import random
from dataclasses import dataclass, field

from verifier import verify

SIZES = ("S", "M", "L")
MENU = {  # giá theo size S / M / L (VND)
    "Cà phê đen": (25000, 29000, 35000),
    "Cà phê sữa": (29000, 35000, 39000),
    "Bạc xỉu": (32000, 38000, 44000),
    "Trà đào cam sả": (35000, 42000, 49000),
    "Matcha latte": (45000, 52000, 59000),
    "Cold brew": (39000, 45000, 52000),
}
TOPPINGS = {"thêm shot espresso": 10000, "trân châu": 8000, "kem cheese": 12000}

# Khuyến mãi, áp dụng đúng theo thứ tự liệt kê trong đề.
RULES = {
    "voucher3": "Đơn từ 3 ly trở lên được giảm 15.000đ.",
    "pct10": "Sau đó, nếu tổng từ 150.000đ trở lên thì giảm tiếp 10% (làm tròn xuống đến đơn vị đồng).",
    "ship": "Cuối cùng cộng phí giao hàng 15.000đ, miễn phí giao hàng nếu tổng (sau giảm giá) từ 200.000đ trở lên.",
}

SYSTEM = (
    "Bạn là thu ngân quán cà phê. Hãy tính tổng số tiền khách phải trả. "
    "Suy nghĩ từng bước ngắn gọn, sau đó ghi DUY NHẤT một đáp số ở cuối theo dạng "
    "<answer>SỐ TIỀN</answer>, chỉ gồm chữ số."
)
# Prompt v2: model 1.5B hay bỏ qua system prompt và ghi "Answer: 81000" (xem data/pilot_prompt_v1_runs.jsonl),
# nên nhắc lại định dạng ở cuối user prompt.
# Prompt v3: v2 có ví dụ "<answer>81000</answer>" -> (1) trùng đáp án của L1-0000 = lộ đáp án,
# (2) model chép lại cả câu nhắc nên ra 2-3 thẻ. v3 bỏ chữ số và không viết thẻ đầy đủ trong câu nhắc.
# Prompt v4: v3 (mô tả định dạng bằng lời) còn tệ hơn. v4 = v3 + 1 ví dụ few-shot (cặp user/assistant)
# dùng menu BỊA KHÁC hẳn (tên món, giá không có trong MENU) nên không lộ đáp án của task thật.
PROMPT_VERSION = "v4"
FORMAT_HINT = (
    "Trình bày phép tính ngắn gọn. Kết thúc bằng đúng MỘT dòng gồm thẻ answer mở, "
    "tổng tiền viết liền bằng chữ số (không dấu chấm, không chữ đ), rồi thẻ answer đóng. Không lặp lại câu hướng dẫn này."
)
FEWSHOT_USER = (
    "MENU\n- Sinh tố bơ: S 41.000đ, M 47.000đ, L 53.000đ\n- Nước cam: S 23.000đ, M 27.000đ, L 31.000đ\n\n"
    "TOPPING\n- thạch dừa: +6.000đ mỗi ly\n\nKHUYẾN MÃI HÔM NAY\n- Không có khuyến mãi.\n\n"
    "ORDER CỦA KHÁCH\n- 2 ly Sinh tố bơ size S, thạch dừa\n- 1 ly Nước cam size L\n\nKhách phải trả bao nhiêu tiền?\n"
)
FEWSHOT_ASSISTANT = (
    "- 2 ly Sinh tố bơ size S, thạch dừa: 2 × (41.000 + 6.000) = 94.000\n"
    "- 1 ly Nước cam size L: 31.000\n"
    "Tổng: 94.000 + 31.000 = 125.000\n"
    "<answer>125000</answer>"
)


@dataclass
class Task:
    task_id: str
    level: int
    lines: list  # [(món, size, số lượng, [topping])]
    rules: list = field(default_factory=list)


def fmt(v: int) -> str:
    return f"{v:,}".replace(",", ".") + "đ"


def make_task(seed: int, level: int) -> Task:
    rng = random.Random(seed * 10 + level)
    n_lines = {1: 2, 2: 3, 3: rng.choice([3, 4])}[level]
    items = rng.sample(list(MENU), n_lines)
    lines = []
    for name in items:
        size = rng.choice(SIZES) if level >= 2 else "M"
        qty = rng.choice([1, 1, 2]) if level == 1 else rng.choice([1, 2, 3])
        tops = rng.sample(list(TOPPINGS), rng.choice([0, 0, 1])) if level >= 2 else []
        lines.append((name, size, qty, tops))
    rules = []
    if level == 3:
        rules = [r for r in RULES if rng.random() < 0.7] or ["pct10"]
    return Task(f"L{level}-{seed:04d}", level, lines, rules)


def compute_total(task: Task) -> int:
    total = 0
    for name, size, qty, tops in task.lines:
        unit = MENU[name][SIZES.index(size)] + sum(TOPPINGS[t] for t in tops)
        total += unit * qty
    cups = sum(q for _, _, q, _ in task.lines)
    if "voucher3" in task.rules and cups >= 3:
        total -= 15000
    if "pct10" in task.rules and total >= 150000:
        total -= total // 10
    if "ship" in task.rules and total < 200000:
        total += 15000
    return total


def render_prompt(task: Task) -> str:
    menu = "\n".join(f"- {n}: S {fmt(p[0])}, M {fmt(p[1])}, L {fmt(p[2])}" for n, p in MENU.items())
    tops = "\n".join(f"- {t}: +{fmt(p)} mỗi ly" for t, p in TOPPINGS.items())
    order = "\n".join(
        f"- {q} ly {n} size {s}" + (f", {', '.join(t)}" if t else "") for n, s, q, t in task.lines
    )
    promo = "\n".join(f"- {RULES[r]}" for r in task.rules) or "- Không có khuyến mãi."
    return f"MENU\n{menu}\n\nTOPPING\n{tops}\n\nKHUYẾN MÃI HÔM NAY\n{promo}\n\nORDER CỦA KHÁCH\n{order}\n\nKhách phải trả bao nhiêu tiền?\n{FORMAT_HINT}"


class CoffeeBillEnv:
    def reset(self, seed: int, level: int) -> dict:
        self.task = make_task(seed, level)
        self._answer = compute_total(self.task)
        prompt = render_prompt(self.task)
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": FEWSHOT_USER + FORMAT_HINT},
            {"role": "assistant", "content": FEWSHOT_ASSISTANT},
            {"role": "user", "content": prompt},
        ]
        return {"task_id": self.task.task_id, "system": SYSTEM, "prompt": prompt, "messages": messages}

    def step(self, completion: str):
        ok, reason = verify(completion, self._answer)
        reward = 1.0 if ok else 0.0
        return None, reward, True, {"verdict": "PASS" if ok else "FAIL", "reason": reason, "expected": self._answer}


if __name__ == "__main__":
    env = CoffeeBillEnv()
    obs = env.reset(seed=7, level=3)
    print(obs["prompt"])
    print("\nĐáp án (ẩn với model):", env._answer)

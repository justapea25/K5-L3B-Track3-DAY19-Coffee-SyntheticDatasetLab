"""Verifier: PASS/FAIL kèm lý do. Không dùng LLM, chỉ dùng code.

verify_v0: bản ngây thơ đầu tiên (giữ lại để chứng minh nó bị lừa, xem exploits.py).
verify_v1: kiểm định dạng + đáp số cuối.
verify   : v2 = v1 + kiểm mọi phép tính viết ra trong lời giải (vá lỗi "đoán may" tìm thấy khi đọc tay dữ liệu).
"""
import ast
import re

ANSWER_RE = re.compile(r"<answer>(.*?)</answer>", re.S | re.I)
# Số nguyên, cho phép tách nghìn bằng "." hoặc "," (45.000 / 45,000), có thể kèm đ/vnd.
NUMBER_RE = re.compile(r"^(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?:đ|vnd|vnđ|đồng)?$", re.I)
MAX_CHARS = 4000


def verify_v0(completion: str, expected: int):
    """Bản đầu: PASS nếu đáp số xuất hiện ở đâu đó trong câu trả lời. Dễ bị lừa."""
    digits = re.sub(r"(?<=\d)[.,](?=\d{3})", "", completion)
    ok = str(expected) in digits
    return ok, "found expected number" if ok else "expected number not found"


ARITH_OK = re.compile(r"^[\d\s+\-*/().]+$")


def _eval(expr: str):
    """Tính biểu thức số học thuần (+ - * / ngoặc) một cách an toàn; None nếu không phải biểu thức số."""
    s = expr.replace("đ", "").replace("×", "*").replace("x", "*").strip()
    s = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", s)  # 29.000 -> 29000
    if not s or not ARITH_OK.match(s) or not re.search(r"\d", s):
        return None
    try:
        node = ast.parse(s, mode="eval")
    except SyntaxError:
        return None
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub)
    if not all(isinstance(n, allowed) for n in ast.walk(node)):
        return None
    try:
        return eval(compile(node, "<expr>", "eval"))
    except ZeroDivisionError:
        return None


def arithmetic_errors(completion: str):
    """Mọi chuỗi 'A = B = C' trong lời giải: các vế tính được phải bằng nhau (sai số < 1đ)."""
    errors = []
    for line in ANSWER_RE.sub("", completion).splitlines():
        if "=" not in line:
            continue
        rhs = line.rsplit(":", 1)[-1]  # bỏ phần chữ trước dấu ':' cuối
        vals = [(p.strip(), _eval(p)) for p in rhs.split("=")]
        vals = [(p, v) for p, v in vals if v is not None]
        for (pa, a), (pb, b) in zip(vals, vals[1:]):
            if abs(a - b) >= 1:
                errors.append(f"{pa} = {pb}")
    return errors


def verify_v1(completion: str, expected: int):
    """Bản v1: chỉ kiểm định dạng + đáp số cuối. Bị lọt 'đúng số nhưng lời giải sai' (xem README)."""
    return _verify_answer(completion, expected)


def verify(completion: str, expected: int):
    """Bản v2 (hiện tại): v1 + mọi phép tính viết ra trong lời giải phải đúng."""
    ok, reason = _verify_answer(completion, expected)
    if not ok:
        return ok, reason
    errs = arithmetic_errors(completion)
    if errs:
        return False, f"inconsistent_work: đáp số đúng nhưng phép tính sai '{errs[0][:50]}'"
    return True, reason


def _verify_answer(completion: str, expected: int):
    if len(completion) > MAX_CHARS:
        return False, f"too_long: {len(completion)} ký tự > {MAX_CHARS}"
    tags = ANSWER_RE.findall(completion)
    if not tags:
        return False, "no_answer_tag: không có <answer>...</answer>"
    if len(tags) > 1:
        return False, f"multiple_answer_tags: có {len(tags)} thẻ <answer>"
    if completion.lower().count("<answer>") != 1:
        return False, "malformed_tag: thẻ <answer> không đóng/mở đúng"
    raw = tags[0].strip()
    m = NUMBER_RE.match(raw)
    if not m:
        return False, f"not_a_single_integer: '{raw[:40]}'"
    got = int(re.sub(r"[.,]", "", m.group(1)))
    if got != expected:
        return False, f"wrong_total: được {got}, đúng là {expected}"
    return True, "correct_total"

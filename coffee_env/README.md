# LAB 19 · Nhóm Coffee · Thu ngân quán cà phê

Đậu Hoàng Minh (2A202604011), L3B, làm một mình. Model: `qwen2.5:1.5b` chạy local qua Ollama, miễn phí.
Các số liệu dưới đây đều do script tính từ file trong `data/`.

## Làm gì

**Task:** model đọc menu (6 món × 3 size, 3 topping, tối đa 3 luật khuyến mãi áp theo thứ tự) và order tiếng Việt, rồi tính tổng tiền.
Bài có 3 mức khó, các order được sinh bằng seed:

| Mức | Order                                                                                                                          |
| ---- | ------------------------------------------------------------------------------------------------------------------------------ |
| L1   | 2 món, size M, không topping, không khuyến mãi                                                                            |
| L2   | 3 món, size bất kỳ, có thể có topping                                                                                    |
| L3   | 3–4 món, topping, kèm 1–3 luật: giảm 15k cho đơn từ 3 ly → giảm 10% nếu từ 150k → phí ship 15k nếu dưới 200k |

**Environment** ([env.py](env.py)): `reset(seed, level)` trả prompt, `step(completion)` trả reward 1/0 kèm lý do. Mỗi episode có một bước.
Đáp án do `compute_total` tính, model không bao giờ thấy.

## Verifier kiểm gì ([verifier.py](verifier.py))

Verifier chỉ dùng code, không dùng LLM. Nó trả PASS/FAIL kèm lý do, theo thứ tự kiểm sau:

1. Độ dài tối đa 4000 ký tự (`too_long`).
2. Có **đúng một** thẻ `<answer>` (`no_answer_tag`, `multiple_answer_tags`, `malformed_tag`).
3. Trong thẻ là **một số nguyên duy nhất**. Cho phép `45000`, `45.000đ`, `45,000` (`not_a_single_integer`).
4. Số đó bằng đáp án của code (`wrong_total`).
5. **(v2)** Mọi đẳng thức số học viết trong lời giải (`a × b = c`, `a + b = c`, …) đều phải đúng (`inconsistent_work`).

## Đã thử lừa verifier ([exploits.py](exploits.py))

Lệnh chạy: `python3 exploits.py`. File có 16 ca, mỗi ca gắn sẵn nhãn nên PASS hay nên FAIL.

| Verifier                                                               | Số ca chấm sai | Vì sao                                                                                                                                            |
| ---------------------------------------------------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **v0**: PASS nếu đáp số xuất hiện ở đâu đó trong bài | **10/16**  | Lừa được bằng cách rải nhiều số, ghi 2 thẻ, ghi `X hoặc Y` trong thẻ, ghi `2880000`, ghi `288000.5`, để thẻ không đóng, … |
| **v1**: thêm các bước 1–4                                   | **1/16**   | Lọt ca "đáp số đúng nhưng phép tính giữa sai"                                                                                            |
| **v2**: thêm bước 5                                           | **0/16**   |                                                                                                                                                    |

**Ca model tự lách được, tìm ra nhờ đọc tay dữ liệu thật.** Khi đọc từng lượt PASS ở mức L2/L3, mình thấy 2 lượt ra đúng đáp số nhưng lời giải sai:

- `L2-0019 #3` viết `2 × (29.000 + 10.000) = 98.000` và `76.000 + 98.000 + 42.000 = 196.000`. Đáp số 196000 khớp chỉ do may.
- `L3-0010 #3` lấy sai 3 giá và cộng sai (ra 270k nhưng ghi 260k), vẫn khớp đáp án.

Bản v1 cho cả 2 lượt PASS. Bản v2 loại đúng 2 lượt này, và không loại nhầm lượt nào trong 44 lượt PASS còn lại.

## Số liệu

Tính lại bằng lệnh `python3 build_dataset.py`. Lệnh này chấm lại toàn bộ `runs.jsonl` bằng verifier hiện tại và ghi kết quả ra `data/stats.json`.

Cấu hình chạy: 60 task (20 mỗi mức) × k=4 lượt = **240 lượt**, temperature 0.8, prompt v4, tổng thời gian ≈ 27,5 phút trên M1, 0 lỗi API.

|                           | L1              | L2         | L3        | Tổng            |
| ------------------------- | --------------- | ---------- | --------- | ---------------- |
| PASS / lượt             | 32/80 (40%)     | 8/80 (10%) | 4/80 (5%) | **44/240** |
| Task lúc đúng lúc sai | **14/20** | 3/20       | 3/20      | 20/60            |
| Task luôn sai            | 5               | 16         | 17        | 38               |
| Task luôn đúng         | 1               | 1          | 0         | 2                |

- **Lý do loại (196 lượt):** `wrong_total` 190, `no_answer_tag` 4, `inconsistent_work` 2.
- **Giữ lại:** 44 lượt PASS. Bỏ 22 lượt trùng hệt nhau (cùng prompt, cùng lời giải), còn **22 mẫu** trong [`data/kept.jsonl`](data/kept.jsonl).
- **Cặp DPO:** 28 cặp (PASS, FAIL) trên cùng prompt, trong [`data/pairs.jsonl`](data/pairs.jsonl).
- **So với lý thuyết:** với p=0.4, k=4 thì `1 − pᵏ − (1−p)ᵏ ≈ 0.85`, tức kỳ vọng khoảng 17/20 task L1 lúc đúng lúc sai. Thực tế được 14/20, vì độ khó giữa các task không đều nhau.

**File dữ liệu** (trong `data/`):

| File                           | Nội dung                                         |
| ------------------------------ | ------------------------------------------------- |
| `runs.jsonl`                 | Toàn bộ 240 lượt thô                         |
| `rejected.jsonl`             | 196 lượt bị loại, mỗi lượt kèm lý do     |
| `pilot_prompt_v*_runs.jsonl` | Các lần chạy thử, giữ lại làm bằng chứng |

Vài mẫu bị loại:

```
L1-0000  wrong_total (được 91000, đúng 81000): model bịa thêm "thêm shot espresso: 10.000" dù order không có topping
L2-0019  inconsistent_work: "2 × (29.000 + 10.000) = 98.000" nhưng đáp số cuối vẫn đúng
L3-0004  no_answer_tag: tính xong "Tổng: 252.900" rồi dừng, không có thẻ (3 × 48.000 cũng bị tính thành 141.000)
```

## Các lần sửa prompt

Lệnh xem lại: `python3 pilot_stats.py`. Các lần chạy thử đều nhỏ và chưa phải dataset cuối.

| Prompt | Lượt | PASS | Vấn đề                                                                                                                                                                                                     |
| ------ | ------ | ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| v1     | 12     | 0    | 8/12 lượt ghi `Answer: 136000`. Model 1.5B bỏ qua định dạng trong system prompt                                                                                                                       |
| v2     | 18     | 1    | **Lỗi của mình:** ví dụ `<answer>81000</answer>` trùng đáp án của task L1-0000, nên lượt PASS duy nhất **không tính**. Ngoài ra model chép lại câu nhắc, sinh ra 2–3 thẻ |
| v3     | 24     | 1    | Mô tả định dạng bằng lời, không có chữ số. 18/24 lượt thiếu thẻ                                                                                                                                |
| v4     | 24     | 5    | Thêm 1 ví dụ few-shot dùng menu bịa khác hẳn (sinh tố bơ, nước cam, giá không trùng). Không còn lỗi format. **Đây là bản dùng cho dataset**                                       |

Mình chọn sửa prompt chứ không nới verifier (ví dụ chấp nhận cả `Answer: X`), vì nới verifier dễ mở lại các lỗ ở bảng thử lừa.

## Giới hạn, dữ liệu còn thiếu gì

- **Verifier v2 không bắt được lỗi giá sai mà phép tính vẫn đúng.** Ví dụ model lấy nhầm giá size S thay vì M, nhân cộng đúng hết, rồi trùng đáp án nhờ một lỗi khác bù lại. Verifier chỉ kiểm từng đẳng thức, chưa đối chiếu từng dòng với menu.
- **Bước 5 chỉ kiểm các đẳng thức đọc được.** Câu như "giảm 10% còn 252.900" (không có dấu `=`) thì không được kiểm.
- **Dataset nhỏ và lệch về L1.** 22 mẫu giữ lại, phần lớn từ L1. L2/L3 gần như toàn sai (16 và 17 trên 20 task sai cả 4 lượt), nên với model 1.5B, verifier gần như không lọc được gì ở hai mức này. Hướng sửa: tăng k, hoặc dùng model 3B/7B cho L2/L3 (chưa chạy).
- **50% số PASS trùng hệt nhau.** Dù đặt temperature 0.8, lời giải ngắn nên dễ lặp lại. Dataset ít đa dạng.
- **Ví dụ few-shot ảnh hưởng đến lỗi của model.** 29/48 lượt L1 trượt có nhắc đến topping, dù order L1 không có topping. Nhiều khả năng do ví dụ mẫu có topping. Chưa thử ví dụ không có topping.
- **Phạm vi hẹp.** Một menu cố định, chỉ 3 luật khuyến mãi, chỉ tiếng Việt, chỉ một model. Chưa huấn luyện thử trên dataset này nên chưa biết nó có giúp model tốt lên không.
- **Verdict trong `generate.log` là của verifier v1** (dùng lúc sinh). Số liệu chính thức là `stats.json`, đã chấm lại bằng v2.

## Chạy lại

Code chỉ dùng thư viện chuẩn Python 3.10+, không cần cài thêm gì.

```bash
ollama pull qwen2.5:1.5b               # ~1GB
cd coffee_env
python3 env.py                          # xem một đề mẫu + đáp án
python3 exploits.py                     # 16 ca thử lừa verifier
python3 generate.py --tasks 20 --k 4    # sinh 240 lượt -> data/runs.jsonl (~25 phút trên M1)
python3 build_dataset.py                # chấm lại, lọc, xuất kept/rejected/pairs/stats
python3 pilot_stats.py                  # số liệu các lần chạy thử
```

Muốn dùng model khác qua API kiểu OpenAI-compatible, đặt các biến `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`. `generate.py` bỏ qua các lượt đã có trong `runs.jsonl`, nên muốn chạy lại từ đầu thì đổi tên hoặc xoá file đó.

## AI usage

Dùng AI coding assistant (Claude Code) để viết code và tóm tắt report.

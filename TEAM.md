# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `Coffee`
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): thư mục [`coffee_env/`](coffee_env/) trong repo này, đọc [`coffee_env/README.md`](coffee_env/README.md) trước
- Task nhóm chọn: Thu ngân quán cà phê: đọc menu (giá theo size, topping, khuyến mãi) + order tiếng Việt, tính tổng tiền. Verifier tự tính đáp án và kiểm từng phép tính trong lời giải.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên      | MSSV        | Vai                                                         |
| --: | ----------------- | ----------- | ----------------------------------------------------------- |
|   1 | Đậu Hoàng Minh | 2A202604011 | Environment, Verifier, Dataset và README (làm một mình) |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## DauHoangMinh-2A202604011

### Phần việc phụ trách

Cả hai phần (làm một mình):

- **Phần 1:** environment và verifier, trong [`coffee_env/env.py`](coffee_env/env.py), [`coffee_env/verifier.py`](coffee_env/verifier.py), [`coffee_env/exploits.py`](coffee_env/exploits.py).
- **Phần 2:** sinh, chấm, lọc, trong [`coffee_env/generate.py`](coffee_env/generate.py), [`coffee_env/build_dataset.py`](coffee_env/build_dataset.py), [`coffee_env/pilot_stats.py`](coffee_env/pilot_stats.py), và README.

### Đóng góp cụ thể

- **Task:** thu ngân quán cà phê. Model tính tổng tiền từ menu (size, topping, khuyến mãi áp theo thứ tự) và order tiếng Việt. Có 3 mức khó, đáp án do code tính.
- **Verifier:** kiểm đúng một thẻ `<answer>`, trong thẻ là một số nguyên duy nhất, số đó bằng đáp án, và (v2) mọi đẳng thức số học trong lời giải đều đúng.
- **Thử lừa:** 16 ca. Bản v0 (chỉ tìm đáp số trong bài) chấm sai 10/16, v1 sai 1/16, v2 sai 0/16. Khi đọc tay dữ liệu thật, mình phát hiện model "đoán may" ở 2 lượt (đúng đáp số nhưng phép tính sai: L2-0019 #3, L3-0010 #3). Bản v1 lọt cả 2, nên mình vá bằng bước kiểm phép tính.
- **Dataset:** sinh 240 lượt (60 task × 4) bằng qwen2.5:1.5b. 44 lượt PASS, bỏ trùng còn 22 mẫu, thêm 28 cặp DPO. 196 lượt bị loại gồm `wrong_total` 190, `no_answer_tag` 4, `inconsistent_work` 2.
- **Sửa prompt:** qua 4 phiên bản. Ở v2 mình làm lộ đáp án (số ví dụ trùng đáp án của L1-0000) và đã ghi rõ trong README.
- **AI coding assistant:** có dùng Claude Code để viết code và tóm tắt report. Mọi số liệu do script tính, không nhập tay.

### Bằng chứng

- Code và dữ liệu nằm trong [`coffee_env/`](coffee_env/). Dữ liệu thô ở `coffee_env/data/runs.jsonl`, số liệu ở `coffee_env/data/stats.json`.
- Tính lại số sinh, giữ, loại: `cd coffee_env && python3 build_dataset.py` (chấm lại toàn bộ 240 lượt thô bằng verifier hiện tại).
- Kiểm tra verifier: `cd coffee_env && python3 exploits.py` (exit code 0 nghĩa là v2 chấm đúng cả 16 ca).
- **Phần chưa làm:** chưa chạy model 3B/7B cho L2/L3, chưa huấn luyện thử trên dataset. Đều đã ghi trong README.

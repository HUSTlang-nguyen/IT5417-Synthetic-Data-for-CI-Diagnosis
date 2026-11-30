# Mốc tạm dữ liệu real v2 ngày 30/11/2026

Kho V5 hiện có **305 mẫu silver** gồm 263 train, 17 validation và 25 test. Mục tiêu là 700/150/150. Việc tuyển chọn cuối, nhãn gold và quyền dùng để huấn luyện vẫn chờ các cổng tương ứng.

| Mẫu | Nguồn | Split | Kết quả và vị trí đề xuất | Hash manifest V5 |
| --- | --- | --- | --- | --- |
| Tablib 613 | SWE-bench-Live | Train | Kiểm chứng đạt sau hiệu chỉnh pytest-cov. `API/type`, `ODSFormat.read_cell`. [Phân tích](dataset-v2-tablib613-corrected-review.json) | `ac489f9c1f7def2a0b719f5f681cab2ce8dace4c91ec5b296733a34d450132a4` |
| POS 3994581468 | AIDev | Train | Base báo `IndentationError` tại dòng 1095, bản sửa qua cùng kiểm tra biên dịch Docker. `syntax`, `PosOrder._cr_build_virtual_move`. [Phân tích](dataset-v2-aidev-pos3994581468-review.json) | `0fccfcba5ce06e08610b76a6c345a1ba5f6da825ea4a88aa0eb7afa9d1b88eb6` |

Lô Tablib/Patroni có 3 hồ sơ thử, 1 tái hiện đạt và 1 mẫu xuất trong 951 giây thực thi. Patroni 2998 dừng trước khi thu thập test do lỗi import ydiff. Patroni 3079 chạm giới hạn 300 giây ở cả hai phía. Lô AIDev kế tiếp vẫn tiếp tục sau khi mẫu POS đã xuất.

Mốc Git này lưu kết quả và hash để đối chiếu. Tập dữ liệu V5, log thô và cây nguồn được giữ ở kho lưu trữ cục bộ.

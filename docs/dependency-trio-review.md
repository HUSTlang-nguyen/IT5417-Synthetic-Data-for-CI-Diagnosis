# Ba nguồn dependency — kiểm chứng và xuất V5

Lô đã kết thúc: **3 nguồn/profile thử, 3 đạt kiểm chứng import, 3 V5 đã xuất (2 validation/1 test)**. Kho hiện **378 V5 (293 train / 42 validation / 43 test)**. [Review và hash](evidence/dataset-v2-dec15-dependency-trio-review.json), [publication trong Docker](evidence/dataset-v2-dec15-isolated-audit-publication.json).

| Nguồn | Split | Bằng chứng | Kiến nghị và giới hạn |
|---|---|---|---|
| video-sweep 3904038329 | validation | Base thiếu `rich`; fixed import Console pass. CLI gốc có import tương ứng, pyproject thiếu dependency; common package versions không đổi. | Đề xuất silver `dependency/configuration`, `pyproject.toml::<module>`. Chưa chạy CLI hoặc thao tác file. |
| podonos 4125407103 | test | Base thiếu `filetype`; fixed import pass. Source gốc import package này; closure chỉ thêm filetype 1.2.0. | Cùng nhãn/vị trí đề xuất; chưa chạy audio, SDK hoặc gọi dịch vụ. |
| agp_tool 3971396388 | validation | Base lỗi ngay ở import xlrd; fixed import xlrd và odf pass. Metadata xác nhận thiếu cả hai engine trong PEP 621 trước sửa. | Cùng nhãn/vị trí đề xuất. requirements.txt đã khai báo engine; chưa đọc spreadsheet hoặc dữ liệu bệnh nhân. Không gọi base odf riêng. |

Đây là harness local có nguồn gốc khai báo riêng, không phải log CI lịch sử hoặc bằng chứng toàn bộ ứng dụng hoạt động. Dòng harness phát hiện lỗi khác với vị trí thiếu khai báo dependency.

V5 hiện chỉ thêm pyproject cho tín hiệu backend smoke đã khóa, chưa cho các import errors này. Không thay retrieval từ heldout để làm kết quả đẹp hơn. Giới hạn định vị phải giữ trong review; kế hoạch v2 không loại mẫu chỉ vì retrieval miss. Chưa có quyết định dùng để train: gold, human confirmation và training eligibility đều pending.

Closure và kiểm tra phần mềm: [receipt](evidence/dataset-v2-dec15-dependency-closure-check.json), 70/70 kiểm thử đạt. Hash manifest lấy trực tiếp từ ba raw runs; audit/export V5 đã hoàn tất trong Docker theo receipt publication.

Bộ duyệt tự động đã từ chối host audit. Phương án thay thế chạy toàn bộ audit Python trong Docker nonroot, network-none, read-only với output riêng, giới hạn RAM/CPU/PID và timeout; đã thành công. 375 mẫu cũ và raw evidence khớp hash trước/sau. Host chỉ dùng CLI guard có sẵn và cmdlet để kiểm hash/copy JSON. Review-ready JSON trước audit giữ nguyên hash như mốc lịch sử; xem receipt publication cho trạng thái hiện tại.

# Mốc tạm dữ liệu real v2 ngày 01/12/2026

Kho V5 có **319 mẫu silver** gồm 267 train, 22 validation và 30 test. Mục tiêu là 700/150/150. Tuyển chọn cuối, nhãn gold và quyền dùng để huấn luyện vẫn đang chờ.

Lô AIDev bổ sung ba mẫu train từ ba repo. Cả ba bản lỗi báo lỗi cú pháp và bản sửa qua cùng phép kiểm tra biên dịch Python 3.11 trong Docker.

| Mẫu | Vị trí đề xuất | Lỗi quan sát | SHA-256 manifest V5 |
| --- | --- | --- | --- |
| aidev-3913700952 | AutoFixer.commit_changes, dòng 394 | Dấu gạch chéo ngược trong biểu thức f-string | `fcb63727f8ae9c87af7a3e6e7a1acdf9dabadc24f08034cf9b275912fcb583e7` |
| aidev-3919870927 | app.py, dòng 16 | Chuỗi ba dấu nháy chưa đóng | `565fb896df0fdcf3477d5b4bda9f8554e2582bd13258d56021dcd40eab837166` |
| aidev-4061200189 | Datenbank._event_schluessel, dòng 325 | Dấu nháy trong biểu thức f-string trùng với dấu phân cách bên ngoài | `988a3878d126402d8c320d7d8926dd258dade3c0744ced524c45e6e0996973f9` |

Thử 3 hồ sơ, tái hiện đạt 3, xuất V5 3. Tái hiện mất 283 giây (38.16 lượt đạt/giờ). Thực thi và audit mất 320 giây (33.75 mẫu xuất/giờ). [Phân tích và hash bằng chứng](dataset-v2-dec01-aidev-three-review.json).

Checkpoint Git lưu nhận định và hash truy vết. Dữ liệu V5, log thô và cây nguồn nằm trong kho cục bộ.

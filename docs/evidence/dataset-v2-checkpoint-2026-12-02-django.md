# Mốc tạm dữ liệu real v2 ngày 02/12/2026 — Django

Kho V5 có **346 mẫu silver**, gồm **279 train, 31 validation và 36 test**. Mục tiêu là 700/150/150. Tuyển chọn cuối, nhãn gold và quyền dùng để huấn luyện vẫn đang chờ.

| Lô Django validation | Hồ sơ thử | Tái hiện đạt | V5 đã xuất | Lượt đạt/giờ | V5/giờ |
| --- | ---: | ---: | ---: | ---: | ---: |
| 15790, 15863, 16002 | 3 | 1 | 1 | 5,43 | 5,22 |

Thời gian thực thi của lô là 663 giây. Tốc độ xuất V5 tính thêm 27 giây audit. Django 15863 dừng ở bước thiết lập test và Django 16002 dừng ở bước nạp ứng dụng. Cả hai lượt gốc nằm ngoài kho V5.

| Mẫu | Split | Nhãn đề xuất | Vị trí | SHA-256 manifest V5 |
| --- | --- | --- | --- | --- |
| django__django-15790 | validation | logic/value | `django/core/checks/templates.py` → `check_for_template_tags_with_the_same_name` | `3888ca6885b76b722617342434dcca1d9b8cc018c1ed9db217d5eaf044f283c0` |

Cùng một đường dẫn thư viện template được đếm hai lần, khiến bản gốc báo nhầm `templates.E003`. Bản sửa qua test mục tiêu. Cả 12 test hồi quy qua ở hai phiên bản. Input V5 truy hồi được tệp và hàm nguyên nhân. [Phân tích và hash bằng chứng](dataset-v2-dec02-django15790-review.json).

Bản Git lưu mốc và hồ sơ rà soát. Input/target V5, cây nguồn và log thô nằm trong kho cục bộ.

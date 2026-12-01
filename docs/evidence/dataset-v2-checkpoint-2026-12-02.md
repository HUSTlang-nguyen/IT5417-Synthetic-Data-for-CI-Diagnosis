# Mốc tạm dữ liệu real v2 ngày 02/12/2026

Kho V5 có **339 mẫu silver** gồm **276 train, 27 validation, 36 test**. Mục tiêu là 700/150/150. Tuyển chọn cuối, nhãn gold và quyền dùng để huấn luyện vẫn đang chờ.

Lô Flask thử hai hồ sơ, tái hiện đạt một và xuất một V5. Tổng thời gian thực thi là 156 giây, tương đương 23,08 lượt đạt/giờ. Flask 4935 cho kết quả 404 trên bản gốc và qua hai test mục tiêu trên bản sửa. Cả 14 test hồi quy đều qua ở hai bản. Flask 4169 dừng ở bước nạp test trên cả hai bản nên nằm ngoài kho V5.

Sáu mẫu dưới đây thuộc các lô SymPy, Requests và Flask mới được đối chiếu.

| Mẫu | Split | Nhãn đề xuất | Hàm | SHA-256 manifest V5 | Bằng chứng |
| --- | --- | --- | --- | --- | --- |
| sympy__sympy-24723 | train | logic/value | MatrixNormalDistribution.pdf | `5655cbcb858b638cf7a335e3bbf1a4f40ad61d7720f3504578e6002276e0b206` | [Phân tích](dataset-v2-dec01-sympy24723-review.json) |
| sympy__sympy-24638 | train | logic/value | <module> | `ac13cc9d990ac068f62b8347e748bdae82a45af246c2cf34b23f868f29466de3` | [Phân tích](dataset-v2-dec02-sympy-three-review.json) |
| sympy__sympy-15345 | train | logic/value | <module> | `8909061c3b0594c887484d5cb92abf85d82aa1baa777b619cfb32ee975503b7e` | [Phân tích](dataset-v2-dec02-sympy-three-review.json) |
| sympy__sympy-20115 | train | logic/value | PythonCodePrinter._print_frac | `663608822f5d5ceb421e65f44837b8b84c63ad41c34dd5eafd009474e10ba5b3` | [Phân tích](dataset-v2-dec02-sympy-three-review.json) |
| psf__requests-5087 | test | logic/value | Response.content | `210f57c1cdc23d82b69c6a3e0dbaf852e0fac365bb2df2851f653b40250df256` | [Phân tích](dataset-v2-dec02-requests5087-review.json) |
| pallets__flask-4935 | train | logic/value | Blueprint.register | `1a652f73b2098944c917a918bd8288c13afa384e5438d57cb9aa4a5ef19ed947` | [Phân tích](dataset-v2-dec02-flask4935-review.json) |

Bản Git lưu số liệu, phân tích và hash. Input/target V5, cây nguồn và log thô nằm trong kho cục bộ. Gói dữ liệu để sử dụng độc lập sẽ được xuất sau khi qua cổng tuyển chọn, quyền phân phối và phục hồi.

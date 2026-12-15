# Kế hoạch thực thi theo tuần dành cho agent

Cập nhật context: 13/11/2026, Asia/Bangkok; đã chốt validation, final test và phân tích pilot. Đây là danh sách công việc để agent tiếp tục triển khai toàn đề tài, không chỉ mô tả kiến trúc hoặc ghi lại việc đã làm.

## Cách dùng khi bắt đầu hoặc khôi phục context

1. Đọc [architecture](architecture.md), các mục mới nhất trong [agent-log](agent-log.md), rồi file này; kiểm tra Git status trước khi sửa.
2. Làm task chưa xong đầu tiên có đủ điều kiện phụ thuộc, bắt đầu ở mục **Điểm tiếp tục hiện tại**. Không bắt đầu lại task đã có evidence chỉ vì mất context.
3. Trước khi làm, đổi trạng thái task thành `doing`. Khi hoàn thành, ghi artifact và kết quả kiểm tra vào agent-log; cập nhật trạng thái/điểm tiếp tục ở đây. Thay đổi kiến trúc hoặc giao thức phải cập nhật architecture.
4. `done` cần đầu ra và bằng chứng đạt điều kiện hoàn thành. Viết code xong không đồng nghĩa thí nghiệm hoặc nhãn đã được xác nhận.
5. Nếu cần dữ liệu, phần cứng hoặc quyết định của người dùng, ghi rõ ở task (`waiting_user`/`blocked`), tiếp tục việc độc lập có ích. Không tự điền nhãn gold, kết quả hoặc quyết định phạm vi còn mở.

Trạng thái: `todo` / `doing` / `waiting_user` / `blocked` / `done` / `deferred`. Đây là trạng thái task trong tài liệu, không phải trạng thái một công cụ quản lý goal.

**Lịch dự kiến:** sáu tuần tương đối theo thứ tự dưới đây; tuần 1 là chặng demo đầu đang khép lại. Chưa có deadline lịch được xác nhận, vì vậy không tự gán ngày kết thúc. Mỗi chặng có thể kéo dài; chỉ chuyển qua cổng nghiệm thu khi đủ bằng chứng. Task độc lập có thể chuẩn bị trước, nhưng không bỏ qua điều kiện dữ liệu/nhãn.

## Điểm tiếp tục hiện tại

- **15/12/2026 — chốt lô để push:** kho 378 V5 (293/42/43), tăng 6 so với Git checkpoint 372; worker terminal, 70/70 kiểm thử liên quan đạt. Snapshot và review đã đồng bộ; prototype chưa tuyển chọn/raw/cache không publish. **Tiếp theo:** tiếp tục nguồn split/lớp thiếu sau checkpoint Git; goal 700/150/150 vẫn chưa hoàn tất. [Bàn giao](evidence/dataset-v2-dec15-git-handoff.json).

- **15/12/2026 — đã giải export bằng Docker, kho 378 V5:** audit cô lập thành công cho 3 dependency cases (2 validation/1 test); kho 293/42/43, trần repo 288/42/43 trước trùng/lớp/phê duyệt. Host audit không chạy; giữ V5 và raw/375 mẫu cũ bất biến. Hạn chế visibility config 0/3 được ghi, không lọc chỉ vì retrieval miss. **Tiếp theo:** tiếp tục intake theo source/split đã ghim, ưu tiên dependency/API-type; dùng đường audit Docker, không thử lại host script đã bị từ chối. [Review](dependency-trio-review.md), [publication](evidence/dataset-v2-dec15-isolated-audit-publication.json).

- **15/12/2026 — trio dependency strict 3/3, export chưa chạy:** thêm 3 lượt tái hiện import đủ evidence (2 validation/1 test), 303 giây. Kho V5 giữ 375 (293/40/42); tổng 584 profile, 547 nguồn, 304 strict, unknown 1. Automatic approval từ chối host audit script hai lần, kể cả sau kiểm call chain chỉ hash/AST/serialize. **Tiếp theo:** làm rõ quyền audit điều phối host hoặc xác minh export Docker; không replay, không đổi V5 từ heldout, không chuyển gold/train sang approved. Summary job c2817e78824944feb6fef92c4492e5ad đã terminal; Prism hold do commit diff không khớp metadata.

- **15/12/2026 — kho 375 V5 sau 7 profile mới:** strict 3/7, xuất 3 (2 train + 1 test), kho 293/40/42. Ba lượt cả base/fixed đều pass nên không xuất; một lỗi archive trước build. Trần repo 288/40/42 trước các cổng khác; final selected vẫn 0. Tổng 581 profile / 544 nguồn / 301 strict / unknown 1. **Tiếp theo:** cohort heldout-next40 đã xong thêm 40, tổng screening 4.540/5.000. Theo source-proof PID 20584 cho rich, xlrd/odfpy và filetype (2 validation/1 test), đọc checkpoint operation dec15-heldout-dependency-source-proof trước cấp Docker. Dùng `.cache/prepare_dec15_windows_checked_template.py`; giữ hold hai tree không tương thích, không retry. [Milestone](evidence/dataset-v2-dec15-collection-milestone.json), [chẩn đoán archive](evidence/dataset-v2-dec15-windows-export-diagnosis.json).

- **15/12/2026 — tiếp tục sau checkpoint Git:** worker Sims4ModSorter syntax đã khởi trên D; CC0 ghim được hỗ trợ bằng marker thật, 53/53 kiểm runner/compile đạt. Chuẩn bị hai nguồn status/services độc lập và sàng lọc tối đa 40 heldout ID mới, tối đa hai tác vụ metadata. **Tiếp theo:** theo job 4c284dbaf94d46b4b6f0b5cb97881020, rà verdict rồi xuất nếu đủ evidence; không mở Docker worker thứ hai. [CC0](evidence/dataset-v2-dec15-cc0-marker-check.json).

- **12/12/2026 — hoàn tất lô hai profile, kho 372 V5:** thêm hai train syntax; kho 291/40/41, trần repo 286/40/41 trước lọc trùng. 574 profile kết thúc, 537 nguồn, 298 strict, unknown 1. 97/97 kiểm thử liên quan đạt. Lô đã kết thúc; gold/training eligibility chưa duyệt. **Tiếp theo:** tiếp tục nguồn cho split/lớp còn thiếu sau checkpoint Git, không chạy lại profile đã xong. [Bàn giao](evidence/dataset-v2-dec12-batch-handoff.json).

- **11/12/2026 — hai profile syntax mới chuẩn bị chạy:** fresh-next40 sàng lọc 40, có 28 cần rà, 5 patch lớn, 7 HTTP. Hai repo MIT đủ provenance cho compile-only; Sims4ModSorter giữ ngoài do chưa có kiểm family CC0 trong recipe. 2do archive lỗi đường dẫn commit trước build, không xuất. **Tiếp theo:** theo đúng lô hai compile và đọc verdict trước rà V5. [Plan](../data-manifests/dataset-v2-dec11-aidev-next40-syntax3-syntax-plan.json).

- **11/12/2026 — sửa fixture Git Windows:** 50/50 kiểm multicase đạt; staging ngắn cùng ổ context, không chạy lại thí nghiệm. Kho giữ 370. **Tiếp theo:** kiểm nguồn và import bị thiếu của 2do 3291576766 trước cấp profile. [Kiểm tra](evidence/dataset-v2-dec11-git-fixture-longpath-check.json).

- **11/12/2026 — kho 370 V5:** MT5 hiệu chỉnh đạt và xuất 1 train syntax. Kho 289/40/41, trần repo 284/40/41. **Tiếp theo:** xử lý fixture cwd dài Windows trong runner, sau đó chọn hồ sơ fresh40 còn lại. [Review MT5](evidence/dataset-v2-dec11-mt5-review.json).

- **11/12/2026 — hiệu chỉnh MT5 đang khởi chạy:** Git archive có thể giữ pointer LFS bằng cờ từng lệnh, giới hạn đúng profile compile MT5. **Tiếp theo:** theo verdict và rà hash. Kiểm runner 49/50 đạt, một fixture Git cũ lỗi khởi tạo. [Plan hiệu chỉnh](../data-manifests/dataset-v2-dec11-mt5-lfs-correction-plan.json).

- **11/12/2026 — MT5 archive lỗi LFS:** profile dừng trước build do checkpoints/.gitkeep trả 404. Kho giữ 369. **Tiếp theo:** kiểm khả năng giữ nguyên pointer LFS cho compile-only bằng hiệu chỉnh khai báo rõ, hoặc chọn nguồn fresh40 tiếp theo nếu chưa đủ bằng chứng. [Review lỗi môi trường](evidence/dataset-v2-dec11-mt5-lfs-review.json).

- **11/12/2026 — MT5 đủ nguồn, ChEMBL giữ ngoài:** một profile compile MT5 đã ghim; ChEMBL thiếu license tại base. **Tiếp theo:** đọc kết quả MT5 và xuất sau khi kiểm compiler log/hash. Kho 369. [Chuẩn bị](evidence/dataset-v2-dec11-aidev-mt5-chembl-syntax-preparation.json).

- **11/12/2026 — kho 369 V5:** calServer thêm 1 train syntax. Fresh40 kết thúc 40 nguồn, 23 cần kiểm tiếp, 11 patch lớn và 6 lỗi HTTP. **Tiếp theo:** xác minh nguồn MT5 3443687192 và ChEMBL 3476595634 có patch Python nhỏ. [Review calServer](evidence/dataset-v2-dec11-calserver-review.json).

- **11/12/2026 — calServer qua kiểm nguồn:** chuẩn bị 1 profile train compile-only, exact commit và giấy phép đã ghim. Lô fresh40 có 40 ID và không trùng 12 ID cũ. **Tiếp theo:** theo worker calServer, đọc tổng kết metadata khi kết thúc. Kho giữ 368. [Plan](../data-manifests/dataset-v2-dec11-aidev-calserver-syntax-plan.json).

- **11/12/2026 — LPM giữ chờ môi trường có bằng chứng:** shim config có sẵn trong layout cài đặt, chưa chứng minh lỗi ở layout gốc. **Tiếp theo:** theo metadata fresh40 PID 20552, bộ lọc đã bao gồm tên biên nhận dec11. Kho giữ 368. [Review LPM](evidence/dataset-v2-dec11-lpm-layout-review.json).

- **11/12/2026 — kho 368 V5:** nomadcast thêm 1 train API/type, lỗi find_spec với parent vắng chuyển fail sang pass. Kho 287/40/41, trần repo 282/40/41 trước lọc trùng. **Tiếp theo:** đánh giá test import LPM dưới layout cài đặt thực, kiểm tránh lỗi do runner thiếu đường dẫn. [Review](evidence/dataset-v2-dec11-nomadcast-probe-review.json).

- **11/12/2026 — nomadcast đang chuẩn bị thực thi:** hồi quy local gọi production method để kiểm ModuleNotFoundError khi parent tùy chọn vắng. **Tiếp theo:** đọc lô Docker và rà evidence trước xuất. [Plan](../data-manifests/dataset-v2-dec11-nomadcast-probe-bound-train-plan.json).

- **11/12/2026 — hai nguồn import đã ghim:** nomadcast và LPM khớp exact diff một file và license gốc. Cả hai có test upstream. **Tiếp theo:** đọc test_daemon/test_app_install của nomadcast và xác minh đường import để chuẩn bị recipe gốc. Kho giữ 367. [Review nguồn](evidence/dataset-v2-dec11-import-source-review.json).

- **11/12/2026 — sàng lọc train 12/12:** tám hồ sơ cần kiểm tiếp, bốn lỗi HTTP. Case video 3768096523 thiếu giấy phép ở commit gốc, giữ ngoài trước Docker. **Tiếp theo:** đọc metadata nomadcast 3854985534 và LPM 3789555756 từ tiến trình ẩn 20948, kiểm khả năng tái hiện import. Kho giữ 367. [Review nguồn video](evidence/dataset-v2-dec11-video-source-review.json).

- **11/12/2026 — kho 367 V5:** DSA thêm 1 train dependency/configuration, import gốc fail và fixed pass. Kho 286/40/41, trần repo 281/40/41 trước lọc trùng. **Tiếp theo:** đọc kết quả screen train tối đa 12 case mới từ metadata AIDev đã ghim. [Review DSA](evidence/dataset-v2-dec11-dsa-prettytable-review.json).

- **11/12/2026 — DSA đang chạy:** đã xác minh đồ thị Linux 72 package ở gốc, 74 ở bản sửa. Hai package bổ sung là prettytable và wcwidth. Worker ẩn kiểm chính lệnh import của analyzer trong hai môi trường cô lập. **Tiếp theo:** đọc kết quả và audit hash nếu đạt. [Biên nhận Linux](evidence/dataset-v2-dec11-dsa-linux-resolution.json).

- **11/12/2026 — kho 366 V5:** lô Mesa sau khi ghim fixture đạt 3/3 và xuất ba case test. Kho 285/40/41; trần repo 280/40/41 trước lọc trùng. **Tiếp theo:** kiểm DSA 3908146518 lớp dependency/configuration trên Linux, dựa trên chênh lệch metadata và import đã chứng minh trong nguồn. [Snapshot](../data-manifests/dataset-v2-status.json).

- **11/12/2026 — kho 364 V5:** Mesa 2523 khớp 1 F2P và 238 P2P khi nạp pytest-mock. Xuất 1 test, hash khớp. Kho 285/40/39, gold và quyền train pending. **Tiếp theo:** theo hai hồ sơ Mesa 2463/2632 trong cùng worker, rà log và đóng tổng kết lô. [Review Mesa](evidence/dataset-v2-dec11-mesa2523-review.json).

- **11/12/2026 — lô Mesa ba hồ sơ:** lượt 2523 ban đầu có 1 F2P khớp. Một P2P thiếu fixture mocker trên cả hai revision. Đã mở một lần hiệu chỉnh 2523 và hai hồ sơ Mesa mới có sẵn plugin. **Tiếp theo:** theo đúng job 2bf710e048ef4b9c89d29d7a215cd303 và đọc biên nhận resolver DSA. [Plan Mesa](../data-manifests/dataset-v2-dec11-mesa-three-pytest-mock-test-plan.json).

- **11/12/2026 — real v2 đang chạy Mesa:** đã mở worker cho case 2523, vai trò test. 2463 và 2632 đã xác minh commit/giấy phép. **Tiếp theo:** đối chiếu kết quả 2523 và ghim lô tiếp theo theo bằng chứng môi trường. [Plan 2523](../data-manifests/dataset-v2-dec09-mesa2523-test-plan.json).

- **09/12/2026 — xarray 6548 giữ ngoài V5:** đủ 10 F2P và 253 test pass phía fixed, chín tham chiếu P2P phía base vẫn fail khi bật Dask. Kho giữ 363. **Tiếp theo:** kiểm biên nhận commit và giấy phép từ mesa/mesa. GitHub xác nhận hai PR đã merge cùng ID repo 24245737, bộ nguồn vẫn giữ định danh projectmesa__mesa và vai trò test. [Review](evidence/dataset-v2-dec09-xarray6548-review.json).

- **09/12/2026 — kho 363 V5:** xuất thêm validation openapi-mock 4168644557. Base lỗi formatter và fixed pass với cùng phiên bản, raw log không có patch. V5 hiện bỏ sót file TOML. Kho 285/40/38, gold và quyền train pending. **Tiếp theo:** theo worker xarray 6548 và rà tất cả tham chiếu khi lô kết thúc. [Review](evidence/dataset-v2-dec09-openapi-formatter-review.json).

- **09/12/2026 — formatter và syntax:** đã ghim openapi-mock 4168644557 để so hai TOML trong Docker. Hai hồ sơ syntax đã xác minh commit nhưng chưa có giấy phép ở bản gốc nên giữ ngoài. **Tiếp theo:** đọc kết quả formatter, đối chiếu đầu vào V5 và vận hành kế tiếp với xarray 6548. [Plan formatter](../data-manifests/dataset-v2-dec09-openapi-formatter-validation-plan.json).

- **09/12/2026 — kho 362 V5:** thêm xarray 6938 vào test sau lượt hiệu chỉnh Windows, 1 F2P và 430 P2P khớp. Kho 285/39/38, trần theo repo 280/39/38 trước rà trùng. Gold, xác nhận và quyền train pending. **Tiếp theo:** kiểm pyproject-fmt 2.20.0 theo cấu hình CI của openapi-mock trên hai revision đã xác minh. [Review xarray](evidence/dataset-v2-dec09-xarray6938-review.json) · [Snapshot](../data-manifests/dataset-v2-status.json).

- **09/12/2026 — xarray 6938 thử hiệu chỉnh:** lệnh Windows 38.248 ký tự dừng trước Pytest. Worker ẩn chạy lần hiệu chỉnh duy nhất với selector theo hàm và giữ nguyên 431 định danh để chấm. **Tiếp theo:** đọc tổng kết và rà bản sao IndexVariable nếu đạt, rồi kiểm biên nhận nguồn AIDev 4168644557/3164784768. [Biên nhận](evidence/dataset-v2-dec09-xarray6938-command-review.json).

- **09/12/2026 — Flask 4045 giữ ngoài V5:** tái hiện đạt cả hai F2P và 50 P2P. Test mục tiêu thay contract tên blueprint và loại exception, chưa chứng minh lỗi tra cứu tuyến. Kho 361 V5. **Tiếp theo:** chạy xarray 6938 với 431 tham chiếu đã ghim, rà bản sao khi có evidence. [Review Flask](evidence/dataset-v2-dec09-flask4045-review.json).

- **09/12/2026 — kho 361 V5:** thêm ParseHealthLog vào validation bằng lỗi import Linux gốc, 1/1 strict và 1 V5. Nhãn và tuyển chọn cuối pending. **Tiếp theo:** chọn nguồn dependency hoặc syntax đã xác minh giấy phép ở commit gốc. CodeBot và PV Predictions giữ ngoài. [Review ParseHealthLog](evidence/dataset-v2-dec09-parsehealthlog-review.json).

- **09/12/2026 — Capsule đạt kiểm chứng, chưa xuất V5:** 1/1 tái hiện import thiếu FastAPI trên Linux, 0 V5 vì harness ghi sẵn file nguyên nhân trong stdout. Hai nguồn dependency validation khác đang được xác minh. **Tiếp theo:** đọc biên nhận nguồn, kiểm yêu cầu runtime và giữ input không chứa gợi ý vị trí do harness thêm. [Review](evidence/dataset-v2-dec09-capsule-import-review.json).

- **09/12/2026 — kho 360 V5:** bổ sung xarray 6394 (test) và Django 15744 (validation). Trên 3 profile của 2 nguồn, 2 lượt tái hiện đạt và đủ điều kiện xuất ứng viên. Tuyển chọn, nhãn gold và quyền train đang chờ. **Tiếp theo:** kiểm chứng Capsule 3126899461 trên Linux với dependency tách riêng theo revision. [Snapshot](../data-manifests/dataset-v2-status.json).

- **09/12/2026 — real v2 chạy tiếp, kho 359 V5:** xarray 6394 thêm 1 test. Capsule 3126899461 qua đối chiếu metadata, chờ recipe Linux tách dependency theo revision. Django 15744 đã qua khâu ghim tham chiếu và đang chạy. **Tiếp theo:** rà Django rồi kiểm chứng runtime case dependency. [Review xarray](evidence/dataset-v2-dec09-xarray6394-review.json) · [Metadata Capsule](evidence/dataset-v2-dec09-capsule-resolver-review.json).

- **09/12/2026 — hoàn tất dọn 30,16 GiB:** 504 context đã đóng được chuyển sang D, giữ đường dẫn gốc và hash của 358 mẫu. C còn khoảng 48,03 GiB, D còn 55,69 GiB. Goal vẫn paused. **Tiếp theo:** xác minh AIDev 3126899461 khi tiếp tục thu thập. [Biên nhận](evidence/dataset-v2-dec09-cleanup.json).

- **08/12/2026 — thử lưu bằng chứng trên D:** ba V5 đọc được từ Git clone sạch khi Docker tắt. Prerequisite để dọn đã được xác nhận bằng trình đọc evidence cho ba hồ sơ. Bản gốc của manifest giữ nguyên đường dẫn qua junction. Goal paused, kho 358 ứng viên. **Tiếp theo:** xác nhận dung lượng qua cổng trước khi mở lại thu thập. [Biên nhận](evidence/dataset-v2-dec08-retention-pilot.json).

- **06/12/2026 — chốt xarray 6400:** 1/1 khớp test tham chiếu, 0 V5 vì test đo tùy chọn hiển thị được thêm, không đo hồi quy hiệu năng HTML nêu trong issue. Kho giữ 358 V5. **Tiếp theo:** xác minh dependency hai phía của AIDev 3126899461 trước khi cấp lượt held-out. [Review](evidence/dataset-v2-dec06-xarray6400-review.json).

- **06/12/2026 — dọn 107 image Docker, kho 358 V5:** Docker giảm 7,49 GB image, Windows chưa thu hồi dung lượng vì VHDX chưa co. Đã kiểm hash 357 V5 cũ và ledger, xuất thêm Sphinx 8729. Kho có 285 train, 37 validation, 36 test, trần theo repo 280/37/36 trước rà trùng và tuyển chọn. **Tiếp theo:** theo lô test xarray 6400 và rà bằng chứng sau thực thi. [Snapshot](../data-manifests/dataset-v2-status.json) · [Rà Sphinx](evidence/dataset-v2-dec06-sphinx8729-review.json).

- **06/12/2026 — dọn tệp tạm, kho 357 V5:** thêm 2 mẫu Sphinx và 1 mẫu Twine, tổng 284 train, 37 validation, 36 test. Có tối đa 279/37/36 mẫu theo trần repo trước rà trùng và tuyển chọn. Gold và quyền train pending. **Tiếp theo:** theo Sphinx 8729 trên worker ẩn, đồng thời chuẩn bị kiểm chứng hồ sơ dependency test AIDev 3126899461. [Review Sphinx](evidence/dataset-v2-dec06-sphinx35-autodoc-review.json) · [Review Twine](evidence/dataset-v2-dec06-twine1188-review.json).

- **06/12/2026 — kiểm lại kho 354 V5:** 354 danh tính nguồn, 0 nhóm repo/commit cắt split, hai nhóm gần trùng cần cân nhắc khi tuyển chọn. Lô autodoc được tiếp tục sau khi khôi phục Docker Linux. Đang xác minh một nguồn cấu hình validation từ hồ sơ đã sàng lọc. **Tiếp theo:** rà kết quả autodoc và kiểm giấy phép, commit cho hồ sơ cấu hình. [Đối chiếu kho](evidence/dataset-v2-v5-real-pool-354-audit-summary.json).

- **06/12/2026 — chốt lô Sphinx 3.5 và giữ Twine:** Sphinx 8721/8633 thử hai, một lượt đạt. 8721 sai cả hành vi mục tiêu lẫn hồi quy so với tham chiếu. Twine 1188 qua build rồi dừng ở cổng dung lượng C trước test. **Tiếp theo:** xuất 8633 từ bằng chứng đã lưu, rồi dùng recipe đã đạt cho nhóm autodoc ngắn. [Rà 8633](evidence/dataset-v2-dec06-sphinx8633-review.json) · [Rà 8721](evidence/dataset-v2-dec03-sphinx8721-review.json).

- **03/12/2026 — 353 mẫu V5:** AIDev 4014994683 thử 1, tái hiện đạt 1 và xuất 1 validation lớp dependency/configuration. Đã ghim hai bug thật Sphinx 3.5 sau khi đọc issue, patch và test mục tiêu. Kiểm nguồn SWE-bench-Live qua API dừng ở HTTP 403, đang đọc nguồn Twine đã có vai trò train qua Git. **Tiếp theo:** theo lô Sphinx và kiểm khả năng dùng hồ sơ Twine. [Rà AIDev](evidence/dataset-v2-dec03-alfredo-dependency-review.json) · [Plan Sphinx](../data-manifests/dataset-v2-dec03-sphinx35-confirmed-bugs-train-plan.json).

- **03/12/2026 — Sphinx 2/2 đạt thực thi, xuất 0:** hai test mục tiêu kiểm tính năng mới. Giữ bốn hồ sơ chưa chạy chờ rà yêu cầu gốc. Phép thử ngoại tuyến cho AIDev 4014994683 đã xác nhận lỗi phiên bản, và hồ sơ validation chính thức đã ghim. **Tiếp theo:** đọc tổng kết lượt AIDev, kiểm hash và xuất nếu đạt. [Rà Sphinx](evidence/dataset-v2-dec03-sphinx-feature-gate-review.json) · [Plan AIDev](../data-manifests/dataset-v2-dec03-alfredo-dependency-plan.json).

- **03/12/2026 — 352 mẫu V5:** Flask thử 2, tái hiện đạt 1, xuất 1 train. Flask 4992 bị skip ở cả hai phía và nằm ngoài kho vì test mục tiêu kiểm một tham số API mới. Đã ghim sáu hồ sơ Sphinx train, mở hai hồ sơ đầu tiên. **Tiếp theo:** theo dõi lô Sphinx và rà các lượt đạt. [Rà Flask 4074](evidence/dataset-v2-dec03-flask4074-review.json) · [Plan Sphinx](../data-manifests/dataset-v2-dec03-sphinx-compact-train-plan.json).

- **03/12/2026 — 351 mẫu V5:** Lô Django 15737/15814 thử 2, đạt 2, xuất 2 validation. Input của cả hai chưa truy hồi đúng hàm nguyên nhân. Worker ẩn đã chuyển sang hai hồ sơ Flask train. **Tiếp theo:** đọc tổng kết Flask, audit lượt đạt và đối chiếu nguồn mới trong danh sách SWE-bench-Live. [Rà 15737](evidence/dataset-v2-dec03-django15737-orm-review.json) · [Rà 15814](evidence/dataset-v2-dec03-django15814-orm-review.json).

- **03/12/2026 — hai hồ sơ Flask train đã ghim:** 4074/4992 khớp commit, giấy phép và toàn bộ tham chiếu gốc. Tiến trình chuyển tiếp chờ lô Django kết thúc. Đã tách 33 hồ sơ SWE-bench-Live từ metadata đã sàng lọc để kiểm nguồn train tiếp. **Tiếp theo:** kiểm tra tổng kết Django và lần chuyển sang Flask. [Plan Flask](../data-manifests/dataset-v2-dec03-flask-two-train-plan.json) · [Danh sách SWE-bench-Live](evidence/dataset-v2-dec03-swe-live-train-shortlist.json).

- **03/12/2026 — 349 mẫu V5:** Django 15995 thử 1, đạt 1 và xuất 1 mẫu validation. Worker ẩn nhận Django 15737/15814. Kiểm toán ở mốc 348 cho thấy cần thêm ít nhất 85 nguồn train ngoài các hồ sơ đã ghim, ngay cả khi mọi ứng viên trong trần repo đều đạt. **Tiếp theo:** rà lô ORM và mở thêm nguồn train ở các repo còn chỗ. [Rà 15995](evidence/dataset-v2-dec03-django15995-orm-review.json) · [Trần nguồn](evidence/dataset-v2-dec03-real-throughput-capacity.json).

- **03/12/2026 — 348 mẫu V5:** Django 16002 tái hiện đạt và xuất một mẫu validation. Phần code truy hồi thiếu hàm nguyên nhân; mẫu chờ cổng tuyển chọn định vị. Worker ẩn đã nhận hồ sơ Django 15995. **Tiếp theo:** đối chiếu tổng kết 15995 trước khi quyết định hồ sơ ORM còn lại. [Review 16002](evidence/dataset-v2-dec03-django16002-orm-review.json).

- **03/12/2026 — hiệu chỉnh Django ORM đã ghim:** Thu thập đủ 13 test tham chiếu trên cả hai revision bằng cách nạp đúng ứng dụng `model_fields`. Job đầu dừng ở preflight Docker với 0 lượt thử. Docker Linux đã phục hồi. **Tiếp theo:** theo cùng job 16002 và đối chiếu đầy đủ F2P/P2P trước khi mở nhóm ORM. [Plan](../data-manifests/dataset-v2-dec03-django16002-orm-correction-plan.json).

- **02/12/2026 — 347 mẫu V5:** Lô Django validation thử 3, tái hiện đạt 1 và xuất 1. Lượt hiệu chỉnh Django 15863 đạt và xuất thêm một mẫu. Input truy hồi đúng hàm nhưng phần code trích dẫn thiếu dòng nguyên nhân. Gold và quyền train vẫn pending. **Tiếp theo:** xác minh quy trình nạp ứng dụng upstream trước khi chạy nhóm ORM. [Mốc Git ở 346 mẫu](evidence/dataset-v2-checkpoint-2026-12-02-django.md).

- **02/12/2026 — ba Django tiếp theo đã ghim:** 3/6 ứng viên có ánh xạ test đầy đủ. Worker hiện tại vẫn chạy. **Tiếp theo:** đọc tổng kết và kiểm chuyển lô tuần tự. [Chuẩn bị](evidence/dataset-v2-dec02-django-six-description-preparation.json).

- **02/12/2026 — Django 15790 tái hiện đạt:** hai hồ sơ trong lô còn chờ tổng kết. Sáu nguồn tiếp theo đã qua đối chiếu metadata, đang kiểm ánh xạ test. **Tiếp theo:** rà theo lô trước khi xuất V5.

- **02/12/2026 — ba Django validation đang chạy:** sáu mô tả unittest đã xác minh khớp duy nhất và giữ nguyên tham chiếu. Một hồ sơ chờ vì chưa định danh được test. **Tiếp theo:** theo worker và rà kết quả. [Bằng chứng](evidence/dataset-v2-dec02-django-four-description-preparation.json).

- **02/12/2026 — 345 mẫu V5:** Setuptools đạt 1/1 và xuất một train cấu hình. Tệp nguyên nhân chưa được truy hồi, chờ cổng tuyển chọn. **Tiếp theo:** kiểm định danh unittest Django ở cả hai phía. [Rà Setuptools](evidence/dataset-v2-dec02-aidev3797621902-review.json).

- **02/12/2026 — Setuptools đang chạy:** worker ẩn đã nhận một hồ sơ train cấu hình. **Tiếp theo:** rà lỗi project.license và audit nếu đạt. [Plan](../data-manifests/dataset-v2-aidev-dec02-setuptools-license3797621902-plan.json).

- **02/12/2026 — hồ sơ Setuptools đã ghim:** 11 kiểm thử liên quan đạt. Chờ dịch vụ duyệt lệnh khởi chạy worker vì giới hạn sử dụng. **Tiếp theo:** chạy plan một hồ sơ, rà và xuất nếu qua cổng. [Plan](../data-manifests/dataset-v2-aidev-dec02-setuptools-license3797621902-plan.json).

- **02/12/2026 — xác minh công thức cấu hình:** Docker đã phục hồi. Setuptools báo lỗi project.license ở base và đọc được bản sửa. **Tiếp theo:** ghim recipe và đưa qua worker real. [Probe](evidence/dataset-v2-dec02-setuptools-license-probe.json).

- **02/12/2026 — lô AIDev cú pháp đạt 1/4, xuất 0:** vị trí hàm của lượt đạt chưa qua cổng. Hai nguồn cấu hình đã khớp Git. **Tiếp theo:** đối chiếu probe Setuptools. [Rà cú pháp](evidence/dataset-v2-dec02-aidev-mixed-syntax-review.json).

- **02/12/2026 — bốn AIDev đang chạy:** một worker ẩn thử ba train, một test từ năm hồ sơ đã kiểm nguồn. Đang kiểm ba ứng viên cấu hình riêng. **Tiếp theo:** đọc tổng kết và rà hồ sơ đạt. [Bằng chứng chuẩn bị](evidence/dataset-v2-aidev-dec02-mixed-syntax-five-preparation.json).

- **02/12/2026 — PyVista 4414 giữ ngoài V5:** hiệu chỉnh đạt 0/1. Đang xác minh năm hồ sơ AIDev hướng syntax và đã đặt chuyển lô tự động. **Tiếp theo:** đọc metadata, rà các lượt đủ bằng chứng. [Kết quả PyVista](evidence/dataset-v2-dec02-pyvista4414-correction-review.json).

- **02/12/2026 — 344 mẫu V5:** Django 15851 đạt và xuất validation. PyVista 4414 chạy lượt hiệu chỉnh với ipykernel. Kho 278 train, 30 validation, 36 test. **Tiếp theo:** đọc verdict và mở nguồn lớp hiếm đủ provenance. [Review Django](evidence/dataset-v2-dec02-django15851-review.json).

- **02/12/2026 — 343 mẫu V5:** SymPy dừng sạch sau 3/6 hồ sơ, 1 đạt và xuất train. Trần train theo repo vẫn 273. Worker ẩn đã tiếp quản Django và PyVista validation. **Tiếp theo:** theo verdict validation. [Phân tích SymPy](evidence/dataset-v2-dec02-sympy15304-review.json).

- **02/12/2026 — ưu tiên validation:** kho đã có 144 SymPy, vượt trần tuyển chọn 140 từ một repo. Đang dừng lô tại ranh giới hồ sơ và đã xếp Django 15851, PyVista 4414. **Tiếp theo:** rà lượt đã đóng và theo job validation. [Chuẩn bị](evidence/dataset-v2-dec02-django-pyvista-validation-preparation.json).

- **02/12/2026 — sáu SymPy đang chạy:** một worker ẩn xử lý sáu hồi quy train. Xác minh metadata hai nguồn validation song song. **Tiếp theo:** đọc verdict rồi rà theo lô. [Plan](../data-manifests/dataset-v2-dec02-sympy-six-regressions-plan.json).

- **02/12/2026 — 342 mẫu V5:** PyVista 4853 đạt sau hiệu chỉnh và xuất validation. Kho gồm 277 train, 29 validation, 36 test. **Tiếp theo:** chạy sáu hồ sơ train SymPy và chuẩn bị nguồn held-out độc lập. [Phân tích](evidence/dataset-v2-dec02-pyvista4853-review.json).

- **02/12/2026 — PyVista 4853 hiệu chỉnh:** lượt gốc dừng ở thu thập test, đạt 0/1. Worker ẩn tiếp tục với công thức cài gói PyVista trong image. Kho vẫn 341. **Tiếp theo:** rà verdict và ưu tiên held-out khác nhóm. [Biên bản](evidence/dataset-v2-dec02-pyvista4853-packaging-correction.json).

- **02/12/2026 — PyVista 4853 đang chạy:** một hồ sơ validation giữ 24 tham chiếu. 4406 chờ vì test dùng API chỉ có ở bản sửa. **Tiếp theo:** đọc verdict và rà nếu đạt. [Sàng lọc](evidence/dataset-v2-dec02-pyvista-heldout-screen.json).

- **02/12/2026 — 341 mẫu V5:** PyVista 3710 đạt 1/1, xuất một validation. Kho 277 train, 28 validation và 36 test. **Tiếp theo:** ghim công thức cho các nguồn validation chưa thử sau khi xác minh metadata. [Phân tích](evidence/dataset-v2-dec02-pyvista3710-review.json).

- **02/12/2026 — chạy PyVista validation:** Docker đã xác minh thư viện VTK, 49 kiểm thử runner đạt. Một worker ẩn xử lý PyVista 3710 với đủ 37 tham chiếu. **Tiếp theo:** theo kết quả và rà nếu đạt. [Bằng chứng runtime](evidence/dataset-v2-dec02-pyvista3710-opengl-proof.json).

- **02/12/2026 — 340 mẫu V5:** Flask 4169 đạt 1/1 sau hiệu chỉnh Blinker, xuất một train. Kho có 277 train, 27 validation, 36 test. **Tiếp theo:** xác minh thư viện động PyVista 3710 cho validation. [Phân tích](evidence/dataset-v2-dec02-flask4169-review.json).

- **02/12/2026 — hiệu chỉnh Flask đang chạy:** một worker ẩn nhận Flask 4169 với Blinker 1.5. Đã xác nhận commit và test hình học của PyVista 3710. **Tiếp theo:** đọc verdict Flask và xác minh runtime VTK cho validation. [Bằng chứng PyVista](evidence/dataset-v2-dec02-pyvista3710-runtime-proof.json).

- **02/12/2026 — 339 mẫu V5:** Flask đạt 1/2, xuất một train. Kho có 276 train, 27 validation, 36 test. **Tiếp theo:** xác minh runtime validation PyVista. [Mốc Git](evidence/dataset-v2-checkpoint-2026-12-02.md).

- **02/12/2026 — 338 mẫu V5:** SymPy đạt 5/7, xuất bốn train. Requests đạt 1/1, xuất một test. Kho có 275 train, 27 validation, 36 test. **Tiếp theo:** theo hai Flask và xác minh runtime validation PyVista. [Review SymPy](evidence/dataset-v2-dec02-sympy-three-review.json) · [Review Requests](evidence/dataset-v2-dec02-requests5087-review.json).

- **01/12/2026 — 333 mẫu V5:** IMOGI đạt 1/1, thêm một train cú pháp. Kho gồm 271 train, 27 validation, 35 test. **Tiếp theo:** chạy lô bảy SymPy dùng công thức cùng phiên bản. [Review](evidence/dataset-v2-dec01-imogi3803310684-review.json).

- **01/12/2026 — 332 mẫu V5:** lô bốn Seaborn/Xarray đạt 2/4, xuất một validation và một test. Kho gồm 270 train, 27 validation và 35 test. Audit kiểm tra 332 danh tính chính xác và không phát hiện nhóm repo/commit cắt split. **Tiếp theo:** theo IMOGI và mở rộng nguồn. [Audit](evidence/dataset-v2-v5-real-pool-332-audit-summary.json).

- **01/12/2026 — 330 mẫu V5:** HiperForge đạt và bổ sung một test dependency/configuration. Kho 270 train, 26 validation, 34 test. iCloud giữ ngoài V5 sau hiệu chỉnh. **Tiếp theo:** theo lô bốn Seaborn/Xarray. [Review HiperForge](evidence/dataset-v2-dec01-hiperforge4139291568-review.json).

- **01/12/2026 — 329 mẫu V5:** PyICS đạt 1/1, xuất mẫu validation dependency/configuration đầu tiên. Kho 270 train, 26 validation, 33 test. **Tiếp theo:** thử hiệu chỉnh iCloud và hồ sơ HiperForge đã ghim. [Review](evidence/dataset-v2-dec01-pyics4005390637-review.json).

- **01/12/2026 — 328 mẫu V5:** AIDev đạt 1/1 sau khôi phục Docker và xuất một train cú pháp. Kho gồm 270 train, 25 validation và 33 test. **Tiếp theo:** kiểm chứng một nguồn validation iCloud với đủ tham chiếu. [Review](evidence/dataset-v2-dec01-aidev3609167293-review.json).

- **01/12/2026 — 327 mẫu V5:** Xarray 6857 đạt sau hiệu chỉnh và xuất một test. Kho 269 train, 25 validation, 33 test. **Tiếp theo:** theo worker AIDev và kiểm tra các recipe held-out đã có provenance. [Review](evidence/dataset-v2-dec01-xarray6857-review.json).

- **01/12/2026 — lô Xarray đạt 0/2:** đã mở một hiệu chỉnh 6857 vì thiếu dependency optional có bằng chứng. Giữ 6601 ngoài V5. Kho giữ 326. **Tiếp theo:** theo worker hiệu chỉnh và xác nhận hai nguồn AIDev qua đọc tĩnh.

- **01/12/2026 — 326 mẫu V5:** lô held-out đạt 4/4, xuất ba validation Seaborn và một test Xarray. Kho gồm 269 train, 25 validation và 32 test. Hồ sơ 7147 đã dùng lượt hiệu chỉnh và giữ ngoài V5. **Tiếp theo:** mở lô Xarray 2022.03/06 đã sàng lọc. [Review Seaborn](evidence/dataset-v2-dec01-seaborn-legend-empty-review.json).

- **01/12/2026 — 323 mẫu V5:** Seaborn 2979 đã xuất validation. Kho gồm 269 train, 23 validation và 31 test. **Tiếp theo:** rà ba hồ sơ còn lại của lô và theo lượt hiệu chỉnh Iris đã xếp hàng. [Review](evidence/dataset-v2-dec01-seaborn2979-review.json).

- **01/12/2026 — 322 mẫu V5:** Marshmallow đạt 2/2 và xuất hai train. Kho gồm 269 train, 22 validation và 31 test. **Tiếp theo:** rà Xarray 7147 và mở lô held-out bốn nguồn từ cache. [Review](evidence/dataset-v2-dec01-marshmallow-two-review.json).

- **01/12/2026 — 320 mẫu V5:** Xarray 2022.03 đạt 1/2 và xuất một test. Kho gồm 267 train, 22 validation và 31 test. **Tiếp theo:** rà Marshmallow, theo Xarray 7147 và sàng lọc nguồn có sẵn cục bộ. [Review](evidence/dataset-v2-dec01-xarray6461-review.json).

- **01/12/2026 — 319 mẫu V5:** thêm ba train AIDev qua biên dịch. Kho gồm 267 train, 22 validation, 30 test. **Tiếp theo:** đọc kết quả Xarray 2022.03 và theo chuyển giao Marshmallow. [Mốc tạm](evidence/dataset-v2-checkpoint-2026-12-01.md).

- **01/12/2026 — 316 mẫu V5:** cả hai hồ sơ Xarray 2022.09 hiệu chỉnh đều đạt và đã xuất test. Kho gồm 264 train, 22 validation, 30 test. **Tiếp theo:** theo AIDev và lượt chuyển giao hai hồ sơ Xarray 2022.03. [Review](evidence/dataset-v2-dec01-xarray-optional-review.json).

- **01/12/2026 — 314 mẫu V5:** lô năm hồ sơ đạt thực thi 5/5, xuất bốn mẫu và giữ ngoài V5 một thay đổi phạm vi hiển thị. Kho gồm 264 train, 22 validation, 28 test. **Tiếp theo:** theo hai lượt Xarray hiệu chỉnh, rồi lô ba nguồn train AIDev đã ghim.

- **01/12/2026 — 310 mẫu V5:** hai Seaborn đạt và đã xuất validation. Hai Xarray tái hiện test mục tiêu, còn thiếu 10 P2P mỗi hồ sơ vì dependency tùy chọn. Tạm dừng công thức Xarray 2022.09 tương ứng. **Tiếp theo:** theo lô năm hồ sơ held-out và kiểm tra plan hiệu chỉnh đã ghim. [Review](evidence/dataset-v2-dec01-seaborn-two-review.json).

- **01/12/2026 — Seaborn/Xarray:** bốn trong bảy hồ sơ đã ghim đang chạy trên một worker ẩn. Giữ role, test và phụ thuộc của công thức đã đo. **Tiếp theo:** rà kết quả lô và xác minh thêm công thức Xarray/Requests.

- **30/11/2026 — audit kho 308 mẫu:** đủ 308 danh tính nguồn chính xác, 0 nhóm repo/commit cắt split, 2 cặp gần trùng cần xử lý khi tuyển chọn. Quét song song theo ổ chậm hơn cấu hình hiện hành và đã bỏ phương án. **Tiếp theo:** ghim lô held-out có provenance và test đầy đủ, ưu tiên dependency/configuration. [Audit](evidence/dataset-v2-v5-real-pool-308-audit-summary.json).

- **30/11/2026 — 308 mẫu V5:** lô held-out 3 hồ sơ, 2 đạt và đã xuất validation. Kho có 264 train, 19 validation, 25 test. Intake SWE-bench-Live dừng sau bằng chứng danh tính chưa đủ và HTTP 403. **Tiếp theo:** đọc kết quả đo quét ổ đĩa và mở nguồn held-out có recipe phù hợp. [Review](evidence/dataset-v2-aidev-nov30-heldout-fstrings-review.json).

- **30/11/2026 — ba hồ sơ held-out sẵn sàng:** hồ sơ test trước dừng lúc chuẩn bị cây nguồn ở Windows. Đã ghim thêm hai validation và một test sau kiểm tra commit, giấy phép và sổ đã thử. **Tiếp theo:** xác nhận chuyển giao ẩn rồi rà kết quả.

- **30/11/2026 — tạm dừng nhóm Patroni:** 1 profile hiệu chỉnh, 0 đạt, 0 V5. Hai phía hết 300 giây. Sàng lọc thêm 18 định danh AIDev, tổng 4.368/5.000. Một ứng viên test đã qua provenance và giấy phép. **Tiếp theo:** theo chuyển giao ẩn sang ứng viên này, ghim các hồ sơ validation và cấu hình còn bằng chứng.

- **30/11/2026 — chuyển sang Patroni validation:** lô sáu profile dừng trước khi chạy vì nhóm ghép có nguồn đã thử dưới profile khác. Chỉ còn một hiệu chỉnh Patroni đủ cổng, đã khởi chạy ẩn. **Tiếp theo:** theo dõi lượt này và sàng lọc nguồn held-out mới theo danh tính nguồn.

- **30/11/2026 — lô AIDev đủ 3 hồ sơ:** 2 tái hiện đạt và đã xuất, kho cục bộ 306 mẫu. Đã chuyển giao ẩn sang một worker cho lô sáu profile. **Tiếp theo:** xác nhận các kết quả held-out trước, rồi rà train.

- **30/11/2026 — 305 mẫu V5, đã đẩy mốc tạm:** Tablib đạt sau hiệu chỉnh và AIDev POS đạt kiểm tra biên dịch. Mốc phân tích và hash đã xác minh trên nhánh codex tại `8dc8558`. **Tiếp theo:** rà các lượt AIDev còn lại và theo lô sáu profile đã ghim. [Mốc tạm](evidence/dataset-v2-checkpoint-2026-11-30.md).

- **30/11/2026 — 304 mẫu V5, điều phối Windows chạy ẩn:** hiệu chỉnh Tablib đạt và đã xuất. Ba profile AIDev đã ghim chờ tiếp quản khi lô Tablib/Patroni kết thúc. **Tiếp theo:** kiểm tra biên nhận chuyển giao và theo worker AIDev.

- **30/11/2026 — 303 mẫu V5:** lô AIDev train đạt 4/4, cả bốn lỗi cú pháp đã xuất. Lô Tablib/Patroni đã chuyển giao tự động sau khi worker AIDev kết thúc. **Tiếp theo:** theo dõi worker 6524 và chỉ xuất mẫu đủ cổng. [Review](evidence/dataset-v2-aidev-train-seven-nov30-review.json).

- **30/11/2026 — AIDev train đang chạy:** bốn hồ sơ đã qua xác minh, ba hồ sơ bị gián đoạn khi chờ khóa metadata. Tablib 613 dừng trước thu thập test vì thiếu pytest-cov. **Tiếp theo:** theo worker 24644, rồi chạy lô đã ghim gồm một hiệu chỉnh Tablib và hai hồ sơ Patroni validation. [Plan](../data-manifests/dataset-v2-swe-live-tablib-patroni-followup-plan.json).

- **30/11/2026 — real v2 hoạt động lại:** áp dụng ngưỡng 20 GiB trên mỗi ổ theo goal mới. Nova đã xuất, nâng kho lên 299 V5. Worker 17256 đang chạy Tablib 613. **Tiếp theo:** theo lô Tablib và xác minh commit, giấy phép cho bảy ứng viên train. [Biên nhận đổi ngưỡng](evidence/dataset-v2-storage-floor-20gib.json).

- **30/11/2026 — real v2 tạm dừng ở cổng dung lượng:** ổ C còn 39,01 GiB, thiếu 0,99 GiB. Lô held-out đạt 2/4, một mẫu Nova đã có review chờ xuất. Tablib 613 đã ghim. **Tiếp theo khi C đạt 40 GiB:** xuất Nova từ evidence đã lưu và mở Tablib 613, sau đó chuẩn bị tiếp Patroni. [Snapshot](../data-manifests/dataset-v2-status.json). Đã lưu thêm [bảy ứng viên train](evidence/dataset-v2-aidev-train-seven-nov30-shortlist.json) chờ đối chiếu commit và giấy phép.

- **30/11/2026 — 298 mẫu V5:** AIDev đạt 5/7, xuất 3 mẫu syntax train, 1 syntax test và 1 dependency/configuration test. Kho hiện có 257 train, 17 validation, 24 test. Lô mới bốn case held-out đã khởi chạy. **Tiếp theo:** theo worker 27924, rà kết quả và sàng lọc ID pytest đầy đủ trước khi mở recipe SWE-bench-Live. [Review](evidence/dataset-v2-aidev-rare-real-cohort-nov30-review.json) · [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 — lô 7 hồ sơ lỗi hiếm:** worker 16656 nhận bốn case train và ba case test. Một case kiểm tra cấu hình backend, sáu case kiểm tra cú pháp. Python-control 1104 có test đích chuyển fail→pass nhưng còn 144 P2P lệch mỗi phía. **Tiếp theo:** theo worker 16656, rà và xuất các case đủ cổng. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 — 293 mẫu V5:** lô AIDev train đạt 2/2 và xuất cả hai mẫu syntax. Kho có 254 train, 17 validation và 22 test. Attrs và PyJWT có test đích fail→pass nhưng còn tham chiếu P2P lệch. **Tiếp theo:** theo worker 16192 của python-control 1104, audit nếu qua cổng, bổ sung nguồn held-out và hai lớp hiếm. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 — 291 mẫu V5:** lô Xarray/Seaborn tái hiện đạt 5/6 trong 679 giây. Xuất thêm Seaborn 2946 và 3190 vào validation, Xarray 7229 vào test. Kho có 252 train, 17 validation và 22 test. Dataset chưa khóa. **Tiếp theo:** theo lượt attrs có ghim `editables` và profile cha chính xác, rồi chạy lô hai nguồn syntax AIDev train đã ghim. [Review](evidence/dataset-v2-measured-heldout-followup-review.json) · [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 — điều phối Windows:** gọi lệnh thu thập trực tiếp bằng Python ở chế độ ẩn. Đọc log và trạng thái từ stdout/stderr. Tiếp tục theo dõi lô 17320 và mở attrs khi worker đã kết thúc. Worker 17320 đã xong 6 lượt, 5 lượt tái hiện đạt. Worker 19212 chạy attrs 1417 trong nền. **Tiếp theo:** theo dõi attrs và rà ba lượt đạt mới của lô held-out.

- **30/11/2026 05:35 — thêm hai V5 từ lô held-out:** Seaborn 2846 validation và Xarray 7233 test đều đạt và đã xuất. Kho 252 train, 15 validation và 21 test. Profile attrs 1417 train đã ghim. **Tiếp theo:** hoàn tất lô worker 17320, audit và mở attrs khi Docker rảnh. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 05:30 — thêm V5 validation Django:** 16067 đạt sau hiệu chỉnh Pillow. Lô sáu hồ sơ Xarray/Seaborn tiếp theo đang chạy qua worker 17320. Đã hỗ trợ đối chiếu JUnit YAML cho attrs của release đã ghim. **Tiếp theo:** kiểm tra biên nhận chuẩn bị attrs, theo lô held-out và audit các lượt đạt. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 05:24 — hết lô Xarray/Seaborn, 3 V5:** tái hiện đạt 4/6, xuất 3 V5 sau review. Kho có 252 train, 13 validation, 20 test. Worker 28652 chạy hiệu chỉnh Pillow cho Django 16067. **Tiếp theo:** audit validator nếu đạt, mở sáu case Xarray/Seaborn đã ghim và mở thêm nguồn train. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 05:17 — thêm hai V5 held-out:** Seaborn 3010 đạt và xuất cho validation, Xarray 7150 đạt và xuất cho test. Kho 252 train, 13 validation, 19 test. Đã ghim sáu nguồn tiếp theo dùng recipe vừa kiểm chứng. **Tiếp theo:** theo worker 24320 hết lô, audit lượt đạt và giữ lịch tuần tự. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 05:11 — thêm một V5 cú pháp test:** kho có 252 train, 12 validation và 18 test. Sáu nguồn Xarray/Seaborn đang chạy tuần tự qua worker 24320. Đã ghim một hiệu chỉnh Pillow cho Django validator riêng. **Tiếp theo:** rà các lượt Xarray/Seaborn đủ cổng và chỉ mở lượt validator khi Docker rảnh. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 05:08 — Django hết lô, chuyển sang nguồn held-out khác:** 6/6 profile Django kết thúc, 0 strict. Tạm ngừng cấp lượt Django cần thiết lập app cho recipe này. Worker 20032 đang chạy case cú pháp test AIDev. **Tiếp theo:** audit nếu lượt hiện hành đạt, rồi mở sáu profile Xarray test và Seaborn validation đã ghim khi Docker rảnh. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 04:45 — thêm hai V5 cú pháp validation:** cả hai case AIDev đạt biên dịch base fail/fixed pass. Kho có 252 train, 12 validation và 17 test. Lô sáu nguồn Django 4.2 đã ghim đang chạy qua worker 27292. **Tiếp theo:** lấy kết quả Django, audit các lượt đạt và đọc kết quả sàng lọc nhóm AIDev 33–38. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 04:38 — hai profile Kubernetes hiệu chỉnh đều đạt:** xuất thêm 2 V5 test, nâng kho lên 252 train, 10 validation và 17 test. Case validation cú pháp AIDev đang chạy trên worker 26736. **Tiếp theo:** rà verdict và audit nếu đạt, mở case validation thứ hai đã ghim, rồi lấy kết quả index các nhóm cuối AIDev. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 04:35 — thêm một prototype test Kubernetes:** 2187 đạt 2 F2P và 243 P2P sau hiệu chỉnh, đã kiểm và xuất V5. Kho có 252 train, 10 validation, 16 test. Sàng lọc đủ 36 hồ sơ ưu tiên mới, tổng 4.200/5.000. **Tiếp theo:** theo 2340 đến verdict, rồi chạy lô cú pháp đã ghim khi Docker rảnh. Linkding còn cần recipe cô lập.

- **30/11/2026 04:28 — thêm hai prototype cú pháp train:** lô AIDev 17–24 có 2/2 strict và xuất 2/2 V5 sau audit. Tổng kho 252 train, 10 validation, 15 test. Lô metadata 25–32 sàng lọc đủ 36/36, tổng 4.164/5.000. **Tiếp theo:** theo worker 25248 chạy hai lượt hiệu chỉnh Kubernetes, rà các lượt đạt, rồi lấy kết quả xác minh nguồn của case validation AIDev. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 04:22 — lô cú pháp đang chạy:** Kubernetes gốc kết thúc 2/2, chưa có strict. Hai profile hiệu chỉnh đã ghim: tmpfs riêng cho fixture TLS ở cả hai case, thêm gói `durationpy` theo requirements gốc của 2340. Worker 13076 chạy hai profile cú pháp train. Một lô metadata nhóm AIDev 25–32 đang chạy. **Tiếp theo:** rà và xuất V5 cho các lượt strict nếu có, rồi mở lô Kubernetes hiệu chỉnh khi Docker rảnh.

- **30/11/2026 04:17 — 36 hồ sơ AIDev đã qua sàng lọc:** ghim hai profile cú pháp train có diff rõ. Kubernetes 2187 vướng hai P2P ở nguồn chỉ đọc. **Tiếp theo:** theo worker 27132 đến hết lô, đối chiếu kết quả 2340 và mở [lô cú pháp đã ghim](../data-manifests/dataset-v2-aidev-train-rare-compile-groups17-24-plan.json) khi worker Docker đã thoát.

- **30/11/2026 04:13 — mở thêm nguồn test và hai lớp hiếm:** lô demistifAI validation kết thúc 1/1. Cả base và fixed đều biên dịch được, nên không xuất V5. Hai case Kubernetes test đã ghim toàn bộ tham chiếu và chạy tuần tự trên worker 27132. Đối chiếu AIDev nhóm 17–24 cho 298 ứng viên metadata. Đang sàng lọc một lô hữu hạn cho cả ba vai trò. **Tiếp theo:** lấy hai checkpoint, audit các lượt strict nếu có và chọn profile mới từ các nguồn đã đối chiếu hồ sơ và test. [Snapshot](../data-manifests/dataset-v2-status.json).

- **30/11/2026 04:06 — worker Windows chạy ẩn:** các lệnh Git, Docker và truy vấn Windows do worker gọi ghi log như trước và chạy không mở console mới. Lô hiệu chỉnh trước đó đã kết thúc 3/3, chưa có strict. **Tiếp theo:** đọc checkpoint chuẩn bị nguồn rồi mở lô mới từ các profile đã ghim bằng `Start`, theo dõi bằng `Status`.

- **30/11/2026 03:58 — lô ba profile hiệu chỉnh đang chạy:** lô Faker/SQLLineage gốc kết thúc 3/3, chưa có strict. Faker thiếu plugin đã khai báo trong source. SQLLineage tạo DB SQLite tương đối dưới source chỉ đọc. Lô hiệu chỉnh dùng plugin gốc và thư mục `/work` có sẵn, giữ test tham chiếu. Sàng lọc 24 nguồn held-out AIDev, chuẩn bị được thêm một profile cú pháp validation. **Tiếp theo:** đọc checkpoint lô hiệu chỉnh rồi thử nguồn validation đã ghim và hoàn thành bằng chứng cho cohort test. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 20:25 — lô Faker/SQLLineage đang chạy:** ghim 2 profile train và 1 validation, lưu đầy đủ node tham chiếu. Worker PID 8100. Trần metadata đã ghim đạt 654 train, 160 validation và 165 test. **Tiếp theo:** đọc checkpoint lô đã mở, rà và xuất các strict nếu đủ cổng, chuẩn bị thêm nguồn test và hai lớp hiếm. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 20:20 — 275 prototype, audit pool và mở nguồn held-out:** audit xong toàn bộ 147 ứng viên v1 đã ghim và xuất Dynaconf sau khi đủ 1 F2P, 27 P2P. Pool có 250 train, 10 validation, 15 test. Rà hai họ trùng Astroid; 0 nhóm repo/commit cắt split trong phép audit. Tablib và Twine đều chưa đạt sau đúng một hiệu chỉnh. **Tiếp theo:** đọc checkpoint chuẩn bị recipe cho 5 nguồn train Faker/Babel và 2 nguồn validation PyJWT/SQLLineage, rồi mở lô một worker. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 20:03 — 249 prototype, hai bước đang chạy nền:** lô audit v1 thứ ba xuất 40 và audit syntax AIDev xuất 2. Lô v1 còn lại đang xử lý 27 đề xuất. Dynaconf đã qua F2P nhưng hụt một P2P ở cả hai phía do dotenv. Profile hiệu chỉnh dùng fixture gốc đã ghim đang chạy. **Tiếp theo:** đối chiếu đúng hai checkpoint hiện hành rồi chuẩn bị recipe Tablib, Twine và Smart Open từ bằng chứng nguồn đã xác minh. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 19:54 — mở nguồn bổ sung:** lô AIDev 4 profile có 2 strict, 2 lỗi môi trường. Hiệu chỉnh appium từ cache commit đã xác minh đạt strict, giữ nguyên lần lỗi gốc. Hai đề xuất syntax chờ audit sau lô v1 thứ ba. Từ SWE-bench-Live đã ghim, sàng lọc cấu trúc 1.319 định danh và lập shortlist 27 train. Dynaconf là trường hợp đầu đã xác minh commit và giấy phép. **Tiếp theo:** chốt và chạy recipe Dynaconf đã ghim, tiếp tục audit v1, rồi sàng lọc nguồn bổ sung theo các vai trò đã khóa. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 19:43 — 205 prototype V5, lô cú pháp tiếp theo đang chạy:** lô 15 profile đạt 12 tái hiện trong 1.371 giây. Rà và xuất 4 trường hợp gồm 2 syntax và 2 logic/value. Audit thêm 40 mẫu v1 train đã xong. Tổng 180 train, 10 validation và 15 test ở vòng prototype. **Tiếp theo:** theo dõi 4 profile AIDev đã ghim, đối chiếu nguồn Python bổ sung và mở rộng audit v1. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 13:19 — 161 prototype V5 và lô 15 đang chạy:** xuất 40 mẫu train v1 và 7 mẫu Sphinx từ evidence đã có, tổng prototype 136 train, 10 validation, 15 test. Lô 15 chạy nền với một worker, PID 12880. **Tiếp theo:** theo dõi checkpoint của job hiện hành, rà strict và mở rộng nguồn vượt trần 645 metadata train. Khoảng thiếu tối thiểu 55 định danh metadata train trước lọc. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 13:16 — mở rộng train và ghim lô tiếp:** 40 nguồn AIDev mới đã qua bước metadata, 35 còn ứng viên cần proof. Chuẩn bị được 2 profile train theo harness biên dịch, loại 1 vì thiếu giấy phép ở base. [Lô 15 profile](../data-manifests/dataset-v2-nov29-next-serial-train15-plan.json) bắt đầu với 2 profile này rồi 13 Sphinx, dùng một worker. **Tiếp theo:** chờ audit v1 train hiện hành kết thúc và đối chiếu checkpoint, xử lý 7 đề xuất Sphinx, chạy lô đã ghim nếu còn qua cổng. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 13:09 — audit v1 train đang chạy:** C đã trở lại trên 40 GiB. Audit V5 có checkpoint cho từng mẫu, PID 6352, 40 ứng viên đã ghim. **Tiếp theo:** đọc checkpoint và đối chiếu tiến trình; khi audit kết thúc thì xử lý 7 đề xuất Sphinx và tiếp tục với một worker nếu còn qua cổng tài nguyên. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 13:02 — chốt lô đo, giữ một worker:** 5/8 strict trong 549 giây với hai worker, 32,79 strict/giờ (+8,68%). Hai lượt cuối dừng trước test khi C xuống dưới 40 GiB. Không còn job hay reservation mở. Tổng cộng 366 case nguồn, 375 profile, 175 strict và 114 prototype V5 (89/10/15). **Tiếp theo:** mở lại cổng C, audit 40 ứng viên v1 train và 7 đề xuất Sphinx đã rà, rồi tiếp tục 13 profile train đã ghim bằng một worker. Ưu tiên xác minh nguồn và giấy phép cho ứng viên AIDev syntax riêng. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 12:52 — xong lô một worker:** 6/8 strict trong 716 giây, 30,17 strict/giờ, không lỗi môi trường. Đã kiểm thử bộ điều phối hai worker và bắt đầu lô đối chiếu. **Next:** theo dõi checkpoint lô hai worker, xem cleanup và guard rồi so với ngưỡng cải thiện 25%. Hàng audit v1 train đã ghim 40 ứng viên đầu trong 147. [Snapshot](../data-manifests/dataset-v2-status.json).

- **29/11/2026 12:40 — đo một worker đang chạy:** Lô cũ dừng sạch sau 8 lượt, 4 đạt, 4 lỗi môi trường. Đã chuyển case context mới sang đường dẫn ngắn trên D, giữ baseline cũ. Hai patch từng lỗi qua kiểm tra chỉ đọc với `core.longpaths`. Quét bốn luồng khớp byte và giảm từ khoảng 22 xuống 16 giây. **Next:** đọc checkpoint lô 8 profile đang chạy. Chờ lô kết thúc trước khi sửa mã worker. Sau đó kiểm thử và chạy lô đối chiếu hai worker nếu lô đầu ổn, rồi audit các đề xuất cũ. [Snapshot](../data-manifests/dataset-v2-status.json).

- **28/11/2026 15:15 — audit V5 xong, chờ pilot:** 33/33 đề xuất đạt audit đầy đủ và đã xuất, 0 bị chặn, giữ nguyên 81 mẫu cũ. V5 hiện có 114 prototype gồm 89 train, 10 validation và 15 test. Khâu tạm của audit và thư mục dựng case mới nằm trên D, cổng áp dụng cho cả C và D. **Next:** đọc `collect.ps1 Status` và theo dõi lô tối đa 20 profile Sphinx do người dùng khởi chạy. So với mốc cùng repo 18/23 trong 2.465 giây và báo thời gian theo bước. [Snapshot](../data-manifests/dataset-v2-status.json).

- **28/11/2026 14:41 — cổng lưu trữ v2 đã mở:** Ổ C còn 43,67 GiB sau khi sao lưu model 3B sang D và dọn bản trên C theo yêu cầu. Docker đã dọn cache build riêng cũ, số image giữ nguyên. Audit 33 đề xuất V5 và lô đo vẫn chờ. Khi tiếp tục goal, chạy audit đã ghim và đọc `collect.ps1 Status` để theo dõi pilot do người dùng khởi chạy. [Snapshot](../data-manifests/dataset-v2-status.json).

- **28/11/2026 06:22 — audit và pilot v2 chờ dung lượng:** Ổ C còn 33,80 GiB, thiếu 6,20 GiB để đạt 40 GiB. Đã kiểm tra lại hash của biên nhận 33 đề xuất và công cụ audit. Worker idle. Sau khi đủ chỗ, dùng công cụ đã ghim để audit và xuất các mẫu đạt. Đọc `collect.ps1 Status` để theo dõi pilot do người dùng khởi chạy. [Snapshot](../data-manifests/dataset-v2-status.json).

- **28/11/2026 06:19 — current, thu thập real v2:** Sổ có 342 case nguồn, 351 profile đã đóng gồm 350 có kết quả và 1 `unknown` sau reboot, 160 lượt tái hiện đạt, 81 prototype V5. Trong [review 61 lượt](evidence/dataset-v2-collection-backlog-nov28-review.json), cả 33 đề xuất giữ đã qua đối chiếu hash trực tiếp, trạng thái theo test nguồn và binding V5. Audit toàn bộ cây source và export còn chờ cổng lưu trữ. Đã kiểm tra hash recipe/patch của 20 profile tiếp theo, đều Sphinx thuộc train. **Next:** đọc `collect.ps1 Status`. Khi ổ C đạt 40 GiB, audit/xuất 33 đề xuất, theo dõi lô người dùng tự khởi chạy và đối chiếu với 23 lượt Sphinx cũ đạt 18/23 trong 2.465 giây. [Lệnh chạy](demo-runbook.md#thu-thập-real-v2-trong-phiên-windows) · [Snapshot](../data-manifests/dataset-v2-status.json).

- **2026-11-24T13:27:00+07:00 — current:**6057f53đãpushcodex, main289ddea khôngđổi;80V5prototype,178tests177pass/1skip. **Live14779:**final86sourceworker; **96431:**metadata tốiđa40 từgroups9–16 mới, logs.cache/dataset-v2-provided-reference-final86-reproduction-live.txt và.cache/dataset-v2-aidev-groups9-16-screen40-live.txt. Index23786terminal0:1.6mrows/2015titlesignals; repojoin92565terminal0:254Python/licensehints(90dependency/164syntax), chưaeligible. **Next:** follow2handles; ghimrareclassproofs vàchạyhelperDjango16046source/settings/license sau khi cóslotmetadata, chưatrial. Django cầnflagSQLite+mappingunittestIDsangPytest(nodeharnessreuse), phảiđợiworkerterminal/cleanboundarytrướcsửa runner; genericenvironmentadapterkhôngđổi retrievalV5 theoheldout. Không3B/train/modeltest/mainmerge.

- **2026-11-24T13:03:25+07:00 — current:**31669marshmallow1524r1terminal0 strict, review8169terminal0→1logic/valueexport, tổng80prototypeV5; emailclassconstantlocationghi rõcoarse.20526prep86terminal0, old7rawverdictgiữ nguyên/86unexecutedrecipes superseded trướcfirsttrial.178tests177pass/1skip; V4/V5source/helperbinding khôngđổi. **Live14779:**planfinal86, log.cache/dataset-v2-provided-reference-final86-reproduction-live.txt, doctor055831335731Zpass. **Next:** follow14779; review34cũ+newstrict, ghim nguồn/lớp hiếm từmixed23(19candidate/4HTTPerror) vàmởmetadataindexvìthiếu17dependencycandidates. Khôngresumeold93 hoặc sửa importedcode, không3B/train/testmodel/mainmerge.

- **2026-11-24T12:56:36+07:00 — current:**17786migrationterminal0:78input/reference/assessmentbyte-identical,312fileV4giữhash;79prototypeV5(syntax9/dependency1/API17/logic52).99174dừngsạchởranhgiớisau7/93lượt,1strict, khôngpartialcase;86recipechưachạyđangthaymatchingmetadata. BộresolverwhitespacetheoSWEofficialđạt178tests177pass/1skip, frozenV4/V5khôngđổi. **Live31669:**solemarshmallow1524r1, log.cache/dataset-v2-marshmallow1524-r1-reproduction-live.txt; **20526:**prep86, log.cache/dataset-v2-provided-final86-preparation-live.txt. Mixed23screen:19cầnreview/4HTTPerror,khôngretry;thiếu17ứngviênsovớiýđịnh40. **Next:** follow2handles, reviewr1rồichạyplanfinal86(khôngresumeold93), review34vàmởlớphiếm. Khôngsửaimplementationđanglive, không3B/train/testmodel/mainmerge.

- **2026-11-24T12:35:13+07:00 — current:**22453calibration52trainterminal0,51promptcũkhớphash/khôngđổi; backendvaluecònsa ucrop, khôngaccuracy. V5đãfreeze277eb3b, parentV4giữ nguyên. **Live99174:**93source first-trial(79train14test), log.cache/dataset-v2-provided-reference-rest93-reproduction-live.txt; **17786:**migrate78sangrootV5mới, kiểmbyteinput/reference/assessmentrồiexport1backend.176tests175pass/1skip. **Next:** follow2handles, khôngsửa importedcode; hoàn tấtmigrationrồireview34/newoutcomes. V4/oldlock/rawgiữ nguyên, finalselected0/new7B0/3B0/train0/testmodel0.

- **2026-11-24T12:26:02+07:00 — current:**3292047đãpushcodex, main289ddeagiữ nguyên.78V4prototype/1configassessmentchưaexport;285source/293profiles/131strict,34cònreview. V5input additive đangsetup, khôngsửa frozenV4files;176tests175pass/1skip. **Live22453:** tokenizer52train, log.cache/dataset-v2-config-input-v5-train52-live.txt;51promptcũphảikhớp, source start/endhash, khôngweights/inference. **Next:** follow22453, freezeV5nếuđạt rồi migrate sangrootmới vàauditequivalence; configexportchỉquađúngbinding. Khôngsửaimplementationworkerđangimport.

- **2026-11-24T12:20:28+07:00 — current:**285source/293profiles/131strict/205fixedpass; **78V4silverprototypes**(syntax9/API-type17/logic-value52), thêm1assessment dependency/config chưaexport. [Năm AIDev](evidence/dataset-v2-aidev-syntax-licensed-five-review.json):4syntax/1bothpass; [review5cũ](evidence/dataset-v2-completed-wave-seventh5-review.json):3export/2featureexclude. Tấtcảworker terminal,34strict chưa rà theo runID,173tests172pass/1skip. Boundnguồn643/159/165 trước curation, vẫnthiếu train/class. **Next:** hiệu chỉnh/freeze configinput riêng trêntrain, giữ V4/v1; review34 và mở nguồn/lớp hiếm. Finalselected0/newsynthetic0, không3B/train/modeltest/mainmerge.

- **2026-11-24T12:10:12+07:00 — current:** 100case worker97066terminal0:24strict/41fixedpass-refsunsatisfied/35fixednotpass. Tổng trước lô mới280source/288profiles/127strict/200fixedpass;71V4silverprototypes và1assessmentdependency/configuration chưaexport. Configsource050236basebackendimportfail/fixedpass; khôngfullbuild hoặcseed sinh.173tests172pass/1skip, V4/v1lockgiữ nguyên.20AIDevsyntaxmetadata→9scope→5pinnedlicense,4chưađạt. **Live91047:**5compile-onlytrials, log.cache/dataset-v2-syntax-licensed-reproduction-live.txt; **92496:**packet5review cũ. **Next:** followđúnghandles, đọc evidence vàreview; configinputcầnfreeze/calibrationtrainriêng trước export.39strictchưarà trước lô mới, chưa chọnfinalv2/newsynthetic0. Khôngsửa importedrunner khiworkerlive, không3B/train/modeltest/mainmerge.

- **2026-11-24T07:53:00+07:00 — current:** 179source/187profiles,102strict,134fixedpass; **67silver prototypes**, finalselected0. Hai lô10review:5export/5featureexclude; pip4430thêm1export. Còn20strict chưa rà, đếm theo run ID. Pip4first-trial:4430strict,9569bothpass,9050harness import error,4982legacyPytestAPI;9050r1vượt distutils nhưng thiếucsv23, hết lượt sửa nên dừng. [Artifact audit](evidence/dataset-v2-pip-four-execution-summary.json).170tests169pass/1skip; flagruntime stdlib_distutils opt-in, defaultkhôngđổi. Tấtcảworker terminal, máy27199s/48h; boundnguồn639/158/164, dependencyclass0. **Next:** review20; mởcohortsource cótestrefs sẵn và AIDevclasshiếm, kiểmtracảtransitive testrequirements trướcrecipe mới. Khôngsource9050thứba, khôngép9569fail, khôngnew7B/3B/train/modeltest.

- **2026-11-24T07:25:31+07:00 — current:** 175source/182profiles,101strict,132fixedpass; **61silver prototypes**, finalselected0. HaiGitPython1314/1547 đạt sau đúng1profile sửa plugin/case, source/tests bất biến; [review](evidence/dataset-v2-gitpython-two-review.json). [Review5](evidence/dataset-v2-completed-wave-third5-review.json):3export/2featureexclude, còn30strict chưa rà. Pip20metadata:9cótest delta/11defer, chưaadmit. Boundnguồn635train/158val/164test, chưa đủtrain700 trước cả curation. Máy26228s/48h, eligibility2626/5000, khôngworker live. **Next:** ghim unit-test/license/blob cho pip9569/9050/4430/4982, loại nhánh cầnservice/functional nặng; review30, mở rộng nguồn và lớp hiếm. Không3B/train/new7B/modeltest hoặc replay.

- **2026-11-24T07:06:51+07:00 — current:** 173source/178profiles/99strict; **56silver prototypes**, finalselected0. [Năm review tiếp](evidence/dataset-v2-completed-wave-next5-review.json):4logic/value+1API/type, hash/inventory/test IDs đạt, human/gold/trainingpending. Còn35strict chưa rà. [10GitPython metadata](../data-manifests/dataset-v2-gitpython-upstream10-metadata.json):2cótest delta(1314/1547),8defer; chưa tạo recipe/chạy. Tất cả worker terminal, máy25471s/48h. **Next:** review35; ghim product/test/license và recipe cho1547/1314, mở rộng train cohort vượt bound633 và lớp dependency/config. Không lặp source/model đã xong.

- **2026-11-24T07:00:51+07:00 — current:** 173source/178profiles/99strict; **51silver prototypes**, finalselected0. Năm case mới đã đối chiếu inventory/hash/test IDs:4đề xuất logic/value,1quarantine ranh giới quy ước mới; [review](evidence/dataset-v2-completed-wave-first5-review.json). Đếm queue bằng run ID cho45case chưa rà, thay con số44suy từ tổng trước đó; còn40sau đợt này. Tất cả worker terminal; máy25271s/48h. **Next:** review40saved outcomes, chuẩn bị recipe/policy rõ cho nguồn dependency/configuration và cohort mới. Không chạy lại source/model đã hoàn tất; chưa gọi7B/3B/train/modeltest.

- **2026-11-24T06:55:01+07:00 — current:** 173 case nguồn / 178 profile đã kết thúc, 99 strict, 130 bản fixed pass; 47 prototype silver v4, finalselected0. Worker2373 hoàn tất cả hai plan, không còn worker live. 169 kiểm thử:168pass/1skip. Metadata groups3–8 thêm1,2triệu dòng/1416 tín hiệu; đối chiếu repo tạo258 tín hiệu Python có license hint, chưa phải mẫu đạt. Sàng lọc20case mới:18 cần kiểm chứng tiếp,1patch lớn,1HTTPerror; eligibility2606/5000, máy25148s/~6,99h/48h, newmodelcalls0. **Next:** review44strict đã lưu; kiểm tra nguồn/license/harness cho dependency candidates ([triage4](evidence/dataset-v2-dependency-static-triage4.json)), đặc biệt pyics4005390637 và import-path4023568668. File cấu hình cần policy evidence/input tường minh trước chạy/export; không gán nhãn từ tiêu đề hoặc lỗi môi trường. Mở cohort nguồn hữu hạn mới, không chạy lại plan đã xong. [Snapshot](../data-manifests/dataset-v2-status.json).

- **2026-11-24T03:39:15+07:00 — current:** snapshot 82source/87profiles including live work,55strict,47v4silverprototypes; finalselected0.169softwaretests168pass/1skip. **Live2373:** originally8heldout then86train, log.cache/dataset-v2-heldout-train-concurrent-metadata-20261124-live.txt; audit26696terminal0. **Next:** follow2373 and broaden licensed/rare-class source metadata independently (at most one metadata worker alongside it); newguard waits120s, no live-code edits. Source bound633/158/164 before failures, eligibility2586/5000, newmodels0.

- **2026-11-24T02:28:30+07:00 — current:** 77source/80profiles,51strict,30v4prototypes.18099terminal1expected review handoff after9newheldoutcases/6strict; no partial. **Live45999:**13case saved-evidence audit,10proposedincludes/1featureexclude/2APIconfounds; not yet counted as exports. **Next:** finish45999, bounded50source train metadata screen, explicit xarray2905 optional-dependency correction, then8heldout+86train. No goal pause/reset, finalselected0, no modelcalls.

- **2026-11-24T02:15:47+07:00 — current:** 69source/72profiles gồm1case live,45strict,30uniform-v4 silver prototypes; finalselected0.165tests164pass/1skip. V4 frozen,27oldIDs migrated with26unchanged inputs, labels/assessments/raw/v3 preserved. Six new AIDev trials reviewed:3exports/2notconfirmed/1pending safe function binding. **Live18099:** serial17heldout then86train, log.cache/dataset-v2-heldout-then-wave2-resume-20261124-live.txt. **Next:** follow18099, review saved outcomes and expand genuine rare classes/cohorts; admitted source upper bounds632/157/164 still insufficient before failures. No newmodel/train/testcalls, no mainmerge.

- **2026-11-24T02:00:28+07:00 — current:** 67source/70profiles,44strict,27v3silver prototypes; finalselected0. Five AIDev trials terminal (3supported/2notconfirmed), no model.163tests162pass/1skip. **Live11080:** stable train-only V4 calibration. Prior calibration disqualified for source hot-edit provenance, preserved. **Next:** finish11080; freeze before heldout syntax review if assertions pass; first trial pinned GPL3 license-resolved source; resume17heldout+86train serially.

- **2026-11-23T19:28:54+07:00 — current:** 62source/65profiles,41strict,27uniform v3 silver candidates; first actual syntax from AIDev local compilation.160tests159pass/1skip. **Live95729:**pin6AIDev source candidates (metadata20terminal); no Docker/model.14776 clean boundary stop(exit1BudgetStop),46070compiled source and36370review terminal0. **Next:** finish95729; inspect/freezecandidate plans, compile trials; train-only function-header retrieval investigation before heldout syntax exports; resume17heldout+86train. Newcode supports separate owned harness and reviewed unparseable function, no generator use. Class/support/input-function coverage still insufficient; finalselected0, no3B/train/new7B.

- **2026-11-23T18:45:34+07:00 — current:** 57source/60profiles, 37strict,26reviewed v3 candidates; finalselected0. **Worker14776live:**23heldout then86remaining train, log.cache/dataset-v2-heldout-then-wave2-live.txt. Metadata77026/review80484terminal0.155tests154pass/1skip; code GitPython milestone pushed9e4ff61. **Next:** follow14776; broaden cohorts and real rare classes. All-role upper bounds628/155/163 are before curation, so keep targets700/150/150, no double-countedv1. New heldout recovery requires separate versioned policy; no existing role or retrieval changes.

- **2026-11-23T18:35:35+07:00 — current v2:** 55 source identities/58 profiles, 36 strict, 22reviewed v3 candidates; finalselected0. GitPython946 r1 strict with original upstream/local references, eighth strict train repo.155tests154pass/1skip. **Live77026:**8pip metadata probes, no Docker/model.91773 clean exit0 at56terminal profiles;11867 refused incomplete parent before side effects. **Next:** finish77026, run prepared train review helper, then23heldout and remaining86wave2 profiles serially. No extra correction for GitPython/Youtube.

- **2026-11-23T18:08:34+07:00 — current v2:** 46 unique source cases/48 profiles, 29 strict reproductions; 18 reviewed v3 candidates, final selected0. Requests6028 correction passed; old raw verdict retained. Worker91773 resumes unfinished114-case wave2, log.cache/dataset-v2-wave2-resume-20261123-live.txt.153tests152pass/1skip. **Next: follow91773 and review saved strict results; expand source cohorts/rare classes.** Do not edit live runner, replay trials, reset budgets or call3B/train.

- **23/11 13:54+07 — tiếp tục từ đây:** worker **54676** đang tiếp tục wave2;71523đã dừng sạch ở ranh giới case,8case xong được bỏ qua/106còn lại, không replay hoặc resetcap.30attempts/20strict,16uniform-v3silvercandidates; finalselected0. Guard full scan tại admission/build/base-test/fixed-test; metadata subcommands vẫn kiểm tra time/free/spec.144tests143pass/1skip; thực nghiệm case đầu sau chuyển89s, trước đó median257.5s trên8casekhác. **Next: follow54676 và review kết quả; chuẩn bị nguồn bổ sung vì capacity train hiện tại chỉ626/700; upstreamtest youtube-dl23199đã khôi phục và so blob, còn cần append-onlyrepo roles/local-test policy/recipe trước chạy.**5caseheld-out mới đãfreeze nhưng chưa chạy. Không sửa multicase khiworkeractive, không đổi retrieval theoheldout hoặc tự chạy3B/train.

- **23/11 13:25+07 — điểm tiếp tục v2:** worker71523đang chạy114case/7repo (wave2-interleaved), followđúnghandle;45769held-out và23771calibration đãterminal.23attempts/14strict,12uniformv3candidateexports; finalselected0. Inputprotocolv3đãfreeze13:19trướcheld-outcausalreview,50traincoverage16/50cảhai/no regression. Seaborn3276giữcandidate, xarray3812loại feature-only dù strictpass. **Next: follow71523, reviewcase mới; mở rộng held-out/rare-class recipe; không đổi retrieval theo held-out hoặc sửa runner đanglive.** Fulltarget/quota/budget giữ nguyên. Xem snapshot thay vì các checkpoint13:14trở về trước dưới đây.

- **23/11 13:14+07:**20sourceattempts/12strict,11train đã review/exportprototype; seaborn validation strictpass, xarray đang chạy **45769**. **23771** tokenizercalibration50train đang chạy(last41), không weights/inference. **Next cụ thể: follow hai handle tới terminal; chốt retrieval từ train calibration, bắt đầu plan114case/7repo `dataset-v2-wave2-interleaved.json` đãfreeze sau khi Dockerworkerterminal, không chạy trùng.**142tests141pass/1skip; reference-free export hook đã kiểm tra, v1default/lock/raw giữ nguyên. AIDev2198excluded do heavy/autoinstallconftest, screeningreceipt đãghi. Dataset v2 chưa khóa, target/quota không giảm.

- **23/11 mới nhất:** wave51624 terminalexit0, cộng dồn18case mới/11strict/11seedpass;7prototype silver (3pydicom+4pvlib), finalv2selected vẫn0. [Review pvlib](dataset-v2-new-data-review.md) đã có code→hành vi→log/hash, human/goldpending. LICENSE.md/Apache support và142tests141pass/1skip đạt. **Worker45769 đang chạy held-out plan2case, seaborn validation đã bắt đầu. Next: follow45769, không chạy trùng; chuẩn bị wave rộng hơn và AIDev admission, freeze retrieval trước held-out export.** Snapshot đã sửa các trường stale; v1.1 vẫn đãpublish, không đổi raw/lock/lineage.

- **23/11 current:** follow51624(live),3real silver prototypes đã export;8train tokenizer preflight cho balancedretrievalv3 coverage3/8→4/8, chưa freeze/chưa inference.141tests140pass/1skip. Hai recipe held-out xarray/seaborn chuẩn bị, cần Apache/LICENSE.md support sau worker terminal. AIDevPR2198 syntax candidate có provenance khớp và test upstream; cần role-lock/recipe trước chạy. **Next: không sửa runner đang live; hoàn tất51624 rồi license support/test, held-out+AIDev lô tiếp và tiếp tục collection.**

- **23/11 Git/worker mới nhất:** gói351mẫu v1.1 đã pushcodex tại9f44bd9, main giữ289ddea. Đã verify archive từ chínhcommit ở đường dẫn khác. **Wave1 đang chạy session51624**,16case mới/4repo, log.cache/dataset-v2-wave1-live.txt; followđúnghandle, không duplicate. Lô60402đãterminal. V2vẫn chưa đạt count/class/repo gates; tiếp tục real collection, held-out recipes và uniformretrieval.

- **23/11 — lô đầu đã kết thúc:**2case mới thử,1strict/seedpass(pydicom1256),1không đạt(pvlib1154fixed còn lỗi toleranceAOI ngoài targetrepair). Pydicom đã có prototype silver, chưa tính vào final v2. [Gói Git v1.1](../research-data/README.md) đủ351mẫu/~15.23MB,1053input/reference/assessment byte-identical, licenses/notices/provenance và relocationcheck đạt.138tests137pass/1skip. **Next: commit/push milestone lên codex; mở rộng recipe/tái hiện và retrieval đồng nhất; không merge main, không đánh dấu goal đủ1.700mẫu.** Worker60402đãterminal, các dòng live bên dưới là lịch sử.

- **23/11 — lô tái hiện v2 đầu tiên đang chạy:** session60402, log.cache/dataset-v2-first-batch-live.txt, plan dataset-v2-first-recipes-ready.json. Firstcase pydicom1256, sau đópvlib1154; không mở worker trùng. Review50real/30synthetic xong:1270hash/77retain/3quarantinev2, xem[review](dataset-v2-development-review.md); user/goldpending,v1unchanged.138tests137pass/1skip trước chạy. **Next: poll60402 đến terminal, đọc evidence mới rồi mở rộng recipe; publication attribution vẫn cần hoàn thiện.**

- **23/11 checkpoint mới nhất:** baseline đã xong, helper15798exit0; giữ charge các lần đo trước, không reset48h. Đã khóa [SWE source roles](../data-manifests/dataset-v2-source-roles.json):2264ứng viên/17repo,856train/1043validation/365test; chưa phải mẫu tái hiện đạt.75v1held-out bị loại; Astropy development không được held-out. Worklist50real/30synthetic có hash khớp; **next: đọc code/patch/log để hoàn tất causal review, attribution publication và recipe từng case trước lô tái hiện đầu**. Execution vẫn disabled. Các dòng baseline-live phía dưới là lịch sử.

- **23/11 preflight mới nhất:**137softwaretests136pass/1skip; study guard đã triển khai/kiểm thử. Ollama portable đã bật nền,7B digest khớp,0inference. Portable metadata-safe351mẫu giữ nguyên input/reference, bỏ101trường Modelfile lộ đường dẫn cá nhân, truy vết hash metadata gốc; notice/license audit chưa hoàn tất. **Baseline helper đang chạy, session27229**: phải poll đúng handle, chưa gọi stage mới. Sau đó review development50/30 và freeze source roles; chưa thu thêm real/synthetic, goal chưa đạt.

  Dataset v2 tiếp tục: audit giấy phép351mẫu đã đối chiếu hash,9repo/28license variants; notice/header và102home-path findings còn cần rà.3portable/publication tests pass. Study riêng đã tạo qua.cache/dataset-v2-active.json, charge chuẩn bị300s bảo thủ; execution chưa mở vì guards/artifact baseline/roles/digest còn pending. Docker elevated probe đạt. Metadata khả thi đã rà offline, chưa chốt repo roles. Next: hoàn thiện publication audit và budget guard, rồi review50real/30synthetic và source-role freeze.

- **23/11 — goal dataset v2 active:** [kế hoạch đã duyệt](dataset-v2-plan.md), [spec](../data-manifests/dataset-v2.json), [snapshot](../data-manifests/dataset-v2-status.json). A0: khôi phục Git từ checkout đã chuyển D:/GitHub thành công. A1 doing: portable staging351mẫu giữ nguyên bytes/hash, kiểm tra relocation đạt;2test mới pass. Chưa publish, chưa audit đầy đủ license/privacy. **Tiếp theo:** hoàn thiện attribution/giấy phép và kiểm tra gói, khởi tạo budget ledger/storage baseline trước thu thập, sau đó review development50real/30synthetic và sàng lọc/khóa repo roles. Goal chưa đạt; không train/3B/test model, không merge main.

- **13/11 — W6-04 `done` (bộ tài liệu giữa kỳ):** [Tài liệu và hướng dẫn](midterm/README.md), outputtại`output/midterm/`:24slidechính+4backupHUST4:3,cónotes20phút; reportLaTeX11trangnộidung/14tổng; cheatsheet1A4; ghi chú6trang vàsourcezip. Đã render/đối chiếu số liệu,template/media vàhashhai ví dụ train; không model/train/Docker/testlại/Gitpush. **Tiếp theo: người dùng điền thông tin bìa, review/tập trình bày và trao đổi phần kiến thức còn thiếu.** Các checkpoint thực nghiệm giữ nguyên, không tự bắt đầu nghiên cứu mới.

  Bổ sung theo yêu cầu: [lời thuyết trình đầy đủ](midterm/talk-script.md), PDF/Markdown ở `output/midterm/loi-thuyet-trinh.*`; mốc24slide tổng1200s,4phần dựphòng riêng. Thời gian là dự kiến, chưa nói thử đo thực tế; slide/kết quả không đổi.

  Báo cáo PDF đã điền Nguyễn Hoàng Kiên — 20250735E và bỏ các dòng ngày cập nhật số liệu trên bìa/header; source LaTeX và archive đã đồng bộ. Bìa slide chưa đổi.

  Theo yêu cầu tiếp theo, báo cáo dùng tên hiển thị M1 cho baseline prompt-only, bỏ đoạn bàn về thay đổi prompt. Giữ nguyên bảng số liệu, danh tính run và cấu hình/evidence đã khóa; không đổi các đầu ra khác.

  Bàn giao Git hoàn tất 13/11: giữ stash dự phòng, kiểm thử lại132tests (131pass/1skip), commit/push toàn bộ phần continuation/evaluation/tài liệu và đồng bộ main. Đã xác nhận remote main/codex cùng780300f trước commit ghi nhận bàn giao; hai worktree sạch. Dataset/model/raw runs không đưa lên Git; task tiếp theo vẫn là review/tập trình bày.

- **13/11 — ba phần evaluation đã hoàn tất:** [validation](evaluation-validation.md), [test/cost](evaluation-results.md), [phân tích lỗi/synthetic](evaluation-error-analysis.md). Run `evaluation-20261112T210848574175Z`, một trial38realtest;37+114=151request mới finished, giữ nguyên checkpointparent104 và parser. M1-P2 ghi rõ prompt mới. M2/M5accuracy22/38vs24/38, jointcùng4/38; silver/goldpending. [Receipt](evidence/dataset-v1-progress/evaluation-integrity-20261113.json);132softwaretests:131pass/1skip. **Task kế tiếp: W6-04 `waiting_user` — bàn phạm vi slide/báo cáo bảo vệ giữa kỳ.** Không tự chấm lại test, chọn lại model từ test, train/generate/Docker/push. Targetmatched175 và ablation chưa thực hiện vẫn chưa hoàn tất; các checkpoint cũ bên dưới giữ lịch sử.

- **13/11 — continuation đã hoàn tất:** M2child183346đạt220updates/10epochs, M5child192802đạt350updates/10epochs; exposures/hash/reload đạt. Cảhai chọnparent104 vì joint không tăng; Macro-F1epoch10 giảm. [Evidence](evidence/dataset-v1-progress/continuation-validation-complete-20261113.json). **Task kế tiếp:** hoàn thiện giải trình M1formatinvalid và khóa lựa chọn, chuẩn bị để người dùng chấm38realtest bằng lệnh riêng; không tự mởtest hoặc tăngepochs. Sau đó W6-03phân tích lỗi/chi phí và W6-04báo cáo. Các checkpoint setup/waiting_user phía dưới giữ lịch sử, đã được mốc này thay thế.

- **Continuation v1.2 setup hoàn tất 13/11:** [protocol](experiment-protocol-v1.2.md), [lệnh continue/resume](training-runbook.md#tiếp-tục-m2m5-đến-tổng-10-epoch), manifest ghim parent104. M2 thêm116updates→220, M5 thêm246→350; cùng tổng10epoch, LRcontinuation2e-5,3h/model. Full123tests:122pass/1skip; cả hai Check aliases pass, chưa tạo study hoặc gọi model. **Task kế tiếp `waiting_user`: người dùng tự chạy `train.ps1 M2 -Continue`, rồi M5; resume dùng `-Continue -Resume CHILD_RUN_ID`.** Giữ các kết quả pilot bên dưới; không tự train, test cuối hoặc push. Đề xuất fresh-base/176 cũ bị phương án continuation đã duyệt thay thế.

- **Checkpoint 13/11 lúc00:39:** bốn model đã hoàn tất validation; M5 finished00:36:59, chọn104/reload/hash đạt. [Bảng cuối](results.md): M2F1 .3515/joint4/37; M5F1 .4060/joint5/37. **Task kế tiếp: chốt ngân sách học tiếp hoặc khóa pilot trước finaltest**. Đề xuất176updates mỗi SFT từ cùngbase (M2≈8epochs/M5≈5,03) mới là tư vấn, chưa duyệt/thực thi, không sửa protocol/cap104. Cần xử lý cách diễn giải M1formatinvalid và hạn chế retrieval/lớp trước kết luận; test cuối chưa mở.

- **Checkpoint 13/11 lúc00:32:** đã đối chiếu [điểm validation bốn model](results.md), cùng37mẫu/prompt hashes, tính lại khớp. M5 đangrunning, step52 là tạm thời; chưa có kết quả chọn checkpoint cuối/reload. M1 strictJSONinvalid37/37 (raw đều Markdown-fenced), cần giải thích yếu tố format khi so SFT, không tự sửa parser/điểm. **Task kế tiếp: kiểm tra M5 hoàn tất rồi tổng hợp W5-04 trước final test**; không gọi lại model để kiểm tra điểm. [Evidence](evidence/dataset-v1-progress/validation-comparison-20261113.json).

- **Checkpoint 21:30 ngày 12/11:** M0/M1 validation hoàn tất; M2 `learning-m2-20261112T135209594691Z` có training_finished21:29:06,104updates≈4,73epochs, chọn checkpoint104, reload/hash đạt. Validation37: accuracy28/37, Macro-F1 .3515, functionTop1 5/37, jointTop1 4/37. **Task kế tiếp: người dùng chạy M5**, chưa mở finaltest hoặc tăng ngân sách; M5 chưa có fit operation tại lần kiểm tra. [Evidence M2](evidence/dataset-v1-progress/m2-validation-20261112.json).

- **Cập nhật 20:37 ngày 12/11:** người dùng đã chạy M0, run `learning-m0-20261112T133340821343Z` có `validation_finished`. Sửa cảnh báo tokenizer ở bước đếm raw log, không đổi prompt/crop/hyperparameter, không chạy lại M0. 16 kiểm thử liên quan pass; [đối chiếu prompt thật](evidence/dataset-v1-progress/tokenizer-warning-fix-20261112.json). Task tiếp theo vẫn do người dùng bắt đầu: M1 và smoke M2, rồi hai SFT theo [runbook](training-runbook.md); chưa mở final test.

- **Bàn giao mới nhất — setup pilot v1.1 hoàn tất, chưa chạy model:** người dùng muốn tự gọi từng lệnh M0/M1/M2/M5. [Protocol v1.1](experiment-protocol-v1.1.md), [manifest](../data-manifests/training-v1.1.json), [runbook](training-runbook.md), [readiness](evidence/dataset-v1-progress/manual-training-readiness-20261112.json) và [kiểm thử 116: 115 pass/1 skip](evidence/dataset-v1-progress/software-tests-manual-v11-final.txt). Dataset 250 real + 101 synthetic đã khóa riêng; không đổi số liệu, target/cap/unknown của vòng v1.0. Không gọi model, smoke hoặc Docker trong lượt setup.
- **Task kế tiếp cụ thể: `waiting_user` — người dùng chạy `.\scripts\train.ps1 -Check`, rồi M0/M1 và smoke M2 trước hai SFT dài khi sẵn sàng.** Chỉ hỗ trợ từ run/log thật sau khi có lệnh; không tự bắt đầu train. Study thủ công chưa tạo, không có calendar cutoff, cap cộng dồn giữ hai giờ mỗi SFT/evaluation; xem protocol mới. Goal v1.0 vẫn thiếu 74 synthetic và chưa hoàn tất.
- **Bàn giao Git:** code setup đã push tại `c0acbcc` trên `origin/codex/w1-review-skill`, chưa merge main. Pull chỉ mang code/tài liệu; runtime/data/model nằm local, lock ghim worktree đã chuẩn bị như [runbook](training-runbook.md).

### Checkpoint vòng thu thập v1.0 và lịch sử phát triển

- **Goal thực thi đã được duyệt ngày 12/11:** [protocol dataset v1/SFT](experiment-protocol.md) khóa mục tiêu 250 real, synthetic bằng real train, M0/M1/M2/M5 và thời hạn 13/11 02:19:29 +07. Điều này thay điểm dừng lập plan trước đó; W2-04 đang triển khai split/lineage, W4/W5 chỉ hoàn tất khi đủ gate và artifact thật. Run hiện hành tham chiếu qua `.cache/active-experiment.json`.

- **Checkpoint thực thi:** 2026-11-12T19:30:07+07:00: chọn250real silver(175train/37validation/38test) từ265real đã rà;105synthetic export,101sau loại trừ cuối, thiếu74/175. Tổng372lời gọi7B/197lượt đạt runner. Software106:105pass/1skip. M0/M1/M2/M5 nghiên cứu chưa chạy; data gate chưa đạt.
- **Điểm dừng v1.0:** đã bàn giao [kết quả thật](results.md) và phần thiếu 74 synthetic. Group review partial351 đã xong; matched175 và lock theo v1.0 chưa đạt. Không tăng cap/replay unknown hoặc báo mục tiêu cũ đã hoàn tất. Pilot v1.1 được người dùng yêu cầu sau đó có gate/lock riêng; muốn tiếp tục sinh vẫn cần quyết định ngân sách/thí nghiệm tiếp theo.


- **Mốc lập kế hoạch lịch sử:** [phiên thảo luận](planning-session-2026-11-12.md) giữ các lựa chọn và câu hỏi trước phê duyệt. Điểm dừng khi đó đã được goal thực thi thay thế; không dùng đoạn lịch sử này để dừng runtime hiện tại.
- **Phạm vi đang thực thi:** 250 tình huống real đủ điều kiện; phân loại nguyên nhân và file/hàm đều là nhiệm vụ chính. Protocol hiện hành thay các quota 60 real, 18–36 synthetic và 120 request cũ. Đây là mục tiêu, chưa phải số thực đạt.

- **Báo cáo đã gom:** [tổng kết phát triển](development-summary.md) và [review dữ liệu](data-review.md) là hai tài liệu chính, chia W1/đợt 01/đợt 02. Sáu đường dẫn cũ giữ chỉ dẫn/anchor. Đã kiểm tra 320 liên kết/anchor, giữ 44 anchor cũ và hash 2.518 file được bảo vệ. Đây là cập nhật tài liệu; W2-04 `doing`, W3-03 `doing` sau khi duyệt kiến nghị giữ/loại, gold/training vẫn pending.

- **Đợt 02 hoàn tất thêm dữ liệu:** [tổng kết](development-summary.md#expansion-02), [review](data-review.md#expansion-02). 8 case nguồn mới + 2 profile hiệu chỉnh, 15 lượt 7B, 11 đạt runner/11 hash khác byte; 1 syntax-violation phải xét riêng khi curate. Cộng hai đợt: 17 case nguồn đã thử/10 repo, 36 lượt, 17 đạt runner/14 hash khác byte. Gold/training vẫn pending.
- **W2-04 đã có đầu ra trung gian:** [development-groups-v1.json](../data-manifests/development-groups-v1.json) và module audit chỉ đọc nhận diện repo/shared-commit groups, exact duplicates và lexical-edit suggestions. 40 source records/42 profile records không có nghĩa 42 case nguồn; chưa có split cuối.

- **Đợt mở rộng 01 đã chạy xong:** [tổng kết](development-summary.md#expansion-01), [review](data-review.md#expansion-01), [registry](../data-manifests/expansion-01.json). Sàng lọc 20, thử 9 case/6 repo, 7 seed pass, gọi 21 lượt 7B, 6 lượt đạt thực thi nhưng chỉ 3 candidate khác byte. Active time được batch ghi nhận 456,233s; integrity image thêm 3,937s. Mẫu số 27 lượt yêu cầu, 6 chưa chạy; gold/training pending, toàn bộ development. W1 không chạy lại.

- **Công cụ hỗ trợ đã tạo và áp dụng:** [skill ci-data-review](../.agents/skills/ci-data-review/SKILL.md) hướng dẫn agent phân tích kỹ thuật và giải thích evidence cho người dùng review; metadata cho phép dùng theo ngữ cảnh hoặc gọi `$ci-data-review`. Kết quả áp dụng cho ba lượt 7B nằm trong bản rà R2; skill không tự phê duyệt dữ liệu. Người dùng đã đồng ý ba kiến nghị; W1-03 `done` ở phạm vi review kết luận/giữ-loại, các trường nhãn gold/training vẫn pending. Kiểm tra skill được ghi riêng trong agent-log.
- **Task kế tiếp: W2-04 (`doing`) — hoàn thiện nhóm/trùng lặp và vai trò split trước vòng train.** W2-01/02 đủ dùng cho development; W2-03 đã có registry và pilot thật. [Review mở rộng](data-review.md#xac-nhan-expansion-01-02) đã được người dùng đồng ý kết luận/kiến nghị giữ-loại hai đợt; chưa duyệt gold/training. Người dùng đã đồng ý ba kết luận/kiến nghị W1-03 qua chat; ghi nhận tại bảng xác nhận trong bản review. Phần W2 development đã được triển khai trong đợt mở rộng được người dùng yêu cầu sau bàn giao Git W1. [Bản rà R2 bằng ci-data-review](data-review.md#w1) giải thích code → hành vi → log, độ chắc chắn và kiến nghị: loại 01 khỏi tập synthetic-failure, giữ 02/03 như ứng viên lỗi API/type và logic có bằng chứng. Phần kết luận/giữ-loại đã được người dùng đồng ý; nhãn/vị trí xác nhận và training approval vẫn pending. Comment vi phạm prompt nhưng leakage chỉ là rủi ro có điều kiện khi input 3B chưa chốt.
- W1-01 hiệu chỉnh vai trò đã xong: chỉ 7B sinh, 3B chẩn đoán ở giai đoạn sau; 31 host tests pass, một Docker integration test bỏ qua có chủ đích. Không chạy lại model/pilot. [Tổng kết W1-04](development-summary.md#w1) hoàn tất; W1-03 đã hoàn tất review kết luận; không coi dữ liệu đã được duyệt gold/training khi các trường tương ứng còn pending.
- Pilot PC đã chạy: properr head pass hai test; log nghiệm thu cũ có 22 kiểm thử phần mềm pass. 7B đạt kiểm chứng thực thi 2/3. Đây chưa phải số mẫu được duyệt để train; 3B chẩn đoán chưa chạy. Model phụ đã bỏ khỏi cấu hình/workflow, không tải/gọi/chạy/rà tiếp; evidence lịch sử giữ nguyên.
- Run 7B W1 đã rà và được người dùng đồng ý kiến nghị: `generate-20261029T054921315491Z`. [Evidence đã commit](evidence/target-pc/README.md); raw run/ZIP nằm local, không đi theo Git clone. Nếu thiếu raw artifacts, khôi phục archive phù hợp hoặc yêu cầu cung cấp; không dựng lại output bằng tay.
- Không tải lại model/chạy lại pilot chỉ để cập nhật tài liệu. Giữ nguyên kết quả vòng đầu, kể cả các lượt bị loại.

## Nguồn dữ liệu dự kiến: AIDev và SWE-bench

Phạm vi nguồn giữ theo [báo cáo nghiên cứu §4](reference/00_bao_cao_dinh_huong_nghien_cuu.md): **AIDev/AIDev-pop và subset SWE-bench phù hợp**. W1 mới triển khai case properr từ AIDev; việc roadmap trước đó chỉ nhắc AIDev là thiếu chi tiết, không phải quyết định loại SWE-bench.

| Nguồn | Phần tận dụng | Phần cần chuẩn bị cho nhiệm vụ chẩn đoán |
|---|---|---|
| AIDev/AIDev-pop | PR, repo/commit và metadata agent; dữ liệu chi tiết tùy subset | Tái hiện/log, nguyên nhân/vị trí và nhãn được rà; metadata PR không chứng minh ai gây lỗi |
| SWE-bench, subset phù hợp (cân nhắc Lite/Verified) | Repo/base commit, mô tả vấn đề, gold solution patch, test patch, FAIL_TO_PASS và PASS_TO_PASS | Chọn task phù hợp, tái hiện và lưu log; ánh xạ taxonomy/vị trí kèm evidence và người duyệt. Chưa chọn subset cuối hoặc tích hợp harness |

SWE-bench có **đáp án sửa lỗi và các test mục tiêu**, giúp giảm công thu thập/kiểm chứng. Nó không cung cấp sẵn mọi nhãn chẩn đoán của đồ án: loại lỗi theo taxonomy riêng, dòng nguyên nhân đã xác nhận hoặc provenance người–agent. Các dòng trong patch là nơi sửa, không tự động là toàn bộ dòng gây lỗi. Không đưa gold patch vào input như diff gây lỗi; giữ nó ở phần tham chiếu/đáp án khi chấm hoặc review. [Cấu trúc nguồn chính thức](https://www.swebench.com/SWE-bench/guides/datasets/).

W2-03 chọn case và ghi nguồn/revision; W2-04 chốt vai trò train/validation/test theo nhóm và rà trùng giữa hai nguồn. Nếu giữ benchmark ngoài với split gốc, không lấy các instance đó làm seed sinh hoặc dữ liệu train. Nếu tự chia subset, công bố protocol riêng. Mẫu `astropy__astropy-12907` đã được đọc trong báo cáo nghiên cứu thuộc phần phát triển, không dùng để khẳng định test độc lập chưa từng xem. Đã chạy năm case SWE Lite dev trong đợt mở rộng 01; nhãn chẩn đoán chính thức mới vẫn pending.

## Tuần 1 — Hoàn tất demo và rà chất lượng pilot

| ID | Trạng thái | Việc làm theo thứ tự | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|
| W1-01 | done | Hiệu chỉnh theo quyết định mới: 7B sinh duy nhất, 3B chẩn đoán; demo một generator và giữ evidence cũ | CLI/config/session/report: 31 host tests pass, một Docker test skip; 358 file evidence/case giữ nguyên hash. Không gọi lại model. [Architecture](architecture.md) |
| W1-02 | done | Tái hiện properr và giữ pilot PC đã chạy như evidence lịch sử; không chạy lại khi đổi phạm vi | [PC evidence](evidence/target-pc/README.md): log nghiệm thu cũ 22 tests pass; 7B ba lượt, 2/3 đạt thực thi; không tự gán gold hoặc sửa artifact lịch sử |
| W1-03 | done | Đã áp dụng ci-data-review, đối chiếu source/test/candidate hash và 15 bộ stage JSON/JUnit của ba lượt 7B; giải thích cơ chế và độ chắc chắn. Không gọi model/Docker/test | [Review W1](data-review.md#w1) R2: 01 không gây lỗi test; 02 TypeError do dùng method như số; 03 sai hệ số; kiến nghị sử dụng có điều kiện, leakage chưa chốt khi input chưa rõ. Người dùng đã đồng ý loại 01, giữ 02/03 làm ứng viên và các giải thích tương ứng; nhãn gold/vị trí theo schema/training vẫn pending |
| W1-04 | done | Tổng hợp demo 7B từ số đo thật và vấn đề chất lượng; dựa bản review W1-03 | [Tổng kết W1](development-summary.md#w1): ba lượt, 2/3 đạt thực thi, tổng giây gọi sinh 49.374, giới hạn và replay năm phút; số liệu/liên kết đã kiểm tra. Chưa tạo slide |

**Cổng G1:** artifact chạy thật có thể xem lại, kết quả không bị sửa tay, mọi lượt có trạng thái; có bảng review nêu rõ phần chưa được duyệt. Có thể chuẩn bị tuần 2 khi review còn pending, nhưng chưa coi mẫu là dữ liệu train.

## Tuần 2 — Chốt bài toán, nhãn và subset dữ liệu thật

| ID | Trạng thái | Phụ thuộc / hành động | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|
| W2-01 | done | Dựa W1-03/04 và revised-plan, định nghĩa input/output chẩn đoán cho cả AIDev và SWE-bench, thông tin được phép thấy (tách gold patch khỏi input), vai trò AI/code/người; ghi câu hỏi workflow/interceptor còn mở | [task-contract.md](task-contract.md) development v0.1: input/output review, reference fields tách riêng, unknown và các quyết định tương lai; chưa có 3B inference/training schema cuối. Không tự implement interceptor |
| W2-02 | done | Từ W2-01, lập taxonomy nhỏ và hướng dẫn gắn nhãn; phân biệt metadata/đáp án nguồn với nhãn chẩn đoán đã rà | [labeling-guide.md](labeling-guide.md) development v0.1: mô tả nhãn tạm thời, phản ví dụ, mức vị trí và thủ tục người duyệt; taxonomy cuối/gold labels vẫn pending. Không ép actor/nhãn khi nguồn không đủ |
| W2-03 | done | Chọn subset/case từ AIDev/AIDev-pop và SWE-bench theo tiêu chí có mục đích; ghim nguồn/revision và mở rộng harness từng repo; chưa tải toàn bộ dataset | [Registry expansion-01](../data-manifests/expansion-01.json): 20 screened, 9 attempted/6 repo, 6 strict-supported, 7 fixed-pass; có nguồn/revision/test recipe/license và lý do loại. Như [tổng kết](development-summary.md#expansion-01); không tuyên bố đại diện nguồn. Raw code/data ở thư mục bị ignore. Mục tiêu thăm dò 10–20 tình huống từ tài liệu nghiên cứu là dự kiến, không phải quota đã hoàn thành hoặc yêu cầu 20 repo/label |
| W2-04 | doing | Dựa registry và W2-02, xác định group id, duplicate family giữa AIDev/SWE-bench và vai trò train/validation/test trước vòng sinh mở rộng; chốt benchmark ngoài hay protocol chia subset riêng | Đang làm: registry và development-groups-v1 có 20 repo groups cho 40 nguồn đã xem, hai profile correction tách riêng; audit có exact/lexical edit duplicates và shared-commit alias evidence. Còn near-duplicate giữa nguồn và train/validation/test; tất cả case đợt 01 giữ development. Đã có protocol và repo-role plan trước thực thi dataset v1; chưa có final dataset đủ gate. properr/case đã dùng phân tích pilot thuộc phần phát triển, không gọi là test chưa từng xem. Tỷ lệ 70/15/15 chỉ là phương án, phải đối chiếu số nhóm/lớp thực tế |

**Cổng G2:** có subset thật tái hiện được, dữ liệu đủ input và nhãn được duyệt cho nhiệm vụ đã chọn; mỗi nhóm chỉ ở một split. Nếu support quá ít, giảm taxonomy/phạm vi và ghi lý do trước khi mở rộng sinh. Không dùng synthetic để che việc chưa có test thật độc lập.

## Tuần 3 — Hoàn thiện sinh và kiểm chứng trên phần phát triển

| ID | Trạng thái | Phụ thuộc / hành động | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|
| W3-01 | doing | Từ review 7B W1-03 và train groups W2-04, thiết kế vòng prompt/budget mới xử lý bug-disclosing comments và thay đổi kém hợp lý; chỉ dùng generator 7B | Đã thử v2 và single-line-site-v3 trên các cohort riêng, giữ options/seed/model 7B; v3 bỏ generator self-label, dùng static sites/test excerpts; raw requests/prompts/digests được lưu. Vẫn cần xử lý instruction drift/invalid output và chốt train groups trước vòng tiếp theo. Không ghi đè pilot đầu; không sửa output model để biến mẫu lỗi thành mẫu đạt |
| W3-02 | doing | Sinh trên seed pass của **train groups**, chạy baseline → fail ổn định → hoàn tác; mở rộng allowlist/test command theo từng repo đã cấu hình | [Đợt 01](development-summary.md#expansion-01) đã có 21 lượt development, 6 execution_verified/3 hash khác byte. Đây là pilot được người dùng cho phép trước split cuối, chưa phải vòng train groups; tests giữ nguyên, container không mạng và có giới hạn. Lỗi JSON/build/timeout/không làm test fail được giữ trong tổng lượt |
| W3-03 | doing | Rà nhãn, vị trí, hợp lý và trùng lặp; phân biệt kiểm chứng thực thi với toàn bộ tiêu chí dùng để train | [Review đợt 01](data-review.md#expansion-01) và [đợt 02](data-review.md#expansion-02) hoàn tất phân tích kỹ thuật; 14 hash khác byte đạt runner, có một syntax/prompt violation và marker-plausibility cần curation. Người dùng đã đồng ý kết luận/kiến nghị giữ-loại: giữ ứng viên development, loại syntax-violation khỏi subset v3 valid-Python và giữ marker/offset để phân tích development, chưa train. [Xác nhận](data-review.md#xac-nhan-expansion-01-02). Còn hoàn thiện nhãn/vị trí/curation sau W2-04; raw review stubs, formal labels và training eligibility vẫn pending, chưa đủ đóng task |

**Cổng G3:** giao thức tái lập được, ứng viên đủ evidence và bộ tiêu chí nhận/loại được ghi rõ. Không kết luận khả năng sinh hoặc chẩn đoán tổng quát từ một case hay tỷ lệ thực thi 2/3 của 7B.

## Tuần 4 — Khóa protocol và đóng gói dataset

| ID | Trạng thái | Phụ thuộc / hành động | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|
| W4-01 | done (pilot v1.1) | Chốt protocol dựa phần phát triển W2/3: nhiệm vụ, splits, nhãn, model chẩn đoán, metric, ngân sách, seeds và cấu hình ưu tiên | [Protocol v1.1](experiment-protocol-v1.1.md), cấu hình seed/context/update và quyết định study thủ công. V1.0 giữ nguyên; chỉ real-only/real+synthetic được chuẩn bị, chưa có pass+fail ablation |
| W4-02 | done (pilot v1.1); blocked (target v1.0) | Đóng gói real train/validation/test và synthetic từ train groups theo schema thống nhất | [Manifest v1.1](../data-manifests/training-v1.1.json) ghim lock 351, provenance/hash/group review và 175/37/38 real + 101 synthetic. Matched-175 v1.0 vẫn thiếu 74; không đóng goal cũ. Raw/cache/model ngoài Git |
| W4-03 | done (lựa chọn pilot) | Kiểm tra leakage, near-duplicate, nhãn pending, trường đáp án lộ trong input và tính đầy đủ evidence | Deep audit 352 → subset 351 sau semantic dedup, review ràng buộc hash, không giao repo/group hoặc exact duplicates giữa splits; gold pending, silver dùng trong pilot có ghi rõ. [Readiness](evidence/dataset-v1-progress/manual-training-readiness-20261112.json); không lặp deep scan khi setup |

**Cổng G4:** dataset/protocol được version hóa và kiểm tra tái lập. Tỷ lệ/chia tập/filter không đổi vì điểm test. Cross-validation theo nhóm trong development là tùy protocol/số liệu; synthetic chỉ nằm ở phần train tương ứng của mỗi fold nếu dùng, test cuối vẫn độc lập.

## Tuần 5 — Baseline và thí nghiệm chính

| ID | Trạng thái | Phụ thuộc / hành động | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|
| W5-01 | done (pilot) | M0 TF-IDF + Logistic Regression cho **phân loại**, người dùng đã chạy | Classifier `learning-m0-20261112T133340821343Z` tái sử dụng; validation6/37,test9/38. Không localization hoặc refit. [Kết quả](evaluation-results.md) |
| W5-02 | done (pilot) | M1 prompt-only, giữ kết quả cũ và lượt M1-P2 được duyệt riêng | M1 cũ37/37fencedJSON bị strictparser từ chối. M1-P2 **prompt mới**, cùng usercode/log; validation29/37,test16/38, invalid1/37và8/38. Không normalize response. [Giải trình](evaluation-validation.md) |
| W5-03 | done (pilot) | M2/M5 parent và continuation do người dùng chạy | Parent104 và child đến220/350updates đều hoàn tất; cảhai chọnparent104, reload/hash đạt. [Evidence continuation](evidence/dataset-v1-progress/continuation-validation-complete-20261113.json); chỉ adapter đã chọn được test |
| W5-04 | done (pilot evaluation v1) | Chốt validation, giải trình format M1 và phân biệt best/epoch10 | [Bảng validation](evaluation-validation.md), [manifest](../data-manifests/evaluation-v1.json). M2/M5 giữparent104 dù child10epoch; M1-P2 không làm đổi selection. Prompt khác nhau ghi rõ, strictparser và nhãn silver giữ nguyên |

**Cổng G5:** có baseline thật và cấu hình cuối truy vết được. Chỉ nói tác dụng fine-tuning/synthetic khi đối chứng tương ứng tồn tại; hai lượt 7B đạt thực thi hiện tại chưa đủ thay thế dataset huấn luyện và chưa được duyệt để train.

## Tuần 6 — Đối chứng bổ sung, đánh giá và báo cáo

| ID | Trạng thái | Phụ thuộc / hành động | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|
| W6-01 | todo | Thực hiện M3/M4 và fail-only/pass+fail theo protocol/tài nguyên; đánh dấu deferred kèm lý do nếu chưa thể | Bảng ablation có task/input/model/split/ngân sách tương ứng. M4 vẫn có thực thi/log; khác ở xác minh nhãn/lọc đầy đủ, không trộn mẫu thiếu an toàn hoặc thiếu input vào train |
| W6-02 | done (pilot evaluation v1) | Khóa trước suy luận, test một lần trên cùng38real | Run `evaluation-20261112T210848574175Z` giữ strictparser/checkpoint104/cohort và prompt riêng;114testrequest finished. [Bảng đầy đủ](evaluation-results.md), [receipt](evidence/dataset-v1-progress/evaluation-integrity-20261113.json). Không chấm checkpoint khác; silver, không phải gold benchmark |
| W6-03 | done (pilot evaluation v1) | Phân tích lỗi và hiệu quả synthetic, parent+continuation cost | [Phân tích](evaluation-error-analysis.md):38case paired/format/retrieval/hash,8chuỗi causal chi tiết; M5 thắng4/thua2 về class, jointthắng1/thua1. M2/M5cost4387/6324s; không quy nhân quả từ một seed hoặc đổi nhãn sau test. M3/M4 và các ablation chưa làm vẫn riêng W6-01 |
| W6-04 | done (giữa kỳ) | Bộ tài liệu theo kế hoạch đã duyệt, chờ người dùng review/tập trình bày | [Source/readme](midterm/README.md);28slide(24+4),notes1200s,reportLaTeX11trangchính/14tổng,cheatsheet1A4,ghi chú6trang,PDF/PPTX/sourcezip. Render,16bảngnative,9template-media và37rawhashhai ví dụđạt; nhãnsilver,khôngthínghiệmlại/push. Báo cáo cuối kỳ và cácablation chưa nằm trong mốc này |

**Cổng G6:** các kết luận đều trỏ được đến thí nghiệm/evidence; hạn chế và phần chưa làm được ghi công khai. M6 sinh cho lớp hiếm, model chẩn đoán bổ sung và interceptor không mặc định là việc đã triển khai.

## Quy tắc bàn giao cuối mỗi phiên

- Ghi task ID, file/run/config đã tạo, kiểm tra pass/fail, lỗi gặp và điều kiện còn thiếu vào agent-log theo Bangkok.
- Cập nhật trạng thái task, evidence và **một task kế tiếp cụ thể** ở đầu file này; không đánh dấu cả tuần done khi còn nhãn/đối chứng chưa xong.
- Cập nhật architecture nếu thay interface/schema/protocol/runtime. Lưu quyết định nghiên cứu riêng trong protocol; không dùng nhật ký thay cho cấu hình thí nghiệm.
- Giữ raw evidence bất biến; sửa report bằng cách dựng lại từ artifact, đổi thí nghiệm bằng run/version mới. Chỉ chạy lại khi có lý do và ghi mối liên hệ với run cũ.
- Kiểm tra phù hợp với thay đổi; chỉnh Markdown không cần chạy lại model/Docker. Trước commit/push, kiểm tra diff, link, secrets và file lớn; không stage cache/weights/raw data. Không xóa stash backup đang được giữ theo yêu cầu trước.

Nguồn và thứ tự ưu tiên: yêu cầu mới nhất của người dùng → quyết định đã chốt trong protocol → [revised-plan](revised-plan.md) / [nghiên cứu §6–10](reference/00_bao_cao_dinh_huong_nghien_cuu.md) → lộ trình dự kiến này. Architecture/evidence phản ánh trạng thái thật, không suy hoàn thành từ bản kế hoạch. Khi đổi phạm vi hoặc lịch đã thống nhất, sửa roadmap và ghi lý do.

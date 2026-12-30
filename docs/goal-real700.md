# Goal: hoàn thiện 700 mẫu real v2, giảm usage Codex

Tiếp tục thu thập và tuyển chọn dữ liệu real v2 cho Synthetic Data for CI Diagnosis, mục tiêu **490 train / 105 validation / 105 test**. Dùng amendment `data-manifests/dataset-v2-real700-amendment.json`; không dùng mục tiêu 1.000 và ngân sách 48 giờ trong các plan lịch sử làm cấu hình hiện hành.

Đọc các mục mới nhất trong `docs/architecture.md`, `docs/agent-log.md`, `docs/implementation-plan.md` và checkpoint ngắn `data-manifests/dataset-v2-checkpoint.json`. Snapshot `data-manifests/dataset-v2-status.json` giữ lịch sử chi tiết, chỉ mở khi cần. Kiểm tra `scripts/collect.ps1 CampaignStatus` và đúng PID/job được lưu. Nếu controller/worker còn sống, theo dõi job đó; không khởi trùng. Nếu hàng đợi đã hết, dùng report lô trước để chuẩn bị lô tiếp, không rà lại toàn kho chỉ để lấy trạng thái.

Giữ **72 giờ thực thi máy cộng dồn**, gồm chi phí cũ, tối đa **10.000 ứng viên nguồn và 2.000 profile**; không reset budget hoặc bỏ chi phí thất bại. Các operation bị gián đoạn chỉ được đối soát bằng evidence xác thực. Dừng sớm khi đủ các cổng; nếu hết giới hạn, bàn giao phần đạt và khoảng thiếu, không tự giảm điều kiện hoặc báo đã hoàn tất.

Dùng controller Windows chạy ẩn, độc lập với Codex. Một Docker worker và tối đa hai tác vụ metadata độc lập. Dựng/tạm trên D theo cấu hình hiện hành; mỗi lô tối đa40 profile. Giữ C/D trống ít nhất20 GiB và growth tối đa100 GiB theo baseline đã khóa. Không tự xóa cache hoặc prune Docker.

Ưu tiên backlog đã sàng lọc, test tham chiếu rõ, recipe đã ổn, repo/lớp/split còn thiếu. Chuẩn hóa bộ xử lý dùng lại; hạn chế helper riêng từng case. Giữ các hold/loại/feature/contract đã có; không chạy lại profile terminal hoặc unknown. Chỉ một correction môi trường/case với bằng chứng cụ thể. Hai case khác nhau trong cùng nhóm gặp cùng lỗi hạ tầng thì ngừng cấp nhóm, giữ lỗi và chẩn đoán trước khi tiếp tục nhóm đó.

Giữ commit/source/tests/raw artifacts và input V5 đã khóa; code nguồn/candidate chỉ thực thi trong Docker cô lập. Build tối đa20phút, test5phút. Với real, kiểm failing/fixed cùng immutable harness, giữ F2P/P2P khi nguồn cung cấp. Phân biệt local smoke/import check với hồi quy ứng dụng và CI lịch sử. Không suy nhãn từ title hoặc chỉ từ tên exception.

Tự động kiểm schema/hash/provenance/JUnit/test references và chống trùng cơ học, chuẩn bị gói review theo lô. Codex đọc summary trước; rà code→hành vi→log theo ci-data-review, đào sâu lỗi mới hoặc evidence chưa rõ. Chỉ xuất V5 sau assessment phù hợp. Khi Codex vắng, worker tiếp tục phần đã sẵn và xếp hàng review; không giả đã review, không tự duyệt gold hoặc quyền dùng để train. Chưa thêm API model trả phí tự động.

Tuyển chọn ít nhất8/3/3repo theo train/validation/test; tối đa147/42/42 mẫu mỗi repo/fork family. Giữ tối thiểu30mẫu train/lớp và10mẫu ở mỗi held-out split/lớp cho syntax, dependency/configuration, API/type và logic/value. Chống trùng repo/fork/commit/semantic family, giữ vai trò split đã ghim. Không đếm nhiều test, profile hoặc retry thành nhiều case độc lập. Prototype ngoài quota giữ làm dự phòng. Gold và training eligibility tiếp tục pending.

Sau mỗi lô, cập nhật checkpoint/snapshot và báo riêng case nguồn, profile thử, strict reproduction, V5 xuất và mẫu đủ điều kiện tuyển chọn. Đo tốc độ cả toàn chuỗi lẫn riêng execution, thời gian từng bước và số lần Codex phải can thiệp. Có mốc tổng kết mỗi12giờ thực thi. Chỉ báo khi lô hoàn tất, có blocker mới hoặc quyết định ảnh hưởng dữ liệu; tránh poll/read lặp bằng lượt Codex.

Khi đủ cổng, đóng gói dataset portable có manifest/checksum/license/dataset card, kiểm tra đọc phục hồi không cần raw/Docker và giữ input/reference tách biệt. Mỗi file dưới10MiB, tổng v1.1+v2 dưới100MiB theo quy tắc hiện hành. Cập nhật roadmap/architecture/runbook/nhật ký. Không tự commit/push nếu không có ủy quyền phù hợp.

Giai đoạn này chỉ làm dữ liệu real. Không gọi7B/3B, sinh synthetic, train/SFT hoặc chấm model trên test. Không tuyên bố giảm usage hoặc tăng tốc theo tỷ lệ chưa được đo.


## Điểm tiếp tục sau bàn giao máy —30/12/2026

Đọc docs/machine-handoff.md và data-manifests/machine-handoff-20261230.json trước mọi worker mới. Backup đã upload46ZIP+3control files; chỉ mục remote khớp hash, ZIP remote restore vẫn pending. Kiểm toàn bộ46ZIP bằng scripts/verify-transfer.py --index trước phục hồi. Giữ split/ledger/budget/terminal/unknown/holds, ánh xạ đường dẫn và đối soát riêng chi phí chuyển máy; không reset ngân sách hoặc chạy lại case. Không cleanup máy nguồn trước khi phục hồi đạt. Mục tiêu700 và các cổng hiện hành giữ nguyên.

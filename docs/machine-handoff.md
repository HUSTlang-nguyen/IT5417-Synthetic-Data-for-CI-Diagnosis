# Chuyển máy và tiếp tục real v2

Mốc bàn giao 30/12/2026: **492 prototype V5 =346 train /80 validation /66 test**; chưa tuyển chọn cuối, gold và training eligibility pending. Mục tiêu vẫn490/105/105. Đây không phải hoàn thành dataset700.

## Lấy code và đọc dữ liệu ngay

Clone repository và checkout nhánh `codex/w1-review-skill`; dùng commit ghi trong biên bản bàn giao. Snapshot nhỏ trong `data-packages/real-v2-prototypes-492/` chứa nguyên byte bốn JSON mỗi mẫu, đọc được sau clone mà không cần Docker hay raw artifacts. `input.json` là log/code; reference và assessment nằm riêng.

```powershell
python scripts/verify-transfer.py --snapshot data-packages/real-v2-prototypes-492
```

## Evidence và trạng thái ngoài Git

Đích đã được người dùng chỉ định: [IT5417 Project I trên Google Drive](https://drive.google.com/drive/folders/1FtKlyub5zcUEwYYw4wU1Q1Sw9ii1k9eC). Chỉ những gói có receipt upload và kiểm tải lại mới được coi là đã sao lưu; liên kết folder không chứng minh dữ liệu đã được tải lên.

Mỗi gói ZIP có `TRANSFER-MANIFEST.json`, kích thước và SHA-256 từng file. Các prefix ánh xạ như sau:

| Prefix trong gói | Vị trí sau phục hồi |
|---|---|
| `workspace-files/` | repo mới (code, tài liệu và snapshot Git) |
| `workspace-cache/` | `.cache/` ở repo mới |
| `workspace-runs/` | `runs/` ở repo mới |
| `drive-d/` | runtime root thay cho `D:\it5417-v2` |

```powershell
python scripts/verify-transfer.py --archive <duong-dan-goi-da-tai.zip>
```

Kiểm toàn bộ46gói bằng một lệnh, dùng chỉ mục đã ghim trong Git:

```powershell
python scripts/verify-transfer.py --index data-manifests/machine-transfer-index-20261230.json --directory <thu-muc-chua-ZIP>
```

Lệnh kiểm SHA-256 từng ZIP, giải nén đọc và kiểm hash mọi payload; dừng nếu thiếu/sai gói. `workspace-files/` là bản lưu code tại commit nguồn, dùng để tham chiếu; ưu tiên checkout Git mới nhất và không ghi đè checkout đó bằng code cũ trong archive.

Kiểm từng gói trước khi giải nén vào thư mục trống. Giữ đường dẫn tương đối. Không ghi đè raw cũ, không chạy file Python từ archive để kiểm khôi phục. Chỉ mục chuyển máy ghi rõ phần nào không đóng gói; không suy rằng toàn bộ môi trường hoặc Docker image đi kèm.

Giữ dataset v1.1, pool V5, source provenance, log/JUnit, review, ledger và checkpoint thu thập. Checkpoint training cần đủ adapter, optimizer, scheduler, RNG, Trainer state và lineage; kiểm hash không chứng minh resume GPU đã đạt. Môi trường Python và Docker image có thể dựng lại. Source/build context bị loại khỏi gói phải có Git revision, patch và inventory tương ứng; kiểm evidence lịch sử có thể cần khôi phục context, không được báo là đã kiểm lại khi chưa phục hồi.

## Trước khi tiếp tục worker

1. Đọc `data-manifests/dataset-v2-real700-handoff.json`, checkpoint ngắn và ledger study `dataset-v2-20261122T190232092876Z` đã phục hồi. Giữ nguyên split, ngân sách, holds và danh sách terminal/unknown.
2. Cấu hình runtime root của máy mới. Các đường dẫn tuyệt đối trong raw manifest là lịch sử; dùng ánh xạ đọc/phục hồi, không tìm/thay toàn bộ raw JSON. Tính tương thích đường dẫn giữa hai máy phải được kiểm tra trước khi khởi worker.
3. PID/creation time từ máy cũ chỉ là lịch sử. Kiểm tra thực tế không có job đang chạy; không tự coi PID cũ là worker hiện tại. Không chạy lại terminal/unknown để tìm lại trạng thái.
4. Kiểm Python, Docker Linux containers, tài nguyên và phần ngân sách còn lại; giữ cổng≥20GiB trống, growth≤100GiB và72giờ cộng dồn. Chỉ real, không gọi model hoặc train.
5. Xử lý công việc kế tiếp đã ghi trong handoff rồi khởi một worker trên manifest đã ghim. Chưa có lệnh tự động resume sau clone; không khởi lại theo kế hoạch cũ một cách mù quáng.

## Phần code mới đã kiểm tra và phần còn lại

Hỗ trợ offline pip wheel fixture đã qua67 kiểm thử phần mềm trong Docker: hash, phạm vi nguồn, không ghi đè fixture, runner và source inspection. Lượt kiểm đầu có hai lỗi do cache fixture của bài kiểm thử ở mount chỉ đọc; lượt thứ hai cấp tmpfs riêng cho cache kiểm thử và67/67pass, không đổi cô lập runner sản phẩm.

**Chưa** tải ba wheel, chưa nghiệm thu fixture bằng môi trường runtime đầy đủ và chưa chạy case pip10459. Nhóm8functional-test candidate mới chỉ được đối chiếu metadata; không tính thành mẫu đạt. Tiếp tục phần này trên máy mới sau khi kiểm phục hồi, giữ nguyên tests và điều kiện cô lập.

Không cleanup local trong lượt bàn giao này. Chỉ dọn sau khi các gói remote đã tải lại, kiểm đủ hash, kiểm khả năng đọc và xác nhận phạm vi.

## Trạng thái publication

Bàn giao rời máy:492prototypeV5=346/80/66, finalselected0/gold/training pending. Git đã có snapshot nguyên byte và code/verifier; [Drive](https://drive.google.com/drive/folders/1FtKlyub5zcUEwYYw4wU1Q1Sw9ii1k9eC) đã báo49uploads complete:46ZIP+3control files,13.794GiB. [Receipt](evidence/machine-transfer-drive-upload.json) lưu49remote IDs;193793payload local đã giải nén kiểm hash, phủ186165file inventory. Chỉ mục tải từ Drive khớpSHA256b819a579...vớiGit; ZIP remote roundtrip còn pending, không cleanup. Packer/source workers terminal. [Hướng dẫn chuyển máy](machine-handoff.md) và [biên bản](../data-manifests/machine-handoff-20261230.json) là điểm tiếp tục. Next: tải/kiểm46gói ở máy mới, phục hồi ánh xạ/ledger/ngân sách, rồi hoàn thiện pip wheel runtime chưa nghiệm thu. Giữ toàn bộ700/72h/roles/classes/holds/source-once/raw/frozenV5; không thí nghiệm mới trong lượt bàn giao.

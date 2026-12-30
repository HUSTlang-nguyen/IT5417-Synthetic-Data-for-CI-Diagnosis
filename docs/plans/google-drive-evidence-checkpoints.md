# Google Drive cho evidence và checkpoint

Bản đề xuất để duyệt. Chưa cho phép upload, xóa local hoặc thay goal đang chạy. Page kế hoạch đã truy cập lại được; bản local là tài liệu triển khai hỗ trợ cho cùng kế hoạch.

## Kết quả cần đạt

Giảm dung lượng local sau khi có bản lưu Google Drive đã tải về, kiểm hash và kiểm đọc phục hồi. Giữ khả năng điều tra dữ liệu và tiếp tục từ checkpoint mà không phải chạy lại thí nghiệm chỉ để lấy lại evidence.

Mục tiêu real v2 giữ nguyên 490 train / 105 validation / 105 test và các cổng của amendment hiện hành. Checkpoint ngày 29/12/2026 ghi 485 prototype (343/79/63), chưa có mẫu được tuyển chọn cuối cùng; gold và training eligibility vẫn pending. Các số này là mốc đọc, không phải điều kiện để được cleanup.

```text
Lô đã kết thúc, hết người ghi
       ↓
Inventory + SHA-256 → gói có ID riêng → Google Drive
                                          ↓ tải về thư mục mới
                         kiểm từng file + đọc phục hồi
                                          ↓
                       đủ điều kiện cleanup → nhật ký xóa
```

## Phân bổ lưu trữ

| Nhóm | Local | Google Drive | Git |
|---|---|---|---|
| Dataset portable, split/lock, checksum, license, dataset card | Giữ | Bản sao theo phiên bản | Theo quy tắc kích thước/giấy phép hiện hành |
| Raw log, JUnit, source/repair/test patch, provenance, manifest, review | Giữ khi đang xử lý; có thể thu hồi sau đủ cổng | Gói bất biến theo lô/run, gồm cả thất bại và hold | Chỉ mục/checksum và tài liệu phù hợp |
| Checkpoint model đã có | Giữ checkpoint đang dùng; phần còn lại theo danh sách duyệt | Adapter/config và đầy đủ trạng thái để resume | Chỉ lineage/checksum/config phù hợp |
| Checkout/source cache, môi trường, image/build cache | Phục vụ công việc đang dùng | Không sao lưu toàn bộ mặc định; giữ source cần chứng minh, recipe/lock/image identity | Recipe và revision phù hợp |
| OAuth token, client secret, credential | Ngoài repo, quyền truy cập hạn chế | Không đưa vào gói dữ liệu | Không đưa vào Git |

Google Drive là kho lưu trữ; worker vẫn dựng/chạy trên D. Không chạy Docker hoặc train trực tiếp trong thư mục đồng bộ Drive.

Sau cleanup, một số raw evidence có thể chỉ còn một bản trên Drive: kiểm hash chứng minh tính toàn vẹn lúc kiểm, không bảo đảm chống mất tài khoản hoặc xóa nhầm cloud. Giữ thư mục riêng tư, không cấp quyền xóa remote cho worker nếu cấu hình hỗ trợ; không có thao tác tự xóa cloud. Dataset portable và chỉ mục vẫn có bản local; đề xuất giữ thêm local bộ evidence tối thiểu cho mẫu đã tuyển chọn và checkpoint tốt nhất/cần resume. Chưa hứa khả năng khôi phục image đúng byte chỉ từ Dockerfile: gói phải giữ đầy đủ ngữ cảnh mà verifier cần; thiếu thành phần không thể thay thế thì chưa được cleanup phần đó.

## Trình tự triển khai sau khi được duyệt

1. **Kiểm kê và cấu hình.** Đọc checkpoint/sổ chạy, xác minh job và dependency đang dùng từng thư mục. Đo dung lượng các nhóm đã định danh; kiểm tra dung lượng Drive thực có, băng thông bằng lô thử và dung lượng staging/restore, vẫn giữ C/D ≥20 GiB. Cấu hình rclone ngoài repo, ghim phiên bản; xác thực người dùng một lần. Kiểm tra yêu cầu OAuth/client ID hiện hành và quyền đối với thư mục dự án trước khi chọn phạm vi truy cập.
2. **Tạo gói thử.** Chọn một lô evidence hoàn tất và một checkpoint model có sẵn, không đang ghi. Inventory ghi đường dẫn tương đối, byte, SHA-256 từng file, nguồn/revision, run/case, loại artifact, dependency và mapping từ đường dẫn cũ. Giữ bytes của manifest gốc; mapping là file riêng. Đóng gói vừa dung lượng trống; không tạo một archive toàn ổ. Giữ cả archive hash và inventory hash tại local ngoài vùng cleanup.
3. **Upload theo lô.** Dùng `rclone copy` tới thư mục dự án riêng, package ID mới và chế độ phát hiện xung đột; không overwrite package đã xác nhận, không dùng sync/move/delete. Lưu remote object ID, kích thước, checksum có sẵn và log; nhận diện file trùng tên/shortcut, không coi tên là danh tính duy nhất. Upload gián đoạn có receipt riêng; có thể tiếp tục chuyển file chưa xong, không hứa resume được giữa byte của mọi file.
4. **Kiểm phục hồi thật.** Tải toàn bộ gói thử về một thư mục mới trên D, không dùng bản staging/sync-cache như bản phục hồi. Kiểm archive và mọi file bằng SHA-256, đối chiếu danh sách/byte, từ chối thiếu/thừa file, traversal và link trỏ ra ngoài. Đọc dataset bằng reader hiện có, mở log/JUnit/patch và giải được mọi tham chiếu qua mapping mà không cần raw ở đường dẫn cũ. Checkpoint phải đủ adapter, optimizer, scheduler, RNG, Trainer state, exposure, config, dataset lock và parent lineage; đọc cấu trúc/trạng thái bằng công cụ tin cậy, không gọi model/huấn luyện. Kết quả này chứng minh bytes và khả năng đọc trạng thái; GPU resume thực tế chỉ được xác nhận ở lần train được phép sau này.
5. **Mở rộng và cleanup.** Chỉ áp dụng cho gói đã `restore_verified`. Trước mỗi lần xóa, kiểm lại hash bản local, remote identity/receipt và trạng thái không còn job/dependency sử dụng; resolve đường dẫn tuyệt đối trong allowlist, từ chối root, reparse point hoặc đường dẫn vượt phạm vi. Nếu thay đổi bất kỳ file nào, receipt cũ mất hiệu lực đối với file đó. Dataset/lock/checksum/chỉ mục/receipt và checkpoint đang dùng vẫn local. Xóa có danh sách byte dự kiến/thực thu hồi; không prune Docker toàn cục, co VHDX hoặc xóa worktree Codex trong phạm vi này. Việc đó cần kế hoạch riêng.
6. **Cập nhật vận hành.** Thêm Python module lưu trữ và wrapper PowerShell theo phong cách repo; dự kiến các thao tác Plan/Backup/VerifyRestore/Cleanup/Status, chưa tạo trong lượt lập kế hoạch. Worker Windows chạy ẩn, độc lập với Codex, ghi checkpoint sau mỗi gói và summary ngắn. Khi quay lại đọc summary trước, chỉ mở log lỗi mới. Cập nhật runbook, architecture, checkpoint, implementation plan và nhật ký bằng kết quả thật.

## Điều kiện chặn cleanup

- Lô/run chưa terminal, còn tiến trình ghi, reservation hoặc dependency active: giữ local.
- Upload thiếu, hash khác, restore/reader lỗi, thiếu lineage hoặc Drive hết dung lượng: giữ local, ghi blocker.
- Không đủ chỗ cho bản tải phục hồi và ngưỡng trống: chọn gói nhỏ hơn hoặc dừng; không xóa bản nguồn để lấy chỗ kiểm chính nó.
- Giữ checkpoint/ledger thu thập đang hoạt động; snapshot chúng tại ranh giới an toàn. Không khôi phục PID cũ thành job đang sống hoặc chạy lại terminal/unknown.
- Không thay split, nhãn, input V5, raw bytes, budget hoặc baseline tăng trưởng khi di chuyển dữ liệu. Báo riêng dung lượng cloud, staging và local; không dùng offload để lách giới hạn.

## Kiểm thử và nghiệm thu

- Kiểm thử CPU trên fixture: một byte sai, file thiếu, archive hỏng, path vượt root, nguồn đổi sau snapshot, job còn sống, remote ID sai/trùng tên, Drive không truy cập được, upload/restore bị ngắt và resume không ghi đè.
- Thử phục hồi đủ một gói evidence và một checkpoint thật có sẵn; toàn bộ file khớp SHA-256, reader/tham chiếu/lineage đạt. Không chạy lại source/model/Docker để nghiệm thu backup.
- Dry-run cleanup phải từ chối mọi trường hợp thiếu cổng và chỉ in đường dẫn/byte trong allowlist; việc xóa thật theo chế độ người dùng chọn bên dưới.
- Báo dung lượng trước/sau, byte upload/download, thời gian và lỗi đo thực. Chưa hứa thu hồi bao nhiêu GiB trước kiểm kê.
- Bàn giao code, cấu hình mẫu không có bí mật, recovery guide và summary/receipts nhỏ. Chưa commit/push nếu chưa được ủy quyền.

## Đề xuất bổ sung goal sau khi duyệt

Giữ nguyên toàn bộ goal real700 và amendment hiện hành; bổ sung đoạn sau, không thay bằng một goal lưu trữ mới:

> Sau mỗi lô hoàn tất, lưu evidence và snapshot checkpoint vào Google Drive theo chính sách lưu trữ đã duyệt. Worker backup chạy ẩn, độc lập với Codex; chỉ nhận artifact terminal/không còn người ghi hoặc snapshot tại ranh giới an toàn. Lập inventory SHA-256 và gói có ID bất biến; copy lên thư mục dự án, tải lại vào thư mục mới, xác minh mọi hash và kiểm đọc dataset/evidence/checkpoint cùng lineage/path mapping. Giữ nguyên raw bytes, split, labels và ledger; không replay source/model để kiểm backup. Chỉ cleanup đường dẫn nằm trong allowlist đã được cấp quyền, sau restore_verified và kiểm lại không job/dependency active, nguồn không đổi. Giữ local dataset portable, lock, chỉ mục, checksum, receipts và checkpoint đang sử dụng. Mọi lỗi giữ local và ghi blocker. Không prune Docker toàn cục, xóa worktree Codex hoặc reset ngân sách/baseline. Báo riêng chi phí lưu trữ/khôi phục và dung lượng thực thu hồi. Chế độ phê duyệt cleanup phải được chốt trước khi bật tự động.

Đề xuất hạch toán backup/restore bắt buộc vào ngân sách máy cộng dồn 72 giờ để giữ trần tổng; vẫn giữ riêng breakdown với thời gian tái hiện. Nếu bước đang chạy của worker không thể sửa cấu hình an toàn, chỉ áp dụng từ ranh giới lô kế tiếp.

## Cần chốt

**Chế độ cleanup:** tự động trong phạm vi đã duyệt sau toàn bộ cổng (đề xuất, giảm lượt can thiệp), hoặc duyệt danh sách đường dẫn/byte cho từng lô trước xóa. Cả hai đều giữ điều kiện phục hồi/hash và phạm vi loại trừ ở trên. Hiện chưa có lựa chọn hoặc quyền xóa theo kế hoạch này.

Đích thư mục Drive và dung lượng khả dụng sẽ xác nhận trong bước cấu hình sau phê duyệt; thiếu quota thì giữ local, không tự mua thêm hoặc giảm số bản evidence.

## Nguồn kỹ thuật đã kiểm tra

- [rclone copy](https://rclone.org/commands/rclone_copy/): không xóa file đích; dùng gói/ID riêng để tránh overwrite.
- [rclone check](https://rclone.org/commands/rclone_check/): có kiểm tải dữ liệu; kế hoạch vẫn yêu cầu bản tải phục hồi riêng và SHA-256 từng file.
- [Google Drive backend](https://rclone.org/drive/): lưu ý hash, trùng tên, OAuth/client ID; kiểm cấu hình thực khi triển khai.

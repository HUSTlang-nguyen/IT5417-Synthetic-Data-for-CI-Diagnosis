# Kịch bản demo đầu tiên

## Real v2: kiểm metadata độc lập

Campaign/intake nhận thêm recipe `hatchling-metadata` cho repair chỉ đổi root `pyproject.toml`, bên cạnh `setuptools-metadata` và `compilation`. Recipe dùng Hatchling1.27.0 cùng closure ghim để kiểm metadata tĩnh bằng chính consumer Hatch; vẫn giữ đầy đủ Git/source/license/repair/test provenance. Không build wheel, cài ứng dụng, gọi SDK/model hoặc coi đây là CI lịch sử hay seed pass cho generator. Backend khác, phiên bản không khớp, dynamic metadata, custom hook/backend path và hatch.toml riêng được giữ unconfirmed bằng skip; không biến skip thành lỗi tái hiện.

Chỉ cấp first trial từ manifest mới ghim hash; không chạy lại profile terminal/unknown hoặc đổi recipe của lượt đã chạy. Kết quả còn cần review code→hành vi→log/hash và audit V5 trong runner hiện hành. Các protocol demo W1 và input/retrieval V5 giữ nguyên. Lệnh nội bộ được controller gọi: `python -m ci_demo.compilation_intake --results <screen.json> --name <fresh-name> --limit 1 --recipe hatchling-metadata`.


## Phạm vi và kết luận được phép

Demo một mẫu repo thật (properr PR #6, record AIDev v5 3256868569) và các lỗi mới do model sinh trên bản head đã pass. Đây là kiểm tra khả thi của pipeline, không phải benchmark, kết quả fine-tuning, bằng chứng actor lịch sử gây lỗi hoặc dữ liệu gold đã duyệt.

Workflow: user yêu cầu sinh ca lỗi -> code điều phối gọi LLM -> ứng viên chỉ sửa file Python cho phép -> test độc lập trong Docker -> log thật -> người rà nhãn.

Vai trò hiện hành: 7B là generator duy nhất; 3B là model chẩn đoán chính ở giai đoạn sau, chưa tải/chạy trong W1. Model phụ đã bỏ khỏi cấu hình và workflow. Dùng [tổng kết W1 và replay](development-summary.md#w1) và [review W1](data-review.md#w1) để replay ba lượt 7B hiện có; không chạy lại chỉ để soạn tài liệu.

## Trước buổi demo trên PC

- Clone repo private và mở terminal ở root repo.
- Cần Python >=3.11, Git, Docker Desktop Linux engine hoạt động, NVIDIA driver và Ollama local. Máy mục tiêu RTX 4070 SUPER 12 GB cần được kiểm tra thực tế.
- Cài/start Ollama theo https://docs.ollama.com/windows. Không cần API key, không dùng cloud.
- Chạy doctor trước. Không chuyển tiếp endpoint Ollama ra Internet.
- Tải model và build image trước buổi họp; các bước này cần mạng/dung lượng và có thể mất thời gian.
- Không cài pytest trong venv base của container: sẽ che mất giả thuyết dependency của PR.

## Lệnh (PowerShell hoặc terminal tương đương)

```text
python -m ci_demo doctor
python -m unittest discover -v
python -m ci_demo reproduce --case properr-6
ollama pull qwen2.5-coder:7b-instruct
python -m ci_demo generate --model qwen2.5-coder:7b-instruct --attempts 3
python -m ci_demo verify --run <RUN-ID-IN-RA-O-TREN>
python -m ci_demo report --run <RUN-ID>
```

Hoặc chạy trọn phiên sinh bằng 7B, ba lượt, trên PC:

```text
python scripts/demo.py --pull-models
```

Nếu đã có passing seed và image được xác minh trên PC: thêm --skip-reproduce. Script vẫn kiểm tra image ID và baseline trước khi sinh.

Script tạo demo manifest/report trước preflight, checkpoint sau doctor/reproduction/generation và kết thúc sau verify. `--pull-models` chỉ tải 7B. Lỗi môi trường/download/generation/verification dừng phiên, trả exit 1 và giữ `demo_incomplete` cùng liên kết evidence đã có; không retry model tự động. Mẫu số luôn ba, lượt chưa thực hiện hiển thị riêng, thời gian chưa đo là chưa biết.

`generation_demo` kết thúc `demo_finished` khi đủ ba lượt có trạng thái cuối và stage verify hoàn tất; có thể không có mẫu nào đạt. Tổng thời gian gọi sinh chỉ cộng các lượt có số đo, không phải toàn bộ wall time hoặc peak VRAM. Nhãn vẫn chờ người duyệt. Không có lệnh `compare` hoặc nhánh legacy trong CLI/demo hiện hành; báo cáo comparison lịch sử giữ nguyên, bộ đọc report vẫn hỗ trợ định dạng cũ.

Nếu unit tests trên Windows báo lỗi quyền ghi ở thư mục tạm hệ thống, đặt thư mục tạm trong cache của repo trước khi chạy lại:

```powershell
New-Item -ItemType Directory -Force .cache/test-temp | Out-Null
$env:TEMP = (Resolve-Path .cache/test-temp).Path
$env:TMP = $env:TEMP
python -m unittest discover -v
```

PC hiện tại dùng bản Ollama portable tại `.cache/tools/ollama/ollama.exe`. Sau khi khởi động lại PC, nếu cần bật lại bản này (PowerShell, từ root repo):

```powershell
$env:OLLAMA_MODELS = Join-Path (Resolve-Path .cache).Path 'models'
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:PATH = (Resolve-Path .cache/tools/ollama).Path + ';' + $env:PATH
Start-Process -FilePath (Resolve-Path .cache/tools/ollama/ollama.exe).Path -ArgumentList 'serve' -WindowStyle Hidden
```

Chỉ chạy bước bật server nếu chưa có Ollama ở cổng 11434; dùng `doctor` để kiểm tra. Runtime và weights đều nằm trong cache bị ignore; clone Git không kèm các file này.

## Đợt development nhiều case (v2)

Đợt đầu có registry tại `data-manifests/expansion-01.json`: 20 case sàng lọc (10/nguồn), chọn tối đa 5/nguồn, 4/repo. Nguồn SWE Lite dev trong đợt này thuộc development. Tài liệu nhiệm vụ và nhãn nháp nằm ở [task-contract](task-contract.md) và [labeling-guide](labeling-guide.md). Không dùng đợt này như test độc lập.

```text
python scripts/screen_expansion.py
python -m ci_demo batch --manifest data-manifests/expansion-01.json
python -m ci_demo batch --resume <BATCH-ID>
python -m ci_demo reproduce --case <REGISTERED-CASE-ID>
python -m ci_demo generate --case <REGISTERED-CASE-ID> --model qwen2.5-coder:7b-instruct --attempts 3
python -m ci_demo verify --run <GENERATION-RUN-ID>
```

Screening script đọc raw metadata đã lưu trong `.cache/expansion`, không tự tải toàn dataset. Từ clone mới cần artifact root/snapshot nguồn đúng hash trước khi chạy; không dựng lại raw patch bằng tay. Case configs nhỏ được version hóa, raw source/patch/weights không vào Git. Mỗi case có recipe Python/dependencies, test targets và tài nguyên rõ ràng; SWE recipes là reconstruction theo test mục tiêu, không thay toàn bộ harness chính thức.

Batch checkpoint trước mọi stage và sau kết quả, dùng source/image/gate riêng theo case và revision. Ngân sách 6 giờ active runtime tính cả discovery đã đo; coding nằm ngoài. Trước mỗi thao tác kiểm tra thời gian và tối thiểu 20 GiB trống. Build tối đa 20 phút, test 5 phút, model call 3 phút; stage đang chạy được giới hạn theo timeout đã khai báo. Không tự retry lỗi môi trường/model, tải 3B hoặc prune Docker.

Resume bỏ qua stage hoàn tất; nếu stage gián đoạn có manifest chưa hoàn tất, đánh dấu kết quả chưa biết và không gọi lại model/test của stage đó. Thời gian bị mất do interruption được báo thành một cận ngân sách riêng, không giả làm số đo thật. Muốn thử lại một case lỗi cần thí nghiệm mới với lý do/giao thức mới; không dùng resume để che lần thất bại.

V2 dùng một phép thay thế `before → after` khớp đúng một lần trong một file Python; raw response và candidate đầy đủ được giữ. Generation và verification là các run riêng có liên kết, không sửa generation đã hoàn tất. Passing gate kiểm tra toàn inventory source/test và image ID. Runtime không mạng, read-only, user 65534, drop capabilities và giới hạn tài nguyên. Recipe TCM khai báo tmpfs `logs/` vì logger upstream cần ghi; source/tests/candidate và raw evidence vẫn không được ghi.

Đạt thực thi chỉ là baseline pass → ba fail có chữ ký ổn định → restored pass. Review bằng `$ci-data-review` đọc artifacts đã lưu; gold labels/training vẫn pending. Báo đủ số selected/requested/unexecuted, cả lỗi build/timeout/output không hợp lệ và thời gian thực đo.

### Cohort 02: v3 và profile hiệu chỉnh

```text
python scripts/screen_expansion_02.py
python -m ci_demo batch --manifest data-manifests/expansion-02.json
python -m ci_demo batch --manifest data-manifests/expansion-02-corrections.json
python scripts/audit_development_groups.py --cohort data-manifests/expansion-01.json --cohort data-manifests/expansion-02.json --cohort data-manifests/expansion-02-corrections.json --output data-manifests/development-groups-v1.json
```

Các lệnh batch không tự nhận biết đây là run mới ngoài `--resume`; không chạy lại manifest chỉ để xem kết quả. Trước khi chạy cohort mới cần raw snapshot/patch đúng hash. Case configs hiện ở `cases/<id>/case.json`; [index](../cases/README.md) phân biệt case nguồn, profile thử lại và cấu hình chưa chọn.

V3 là opt-in `single-line-site-v3`: đọc AST tĩnh của source/test seed, cung cấp site ID và test excerpt, nhận path/site_id/replacement/explanation; không yêu cầu 7B tự gán nhãn. Renderer thêm lại indent/newline gốc theo hợp đồng và lưu per-attempt prompt/site catalog. Không parse/import/execute candidate trên host. Kết quả runner chưa chứng minh tuân thủ valid-syntax prompt; review đợt 02 đã phát hiện một syntax violation và giữ nguyên raw status.

Dataset-v1 ghi thêm prompt revision `single-line-site-v3-quality-r2` cho lượt mới sau review train: cấm marker/offset tùy ý và điều kiện bị ép hằng. Model/options/seed/edit schema vẫn như v3. Run cũ không bị sửa hoặc gọi lại; xem protocol để phân biệt cohort prompt. Ràng buộc prompt không thay thế review tính hợp lý hoặc dedup.

Profile hiệu chỉnh có ID mới `-r1`, source_case_id/trial_of/reason. Cumulative budget charge kế thừa từ parent, không cộng parent charge hai lần khi báo thời gian. Hai profile này không là hai PR/case nguồn mới. Pytest/version/plugins được khai báo và kiểm tra allowlist; runtime giữ plugin autoload disabled, logs/test_logs chỉ có tmpfs khai báo không che source/tests. Kết quả thất bại của profile gốc không bị sửa hoặc ghi đè.

Audit grouping chỉ đọc các batch đã hoàn tất: repo/shared-commit group, exact hashes và lexical-edit suggestions. Nó không phê duyệt nhãn, xóa raw hoặc tự chia train/validation/test. [Tổng kết 02](development-summary.md#expansion-02) nêu số đo và giới hạn.

## Replay W1 đã lưu khoảng 5 phút

1. Nêu nguồn dataset, PR và commit; tách tái hiện lịch sử khỏi synthetic.
2. Mở báo cáo reproduce: base không có pytest, head chạy test. Nếu kết quả không đúng giả thuyết, phải nói rõ.
3. Chạy generate một model với ba lượt, hoặc mở kết quả đã lưu và ghi rõ không live.
4. Chạy verify; chỉ ra baseline, ba lần ứng viên và restoration. Không nhầm fail build với lỗi test.
5. Mở report HTML: diff, log, timing, lượt không đạt và review pending. Giữ mẫu số đủ ba lượt 7B; phân biệt đạt thực thi với được duyệt để train.
6. Kết luận khả thi/điểm hỏng, không khẳng định synthetic cải thiện ML.

## Đầu ra và phục hồi

Lệnh in run ID và đường dẫn report. Evidence nằm trong runs/<id>, bị Git ignore. Sao lưu thư mục run khi cần chuyển máy hoặc trình diễn offline; đây là dữ liệu nguồn và model output, không kèm secret.

Không chỉnh candidate.py sau khi sinh; verify kiểm tra hash. Không ghi đè run đã verify. Muốn thử lại hãy tạo run mới.

Kiểm tra Docker runner sau reproduce trong PowerShell: `$env:CI_DEMO_DOCKER_TESTS='1'; python -m unittest discover -v`. Fixture này chỉ kiểm thử phần mềm, không gọi LLM hoặc tạo kết quả nghiên cứu. Xóa biến sau bằng `Remove-Item Env:CI_DEMO_DOCKER_TESTS`.

Nếu Ollama/PC chưa sẵn sàng, reproduce vẫn chạy riêng. Không dùng patch tự viết thay cho output LLM rồi gọi là model-generated. Unit tests có fixture/mock chỉ kiểm tra pipeline, không tính vào kết quả sinh.

## Giới hạn

- Cấu hình Docker tái dựng local, không khôi phục chính xác image GitHub Actions lịch sử.
- Các toolchain/runtime được lưu cùng evidence; model tag có thể đổi nên lưu digest mỗi run.
- Một repo không đại diện AIDev. properr gồm Python và Rust, không phải bộ repo Python thuần.
- Nhãn và tính hợp lý cần người duyệt; pass-fail-pass chưa tự xác nhận nguyên nhân hoặc tác giả.
- Chưa có fine-tuning, interceptor, đối chứng pass/fail hoặc test độc lập cuối cùng.


## Thu thập real v2 trong phiên Windows

Chạy từ worktree đã có study v2, Git, Python và Docker Desktop ở chế độ Linux. Mở PowerShell của bạn để điều khiển tiến trình độc lập với Codex.

```powershell
.\scripts\collect.ps1 Status
.\scripts\collect.ps1 Start -Plan data-manifests\dataset-v2-provided-reference-final86-plan.json -Limit 20
.\scripts\collect.ps1 Stop
.\scripts\collect.ps1 Resume
```

- `Start` ghim manifest và tối đa 20 profile chưa có trong sổ chạy khi dùng `-Limit 20`. Worker vẫn chạy khi đóng Codex. Windows tắt hoặc khởi động lại sẽ làm gián đoạn tiến trình. Sau khi máy sẵn sàng, dùng `Resume` để tiếp tục cùng hàng chờ.
- Trên Windows, worker mới và các lệnh Git/Docker của nó chạy ẩn. Dùng `Status` và log của lô để theo dõi. Khi Codex điều phối, gọi Python trực tiếp qua tiến trình ẩn và thu stdout/stderr, tránh mở một cửa sổ lệnh riêng. Lệnh chạy thủ công vẫn hiển thị trong PowerShell đang mở.
- `Stop` yêu cầu dừng ở ranh giới case. Dùng `Status` để thấy khi nào worker đã thoát. Output trạng thái có case, bước, log, số lượt đạt/giờ của job, ngân sách và ổ đĩa. Khi sổ đang bận, trạng thái vẫn trả checkpoint của worker.
- Nếu `Start` bị chặn trước khi tạo job, xử lý blocker rồi gọi lại `Start`. Nếu worker báo plan hoặc mã đã đổi qua một lần dừng, khôi phục đúng phiên bản đã ghim để `Resume`, hoặc dùng `Start` với plan đã xác nhận. Sổ chạy luôn loại profile đã có kết quả hoặc trạng thái chưa xác định.
- Nếu máy khởi động lại giữa case, `RecoverAfterReboot` kiểm chứng mốc reboot từ System log, sau đó ghi chi phí theo cận trên và đóng profile dở là `unknown`. Tài khoản cần quyền đọc System log. Lệnh từ chối khi worker còn sống, bằng chứng mới hơn mốc reboot hoặc artifact đã có verdict cần đối chiếu riêng. Profile dở giữ nguyên và không được chạy lại.
- `ReviewQueue` cập nhật hàng chờ từ sổ chạy, assessment và biên nhận review. Nó báo riêng case đã được đề xuất giữ nhưng còn chờ xuất V5. Đầu ra vận hành nằm trong `runs/<study>/collection/`. Mỗi lượt chạy nền có log riêng và mỗi case hoàn tất có số đo riêng cho build, test và các kiểm tra trước bước.

Hai cổng lưu trữ của study là 20 GiB trống trên các ổ ghi artifact/Docker và 100 GiB tăng trưởng tối đa. Lệnh báo số GiB còn thiếu. Theo dõi bằng `Status` khi Codex quay lại, rồi đọc log/artifact của case mới hoặc bị chặn.

Study hiện hành đặt thư mục dựng case mới và thư mục tạm audit V5 trên ổ D. Sổ chạy, prototype V5 và đĩa Docker giữ đường dẫn hiện có trên C. `Status` kiểm tra cả hai ổ. Giữ thư mục dựng case trên D để kiểm tra lại hash và đọc evidence của các lượt mới.

### Fresh-generation quality-r3 — before its first request

`single-line-site-v3-quality-r3` replaces the always-near-line1 site preference for fresh workers. It prefers statically test-named source functions/classes, then chooses at most18 sites by SHA256(case identity,line), with whole-file fallback. Each attempt shows its own bounded source neighborhoods. This is a diversity heuristic, not measured test coverage; no gold repair, review/reference labels or heldout model feedback enter it. Model/options/seeds5417–5419, schema,180s requests and global600 cap stay fixed. The existing40-seed quality-r2 worker continues its loaded code; raw per-attempt prompts/revision and hash-verified implementation snapshots distinguish cohorts even when its on-disk implementation hash observes the newer file. New R3 requests are not yet measured. Software105tests:104pass/1skip.


### Fresh verification timeout stop

The next quality-r3 worker stops candidate repetitions after its first timeout, still executes restoration, and records `verification_policy=stop_repetitions_after_timeout_restore_still_required_v1`. Acceptance still requires three stable test failures; a timeout can never pass. Three generation attempts remain in the denominator, with incomplete repetition count visible. The in-flight quality-r2 cohort is unchanged. The prior waiting r3 queue was cancelled before calling run_batch and replaced to load the tested verifier; no completed seed is repeated. Software106:105pass/1skip.

## Controller real700 sau amendment

Cấu hình mới nằm ở `data-manifests/dataset-v2-real700-amendment.json`, giữ nguyên spec và plan lịch sử. CLI `python -m ci_demo.data_study --check` kiểm cấu hình hiệu lực và ngân sách cộng dồn. Việc áp amendment đã được ghi kèm bản ledger trước chuyển đổi; không chạy lại migration để reset budget.

Controller dùng campaign manifest ghim hash của các plan hoặc metadata intake. Intake hiện hỗ trợ họ compilation một file AIDev, kiểm exact commit/diff/license/path trước tạo recipe; không gán nhãn từ tiêu đề. Các họ recipe mới cần được kiểm chứng riêng.

```powershell
.\scripts\collect.ps1 CampaignStatus
.\scripts\collect.ps1 CampaignStart -Campaign data-manifests\dataset-v2-real700-pilot-campaign.json
.\scripts\collect.ps1 CampaignStop
.\scripts\collect.ps1 CampaignResume
```

Không dùng CampaignStart nếu controller đang sống. Resume giữ campaign/implementation đã ghim; code thay đổi thì cần checkpoint và handoff có kiểm tra. Controller chỉ nối các nguồn/plan đã đủ chuẩn bị; hết queue là `queue_completed`, không phải dataset đã đủ700. Review/gold/training eligibility không tự được phê duyệt. Khởi recipe mới chỉ sau xem report lô, không chạy lại terminal/unknown.

[Prompt goal hiện hành](goal-real700.md) dành để bật lại goal trong ứng dụng; worker Windows chạy độc lập với trạng thái usage của Codex.

Đọc `data-manifests/dataset-v2-checkpoint.json` trước để lấy số kho, lớp còn thiếu, thời gian đã dùng và receipt lô gần nhất. `CampaignStatus` kiểm tra job còn sống ở thời điểm gọi; checkpoint trên đĩa chỉ là ảnh chụp tại mốc ghi. Sau lô, controller có thể dùng `audit_image` đã ghim để tạo review packets tự động. Packet không có assessment chỉ tập hợp evidence, không tự xuất nhãn hoặc phê duyệt dữ liệu. Pilot hiện tại đã kết thúc 2/2, kho 380; muốn chạy nguồn mới cần campaign mới đã ghim, không gọi lại pilot để tăng số mẫu.

Intake `swe-reference` nhận request schema `swe-reference-intake-v1` với danh sách `repositories`, đọc metadata SWE đã ghim và chọn case chưa thử có recipe pass cùng repo/version. `data-manifests/dataset-v2-real700-swe-pilot8-campaign.json` là lô đầu tám profile; kiểm CampaignStatus trước thao tác. Không dùng lại queue compilation đã hết nguồn, không hạ chuẩn test ID khi gặp Django short descriptions. Worker chỉ tạo review packets; xuất V5 cần phân tích kỹ thuật riêng.

Intake `django-reference` nhận schema `django42-reference-intake-v1`, tối đa40 ID nguồn và tối đa8 profile chuẩn bị trong một intake. Dùng recipe Django4.2 đã pass, proof từ nguyên bản `tests/runtests.py` và AST của các test được ghim. Chỉ map short description khi duy nhất; không bỏ reference để làm case chạy được. App list được kiểm giới hạn rồi truyền qua JSON argv riêng; source chỉ chạy trong Docker. `dataset-v2-real700-django-bugs4-campaign.json` là worklist lỗi hành vi sau pilot proof; kiểm checkpoint/PID trước Start, không resume controller cũ đã blocked do audit.

Nguồn đã strict vẫn cần review phạm vi: feature/deprecation/observability không tự thành lỗi CI. Packet request không tính là review đã hoàn tất. Audit/export Django kiểm proof bên trong `review_job`; không sửa `dataset.py` hoặc source hash thuộc V5 đã khóa. Nếu binding sai, dừng audit, phục hồi đúng byte triển khai đã khóa rồi audit lại raw cũ, không replay source. [Scope review](evidence/dataset-v2-real700-feature-scope-review.json), [checkpoint hiện hành](../data-manifests/dataset-v2-checkpoint.json).

Campaign `dataset-v2-real700-django-correct1-bugs8-campaign.json` ghép đúng một correction15741 với intake8case mới. Bật `django_disable_nose` chỉ trong recipe có original-source proof; legacy15863 giữ exact guard cũ. Lô này không khai báo optional `audit_image` của controller: đọc summary/code/log đã lưu để làm assessment, sau lô chạy `ci_demo.review_job` với assessment và image audit đã ghim, nhóm nhỏ phù hợp cap600giây. Publication vẫn kiểm đầy đủ inventory/hash/reference/input V5; chưa có assessment thì không xuất. Không khởi lại campaign bugs4 đã terminal hoặc campaign bugs8 riêng đã được supersede.

Sàng lọc AIDev mới dùng `python -m ci_demo.github_metadata --worklist <manifest> --name <fresh-name> --image <pinned-image-id>`. Chỉ chạy khi worker nguồn/audit đã kết thúc để giữ Docker tuần tự; tên operation/worklist đã chạy không được dùng để retry. Windows có thể launch CLI bằng `Start-Process -WindowStyle Hidden` và redirect log. Đọc `metadata_job` trong checkpoint, kiểm PID, rồi đọc summary kết thúc thay vì mở từng response. Tối đa40ID, giữ ngân sách/cổng ổ đĩa và rawD; token không đi vào command/env/file. HTTP401/403/429 dừng lô, không tự retry. Metadata đủ dùng chưa phải case đã tái hiện hoặc nhãn đã duyệt.

Django16041 có một correction ghim Jinja2/MarkupSafe và `django_preserve_warning_filters`; `no:warnings` giữ warning-as-error của original runtests, không chuyển warning thành ignore. Các source/test/reference cũ bất biến. Audit có assessment dùng full frozen exporter một lần, đối chiếu toàn bộ evidence hashes và old pool; không cần chạy packet-only trước. [Environment proof](evidence/dataset-v2-real700-django16041-environment-review.json).

Tùy chọn intake SWE `environment_template_policy: fixed_head_complete_v1` yêu cầu `fixed_head_templates` ghim case_id/run_id/case_sha256/manifest_sha256, tối đa8 môi trường. Chỉ nhận fixed command pass và đủ mọi source reference được resolve/pass; strict template được ưu tiên. Đây là recipe môi trường, không phải mẫu lỗi đã đạt hay passing gate. Mặc định `strict_reproduction` giữ nguyên. Không đưa source cũ vào trial lại, không bỏ hold Xarray/SymPy hoặc giữ các yêu cầu feature chỉ để tăng số mẫu. Chưa launch tùy chọn cho ba environment candidate do không còn fresh fault phù hợp.
Intake metadata root dùng `python -m ci_demo.compilation_intake --results <manifest> --name <fresh-name> --limit 2 --recipe setuptools-metadata`, hoặc campaign intake `recipe: setuptools-metadata` (tối đa8). Chỉ là chuẩn bị metadata/Git, chưa chạy source; bước thực thi dùng source worker Docker sau đó. Mỗi PR phải sửa đúng một root `pyproject.toml`, original license/commit/blob/test boundary đều được ghim. Owned validator75.6.0 không cài ứng dụng hoặc dependencies; không dùng kết quả của nó để khẳng định import missing hoặc cả hệ thống build đã đúng. Mặc định CLI vẫn compilation. Hai source đầu ở `dataset-v2-real700-metadata-faults2-results.json` là duplicate-key và missing-version hypotheses, chưa gán nhãn trước thực thi.

Lần nối metadata40 ngày21/12 đã hoàn tất sau khi launcher được rà ranh giới: HTTP chỉ ở Docker, Windows chỉ điều phối và đưa credential hiện có qua stdin. Sidecar PS5 cũ dừng trước launch vì thiếu Get-FileHash, không tiếp tục gọi lại sidecar đó. [Boundary proof](evidence/dataset-v2-real700-metadata-boundary-proof.json) và operation `screen-real700-dependency40-v3` lưu kết quả thật; không dùng PID đã lưu như chứng minh process còn sống.
Với phiên bản SWE chưa có recipe pass, intake có thể nhận `new_environment_recipes` kèm `candidate_ids` rõ ràng, tối đa8nguồn cho pilot. Recipe ghim `.cache/dataset-v2-harness-source/...`/SHA và dataset revision; chỉ nhận environment fields. Không gọi đó là seed hoặc môi trường đã pass. Worker vẫn dựng image mới và kiểm mọi reference trên base/fixed. Template strict cùng repo/version được ưu tiên nếu đã có. `dataset-v2-real700-pytest54-pilot2-campaign.json` là pilot7432/7205; request `pilot2-v2-intake` supersede bản `recipe-intake` chưa chạy trước đó. Không start lại bản cũ để chạy lặp7432, không dùng điểm hoặc nhãn từ template.

Mốc21/12,11:00: pilot pytest7205 và correction7432 đã strict, assessed và xuất, kho397. Controller hiện hành là `dataset-v2-real700-pytest54-guarded8-campaign.json`/attempt0ad953b05c674cc49286c2237849c6a8; PID24780 điều phối sourcePID14792/attemptb3b046395fe94636844e81914d34c52a cho8nguồn mới. Kiểm PID/CommandLine hiện tại trước thao tác. Campaign toml-then8 cũ đã dừng sau profile7432 hoàn tất; không resume bản đó. Successor tự bỏ qua correction đã xong, kiểm prerequisite strict và hash request trước deferred intake. Hai startup lỗi hạ tầng chung hoặc cùng P2P skip ở hai nguồn sẽ dừng nhóm để chẩn đoán; không tự bỏ control hoặc retry. [Handoff/hash/visibility](evidence/dataset-v2-real700-pytest-two-handoff.json).

Mốc21/12,11:18: guarded Pytest queue đã hoàn tất sau pause/resume an toàn,6profile/5strict/4xuất. Kho401, hai source giữ ngoài vì test-interface mismatch và fixed control failure. Lô hiện hành `dataset-v2-real700-django-validation-next8-campaign.json`, controller7928/attempt5f9bba67b4eb4089a95d7d711d362301; kiểm exact PID/source mới từ checkpoint trước thao tác. Pytest52pilot2 là manifest đã chuẩn bị, chưa start và chưa recipe pass. [Handoff401](evidence/dataset-v2-real700-pytest-six-handoff.json) giữ full denominator/hash/visibility. Không replay terminal/unknown hoặc sửa test để tăng số.
Mốc21/12,11:38: kho403 và source/audit validation2 đã terminal. Queue hiện hành `dataset-v2-real700-metadata1-explicit8-pytest52-campaign.json`, controller4588/attempt35a5def4bb8d4c8c9f4b480f095d1cc2. Chuẩn bị metadata trước rồi thực thi từng plan tuần tự:1root-pyproject metadata check, tối đa8DjangoF2Pexplicit và2Pytest5.2new-environmentpilot. Heart preparation đã finished nên intake reuse receipt, chưa phải verdict nguồn. Các campaign explicit8-pytest52/pytest52riêng chưa launch, không start trùng. [Handoff403](evidence/dataset-v2-real700-django-validation2-handoff.json) ghi đúng số nguồn/profile/strict/export, hash và giới hạn retrieval. Kiểm exact live PID và source progress trước mọi thao tác; queue_completed vẫn khác goalcomplete.
Mốc21/12,12:11: **goalpaused, không còn job sống, kho406**. Queue cũ và audit đãterminal, khôngresume tựđộng. Optional request `control_description_policy: all_exact_members_v2` chỉ dành cho freshDjangoP2Psourceproof: gộp tất cả exactASTmembers2–16, mọi member phảipassởcảhairole; không chọnnode, bỏtest hoặc thayF2P. Defaultunique_v1 và frozenV5khôngđổi.158softwarechecks157pass/1skip đã đạt, firstsourcepilot **chưa chạy**. Sauuserreactivate cần tạo fresh controls4request/campaign cho15648/15747/16256/16100(chưatrial), không dùng lệnh trỏ file controls4campaign chưa tồn tại. Automatic approval đã chặn launch vìpaused, không thửworkaround. [Pause/deployment/evidence](evidence/dataset-v2-real700-next5-publication-pause-handoff.json).
### Khám phá metadata API/type từ AIDev đã ghim

Dùng môi trường công cụ riêng hiện có: .cache/data-tools/Scripts/python.exe -m ci_demo.aidev_projection --name <fresh-name> --groups 1,2. Chỉđọc các cộtmetadata,khôngchạycodecủadataset; phépđọcbịgiớihạnthờigian,budget72giờ/cổngdunglượngvẫnápdụng. Khôngdùng--readertrựctiếp:workerchỉchấpnhậnđúngoperationđãreservedvàOSownerlock. Theo.cache/dataset-v2-active-metadata.jsonvàcheckpointcủaoperation;WindowsvenvPIDlauncher cóthểkhácPIDPythonthực. KếtquảchỉlàdiscoveryindexngoàiGit,chưaphảimẫuhaynhãn;sànglọcGitHub≤40IDsởbướcmetadatachi tiếtsauđó,giữrole/hashvàmọicổngsource/verification/review. Khôngreplayoperationterminalhoặcbịgiánđoạnđểlấycontext.

### Kiểm tra Git metadata trước khi chọn functional recipe

**Complete-core import recipe (scoped):** `local_role_isolated_full_core_nltk_import_v1` chỉ dành cho AIDev3127786300/test và hai commit đã ghim trong `ci_demo/dependency_closure.py`. Proof metadata35→39 distributions phải giữ mọi baseline wheel/version/hash và đúng bốn additions; không thay bằng môi trường chỉ có nltk. Runtime riêng từng role, offline/nonroot/read-only. Test owned `test_nltk_import.py::test_nltk_import` chỉ import/check callable, không gọi tokenizer/corpus/model hay subject app; không có upstream F2P/P2P từ nguồn. Provenance mặc định vẫn một product file; chỉ recipe này thêm exact original `.codex/setup.sh` vào kiểm hash hai role, không thực thi shell. Không gọi đây là functional seed hoặc CI lịch sử. [77 kiểm thử và giới hạn](evidence/dataset-v2-real700-nltk-full-core-software-check.json), [assessment](evidence/dataset-v2-real700-nltk-core-review-request.json). Không chạy lại source terminal để kiểm recipe.

`python -m ci_demo.source_inspection --results data-manifests/<original-full-results>.json --id <original-numeric-ID>` chỉ đọc original Git/PR/tree/license metadata; không import/chạy source hoặc Python AST, chưa tạo case/test/nhãn. Theo `.cache/dataset-v2-active-metadata.json` và exact PID/operation; kết quả nằm trong `.cache/dataset-v2-source-inspections/aidev-ID/inspection.json`, Git objects trên D. Kết quả terminal được đọc lại, failure/interruption không tự retry. Giữ nguyên hold và prospective/admitted roles; không dùng inspection để chạy lại source cũ. Chỉ chọn execution recipe sau khi đọc contract/callsite/upstream tests; toàn bộ source/test thực thi và Python artifact auditing vẫn trong Docker cô lập. Lệnh inspector mới có23owned tests Docker, chưa phải chứng minh mọi app chạy được.
Để tìm ứng viên lớp dependency từ original metadata: `.cache/data-tools/Scripts/python.exe -m ci_demo.aidev_projection --name <fresh-name> --groups 0,1,2,3,4,5,6,7 --signal dependency`. Mặc định `api` giữ nguyên. Tối đa8row groups/lượt; chỉ đọc7cột gốc, không source/AST/model, chưa tăng detailed-screen. Signal và nhóm phải khớp owner reservation; không dùng `--reader` riêng. Đọc receipt `data-manifests/dataset-v2-<name>-projection.json`, rồi mới chọn≤40ID chưa screened/reserved, giữ prospective/cohort role trước HTTP/outcome. ImportError/ModuleNotFoundError trong title chỉ là giả thuyết; phải có original contract/code/log và environment phù hợp trước khi gán nhãn.
Trạng thái nhanh: đọc `data-manifests/dataset-v2-checkpoint.json` trước. Snapshot dài có thêm `live_collection`, được worker cập nhật từ checkpoint và giữ nguyên các trường lịch sử; không sửa tay `eligibility_screen_count` hoặc biến object thành số. `compact_checkpoint` vẫn là chuỗi đường dẫn cũ. Có thể refresh metadata bằng `python -m ci_demo.collection_checkpoint`; lệnh không chạy source/model. Nếu counter tiến lên cùng lúc, rolling snapshot chờ lần refresh sau thay vì ghi đè số mới. Bộ kiểm20fixture bảo toàn nested counter/history/approval/pointer type, từ chối counterint và giữ cả default API/dependency reader.

Đọc original syntax-title metadata bằng `.cache/data-tools/Scripts/python.exe -m ci_demo.aidev_projection --name <fresh-name> --groups 8,9,10,11,12,13,14,15 --signal syntax`. Chỉ là discovery, không suy nhãn hoặc đếm mẫu. Giữ giới hạn8groups/600s, owner/signal binding, không replay operation cũ và source/test/audit chỉ qua Docker đã cô lập.

Recipe build native cho SWE scikit-learn1.3/1.4/Python3.9 dùng `system_tools:["build-essential"]`, chỉ được validator nhận trong đúng phạm vi đó. Gói compiler chỉ cài trong image build và ghi `dpkg-query`; không cài lên host. `stdlib_distutils:true` áp dụng cho cả source install trong build và test runtime. Hai revision nguyên gốc được build riêng trong image, giữ hash source/tests và gate mọi F2P/P2P; không thay subject bằng wheel release. Pilot mới chỉ được công nhận sau build≤20phút, test≤5phút và fullfixed pass;64fixture checks chỉ xác nhận phần mềm/guard, không bảo đảm môi trường thực tế. Runtime vẫn network-none/read-only/nonroot, cùng giới hạn tài nguyên. Đọc checkpoint/queue trước, không chạy trùng `dataset-v2-real700-sklearn13-native-pilot2-campaign.json`.

SWE scikit-learn dùng original `parse_log_scikit = parse_log_pytest_v2`, cắt test-ID tại khoảng trắng. Intake mới chọn policy `swebench_pytest_whitespace` đã có; validator chỉ mở thêm đúng repository. Tất cả thành viên trong một canonical group phải đúng trạng thái, không chọn một member thuận lợi hoặc bỏ control.65fixture checks và read-only savedXML diagnostic của26323 giữ đủ1F2P/188P2P. Báo cáo cũ không được viết lại; nếu case cũ bị lỗi exact mapping, chỉ một profile correction có proof/parent rõ ràng được phép, vẫn qua pipeline chuẩn và giữ chi phí cũ. [Proof](evidence/dataset-v2-real700-sklearn26323-parser-environment-review.json).

### Hàng đợi compile-only tự động, 26/12/2026

Đọc [current handoff](../data-manifests/dataset-v2-real700-handoff.json) và `.cache/real700-compile-backlog-loop-r1-checkpoint.json` trước khi gọi status nặng hoặc mở rawlogs. Coordinator15764 chạy ẩn/độc lập, config [compile-backlog-loop-r1](../data-manifests/dataset-v2-real700-compile-backlog-loop-r1.json) và driver hash ghim trong handoff. Nó đã audit chỉ Yolo4078228607 đã được review, sau đó cấp tối đa5wave, mỗi wave≤8first-trial compilation profiles. Future metadata≤40ID/wave,≤1ID/repo, giữ20/10/10 prospective roles và không bù quota. Tổng trần là40sourceprofiles và160metadataID mới sau lô40hiện có; không hứa số strict/V5.

Case nguồn chỉ được compile trong owned constrained Docker harness, không import ứng dụng hoặc gọi app/GPU/model. Existing provenance/license/test/hash/isolation/timeout/resource/budget/hold gates vẫn chạy. New packets chỉ chờ rà, không tự gán causal labels hay xuất V5. Không launch lại wave, parentmetadata hoặc audit cũ từ chat khi coordinator còn sống. Nếu bị gián đoạn, đọc exactcheckpoint/CIM/campaign attempt; driver từ chối replay state đã tồn tại.

Nếu được yêu cầu dừng, `.cache/real700-compile-backlog-loop-r1-stop.json` chặn stage tiếp theo. Để dừng current source ở ranh giới case, dùng thêm existing CampaignStop của collect.ps1; không kill source đang chạy hoặc xóa owner/reservation. Stopped/failed queue cần đối soát evidence, không restart tự động. Không có lệnh train/model/cleanup/prune/Git trong queue. Formulaic3858283340 còn localizationhold và không được đổi root để qua gate.

## Original SWE scikit-learn0.22 compatibility pilot

Bounded compiler recipe now accepts0.22 only with pinned original SWE dataset/revision, complete declared dependency pins, Python3.9, stdlib distutils and0.22.0 build identity. Cached upstream harness declared3.6; local3.9 is explicitly a new compatibility trial.105owned Docker checks and wheel-only resolver metadata are recorded under docs/evidence/dataset-v2-real700-sklearn022-*.json. Existing demo/W1/frozenV5 unchanged. Use existing collection campaign with hash-pinned request, one Docker worker and every original F2P/P2P; no automatic labels/approval or model calls.

## Explicit bootstrap corrections under infrastructure holds

`bootstrap_toolchain: legacy-sklearn022-v1` selects setuptools59.8.0/wheel0.38.4 only for the complete registered0.22 recipe; no marker retains75.6.0/0.45.1. Original failed profiles remain unchanged. `infrastructure-holds.json` may register `correction_permissions` keyed by exact child case, binding child/parent case hashes, terminal parent environment-error manifest and reviewed evidence SHA. Collection accepts only a single original failed lineage with unchanged source/tests/reference lists; fresh profiles, unknown parents and already allocated second/third attempts remain blocked. Hold is retained. Use the frozen correction campaign in current handoff, never replay a parent or loosen isolation.

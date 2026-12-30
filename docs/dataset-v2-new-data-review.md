# Rà dữ liệu mới của v2

Số liệu và worker mới nhất đọc ở [snapshot](../data-manifests/dataset-v2-status.json); các tổng trong từng mục dưới đây là checkpoint tại thời điểm review, không cộng chồng giữa các phiên bản export. Các review mới nằm cuối trang.

Đây là nhận định kỹ thuật từ source/diff và log thực thi đã lưu. Các nhãn là **silver đề xuất**; xác nhận người dùng, gold và training eligibility còn pending. Không chạy lại thí nghiệm để viết review. Các bản export hiện là prototype, chưa thuộc bộ v2 đã khóa.

## Pvlib — wave 1

Cả bốn case có base fail, fixed pass trên cùng harness; đã đối chiếu hash patch, toàn bộ inventory source/test và F2P/P2P bằng `real_evidence`. [Chi tiết, run IDs và hash](evidence/dataset-v2-pvlib-wave1-review.json). Mỗi mẫu là một lỗi nguồn; không lấy số assertion hoặc số hunk làm số mẫu.

| Case | Quan sát và nguyên nhân đề xuất | Nhãn / vị trí | Kiến nghị |
|---|---|---|---|
| pvlib-python-1072 | `np.diff(index).astype(float)` gặp `Timedelta` từ timestamp có timezone và báo TypeError tại temperature.py:602. Patch lấy số giây qua `Series.diff().dt.total_seconds()` rồi đổi sang giờ. Đây là giả định không đúng về biểu diễn/API thời gian; không có bằng chứng thiếu dependency. | API/type; `pvlib/temperature.py::fuentes`, dòng base 602–603 | Giữ ứng viên silver; chắc chắn cao trong môi trường đã ghim. |
| pvlib-python-1854 | Truyền một `Array` vào `PVSystem` đi tới `len(arrays)` và báo không có len tại pvsystem.py:223. Patch nhận diện Array đơn và bọc tuple một phần tử. Patch cũng mở rộng mô tả input được hỗ trợ. | API/type; `pvlib/pvsystem.py::PVSystem.__init__`, dòng base 223–230 | Giữ ứng viên silver cho tương thích Array đơn; không khái quát mọi iterable. |
| pvlib-python-1707 | Với `n=1, L=0`, test mong IAM bằng 0 tại 90/100 độ nhưng base trả NaN. Công thức có mẫu số bằng 0 và thiếu xử lý ranh giới ánh sáng từ phía sau; patch bổ sung ranh giới này và xử lý cảnh báo số học. | logic/value; `pvlib/iam.py::physical`, dòng base 166–218 | Giữ ứng viên silver. NaN/cảnh báo không tự trở thành lỗi API/type. |
| pvlib-python-1606 | Tối ưu golden-section ném `Iterations exceeded maximum` tại tools.py:383. Trần vòng lặp ước lượng riêng dừng trước khi thỏa hội tụ trong case đã lưu. Patch bỏ trần này, dùng độ rộng khoảng và trả ước lượng midpoint. | logic/value; `pvlib/tools.py::_golden_sect_DataFrame`, dòng base 351–393 | Giữ ứng viên silver; patch có nhiều thay đổi liên quan, log chứng minh trực tiếp lỗi dừng sớm, không chứng minh từng hunk là lỗi độc lập. |

**Đánh giá sử dụng:** test chỉ là nơi phát hiện; target trỏ hàm sản phẩm gây lỗi. Input chẩn đoán chỉ có log và code truy xuất từ bản lỗi, không có repair patch, assessment hay nhãn. Không phát hiện lý do loại chỉ vì comment upstream. Chưa chốt retrieval v2 cuối nên chưa kết luận coverage/leakage cho input cuối; bản prototype dùng retrieval hiện hành của pilot.

**Phần người dùng review:** có thể xem xét bốn lập luận và kiến nghị giữ ở trên; chưa yêu cầu tự dò code/log. Việc tiếp tục thu thập không tự xác nhận nhãn hoặc phê duyệt dùng để train.

## Sphinx và pytest — wave 1

Bốn case tiếp theo cũng đã qua đối chiếu source/test inventory, patch, F2P/P2P và log fixed pass. [Chi tiết và hash](evidence/dataset-v2-sphinx-pytest-wave1-review.json). Cả bốn nhãn đề xuất là logic/value; không lấy tên exception hoặc chữ “config” làm nhãn tự động.

| Case | Chuỗi nguyên nhân và bằng chứng | Vị trí đề xuất / độ chắc chắn | Kiến nghị và giới hạn |
|---|---|---|---|
| sphinx-7910 | `_skip_member` tra class qua globals của wrapper đã decorate. Lookup sai bị bắt exception, dẫn đến không nhận diện class sở hữu method. Test nhận None thay vì False. Patch unwrap trước lookup. | `sphinx/ext/napoleon/__init__.py::_skip_member`, base:441; vừa | Giữ ứng viên silver. Exception trung gian bị nuốt nên cơ chế namespace là suy luận từ code/patch, không có trace riêng. |
| sphinx-11192 | `index_page` nằm trong `write_doc`, pha ghi song song. Test search index chỉ có `index`, thiếu `nosearch` và `tocitem`. Patch chuyển cập nhật index sang pha serialized. | `sphinx/builders/html/__init__.py::StandaloneHTMLBuilder.write_doc` và `write_doc_serialized`; vừa | Giữ ứng viên silver. Log chứng minh mất mục index; trạng thái riêng của worker là giải thích từ cấu trúc code/patch, không phải phép đo bộ nhớ bổ sung. |
| pytest-10051 | `caplog.clear()` gọi reset để gán một list mới, nhưng stash của pha call vẫn trỏ list cũ. `get_records('call')` còn LogRecord cũ thay vì rỗng. Patch xóa list tại chỗ. Base:399/699 thể hiện đọc/lưu reference vào stash. | `src/_pytest/logging.py::LogCaptureHandler.reset` và `LogCaptureFixture.clear`; cao | Giữ ứng viên silver. Đây là code sản phẩm pytest; tên `_pytest` không khiến nó thành file test. |
| pytest-11044 | `testpaths` không khớp file, code chuyển sang tìm từ invocation directory nhưng thiếu cảnh báo cấu hình. Test không tìm thấy `No files were found in testpaths`; patch thêm cảnh báo và giữ fallback. | `src/_pytest/config/__init__.py::Config.parse`, base:1382–1387; vừa | Giữ ứng viên silver, nhãn tạm logic/value cho thiếu hành vi cảnh báo. Trigger là cấu hình nhưng chưa có bằng chứng dependency hoặc môi trường bị hỏng. |

Input prototype vẫn chỉ gồm log và failing code truy xuất không dùng reference. Target/repair/assessment nằm riêng. Nhận định, kiến nghị giữ, xác nhận người dùng và gold là các phần khác nhau; tất cả xác nhận của người dùng cho nhóm mới này còn pending. Không biến các trường hợp chắc chắn vừa thành nhãn gold.

## Hai case held-out đầu tiên

Rà nguyên nhân sau khi [input protocol v3](../data-manifests/dataset-v2-input-protocol.json) đã khóa, không dùng các mẫu này để chỉnh retrieval. [Receipt và hash](evidence/dataset-v2-first-heldout-review.json).

| Case / role | Kết luận và bằng chứng | Nhận định / kiến nghị |
|---|---|---|
| seaborn-3276 / validation | Base/fixed đạt strict gate. `norm=None` có mặt trong dictionary nên điều kiện `"norm" not in kws` bỏ qua vmin/vmax, làm màu khác với khi không truyền norm. JUnit báo khác RGBA; issue cũng mô tả mất vmin/vmax. Patch kiểm tra giá trị None ở `seaborn/matrix.py:301`. | logic/value tại `_HeatMapper.plot`, chắc chắn cao. Giữ ứng viên silver; target/repair/issue nằm ngoài input chẩn đoán. Đã xuất theo v3, vẫn pending final curation và xác nhận. |
| xarray-3812 / test | Base/fixed đạt strict gate: OPTIONS display_style từ text sang html, test mới đòi html. Issue “Turn on _repr_html_ by default?” hỏi thay đổi một mặc định đã có lựa chọn khác, không nêu defect hiện hữu. | Loại khỏi cohort real-fault v2 vì thay đổi tính năng/mặc định. Không ép nhãn logic/value chỉ do assertion fail. Giữ lượt thử, strict result, log/hash và lý do loại; không xuất mẫu này vào dataset. |

Số tái hiện đạt có thể lớn hơn số ứng viên được giữ. Không mô tả log tái dựng local là log CI lịch sử; không suy actor từ tác giả PR. Người dùng chưa xác nhận các kiến nghị mới hoặc nhãn gold.

## Bốn mẫu đầu được rà ở wave 2

[Receipt, source/patch/log hashes và bản xuất v3](evidence/dataset-v2-wave2-first4-review.json). Cả bốn có base fail, fixed pass và F2P/P2P khớp; issue nguồn xác nhận đây là hành vi lỗi hiện hữu. Các kiến nghị sau còn chờ người dùng xác nhận.

| Case | Nguyên nhân và bằng chứng | Nhãn / vị trí đề xuất | Kiến nghị |
|---|---|---|---|
| marshmallow-1359 | DateTime lồng trong List/Tuple nhận container làm đối số schema, nhưng đọc `schema.opts` như một Schema. Log báo List không có opts tại fields.py:1117. Patch lấy opts từ root Schema. | API/type; `src/marshmallow/fields.py::DateTime._bind_to_schema` | Giữ ứng viên silver; chắc chắn cao. Đây là regression được issue mô tả, không phải thiếu dependency. |
| astroid-1268 | Visitor dispatch gọi `visit_unknown` chưa được triển khai. Log báo AsStringVisitor không có method đó; patch bổ sung method trả representation của Unknown. | API/type; `astroid/nodes/as_string.py::AsStringVisitor.visit_unknown` | Giữ ứng viên silver; ghi rõ causal absence, không bịa dòng method trong bản lỗi. NodeNG.accept là nơi phát hiện. |
| pytest-11160 | `WarningsRecorder.pop` lấy subclass đầu tiên, bỏ qua exact match hoặc lớp phù hợp hơn ở phía sau. Hai assertion nhận Child/ChildOfChild thay vì Parent/Child. | logic/value; `src/_pytest/recwarn.py::WarningsRecorder.pop` | Giữ ứng viên silver; lỗi chọn phần tử theo thứ tự, không phải warning class không hợp lệ. |
| sphinx-7350 | Khi phát sinh directive attribute/method, Napoleon không truyền tiếp noindex đã có trong options. Test thấy thiếu hai dòng `:noindex:`. | logic/value; `sphinx/ext/napoleon/docstring.py::GoogleDocstring._parse_attributes_section` và `_parse_methods_section` | Giữ ứng viên silver; đây là bỏ sót option đã tồn tại. Issue yêu cầu sửa việc option bị bỏ qua. |

Đã xuất cả bốn bằng input v3 đã khóa; reference, issue và assessment vẫn ở ngoài input. Chưa có nhãn gold hoặc training approval. Các mẫu không thấy causal function trong retrieved code vẫn giữ nguyên trạng thái coverage, không thêm reference vào truy xuất.

## Hai mẫu train tiếp theo ở wave 2

[Receipt và hash nguồn/log](evidence/dataset-v2-wave2-next2-review.json). Cả hai qua full real_evidence và xuất input v3 cố định; chưa có xác nhận người dùng, gold hoặc training approval.

| Case | Quan sát và giải thích | Nhãn/vị trí đề xuất; kiến nghị |
|---|---|---|
| sympy-24102 | Hai test parser báo SyntaxError ở mathematica.py:909, fixed pass. Biểu thức tokenizer tại dòng657 áp regex định hướng ASCII lên cả ký tự Hy Lạp, làm mất toán hạng; patch giữ nguyên toán hạng non-ASCII. | logic/value, MathematicaParser._from_mathematica_to_tokens; cao. Python không sai grammar: đây là exception do thư viện báo khi xử lý input hợp lệ. Giữ ứng viên silver. |
| marshmallow-1343 | Dữ liệu nested sai kiểu trả None; validator vẫn subscript như mapping và chỉ bắt KeyError. JUnit báo NoneType not subscriptable tại schema.py:894, fixed pass sau khi bắt thêm TypeError. | API/type, BaseSchema._invoke_field_validators; vừa. Mô tả việc dùng interface mapping trên None, đồng thời ghi ranh giới taxonomy với logic/error-path guarding. Giữ ứng viên silver. |

Log là tái dựng local; exception name không tự quyết định nhãn. Input chỉ có failing code/log, không chứa repair/issue/assessment. Người dùng review kết luận, không phải tự dò lại code/log.

## Bốn mẫu heldout tiếp theo

[Receipt, hash và xuất v3](evidence/dataset-v2-heldout-wave2-four-review.json). Đã rà sau khi input protocol khóa; không chỉnh retrieval từ heldout.

| Case / role | Quan sát → nguyên nhân đề xuất | Nhãn / vị trí và kiến nghị |
|---|---|---|
| seaborn-3407 / validation | MultiIndex tuple bị chuyển thành ndarray; pandas nhận thành nhiều key, báo KeyError [1] not in index. Giữ list tránh làm mất biểu diễn tuple. Fixed pass. | logic/value, PairGrid.map_diag tại seaborn/axisgrid.py:1475; giữ silver. Lỗi ở pandas là điểm phát hiện, không tự thành lỗi dependency. |
| xarray-3677 / test | Dataset.merge đưa DataArray vào nhánh cần interface items(), không đổi sang Dataset. Log báo thiếu DataArray.items; fixed pass. | API/type, Dataset.merge tại xarray/core/dataset.py:3607; giữ silver. common.py.__getattr__ là nơi phát hiện. |
| xarray-4629 / test | merge_attrs trả dictionary attrs đầu vào theo reference. Sửa attrs ở kết quả làm nguồn đổi x từ0 thành2. Fixed pass sau shallow copy. | logic/value, merge_attrs tại xarray/core/merge.py:504; giữ silver. Không khẳng định deep-copy mọi giá trị lồng nhau. |
| requests-6028 / test | Ghép lại URL bằng netloc nhưng bỏ phần auth được parse riêng, mất user/password trong hai test utility. Fixed pass. | logic/value, prepend_scheme_if_needed tại requests/utils.py:966–982; giữ silver. Không gọi proxy/network, không coi HTTP407 trong issue là kết quả local. |

Cả bốn đã đối chiếu full inventory, patch/log/JUnit và source F2P/P2P; Requests dùng profile hiệu chỉnh ID đã khai báo. Silver, xác nhận người dùng/gold/training vẫn pending. xarray4098 chưa được gán nhãn/chọn: issue chỉ nói groupby nên hỗ trợ name=None, còn cần phân biệt sửa lỗi với mở rộng điều kiện API.

## Bốn mẫu train: GitPython và wave 2

[Receipt, full inventory/log/patch hashes và bản xuất v3](evidence/dataset-v2-train-plus-gitpython-four-review.json). Nhãn đề xuất dưới đây còn pending xác nhận/gold/training.

| Case | Chuỗi nguyên nhân và phạm vi chứng minh | Nhãn / vị trí đề xuất |
|---|---|---|
| GitPython-946 | Constructor tzoffset cần offset, nhưng pickle mặc định không cung cấp đối số khi dựng lại object. Test pickle.loads báo thiếu secs_west_of_utc; sửa __reduce__ cung cấp constructor/offset/name và test pass. Control dashify pass hai phía. | API/type; tzoffset.__reduce__ (causal absence) và tzoffset.__init__, git/objects/util.py. Giữ silver; không bịa dòng method chưa có hoặc khẳng định đã chạy chương trình multiprocessing trong issue. |
| pytest-7571 | set_level đổi cả logger và handler, nhưng state/finalizer chỉ lưu/khôi phục logger. Handler level rò sang test kế tiếp; test nested nhận2fail thay vì3pass. Fixed pass. | logic/value; LogCaptureFixture._finalize, set_level và __init__, src/_pytest/logging.py. Giữ silver; chỉ xác nhận chuỗi test đã lưu, không mọi cách gọi set_level lặp lại. |
| SymPy-20916 | Regex module chỉ nhận chữ/digit ASCII, nên split_super_sub không tách Unicode letter/digit thành subscript. Assertion nhận tên chưa tách và list subscript rỗng; fixed pass. | logic/value; <module> (regex _name_with_digits_p) và split_super_sub, sympy/printing/conventions.py. Giữ silver. Ký tự Unicode ngoài BMP bị JUnit hiển thị #x...; source test thực có Unicode, không phải chuỗi literal #x. |
| astroid-1196 | Dict.getitem gọi .getitem lên AST Name của biểu thức unpack, chưa infer thành Dict. Hai test báo Name thiếu getitem tại node_classes.py:2364; fixed pass khi infer/check type trước. | API/type; Dict.getitem, astroid/nodes/node_classes.py. Giữ silver; TODO về overriding là giới hạn riêng, không coi mọi pattern unpack đều đã kiểm chứng. |

GitPython dùng upstream recovered local expectations, không phải F2P/P2P có sẵn từ nguồn. Cả bốn input chỉ là log/failing code theo v3 khóa; reference, patch, issue và nhận định ở ngoài input.

## AIDev: một lỗi cú pháp được kiểm chứng local

[Review/hash](evidence/dataset-v2-aidev-first-compilation-review.json), [coverage input](evidence/dataset-v2-aidev-compilation-input-coverage.json), run `reproduce-20261123T120616750003Z`. Case `aidev-3232895285`, repo tinystork/zeanalyser, [PR52](https://github.com/tinystork/zeanalyser/pull/52). Nguồn ghim từ AIDev; base/head là hai commit thật, không phải candidate synthetic.

- **Kết luận:** base không biên dịch được với Python3.11; head biên dịch pass bằng cùng owned harness. Đây là kiểm tra cú pháp local, chưa chạy GUI, dependency hay test pytest của repo; không phải log CI lịch sử.
- **Bằng chứng/cơ chế:** block sau `if processed_count > 0` dùng17dấu cách từ dòng3180, rồi lùi về16ở dòng3185; mức16không có trong stack indentation. Log báo IndentationError tại3185. Patch sửa block về16dấu cách; source blobs, full inventories và harness đều khớp hash.
- **Vị trí đề xuất:** syntax / `analyse_gui.py::AstroImageAnalyzerGUI.finalize_analysis`, chắc chắn cao. Header3117 và toàn bộ prefix trước nó không đổi so với fixed. Đây là hàm hiện hữu trong file lỗi cú pháp, không phải causal absence; dùng trường unparseable_definitions riêng. Dòng Python phát hiện lỗi và đầu block gây lỗi được phân biệt.
- **Kiến nghị:** giữ ứng viên silver cho chẩn đoán; không dùng làm seed sinh vì chỉ có compile check. AIDev metadata cho biết tác giả PR sửa lỗi, không chứng minh ai đưa lỗi vào code. Input giữ source/log, repair/PR/nhận định ở ngoài.
- **Giới hạn input/người dùng review:** v3 lấy được file lỗi nhưng không có tên finalize_analysis trong input đã xuất; không coi đây là mẫu đã đủ evidence để model trả đúng hàm. Giữ kết quả coverage thay vì thêm đáp án vào input hoặc loại âm thầm. Gold và training eligibility vẫn pending. Người dùng review các kết luận/kiến nghị này; không phải tự phân tích lại log.

## Sáu lượt AIDev từ đợt sàng lọc 20

[Receipt, run IDs, hash và nhận định](evidence/dataset-v2-aidev-screen20-compilation-review.json). Cả sáu giữ vai trò repo đã ghim trước kết quả. Chỉ kiểm chứng biên dịch Python3.11 bằng owned harness; không gọi là test chức năng hoặc CI lịch sử. Không có generator tự gán nhãn cho các case thật này.

| Case / role | Code → hành vi → log | Kiến nghị |
|---|---|---|
| 3194109543 / train | `Gallery_tab.add_tag_changes`: `last_tag` dòng718 ngang mức `if`716 nên block chỉ có comment, không có statement. Log báo expected an indented block, fixed pass khi indent assignment. Header507 không đổi. | syntax, chắc chắn cao; giữ ứng viên silver, đã export v4. |
| 3245143429 / validation | `_determine_bpjs_field_name`: sau docstring, assignment161 thụt thêm mức dù không mở block. Log unexpected indent, fixed pass. Repair còn sửa các nhánh khác; không coi từng lỗi tiềm ẩn là một lượt đã thực thi riêng. | syntax, chắc chắn cao; giữ ứng viên silver, đã export v4. |
| 3263598324 / validation | `AutoML.py`: khai báo class ở8932 bị đưa ra module, trong khi class tiếp theo tại8958 vẫn indent4; parser không có mức4 để quay về. Log phát hiện tại8958, repair đổi khai báo8932. | syntax, `<module>` vì nguyên nhân nằm ở khai báo class; giữ silver. Retrieval v4 chưa trả vị trí tham chiếu module: ghi miss, không sửa protocol từ heldout. |
| 3137319809 / train | `resolve` được chuyển từ module vào `AttackAction`, nhưng base và fixed đều compile pass. Thay đổi ownership có thể ảnh hưởng hành vi; compile-only không kiểm chứng được điều đó. | Loại khỏi subset lỗi cú pháp của harness này; không kết luận repo không có lỗi, không gán syntax theo tiêu đề. |
| 3136962971 / test | Đổi nesting của các thao tác reproject/combine; base và fixed đều compile pass. | Không xuất mẫu lỗi từ kết quả này; không suy nhãn từ thay đổi indentation, không tự retry test khác. |
| 3226294394 / train | Docstring tại6 không indent sau `def print_message`5; log expected an indented block, fixed pass. Repair còn thêm import/fallback và đổi annotation header. | Đề xuất syntax / `print_message`, nhưng giữ pending binding, chưa export: validator hiện yêu cầu prefix/header không đổi. Không ép sang module hoặc causal absence để vượt gate. |

GPL3 của case3226294394 được đọc từ LICENSE của đúng base; API hiện tại gợi ý MIT không thay giấy phép nguồn đã ghim. Lần chuẩn bị thất bại trước đó vẫn lưu; đây là lượt tái hiện đầu tiên, không phải retry môi trường.

Tất cả source/log/patch giữ nguyên. Input chỉ có failing source và log, không chứa repair, PR body hay assessment. Comment tự nhiên và stack trace không tự bị coi là lộ đáp án. Các nhãn/vị trí trên là nhận định kỹ thuật; người dùng review kết luận/kiến nghị, không phải tự dò lại log. Xác nhận người dùng, gold và training eligibility vẫn pending.

## Export v4, giữ lịch sử v3

[Kiểm tra chuyển27mẫu](evidence/dataset-v2-uniform-v4-export-27.json), [calibration train51](evidence/dataset-v2-retrieval-v4-train-calibration-51-r2.json), [protocol](../data-manifests/dataset-v2-input-protocol-v4.json). Cùng27danh tính, không cộng thêm27mẫu:26input không đổi; chỉ case3232895285 bổ sung được header hàm từ source quan sát. Nhãn/vị trí nguyên nhân và assessment không đổi, v3/raw giữ nguyên. Phần coverage v3 ở mục cũ là kết quả lịch sử, không bị viết lại.

Sau ba export mới, hiện có30ứng viên silver khác danh tính; chưa có final selection v2. Calibration16/51→17/51 là độ hiện diện header sau crop, không phải độ chính xác model. Với các mẫu mới, trường reference_location_retrieved trong receipt chỉ đo metadata retrieval trước token crop; không suy thành điểm hàm hay chẩn đoán.

## Rà13case tồn sau tái hiện

[Receipt, code/log hashes và assessment từng mẫu](evidence/dataset-v2-backlog13-data-review.json). Đã kiểm tra lại toàn bộ inventory source/test, patch và JUnit bằng `real_evidence`; xuất theo input v4 đã khóa. Không chạy lại source/model cho review.

| Case | Code → hành vi → log | Nhãn/vị trí đề xuất; kiến nghị |
|---|---|---|
| pydicom-1562 | So string PatientName trực tiếp với key Tag/int thay vì chuẩn hóa; trả False dù annotation/API cho phép keyword. Fixed chuẩn hóa Tag. | API/type; `dictionary_has_tag`; giữ silver, cao. Lỗi quan sát là boolean sai, không phải TypeError. |
| marshmallow-1229 | List/Mapping không nhận/truyền only/exclude đến Nested khi khởi tạo và bind; tám assertion về lựa chọn field sai, fixed pass. | logic/value; `List.__init__`, `List._bind_to_schema`, `Mapping.__init__`, `Mapping._bind_to_schema`; giữ, cao. |
| sphinx-9281 | Enum rơi vào repr chung, trả `<MyEnum.FOO: 1>` thay vì `MyEnum.FOO`; fixed xử lý Enum riêng. | logic/value; `object_description`; giữ, cao; lỗi biểu diễn có phạm vi hẹp. |
| pytest-9681 | Tạo module placeholder dù package thật có thể import; placeholder che package và làm import tests.subpath báo không phải package. | logic/value; `insert_missing_modules`; giữ, cao. Không phải thiếu dependency bên ngoài. |
| sympy-11787 | Bỏ mẫu số trước tìm nghiệm đưa nghiệm đã bị khử trở lại; test nhận -2 thay vì -1 cho biểu thức đã lưu. | logic/value; `nsolve`; giữ, cao. Không dùng ví dụ khác trong issue như một run đã đo. |
| seaborn-3216 | Figure do người dùng cấp bị đặt layout engine=None dù không yêu cầu đổi; test nhận NoneType thay MockEngine. | logic/value; `Plotter._finalize_figure`; giữ, cao; chưa đo lại ảnh/title. |
| seaborn-3217 | Đổi width riêng sang data space rồi căn giữa tuyến tính gây sai mép bar trên log scale; hai mép lẽ ra trùng lại khác nhau. | logic/value; `Plotter._unscale_coords` và `BarBase._make_patches`; giữ, cao. |
| seaborn-3394 | pd.NA còn trong suy kiểu nên dữ liệu số thành categorical; đường coordinate giữ nullable Int64 thay float. | logic/value; `_core.rules.variable_type`, `_oldcore.VectorPlotter.comp_data`; giữ, cao. |
| xarray-4098 | GroupBy chặn tên None bằng ValueError thay vì dùng tên mặc định; fixed pass. | logic/value; `GroupBy.__init__`; giữ đề xuất silver, vừa. Issue rất ngắn; ranh giới sửa restriction hay mở rộng API cần giữ trong curation. |
| xarray-5131 | Chuỗi repr có một space ngay trước newline, làm nhiều assertion biểu diễn fail; fixed bỏ space. | logic/value; `GroupBy.__repr__`; giữ, cao. Không gọi là lỗi cấu hình flake8 hay CI lịch sử đã đo. |
| sphinx-8951 | Thêm toán tử spaceship của C++20 vào grammar parser; log DefinitionError trên cú pháp C++ mới được hỗ trợ. | Kiến nghị loại khỏi subset lỗi hiện hữu vì là mở rộng tính năng; Python source không sai syntax. |
| pvlib-1653 | Issue có lỗi mô hình thật, nhưng patch đồng thời thêm string_factor trước angle_of_repose. Test mới gọi10đối số hoặc bị bind đối số thứ9 sang angle cũ. | Quarantine: lỗi giao diện mới và sai số mô hình bị trộn trong log, chưa xuất một nhãn đơn để train. Không sửa test hoặc chạy lại ngầm. |
| pvlib-1737 | Test mới truyền encoding, base chỉ báo unexpected keyword; patch còn đổi đọc thời gian/file. | Quarantine: failure này chưa tách riêng lỗi file/phút ban đầu. Giữ evidence, chưa xuất làm lỗi gốc được chứng minh. |

Mười bản export mới là ứng viên, không phải mười mẫu đã duyệt huấn luyện. Tổng hiện40danh tính silver v4; toàn bộ human confirmation, gold và training eligibility còn pending. Các comment/source/log trong input đã xác định, repair/issue/assessment ở ngoài. Các kiến nghị trên là phần để người dùng review, không phải yêu cầu người dùng tự phân tích code/log lại.

## Tám case wave3 và pip

[Receipt/hash/assessment](evidence/dataset-v2-wave3-plus-pip-review.json): sáu export silver, hai yêu cầu mở rộng tính năng được kiến nghị loại. Hai profile hiệu chỉnh vẫn là hai danh tính nguồn cũ, không tạo thêm case mới.

| Case | Quan sát → nguyên nhân đề xuất | Kiến nghị |
|---|---|---|
| xarray-2905 | `getattr(data, values, data)` bóc `.values` của object bất kỳ, làm đổi shape/kiểu trước dựng Variable. Log ValueError về dimensions/ndim; fixed giới hạn bóc giá trị cho đối tượng pandas. | API/type; `as_compatible_data`; giữ, cao. Profile r1 bổ sung bottleneck/sparse để toàn bộ P2P hết skip; test/source không sửa. |
| xarray-4419 | Dict kết quả chèn biến merge trước các biến concat, không tái lập đúng thứ tự ban đầu; assertion nhận x thay time. | logic/value; `_dataset_concat`; giữ, cao. Hunk ghi tên helper ensure_common_dims nhưng dòng sửa nằm ngoài helper. |
| xarray-3156 | Thiếu kiểm tra group rỗng ở constructor; test mong ValueError nhưng không raise. | logic/value; `GroupBy.__init__`; giữ, cao. StopIteration là mô tả issue, không phải exception đã thấy trong run này. |
| xarray-4802 | `np.ndim > 0` không đảm bảo có `.item()`; list một phần tử gây AttributeError. | API/type; `CFScaleOffsetCoder.decode`; giữ, cao; fixed chuyển sang ndarray trước lấy scalar. |
| xarray-3406 | Nhãn nhóm NaN và dữ liệu không được lọc đồng bộ; index10 vượt size9. | logic/value; `GroupBy.__init__`; giữ, cao; không chạy lại ví dụ ngẫu nhiên trong issue. |
| pip-10079 | So Link/URL nguyên trạng làm fragment egg dư thừa bị xem khác package; drop-egg assertion fail trên base, fixed pass; control khác hash pass cả hai. | logic/value; `links_equivalent`; giữ, cao. Unit offline, không phải full pip install hay log CI lịch sử; nguồn train không cung cấp F2P/P2P. |
| xarray-4248 | Issue yêu cầu hiển thị đơn vị trong overview; patch thêm hook biểu diễn inline. | Loại feature extension khỏi subset lỗi hiện hữu, không ép nhãn theo assertion mới. |
| xarray-3364 | Yêu cầu concat linh hoạt hơn khi thiếu biến; code cũ chủ động từ chối, patch đổi chính sách. | Loại feature extension; ValueError không tự chứng minh lỗi gốc. |

Nguồn pip đã đối chiếu original repair với blob upstream, giấy phép MIT tại base và hai node unit chọn trước chạy. Profile đầu lỗi do hai ghim setuptools/wheel của recipe mâu thuẫn bootstrap runner; chỉ r1 loại hai ghim trùng, raw thất bại vẫn giữ. Không tự thêm lần thử thứ ba.

## AIDev projected groups: load_icon

[Receipt](evidence/dataset-v2-aidev3857454812-review.json), run `reproduce-20261123T201622155100Z`, case3857454812 / validation. Source được lấy từ projection metadata tại revision ghim, không tạo body thay thế; Git blobs/API merge/license tại base được kiểm tra riêng.

Trong `19build_updated_v6.py`, try308 indent8 nhưng assignment309 vẫn indent8 nên try không có body. Log phát hiện309; repair một dòng dedent try về4. Fixed compile pass; header `load_icon`287 và prefix không đổi. Kiến nghị syntax / load_icon, chắc chắn cao cho lỗi grammar đã đo. Chưa import Tk/Pillow, chưa chạy GUI/icon và không dùng compile-only làm seed sinh. Input v4 lấy được vị trí hàm trước crop; không suy thành điểm chẩn đoán.

Ứng viên LSB-Helsinki không được thử vì chưa thấy giấy phép ở đúng base, dù API hiện tại gợi ý MIT. Metadata/title discovery không được cộng thành mẫu đạt. Sau đợt này47prototype khác danh tính; human/gold/training eligibility vẫn pending, final v2 selection vẫn0.

## Sàng lọc dependency/configuration sau khi hoàn tất lô nguồn

[Sàng lọc20case](../data-manifests/dataset-v2-aidev-dependency-screen-results20.json) có18case cần điều tra tiếp,1patch lớn và1HTTPerror. Đây là metadata, không phải18mẫu lỗi được chứng minh. [Triage4 chỉ đọc diff](evidence/dataset-v2-dependency-static-triage4.json) giữ hash và phần chưa biết:

| Case | Quan sát từ diff | Kiến nghị tiếp theo |
|---|---|---|
| Open-ipa-Library4023568668 | Thêm project root vào sys.path trước import src.orchestrator | Điều tra cách gọi chương trình và package resolution; chưa kết luận thiếu thư viện ngoài |
| Monkey-Head-Project3122497433 | Thêm pyyaml vào install_requires | Kiểm tra import thực tế và môi trường sạch; dependency bắc cầu có thể che lỗi |
| capsule-mcp3126899461 | Thêm fastapi trong pyproject | Kiểm tra fastmcp có cung cấp fastapi bắc cầu hay không, chưa có log fail/pass |
| pyics4005390637 | Diff thể hiện lặp bảng project.scripts/tool.setuptools ở base và sửa nhiều phần packaging | Ưu tiên xác minh file/license ở commit ghim; cần policy kiểm tra TOML và input cấu hình rõ ràng trước chạy/export |

Chưa có log thực thi cho bốn case này, chưa gán nhãn silver hoặc vị trí được xác nhận. Không có generator tham gia; gold/human/training vẫn pending. Không đưa patch sửa hoặc nhận định ở đây vào input chẩn đoán. 44case strict mới còn chờ phân tích nhân quả; tổng prototype vẫn47.


## Lô đã hoàn tất: năm case đầu

[Receipt và hash evidence](evidence/dataset-v2-completed-wave-first5-review.json). Cả năm đáp ứng kiểm chứng base/fixed với cùng test patch; không chạy lại để review. Các vị trí dưới đây là nguyên nhân đề xuất ở source base, khác dòng test phát hiện lỗi.

| Case | Quan sát và nguyên nhân | Kiến nghị |
|---|---|---|
| xarray4075, test | Weighted._sum_of_weights dòng145 dùng phép giảm boolean nên tổng hai trọng số thành1; mean thành2thay vì1. Fixed chuyển trọng số sang int. | Silver logic/value, chắc chắn cao |
| xarray3905, test | short_data_repr dòng450 trả repr trực tiếp; log ghi601dòng, yêu cầu<50. Fixed giới hạn độ dài nhánh này. | Silver logic/value, chắc chắn cao; không phải hỏng dữ liệu số |
| astroid1978, train | InspectBuilder.imported_member dòng474 gọi getattr không giữ/định tuyến stdout/stderr; test caplog thiếu chuỗi INFO mong đợi. Fixed ghi lại qua logger. | Silver logic/value, chắc chắn vừa: test mô phỏng hook, chưa chứng minh mọi FutureWarning từ numpy được xử lý |
| pytest8022, train | Session.collect dòng772–775 áp đặc lệ __init__.py cho cả DoctestModule và chỉ yield phần tử đầu; log1test thay vì2. Fixed chỉ áp cho Package. | Silver logic/value, chắc chắn cao |
| xarray4966, test | Bốn test yêu cầu giải mã unsigned thành signed với _Unsigned=false thất bại ở base, fixed pass. Issue mô tả quy ước trước đó chưa được hỗ trợ. | Quarantine ranh giới bug/feature; chưa gán taxonomy hoặc export |

Repair/issue/assessment nằm riêng khỏi input v4, không có nhãn generator cho các lỗi nguồn này. Kiến nghị giữ bốn prototype để tuyển chọn tiếp; người dùng chưa xác nhận nhãn, gold và training eligibility vẫn pending. Tổng51prototype (syntax5/API-type12/logic-value34/dependency0), finalselected0. Đếm đầy đủ theo run ID sửa backlog trước rà từ44thành45, còn40sau năm case này.


## Lô đã hoàn tất: năm case tiếp theo

[Receipt đầy đủ](evidence/dataset-v2-completed-wave-next5-review.json); cùng test patch trên base/fixed, inventory và log/reference hash đã kiểm tra. Đây là năm đề xuất silver, không phải gold hoặc duyệt training.

| Case train | Code → hành vi → log | Nhãn/vị trí đề xuất và giới hạn |
|---|---|---|
| Sphinx9711 | So sánh chuỗi3.9>3.10 làm từ chối phiên bản đủ mới; saved test báo VersionRequirementError, fixed pass | logic/value / verify_needs_extensions; không phải dependency chưa cài |
| Sympy21259 | Range.as_relational thiếu ràng buộc modulo bước nhảy; Range.size loại biểu thức symbolic trước rút gọn | logic/value / Range.as_relational, Range.size; mức vừa, repair hai cơ chế. So sánh biểu thức step1 đơn thuần chưa chứng minh lỗi ngữ nghĩa; step2 và cardinality hỗ trợ kết luận |
| Pytest11178 | _repr_compare trừ None và float khi tạo chi tiết assertion; outer test nhận2dòng thay6, traceback có TypeError tại269 | API/type / ApproxMapping._repr_compare; lỗi tạo báo cáo, không phải phép so sánh ban đầu đáng ra phải pass;16skip giữ nguyên |
| Sphinx8435 | Hai documenter không truyền autodoc_type_aliases vào get_type_hints; in int thay vì myint | logic/value / DataDocumenter.add_directive_header, AttributeDocumenter.add_directive_header; cấu hình hợp lệ bị bỏ qua |
| Sympy15225 | _finger tính trọng số cả lần xuất hiện phủ định gây trùng fingerprint; bool_map trả mapping cho XOR/XNOR | logic/value / _finger; repair cũng sửa đường trả no-match trong bool_map, test không tách tác động từng edit |

Tổng56prototype:syntax5/API-type13/logic-value38/dependency0. Còn35saved strict outcomes chưa rà; finalselected0. Repair, issue và nhận định không vào input v4; không có generator label cho các case thật này. Người dùng cần review kết luận/kiến nghị khi bàn giao, không cần tự lần lại log từ đầu.


## Lô đã hoàn tất: năm case thứ ba và hai GitPython mới

[Review5](evidence/dataset-v2-completed-wave-third5-review.json) / [GitPython2](evidence/dataset-v2-gitpython-two-review.json): inventory, hash patch/log và test IDs đã đối chiếu, không chạy lại để phân tích.

| Case | Code → hành vi → log | Kiến nghị |
|---|---|---|
| pvlib1213 | _compute_wavelet bắt đầu bằng tín hiệu đã lấy trung bình, thiếu detail scale nhỏ nhất và lệch crop/alignment. Saved test có12scale thay13; kiểm tra tổng wavelet sai3/10000phần tử, sai số lớn nhất0,1. Fixed13test pass. | logic/value / _compute_wavelet, cao; nhiều edit liên quan, không tách hiệu quả từng edit |
| Sphinx10427 | update_defvalue gán __signature__ trực tiếp cho bound classmethod, lỗi bị catch; default hiển thị giá trị đã evaluate thay tên biểu thức. Fixed xử lý storage và cls. | API/type / update_defvalue, cao; log là assertion về text, không có uncaught AttributeError |
| Sympy23191 | Chèn tên vector tại dấu ngoặc phải đầu tiên bên trong biểu thức thay vì ngoặc ngoài cùng; i_C lọt giữa sin/cos trong saved diff. Fixed4test pass. | logic/value / PrettyPrinter._print_BasisDependent, cao; lỗi biểu diễn, không phải tính vector sai |
| pvlib1616 | Hai base failures dùng keyword n_ar mới; source issue yêu cầu thêm mô hình AR coating | Loại khỏi subset lỗi hiện có: feature extension, không ép thành API/type |
| Sympy13852 | Base giữ polylog(2,2) unevaluated; test mới đòi closed form. Patch cũng sửa nhánh s=1 nhưng các test được chọn chưa chứng minh lỗi nhánh đó. | Loại evidence bổ sung phép evaluate; chưa gán lỗi số học từ biểu thức chưa rút gọn |
| GitPython1314 | Actor._main_actor gọi default() khi tạo argument cho get_value, dù config đã có name/email. Mock getpass bị gọi, assertion True is not false. Fixed2node pass. | logic/value / Actor._main_actor, cao; Actor là tên class, không phải nhãn người/agent gây lỗi |
| GitPython1547 | Hai hàm đổi múi giờ coi HHMM là giờ thập phân: +0001 ra-36thay-60giây; chiều ngược ra+0550thay+0530. Fixed3node pass. | logic/value / utctz_to_altz, altz_to_utctz_str, cao |

GitPython dùng test upstream gốc được phục hồi, có local expectations riêng; nguồn SWEtrain không cung cấp F2P/P2P. Lần đầu cả hai case dừng vì thiếu plugin do pyproject yêu cầu; đúng một profile hiệu chỉnh khai báo plugin đã đạt, không sửa test/source. Đây là tái hiện local, không phải log CI lịch sử.

Tổng61prototype (syntax5/API-type14/logic-value42/dependency0), còn30saved strict outcomes chưa rà; human/gold/training vẫn pending, finalselected0. Các nhận định/repair nằm ngoài input v4. Kiến nghị giữ năm prototype mới để tuyển chọn tiếp, không tự phê duyệt huấn luyện.


## Lô đã hoàn tất: mười review tiếp và pip4430

[Review4th5](evidence/dataset-v2-completed-wave-fourth5-review.json) / [review5th5](evidence/dataset-v2-completed-wave-fifth5-review.json) / [pip4430](evidence/dataset-v2-pip4430-review.json). Tất cả kết luận dựa trên source/diff/test/JUnit đã lưu, kiểm tra inventory/hash/reference; không chạy lại để rà dữ liệu.

| Case | Bằng chứng và nguyên nhân đề xuất | Kiến nghị |
|---|---|---|
| pydicom944 | convert_single_string chỉ bỏ một space; log còn2space từ3padding. Fixed loop bỏ padding; test còn kiểm tra NUL và multivalue. | logic/value, cao. Base dừng ở assert đầu; chưa chứng minh độc lập lỗi MultiString hoặc charset KeyError lịch sử |
| astroid2240 | Arguments.arguments chỉ gom positional nodes; test nhận fruit thay fruit,args,b,c,kwargs. Fixed bổ sung aggregation/variadic nodes. | logic/value, vừa; repair nhiều phần và phạm vi API all-arguments cần người dùng review.187test tổng,9skip,0fail ởfixed |
| pvlib1589 | _ground_angle/masking_angle tính1/gcr vớigcr0, haiZeroDivisionError; công thức fixed loại trung gian chia0. | logic/value, cao; kiểm chứng haihelper, chưa thêm thí nghiệm hệPV |
| pydicom965 | Empty SQ sauwrite/read thànhNone thay[]; empty_value_for_VR thiếu nhánhSQ đầu tiên. | API/type, cao về representation contract; local làassert None!=[], không phải loglen(None) lịch sử |
| pytest9646 | Item.__init_subclass__ phátwarning khi định nghĩa class; testwarnings-as-errors fail trước giai đoạn tạo node. Fixed dời việc check và chỉwarning một lần/class. | logic/value, cao; cấu hình hợp lệ làm lộ sai lifecycle, không phải cấu hình người dùng hỏng |
| pip4430 | auto_decode truyềnNone từlocale.getpreferredencoding vào bytes.decode; TypeError tạiencoding.py31. Fixedfallbackdefaultencoding và cả2node pass. | API/type, cao; localeNone do test upstream mock, không phải đo locale thật của host |

Năm case còn lại (Sphinx8273/10325/11109,Sympy20049,pvlib1764) bị loại khỏi subset lỗi hiện có: lần lượt thêm thư mục section manpage, danh sách inherited classes, tùy chọn Literal ngắn, tự suy vận tốc và method_kwargs solver. Test mới yêu cầu tính năng chưa tồn tại; không ép thành nhãn lỗi vì base fail/fixed pass.

Lô pip4 được báo riêng trong [audit thực thi](evidence/dataset-v2-pip-four-execution-summary.json):9569pass cảhairole dưới UTF8 nên khôngxácnhận;4982bị chặn bởi conftest.get_marker củapytestcũ trước khi đo subprocess.9050lầnđầu vướngimport-order distutils; một r1tườngminh vượt lỗi đó nhưng thiếu helper csv23, không thử profile thứba. Các lỗi harness này không được gán thành dependency/configuration cho sản phẩm. Bốn recipe chuẩn bị bị thừa lineage của template đã được phát hiện và thay trước chạy; lịch sử/hash giữ riêng, không cộng vào profile đã thực thi.

Tổng67prototype:syntax5/API-type16/logic-value46/dependency0; còn20strict chưareview, finalselected0. Human/gold/training eligibility tiếp tục pending; sourceissue/repair/assessment nằm ngoài inputv4. Giữ sáu prototype mới để tuyển chọn tiếp; user review kết luận còn quan trọng, không phải tự dò lại log.

## Năm review tiếp theo và một case cấu hình

[Review5 đã lưu](evidence/dataset-v2-completed-wave-sixth5-review.json): giữ bốn ứng viên logic/value (Sympy21596, Sphinx11445, pytest8033, pvlib1089); loại Sympy18351 khỏi subset lỗi hiện hữu vì mở rộng tính năng matrix printer. Đã đối chiếu inventory/hash/reference qua `real_evidence`; bốn export V4 nâng tổng lên71, không phải71mẫu đã duyệt train.

[Review backend train AIDev3985713186](evidence/dataset-v2-train-backend-config-review.json): dòng3 `pyproject.toml` trỏ `setuptools.backends._legacy:_Backend`, module không có trong môi trường setuptools75.6.0 đã ghim. Cùng harness báo ModuleNotFoundError ở base và pass sau thay thành `setuptools.build_meta`. Đề xuất **dependency/configuration**, vị trí `pyproject.toml::<module>`, chắc chắn cao trong phạm vi nạp backend. Nơi phát hiện là hàm harness; nguyên nhân nằm ở cấu hình sản phẩm.

Kiến nghị giữ assessment silver nhưng **chưa export**: cần giao thức input cấu hình được hiệu chỉnh/freeze trên train, vì V4 chỉ lấy Python. Chưa chứng minh wheel build, cài project hoặc chạy ứng dụng; không được dùng làm seed sinh. Không có output generator, chưa có input chẩn đoán nên chưa kết luận leakage cho input cuối. PR metadata không chứng minh actor gây lỗi. Human confirmation, gold và training eligibility vẫn pending; không cần người dùng tự phân tích lại log từ đầu.

## Năm review kế tiếp từ evidence cũ

[Chi tiết](evidence/dataset-v2-completed-wave-seventh5-review.json) giữ ba ứng viên: pytest9709 (API/type, `approx` nhận collection không có thứ tự và bỏ sót indexed sequence), Sympy12270 (logic/value, trả None khi tách hệ số âm hợp lệ), pydicom1033 (logic/value, ép callback bulk-data vốn tùy chọn thay vì fallback InlineBinary). Với pydicom, traceback trong issue cũ là AttributeError nhưng log local thực tế là TypeError; nhãn và giải thích bám log local đã lưu, không đồng nhất hai sự kiện.

Sphinx8552 (thêm mục Receives) và pytest7939 (thêm alias --sw-skip) bị loại khỏi subset lỗi hiện hữu: test thất bại đòi tính năng mới. Các thay đổi phụ trong patch không tự trở thành lỗi đã chứng minh. Cả năm đã qua đối chiếu inventory/hash/source references; không chạy lại. Tổng74prototypeV4 sau ba export, human/gold/training vẫn pending; xem snapshot cho trạng thái mới hơn.

## AIDev: bốn lỗi cú pháp mới, một trường hợp chưa xác nhận

[Review và hash](evidence/dataset-v2-aidev-syntax-licensed-five-review.json) dùng log compile-only đã lưu, giữ input V4, không chạy ứng dụng hoặc model trong review:

| Case / role | Quan sát và nguyên nhân đề xuất | Vị trí / kiến nghị |
|---|---|---|
| TI_IP_checker3561290605 / validation | SyntaxError dòng67: hai biến ip_list1 và ip_list2 đứng cạnh nhau thiếu toán tử +. Patch còn sửa nhiều chỗ; compiler chỉ chứng minh lỗi đầu tiên trước khi chạy chương trình. | get_unique_ips; giữ silver syntax, không khẳng định UI/API hoặc các lỗi sau đã được thực thi. |
| SlideManager3750825784 / train | SyntaxError dòng449: dấu nháy của f-string bị escape ngoài chuỗi, gây line-continuation không hợp lệ. | IndexService.rebuild_for_files; giữ silver syntax, chưa kiểm thử render slide/vector. |
| Amon3987537006 / test | SyntaxError dòng2410: log_event( mở ngoặc nhưng không đóng; bản sửa bỏ block logging thừa. | AmonCore.call_mcp_tool; giữ silver syntax, không gọi MCP/server. |
| RPG3647749931 / train | IndentationError phát hiện ở dấu đóng ngoặc dòng126; trước các f-string thiếu baseline_context = (. | AssessmentAgent._assess_single; giữ silver syntax, phân biệt nơi phát hiện với chỗ thiếu câu lệnh. |
| tsce_demo3134162238 / train | Cả base/fixed đều compile pass. Patch thêm sanitizer cho chuỗi script sinh lúc runtime; phép compile source không đo output đó. | Chưa xác nhận bằng phép kiểm tra này; không sinh hoặc chạy lại script để lấp bằng chứng. |

Bốn header hàm được đối chiếu với prefix source không đổi và AST bản sửa; không gán thành hàm mới bị thiếu. Tổng78prototype V4 (syntax9/API-type17/logic-value52), thêm1assessment cấu hình chưaexport. Mọi xác nhận người dùng, gold và training eligibility còn pending; chưa đạt cổng v2 cuối.

## Input V5 và mẫu cấu hình đã xuất

[Hiệu chỉnh52train](evidence/dataset-v2-config-input-v5-train-calibration52.json) giữ nguyên51prompt cũ và thêm cấu hình lỗi vào input của case backend; số17/52→18/52 chỉ đo sự hiện diện file/hàm sau crop, không phải accuracy. [Protocol V5](../data-manifests/dataset-v2-input-protocol-v5.json) được freeze trước bước chuyển/export; không lấy patch/nhãn làm đầu vào truy xuất.

[Audit chuyển và export](evidence/dataset-v2-input-v5-migration-config-export.json) xác nhận78input/reference/assessment byte-identical;312fileV4 không đổihash. Một assessment backend đã có từ trước được xuất thành mẫu thứ79 với cùng nhãn silver đề xuất và giới hạn nạp backend local, không phải fullbuild/seed sinh. Các đoạn “chưaexport” bên trên là lịch sử trước mốc này. Không cộng78mẫu chuyển phiên bản thành78case mới; human/gold/training eligibility vẫn pending, finalselected0.

## Marshmallow1524: lỗi logic validator sau hiệu chỉnh ID nguồn

[Review/hash](evidence/dataset-v2-marshmallow1524-review.json): năm test base không ném ValidationError cho URL/email chứa newline; cùng132test đều pass fixed. Regex dùng `$`, vốn chấp nhận vị trí trước newline cuối, thay vì `\Z` kiểm tra cuối chuỗi nghiêm ngặt. Đề xuất logic/value; URL có vị trí `URL.RegexMemoizer._regex_generator` dòng68. Regex Email là class constants khởi tạo ở phần thân class, được biểu diễn bằng `<module>` theo schema hiện hành; đây là định vị thô, không tự gán hàm caller `Email.__call__` thành chỗ định nghĩa lỗi.

Profile r1 chỉ sửa phép ghép ID theo parser nguồn đã ghim, không sửa source/test/dependency/command hoặc verdict raw cũ. Đã qua đối chiếu inventory, patch, F2P/P2P, log/hash/cleanup. Giữ thêm một ứng viên silver, tổng80prototypeV5; chưa đo tác động bảo mật, chưa có gold hoặc phê duyệt train.

## Rà hàng chờ 61 lượt tái hiện đạt ngày 28/11/2026

Đã rà hết các lượt đạt còn thiếu biên nhận tại thời điểm lập hàng chờ. Hồ sơ từng case ghi quan sát trong test, cơ chế, vị trí đề xuất và hash của patch, log, JUnit cùng các file nguồn được viện dẫn. [Biên nhận 61 lượt](evidence/dataset-v2-collection-backlog-nov28-review.json).

| Kiến nghị | Số lượt | Căn cứ |
|---|---:|---|
| Giữ để kiểm tra và xuất silver V5 | 33 | 31 train, 2 test. Có 24 logic/value, 8 API/type và 1 dependency/configuration. |
| Loại khỏi tập lỗi hiện có | 12 | Các test chỉ xác nhận tính năng hoặc tham số mới chưa có trong base. |
| Chờ làm rõ bằng chứng | 16 | 11 trường hợp chưa rõ hợp đồng trước sửa, 4 trường hợp log đo khác lỗi được mô tả, 1 trường hợp có nhiều nguyên nhân với cách biểu diễn vị trí chưa chốt. |

Ví dụ pytest9798 cho thấy trình dựng thông báo khi so sánh sequence đã nhập NumPy chỉ để lấy giá trị vô cực. Cài đặt thiếu NumPy vẫn chạy tới chỗ so sánh nhưng log không dựng được chi tiết mismatch. Đề xuất `dependency/configuration` tại `ApproxSequenceLike._repr_compare`. Xarray4339 ghi nhận cả tham số fallback đã được mô tả nhưng vắng trong chữ ký `StringAccessor.get` và tùy chọn của `StringAccessor.wrap` không được chuyển tiếp. Hai vị trí cùng thuộc một case `API/type`.

Audit đầy đủ ngày 28/11 đã xuất cả 33 đề xuất sau khi kiểm tra inventory base/fixed, hash evidence và giao thức V5. Tổng có 114 prototype, gồm 89 train, 10 validation và 15 test. Bản tạm trên D và bản xuất hiện hành khớp hash. Nhãn gold, xác nhận người dùng và quyền dùng để huấn luyện của các mẫu mới đều `pending`. Các nhóm Sphinx cùng file cần được kiểm tra họ trùng lặp trước khi chọn bộ cuối. [Kết quả audit trong snapshot](../data-manifests/dataset-v2-status.json).

## Xarray và Seaborn — lô held-out tiếp theo

Ba lượt đã đối chiếu patch, hash file nguồn và log base/fixed. Vị trí dưới đây là dòng của bản lỗi. [Chi tiết, run IDs và hash](evidence/dataset-v2-measured-heldout-followup-review.json).

| Case | Quan sát và nguyên nhân | Nhãn và vị trí đề xuất | Kiến nghị |
|---|---|---|---|
| Seaborn 2946 | Callable estimator đi qua `Series.agg`, làm phép so với scalar sinh Series và báo lỗi giá trị chân lý mơ hồ. Bản sửa gọi callable một lần với cả cột. | `logic/value`, `seaborn/_statistics.py`, `EstimateAggregator.__call__`, dòng 481 | Giữ prototype validation. |
| Xarray 7229 | `keep_attrs=True` dùng thuộc tính cấp DataArray làm giá trị chung. Tọa độ ghi `x_da` thay vì `x_coord` như assert yêu cầu. | `logic/value`, `xarray/core/computation.py`, `where`, dòng 1863–1866 | Giữ prototype test. |
| Seaborn 3190 | Hai giá trị boolean đi qua phép đổi đơn vị và transform, rồi bị trừ để tính span. NumPy báo TypeError. Bản sửa chuyển hai đầu mút sang float. | `API/type`, `seaborn/_core/scales.py`, `ContinuousBase._setup`, dòng 349–351 | Giữ prototype validation. |

Cả ba đã xuất V5 với input gồm log và code, còn patch và nhãn nằm trong evidence/reference. Xác nhận người dùng, gold và quyền dùng để huấn luyện vẫn pending.

## AIDev train — hai lỗi cú pháp

- **Fermentatorium 4060392403:** `app.py` cấp module, dòng 428–431. Một nhánh `if` có comment nhưng thiếu câu lệnh nên Python báo `IndentationError` khi đến `except`. Bản sửa thêm `pass` cho nhánh `if` và lệnh ghi cảnh báo cho nhánh `except`.
- **KManager 3771144807:** `vermietung/models.py`, thân class `Vertrag`, dòng 333–338. Lời gọi khai báo `CharField` thiếu dấu đóng. Schema file/hàm dùng `<module>` cho vị trí ngoài phương thức, còn receipt giữ dòng và tên class.

Cả hai bản lỗi fail và bản sửa pass cùng phép kiểm tra biên dịch trong Docker. Hai mẫu đã xuất V5 train với nhãn `syntax` silver. Bằng chứng chỉ xác nhận cú pháp trong môi trường đã ghim. Gold và quyền dùng để huấn luyện còn pending. [Review, run IDs và hash](evidence/dataset-v2-aidev-train-syntax-groups33-38-review.json).

## AIDev — lô bảy hồ sơ lỗi hiếm ngày 30/11

Năm lượt base fail và fixed pass qua harness đã ghim. Ba lỗi cú pháp train là constructor sai thụt lề, phép gán vào lời gọi hàm và dấu backtick thừa. Mẫu test syntax là f-string xuống dòng ở Python 3.11. Mẫu test dependency/configuration trỏ đến backend setuptools không tồn tại trong môi trường đã ghim. Cả năm được xuất V5. Phép kiểm tra backend chỉ xác nhận import và sự hiện diện của hook. Gold và quyền dùng để huấn luyện vẫn pending. [Review và hash nguồn](evidence/dataset-v2-aidev-rare-real-cohort-nov30-review.json).


## Hai lỗi cú pháp train — hoàn tất ngày 12/12

| Case | Quan sát đã kiểm chứng | Vị trí và giới hạn | Kiến nghị |
|---|---|---|---|
| Unit conversion 3644542903 | Dictionary dùng `"c" := celsius` ở dòng 455; base SyntaxError, fixed compile pass. | Lỗi trong async_setup nhưng prefix thay đổi trước header, nên mapper lưu `<module>`. Chưa chạy Home Assistant. | Giữ prototype silver train. |
| Pierwszy 3569300314 | Method chèn sai và dòng 195 thụt lề bất ngờ; base IndentationError, fixed compile pass. | Header method di chuyển trong patch; mapper lưu `<module>`. Chưa kiểm giá trị tính toán. | Giữ prototype silver train. |

[Review và hash](evidence/dataset-v2-dec12-next40-syntax2-review.json). Hai lượt dùng cùng harness compile-only giữa base/fixed, tổng 147 giây. Kho 372 V5: 291 train, 40 validation, 41 test. Gold và quyền train chưa được duyệt. [Bàn giao](evidence/dataset-v2-dec12-batch-handoff.json).


## Lô tiếp tục ngày 15/12 — 7 profile, 3 V5

| Nguồn | Split | Kết quả quan sát | Kiến nghị |
|---|---|---|---|
| Sims4ModSorter 3533632238 | train | Thiếu dấu đóng items.sort, base SyntaxError tại 5902, fixed pass; định vị Sims4ModSorterApp.on_scan.worker có prefix bất biến. | Giữ prototype silver. |
| conanserverstatus 3599938161 | train | List mở ở 179 bị chèn assignment và đoạn logging rơi rớt; compiler báo mismatch tại 228; fixed pass. Mapper giữ module do header thay đổi. | Giữ prototype silver. |
| Fame2PyGen 3368354833 | test | Backslash ngoài dấu quote của f-string ở 180/188 làm SyntaxError; fixed pass, hàm generate_pipeline_script có prefix bất biến. | Giữ prototype silver. |
| Limbuswiki 3739532069 và Portable-Alpha 3377518139 | validation | Cả base/fixed đều compile pass trong môi trường ghim. | Không xuất từ các profile này; không suy nhãn từ title. |
| Runyoro 3262259849 | test | Base/fixed đều compile pass, không chạy script train. | Không xuất, không retry. |
| Composer2 3152049055 | test | Git archive không xuất được tên PDF có colon trên Windows, chưa build/test. | Giữ hold compatibility; không rename/drop source. |

[Review train](evidence/dataset-v2-dec15-train-compile2-review.json), [Fame test](evidence/dataset-v2-dec15-fame-test-review.json), [milestone/log/hash](evidence/dataset-v2-dec15-collection-milestone.json). Chỉ kiểm grammar bằng harness local, chưa chứng minh behavior ứng dụng hoặc CI lịch sử. Kho 375 V5 gồm 293 train, 40 validation, 42 test; gold và quyền train chưa duyệt. Triage và chỉ mục review cũ giúp tiếp tục từ checkpoint, không thay kết luận đã ghi.

## Ba nguồn dependency — hoàn tất ngày 15/12

Thêm 2 validation và 1 test từ video-sweep, agp_tool và podonos; cả ba base fail/fixed pass qua import harness local. Đã audit/export bằng Docker, kho hiện 378 V5 (293/42/43). Vị trí config không được retrieval V5 chọn trong cả ba input; giữ hạn chế này và không thay retrieval theo heldout. Gold, xác nhận người dùng và quyền train vẫn pending. [Phân tích và giới hạn](dependency-trio-review.md), [publication/hash](evidence/dataset-v2-dec15-isolated-audit-publication.json).

## Pilot real700 — hoàn tất ngày 21/12, thêm hai prototype train

Cùng harness biên dịch Python 3.11 giữa bản base và fixed, hai case mới đều base fail/fixed pass. Đây là tái hiện local; chưa xác nhận CI lịch sử hoặc hành vi đầy đủ của ứng dụng. Không có generator tham gia, actor vẫn unknown.

| Case và run | Code → lỗi quan sát → bản sửa | Nhận định và kiến nghị |
|---|---|---|
| AIDev 3118241762, `reproduce-20261220T204929593400Z` | `comparateur_jsonV9/app.py:529` ghép `print(result.stdout)` và `return` trên cùng dòng không có dấu phân cách, gây `SyntaxError`. Patch tách câu lệnh và sửa thêm các điểm cú pháp khác trong file; fixed compile pass. | Đề xuất silver `syntax`, `FaultEditor.run_coherence_check_step`, độ chắc chắn cao theo code/log. Giữ prototype train, với giới hạn đây là một case có nhiều chỗ sửa; vị trí chính là lỗi compiler đầu tiên. Chưa chạy GUI, API dịch hoặc subprocess của ứng dụng. |
| AIDev 3509799464, `reproduce-20261220T205054341420Z` | `src/knowledge_base/git_ops.py` có `try` ngoài trong `GitOperations.push` thiếu `except/finally`. Compiler báo tại header `add_commit_push:181` kế tiếp. Patch bỏ wrapper và hạ thụt lề, giữ các handler hẹp; fixed compile pass. | Đề xuất silver `syntax`, vị trí nguyên nhân `GitOperations.push`, độ chắc chắn cao. Giữ prototype train. Dòng phát hiện 181 khác vị trí nguyên nhân; chưa import module, kiểm Git push hoặc mạng. Các thay đổi xử lý exception chưa được kiểm hành vi. |

[Assessment, hash manifest và giới hạn từng mẫu](evidence/dataset-v2-real700-pilot-review-request.json); log base/fixed và JUnit nằm trong thư mục run tương ứng, ngoài Git. Audit cô lập đã kiểm patch/source/log/hash trước xuất, với biên nhận tại `runs/dataset-v2-20261122T190232092876Z/collection/review-c90d64c9f3c7469f846699e6cff876c2/publication.json`. Không chạy lại case để viết review.

Input V5 giữ log/code, patch và assessment ở phần reference/evidence riêng; không có nhãn generator tự đề xuất. Chưa kết luận thêm về comment nếu không dẫn đoạn input cụ thể; không dùng từ khóa để loại mẫu. Kiến nghị giữ prototype là phân tích kỹ thuật, chưa phải phê duyệt train hoặc gold. Xác nhận người dùng, gold và training eligibility của cả hai vẫn **pending**. Kho hiện **380 (295 train/42 validation/43 test)**; [checkpoint](../data-manifests/dataset-v2-checkpoint.json) và [bàn giao](evidence/dataset-v2-real700-implementation-handoff.json) phân biệt số prototype với số tuyển chọn.

## Hai mẫu SWE tham chiếu — xuất ngày 21/12, kho 382

| Mẫu | Bằng chứng và nguyên nhân | Nhận định kỹ thuật |
|---|---|---|
| Sphinx 8621, train; `reproduce-20261221T002450839123Z` | `KeyboardTransform.pattern` trong `sphinx/builders/html/transforms.py:40` cũng bắt dấu phân cách ở đầu/cuối chuỗi. `KeyboardTransform.run` tách chuỗi và tạo node từ phần rỗng, sinh thẻ `kbd` rỗng khi phím là `-` hoặc tổ hợp kết thúc bằng `^`. Log base báo assertion sai HTML; patch chỉ tách dấu ở giữa hai ký tự. Hai F2P và 31 P2P đều khớp đủ điều kiện giữa base/fixed. | Đề xuất silver `logic/value`, độ chắc chắn cao. Vị trí causal là class attribute; schema file/hàm lưu `<module>`, phần giải thích giữ rõ `KeyboardTransform.pattern` và hàm tiêu thụ `KeyboardTransform.run`. Dòng test báo lỗi `tests/test_markup.py:102` là nơi phát hiện. Giữ prototype, chưa duyệt train. |
| Xarray 6721, test; `reproduce-20261221T002607509330Z` | `get_chunksizes` trong `xarray/core/common.py` gọi `hasattr(v.data, 'chunks')`; việc đọc property `.data` đã truy cập dữ liệu lazy trước khi kiểm tra metadata. Test `test_chunks_does_not_load_data` ném `UnexpectedDataAccess`. Patch đọc `v._data`; một F2P và toàn bộ 1.405 P2P khớp trong cả hai vai trò. | Đề xuất silver `logic/value`, `xarray/core/common.py::get_chunksizes`, độ chắc chắn cao theo code/patch/log. Giữ prototype test. Phần truy cập ngoài ý muốn là nguyên nhân; exception của test là tín hiệu phát hiện. |

Mỗi case có đúng một correction có bằng chứng: Sphinx dùng parser ID nguồn tách whitespace, Xarray thêm dependency test tùy chọn `numbagg==0.2.1` ở cả hai môi trường. Parent unconfirmed và raw/test/reference IDs giữ nguyên; không bỏ test skip hoặc sửa output. [Evidence correction](evidence/dataset-v2-real700-reference8-corrections.json), [assessment/hash](evidence/dataset-v2-real700-swe-two-review-request.json), [bàn giao](evidence/dataset-v2-real700-swe-two-handoff.json). Log nằm ở `runs/<run_id>/historical-base.stdout.txt`, `historical-fixed.stdout.txt` và các JUnit tương ứng, ngoài Git.

Giới hạn input được ghi nhận: V5 **không lấy trúng file/hàm nguyên nhân của cả hai mẫu** trong top5; Sphinx bị xếp các hàm cảnh báo Jinja, Xarray lấy các wrapper indexing/variable. Đây là prototype có nguyên nhân được hỗ trợ bởi evidence ngoài input, chưa phải mẫu đã đủ điều kiện huấn luyện hoặc chấm định vị. Không thay retrieval, sửa input đã xuất hoặc loại heldout theo kết quả model. Không có generator tham gia; log/assertion/số dòng là evidence hợp lệ, patch/assessment nằm ngoài input chẩn đoán. Chưa kết luận thêm về comment nếu không có đoạn input cụ thể cần đánh giá. Xác nhận người dùng, gold và training eligibility đều **pending**; final selection vẫn 0.

## Lô ready6 — xuất ba Sphinx train ngày 21/12, kho 385

| Mẫu và run | Code → hành vi → bằng chứng | Kiến nghị kỹ thuật |
|---|---|---|
| Sphinx8620, `reproduce-20261221T003300013210Z` | `sphinx/builders/html/transforms.py::KeyboardTransform.run` tạo các node phím con nhưng không gắn CSS class `compound` cho node chứa. Hai assertion HTML Control+X và M-x M-s thiếu class trên base; bản sửa thêm class, cả2F2P/29P2P khớp. | Silver `logic/value`, chắc chắn cao cho cấu trúc HTML; chưa kiểm giao diện trong trình duyệt. Giữ prototype, chờ semantic dedup với8621/8719. |
| Sphinx8719, `reproduce-20261221T003535993793Z` | Cùng hàm trên tách `Caps Lock` thành hai phím. Bản sửa giữ tên phím nhiều từ; assertion Caps Lock chuyển fail→pass, 1F2P/33P2P khớp. | Silver `logic/value`, chắc chắn cao cho Caps Lock. Patch có các string literal liền nhau ở tên phím khác; không suy rộng rằng mọi tên đã được sửa đúng. |
| Sphinx8731, `reproduce-20261221T003818790674Z` | `sphinx/ext/napoleon/docstring.py::GoogleDocstring._parse_yields_section` gọi `_consume_returns_section` chưa bật type preprocessing. Base cho `:Yields: *str*` thay vì tham chiếu `:class:`; bản sửa chuyển type trước định dạng. 1F2P/46P2P khớp. | Silver `logic/value`, hai hàm causal nêu trên, chắc chắn cao trong phạm vi test chuyển docstring; chưa kiểm site hoặc intersphinx thực. |

[Assessment, manifest hashes và giới hạn](evidence/dataset-v2-real700-ready6-review-request.json), [publication, hash và mẫu số](evidence/dataset-v2-real700-ready6-handoff.json). Log/JUnit nằm trong `runs/<run_id>/historical-{base,fixed}.*`, không đưa raw vào Git. Cả ba được audit/export từ artifacts đã có, không chạy lại để viết review. V5 top5 đều không chứa vị trí causal; giữ input đã khóa và ghi hạn chế. Patch, nhãn và phân tích ở ngoài input; chưa có kết luận leakage bổ sung từ comment. Gold, xác nhận người dùng và training eligibility **pending**, final selected0. Ba case keyboard8620/8621/8719 cùng train, có registry [semantic family](../data-manifests/dataset-v2-real700-review-families.json), chưa đếm thành ba tình huống độc lập sau curation.

Ba Xarray trong ready6 chưa đạt:7120/7101 có P2P skip do dependency tùy chọn; nhóm đã infrastructure hold.6598 khớp toàn bộ reference được cung cấp nhưng toàn lệnh fixed còn fail với OutOfBoundsTimedelta; không thu hẹp test để ép pass. Giữ nguyên raw và không xuất từ các profile này.

## Phân biệt feature với lỗi — ba profile strict chưa xuất

[Scope review](evidence/dataset-v2-real700-feature-scope-review.json) giữ riêng Sphinx8658 (thêm kiểu custom section), Django15752 (thêm deprecation warning) và Django16208 (thêm log COMMIT/ROLLBACK). Test fail→pass chứng minh thay đổi theo yêu cầu mới; chưa chứng minh lỗi tính toán/giao tiếp cũ. Kiến nghị loại hai case đầu khỏi fault dataset và defer case observability; không ép taxonomy. Run IDs, manifest hashes và lý do nằm trong receipt, raw giữ nguyên. Đây là nhận định kỹ thuật, không phải xác nhận người dùng hoặc gold.

## Bốn lỗi Django ngày 21/12 — đã xuất, kho389

| Case | Code → hành vi → log | Nhận định kỹ thuật |
|---|---|---|
| 16333, `reproduce-20261221T012255571774Z` | `django/contrib/auth/forms.py::UserCreationForm.save` gọi parent với `commit=False`, rồi chỉ lưu user mà không gọi `save_m2m`. Test tạo organization và chọn qua form nhưng nhận queryset rỗng tại `tests/auth_tests/test_forms.py:273`. Bản sửa gọi deferred save; 1F2P/87P2P khớp. | Silver `logic/value`, chắc chắn cao trong phạm vi dữ liệu quan hệ của form. Không đánh giá bảo mật hay toàn bộ authentication. [Assessment/hash](evidence/dataset-v2-real700-django16333-review-request.json). |
| 15741, `reproduce-20261221T013750731305Z` | `django/utils/formats.py::get_format` đưa lazy proxy vào `getattr`, đòi tên thuộc tính kiểu `str`; TypeError tại dòng128. Bản sửa chuẩn hóa chuỗi trước cache/lookup. Sau correction nose duy nhất, cả2F2P/104P2P khớp, fixed106pass. | Silver `API/type`, chắc chắn cao. Parent có14setup errors giữ nguyên; không bỏ test để đạt. [Assessment](evidence/dataset-v2-real700-django15741-review-request.json), [environment proof](evidence/dataset-v2-real700-django15741-environment-review.json). |
| 15731, `reproduce-20261221T014543792268Z` | `django/db/models/manager.py::BaseManager._get_queryset_methods.create_method` sao name/doc nhưng thiếu wrapped-callable metadata. `inspect.signature` trả `(*args, **kwargs)` thay chữ ký bulk_create; assertion phát hiện tại `tests/basic/tests.py:745`. `functools.wraps` sửa metadata, 1F2P/58P2P khớp. | Silver `logic/value` cho thông tin signature sai; chưa quan sát lời gọi ứng dụng không tương thích. Ranh giới với nhãn API/interface vẫn mở để review. [Assessment/hash](evidence/dataset-v2-real700-django15731-review-request.json). |
| 16041, `reproduce-20261221T020133563972Z` | `django/forms/formsets.py::BaseFormSet.empty_form` truyền `empty_permitted` hai lần, trực tiếp và qua kwargs. Python báo duplicate-keyword TypeError tại dòng260. Bản sửa merge một dictionary với giá trị nội bộ ưu tiên; 2F2P/113P2P khớp, fixed115pass. | Silver `API/type`, chắc chắn cao cho cả normal/Jinja2 formset được test. Một correction bổ sung dependency test và giữ warning policy gốc; không sửa test hoặc output. [Assessment](evidence/dataset-v2-real700-django16041-review-request.json), [environment proof](evidence/dataset-v2-real700-django16041-environment-review.json). |

Đây là local reconstruction trên SQLite trong Docker, không phải log CI lịch sử. Không có generator; actor gây lỗi vẫn unknown. Log nằm trong `runs/<run_id>/historical-base.stdout.txt`, `historical-fixed.stdout.txt` và JUnit tương ứng, ngoài Git. Nhãn/repair/explanation dành cho reference, input V5 chỉ có execution log và code. Trích dẫn assertion/stack trace là bằng chứng hợp lệ; không loại mẫu theo từ khóa comment. Visibility của từng record được đối chiếu sau export, không sửa retrieval theo heldout. Kiến nghị giữ prototype là kết luận kỹ thuật; **human confirmation, gold và training eligibility vẫn pending**.

Django16379 không đạt: AST short-description mapping trỏ vào `BaseCacheTests`, một mixin chưa phải collected TestCase; cả hai lệnh báo node notfound và không test nào chạy. Giữ ngoài dataset, không bỏ control hoặc đoán subclass. [Hold và source hash](evidence/dataset-v2-real700-django16379-test-mapping-hold.json).

Hai audit đã xuất cả bốn record và kiểm16JSONhash mới; old385 nguyên vẹn qua hai lần đối chiếu liên tiếp. Kho **389 (299/46/44)**, final selected0. Trong raw V5 top5, cặp file/hàm causal xuất hiện ở16333/15741/16041;15731 thiếu cả file manager, bị nhiễu bởi từ signature. Chưa đo lại sau crop2048token, chưa có inference model; đây không phải điểm chẩn đoán. Giữ input đã khóa và hạn chế này. [Bàn giao/hash/visibility](evidence/dataset-v2-real700-django-four-handoff.json).

Nhóm năm source này dùng7profile, gồm hai parent chưa đạt và hai correction, có4strict/4V5. Từ timestamp đã lưu:1.454giây source execution,9,90strict/source-hour;2.403giây hợp các stage intake/source/audit được liệt kê,5,99V5/stage-hour. Wall hỗn hợp3.709giây gồm cả công việc khác/review,3,88V5/wall-hour; không phải benchmark thuần hoặc phép đo tiết kiệm token. [Mẫu số và operation IDs](evidence/dataset-v2-real700-django-four-throughput.json).

## Hai lỗi cấu trúc Python AIDev — kho391

| Mẫu validation | Code → hành vi → log | Kết luận kỹ thuật |
|---|---|---|
| 3533803259, `reproduce-20261221T022548753505Z` | `gemini_integration/gemini.py::generate_chat_response.process_response_stream` thừa một mức thụt lề sau lời gọi tool, không có block header mới. Compiler báo `IndentationError: unexpected indent` tại715; patch gốc dedent block, cùng harness pass. | Silver `syntax`, chắc chắn cao trong phạm vi compile. Không import module, gọi tool/Gemini/model hoặc xác nhận hành vi ứng dụng. |
| 3676618714, `reproduce-20261221T022741394715Z` | `.github/scripts/context_chunker.py::<module>` bắt đầu bằng `self.config`, tiếp theo là suite thụt lề nhưng thiếu class/function bao ngoài. Compiler dừng tại4. Patch gốc khôi phục imports/class/initializer và tổ chức lại script; compile pass. | Silver `syntax`, chắc chắn cao ở cấu trúc module; không gán hàm chưa tồn tại trong base. Patch còn nhiều thay đổi hành vi chưa kiểm. License Apache2.0 được xác minh ở commit gốc. |

[Assessment và manifest hashes](evidence/dataset-v2-real700-rare40-compile-review.json), [audit và kiểm tám JSONhash](evidence/dataset-v2-real700-rare40-compile-handoff.json). Hai lượt dùng cùng owned compile harness trên base/fixed; không có F2P/P2P từ nguồn, không phải hồi quy ứng dụng hoặc log CI lịch sử. Comment tự nhiên và compiler line là evidence hợp lệ; repair/assessment nằm ngoài input. Kiến nghị giữ làm prototype lỗi cú pháp, **human/gold/training vẫn pending**, không tự thành mẫu tuyển chọn. Old389 không đổi; kho391 (299/48/44), final selected0.
## Ba lỗi Django tiếp theo — đã xuất, kho394

| Case / run | Bằng chứng và nguyên nhân | Kiến nghị kỹ thuật |
|---|---|---|
| 16139 / `reproduce-20261221T024509201502Z` | `UserChangeForm.__init__` tạo link `../password/`, giữ username trong URL khi admin dùng `to_field`. Assertion tại `tests/auth_tests/test_forms.py:915` nhận `/testclient/password/` thay vì `/1/password/`. Patch dùng `instance.pk`; 1F2P/86P2P khớp, fixed87pass. | Silver `logic/value`, chắc chắn cao trong phạm vi tạo URL; không suy ra vấn đề bảo mật. [Assessment/hash](evidence/dataset-v2-real700-django16139-review-request.json). |
| 15799 / `reproduce-20261221T024833968403Z` | `BaseModelAdmin.formfield_for_manytomany` chỉ xét kiểu widget, bỏ qua `allow_multiple_selected=False`. Test tại `tests/admin_widgets/tests.py:294` nhận hướng dẫn chọn nhiều thay vì chuỗi rỗng. Patch kiểm capability; 1F2P/63P2P khớp, fixed64pass. | Silver `logic/value`, lỗi nội dung trợ giúp của capability đã có, không phải thêm feature. Chưa kiểm UI trình duyệt. [Assessment/hash](evidence/dataset-v2-real700-django15799-review-request.json). |
| 16306 / `reproduce-20261221T025208270741Z` | `BaseForm.__getitem__` trả BoundField cache trước khi kiểm `self.fields`. Field đã bị xóa vẫn truy cập được. Hai test normal/Jinja2 tại `tests/forms_tests/tests/test_forms.py:4595` không nhận KeyError; patch kiểm field hiện tại trước cache. 2F2P/223P2P khớp, fixed225pass. | Silver `logic/value`, cache invalidation đã được test chứng minh; không suy nhãn từ tiêu đề tối ưu hiệu năng. [Assessment/hash](evidence/dataset-v2-real700-django16306-review-request.json). |

Audit đã kiểm12JSONhash mới và giữ old391 bất biến; kho **394 (299/51/44)**. [Bàn giao, audit và mẫu số tốc độ](evidence/dataset-v2-real700-django-fresh3-handoff.json). Cả ba dùng tests gốc, không sửa source hoặc chạy lại để viết review; reference repair/assessment tách khỏi input. Chưa đo retrieval visibility của nhóm này, không sửa V5. Kiến nghị giữ prototype; **human confirmation/gold/training pending**, final selected0. Năm source còn lại của intake8 giữ hold trước trial do mô tả test không duy nhất, không đoán node hoặc bỏ control.
## Một lỗi metadata cấu hình train — đã xuất, kho395

`aidev-3835499259`, run `reproduce-20261221T031721714682Z`: root `pyproject.toml` khai báo `setuptools.build_meta` và `[project]` có name, thiếu cả version tĩnh và khai báo dynamic. Owned checker Setuptools75.6.0 báo `project must contain ['version'] properties`; patch gốc chỉ thêm `version = "1.6.3"`, cùng checker pass. Đề xuất silver **dependency/configuration**, vị trí `pyproject.toml::<module>` tại bảng project; không bịa dòng của field đang thiếu. Đây là metadata validation, không phải lỗi cú pháp Python, cài dependencies, backend build hoặc hồi quy ứng dụng.

[Assessment/hash](evidence/dataset-v2-real700-poe3835499259-review-request.json), [bàn giao và audit](evidence/dataset-v2-real700-metadata-first-handoff.json). Audit kiểm4JSONhash mới, old394 unchanged. Kho **395 (300/51/44)**; **final selected0, human/gold/training pending**. Root pyproject **không có trong raw V5 top5 snippets**; hiện chỉ log cho tín hiệu cấu hình, chưa đo model/postcrop. Giữ hạn chế retrieval và input đã khóa, không tự nhận mẫu này đủ điều kiện train. Mẫu metadata Ansible3797621902 cũ liên quan kiểu trường license, khác field version ở đây; không gộp thành trùng chỉ vì cùng checker/file name.

Case3361514482 giữ hold trước trial: API mô tả1file nhưng diff thật của pinned base/head có3file (`frontend/package.json`, `package-lock.json`, `pyproject.toml`). Không thu hẹp patch, đổi base hoặc đoán kết quả validator để lấy mẫu. Metadata-prep lỗi prefix trước đó chưa chạy source và chi phí/artifact vẫn giữ; một source đủ proof đã thực hiện đúng một first trial129giây và đạt local strict.

## Hai lỗi pytest train — đã xuất, kho397

| Mẫu và kết luận | Code → hành vi → log | Kiến nghị và giới hạn |
|---|---|---|
| `pytest-dev__pytest-7205`, run `reproduce-20261221T032952080703Z`; strict10F2P/16P2P, base10fail16pass, fixed26pass. | `src/_pytest/setuponly.py::_show_fixture_action` dùng format ngầm chuyển `cached_param` bytes sang chuỗi. Test gốc chạy tiến trình con `python -bb` khiến việc chuyển này báo BytesWarning; sửa dùng saferepr và đổi biểu diễn chuỗi thành có dấu nháy. Chín F2P khác kiểm biểu diễn mới; đây là một case, không phải10lỗi độc lập. | Đề xuất silver `logic/value`, chắc chắn vừa do ranh giới với `API/type`. RawV5 top5 có exact causal file/function; chưa đo sau crop/model. Giữ có điều kiện chốt taxonomy; chưa có nhãn gold hoặc quyền train. [Assessment](evidence/dataset-v2-real700-pytest7205-review-request.json). |
| `pytest-dev__pytest-7432`, run `reproduce-20261221T034340613103Z`; strict1F2P/77P2P, base1fail78pass, fixed79pass. | `src/_pytest/skipping.py::pytest_runtest_makereport` đặt bước sửa vị trí skip trong nhánh elif cuối. Nhánh runxfail chạy pass nên không sửa vị trí; log in skipping.py:239 thay vì test_sample.py:2, assertion gốc ở testing/test_skipping.py:261. Repair tách điều kiện thành if độc lập. | Đề xuất silver `logic/value`, chắc chắn cao cho hành vi được test. Một correction chỉ thêm toml0.10.2 vốn có trong setup.cfg gốc ở cả hai role; parent thiếu dependency dừng trước collection, JUnit null, giữ nguyên. RawV5 top5 thiếu causal file/function; không sửa input để bù. [Assessment](evidence/dataset-v2-real700-pytest7432-review-request.json), [environment](evidence/dataset-v2-real700-pytest7432-toml-environment.json). |

[Handoff/hash](evidence/dataset-v2-real700-pytest-two-handoff.json):8JSONhash mới đúng, old395 bất biến; tổng hai nguồn/3profile/2strict/2exports,379giây source. Rate19strict/source-hour chỉ tính execution; toàn chuỗi mixedwall1718giây đạt4,19V5/hour, có engineering/review/việc khác nên không dùng để khẳng định tăng tốc. Pool397=302/51/44, final selected0; **human/gold/training pending**. Đây là log local Python3.9, không CI lịch sử. Repair/assessment nằm ngoài diagnosis input, comment không tự là lý do loại. Nhóm path-reporting có thể có semantic overlap với các nguồn kế tiếp; chưa đếm là các họ lỗi độc lập. Không chạy lại test để viết review.
## Pytest5.4 lô tiếp — năm strict, bốn mẫu xuất, kho401

| Nguồn | Bằng chứng và nguyên nhân đề xuất | Kiến nghị |
|---|---|---|
|7158, run `reproduce-20261221T035759345795Z`|`skipping.py::pytest_runtest_makereport` dùng item.location tương đối rootdir nên log mất prefix tests/. Regression test_relpath_rootdir ở test_skipping.py:1193 đòi tests/test_1.py:2, base chỉ in test_1.py:2; repair dùng reportinfo.1F2P/74P2P đầy đủ, fixed76pass.|Silver logic/value, cao. Giữ prototype; rawV5 thiếu causal pair. Cùng hàm với7432 nhưng khác nhánh lỗi, semantic-family pending, không tự gộp/loại.|
|7352, run `reproduce-20261221T040009976160Z`|`pathlib.py::ensure_deletable`, dòng293, để OSError từ unlink thoát khỏi boolean predicate. Test gốc mock lỗi filesystem, không chứng minh một race thật đã xảy ra; repair suppress và trả False, normal removal vẫn True.1F2P/41P2P; fixed42pass.|Silver logic/value, cao cho missing exception handling, không suy dependency vì tên OSError. Giữ; rawV5 có exact causal pair.|
|7220, run `reproduce-20261221T040429875891Z`|`nodes.py::Node._repr_failure_py` luôn dùng relative path dù fixture đổi cwd. Outer test_nodes.py:87 fail vì log ../test_failure_with_changed_cwd.py thay vì absolute path. Inner assert False là dữ liệu hồi quy cố ý, không phải vị trí lỗi sản phẩm.1F2P/11P2P; fixed12pass.|Silver logic/value, cao. Giữ; rawV5 thiếu causal pair. Có liên quan lĩnh vực report-path, chưa chứng minh trùng semantic với7158/7432.|
|7373, run `reproduce-20261221T040939401835Z`|`mark/evaluate.py::cached_eval` dùng expression làm khóa mà không xét globals: skip=True của module1 bị dùng cho module2 skip=False. Test_mark.py:737 đòi1pass/1skip, base2skip.1F2P/81P2P đầy đủ; fixed91pass/1skip, skip ngoài các reference bắt buộc.|Silver logic/value, cao. Giữ; định vị hàm ở base, repair thay bằng compiled_eval. RawV5 thiếu causal pair.|
|7186, run `reproduce-20261221T040215801015Z`|Strict5F2P/121P2P, nhưng cả5basefail đều TypeError thiếu config/path/parent vì test gọi `_is_setup_py(path)` theo signature đã refactor, trước khi chạy path.read(). Chưa tái hiện Unicode/encoding theo issue gốc.|**Giữ ngoài phần xuất.** Không ép nhãn API/type để hợp thức hóa test-interface mismatch; không sửa test hoặc replay để lấy lỗi khác. [Hold](evidence/dataset-v2-real700-pytest7186-interface-hold.json).|
|7046, run `reproduce-20261221T041138868034Z`|Whole fixed còn test_keyword_option_parametrize[None-expected_passed0] fail, cũng fail ở base. Base167test/3fail/2skip, fixed167test/1fail/2skip; source F2P đã đổi nhưng kiểm soát/gate đầy đủ chưa đạt.|**Không xuất.** Giữ nguyên log và references; chưa có căn cứ correction môi trường, không bỏ control. [Hold](evidence/dataset-v2-real700-pytest7046-control-hold.json).|

[Assessment4](evidence/dataset-v2-real700-pytest-next4-review-request.json), [handoff/hash/tốc độ](evidence/dataset-v2-real700-pytest-six-handoff.json). Audit65giây,16JSONhash mới khớp và old397 bất biến. Tám nguồn đề xuất chỉ sáu chuẩn bị được, hai giữ ngoài trước trial do cần recipe test-reference/network riêng. Hai segment sau pause/resume thử tổng6nguồn/6profile,5strict,4exports; không chạy lại4terminal.748giây source,24,06strict/source-hour; toàn chuỗi mixedwall1200giây gồm pause/review/planning cho12V5/hour, không claim tăng tốc. Kho **401 (306/51/44)**, final selected0, **human/gold/training pending**. Exact causal pair trong rawV5 chỉ1/4; đây là hạn chế retrieval, không tự sửa input/loại mẫu hoặc coi là model score. Nhận định trên do phân tích evidence local, không generator label hoặc phê duyệt người dùng.
## 21/12/2026 — validation2 đạt, đang audit trước xuất

Django16037/16032 đều strict với tests gốc:1F2P/98P2P và2F2P/77P2P.16037 base báo sub-select9columns thay vì1; nguyên nhân Exists kế thừa Subquery.get_group_by_cols trước khi .exists() hạn chế projection, không phải EmptyResultSet trong giả thuyết metadata ban đầu.16032 báo4/10columns thay vì1 khi annotate/alias làm has_select_fields hiểu sai ý định chọn cột của IN subquery. Hai lỗi được phân tích tại [assessment](evidence/dataset-v2-real700-django-validation2-review-request.json); cùng triệu chứng không tự là trùng root cause. Kiểm chứng output/hash đang chạy, **chưa cộng vào kho401 ở mốc ghi này**, human/gold/training pending. Sáu nguồn của intake8 giữ trước trial do F2P short description chưa thuộc protocol hoặc P2P không duy nhất; không đoán node hoặc bỏ reference. Lô sau ưu tiên F2P có method/class rõ trong metadata, không đổi parser/gate.
### Đã xuất hai validation: kho403

Audit `review-a2787d768c264da8839af21ad23505c1` đã verified,8JSONhash mới khớp và old401 bất biến. Hai assessment16037/16032 đã xuất; kho **403=306train/53validation/44test**, final selected0, **human/gold/training pending**. Causal pair trong rawV5 **0/2**: top5 đều là cursor/error wrappers; không đổi input hoặc suy đây là điểm model. [Handoff403 và tốc độ](evidence/dataset-v2-real700-django-validation2-handoff.json). Hai nguồn khác root path dù log đều có sub-select width; semantic relation còn chờ rà, không tự tính thành một hoặc hai họ độc lập. Mục “đang audit” phía trên là trạng thái tại mốc trước, được kết quả này thay thế.
## Lô năm nguồn tiếp theo — xuất ba mẫu, kho406; goal paused

| Nguồn | Bằng chứng và nguyên nhân đề xuất | Kiến nghị |
|---|---|---|
|AIDev3760272404, run `reproduce-20261221T044020514463Z`, validation|`pyproject.toml::<module>`, [project.urls] dòng57–61, Documentation chứa placeholder thay vì URL. OwnedSetuptools75.6 báo `project.urls.Documentation must be url`; cùng validator trên repair1pass. Không độc lập kết luận các sửa email/description/license khác gây lỗi.|Silver dependency/configuration, cao cho local metadata check. Không install app/dependencies, build wheel/backend hoặc claim CI lịch sử. Giữ prototype; gold/human/train pending.|
|Pytest6214, run `reproduce-20261221T045326884765Z`, train|`src/_pytest/setupplan.py::pytest_fixture_setup` lưu cache key None khác fixturedef.cache_key(request); --setup-plan in thừa lifecycle events. Assertion setup_count2 thay vì1 ở setup_plan.py:66 và so dòng setup-show tại:110 fail;2F2P/1P2P đủ, fixed3pass.|Silver logic/value, cao. Chỉ lỗi hiển thị plan; ordinary fixture lifetimes đã đúng, không suy lỗi giá trị/runtime ứng dụng.|
|Pytest6197, run `reproduce-20261221T045550242899Z`, train|`src/_pytest/python.py::Package.collect` gọi eager `PyobjMixin._mount_obj_if_needed`, import package không cần và đưa src lên sys.path. Hai test gốc chờExitCode.OK nhưng nhậnINTERRUPTED/TESTS_FAILED ở test_collection.py:1267/1280.2F2P/145P2P đủ, fixed148pass/1skip ngoài reference.|Silver logic/value, cao. Inner assert False/expected ImportError là fixture hồi quy, không vị trí nguyên nhân sản phẩm. Giữ prototype, pending phê duyệt.|
|Django15774/16027, runs `reproduce-20261221T044407569847Z` / `reproduce-20261221T044807986705Z`|Fixed pass nhưng một sourceF2P đã pass trên base: test_get_supported_language_variant_null và test_depth_invalid. Whole original strict transition chưa đủ.|Không xuất, không bỏ reference hoặc retry môi trường không có căn cứ. [Hold](evidence/dataset-v2-real700-django15774-16027-reference-holds.json).|

[Assessment3](evidence/dataset-v2-real700-next5-publish3-review-request.json), [publication/pause handoff](evidence/dataset-v2-real700-next5-publication-pause-handoff.json). Kho **406=308train/54validation/44test**, final selected0, **human/gold/training pending**. Audit verified12JSONhash mới và old403 bất biến; rawV5 causal pair **0/3**, không sửa input hoặc gọi model. Lô5nguồn/5profile/3strict/3xuất,891giây source;12,12strict/source-hour, không phải tốc độ toàn chuỗi hoặc claim giảmusage. Goal đãpaused, không còn worker. Phần mở rộng ánh xạ control có158test (157pass/1Windows-onlyskip), đã triển khai byte được test nhưng **chưa có source pilot**; lệnh khởi mới bị automatic approval chặn trước tạo manifest do userpause.
## 21/12/2026 — Django controls4: bốn lỗi validation đã audit và xuất V5

Áp dụng ci-data-review trên source/repair/test patch/log đã lưu; không chạy lại nguồn. Bốn profile đạt strict trong623giây (23,11strict/giờ execution-only). Số này chưa tính chuẩn bị metadata, review, audit hoặc thời gian Codex. Mỗi case vẫn chỉ là một tình huống lỗi, dù có nhiều test. Hash repair/test của4/4 khớp manifest; mọi thành viên của sáu nhóm P2P có mô tả trùng đều pass ở cả hai revision.

| Case | Kết luận kỹ thuật và bằng chứng | Nhãn/vị trí đề xuất | Kiến nghị và giới hạn |
| --- | --- | --- | --- |
| Django15648 | Dispatcher đếm tham số wrapper nên gọi attr() thiếu obj/item. Hai TypeError tại views.py:92 và test wrapper; base2fail/28pass, fixed30pass,2F2P/27P2P. | API/type; django/contrib/syndication/views.py::Feed._get_dynamic_attr, chắc chắn cao. | Giữ ứng viên. Một P2Pdescription gồm2method đều pass; lỗi decorator không có wraps là nhánh chẩn đoán rõ ràng, không hai mẫu độc lập. |
| Django15747 | update() xóa annotations trong khi order_by còn alias, dẫn FieldError abs_id. Base2fail/18pass, fixed20pass,2F2P/16P2P. | logic/value; django/db/models/query.py::QuerySet.update, chắc chắn cao. | Giữ ứng viên. Không dùng dòng phát hiện trong sql/query.py làm nguyên nhân; chưa chứng minh backend MySQL. P2Pgroup3method đều pass. |
| Django16256 | Async method kế thừa chạy trên QuerySet thay vì override đồng bộ của related manager, nên mất relation/link hoặc metadata bắt buộc.9test báo DoesNotExist, count0thay1 hoặc NOT NULL; fixed64pass,9F2P/53P2P. | logic/value; create_forward_many_to_many_manager, create_reverse_many_to_one_manager, create_generic_related_manager trong hai file production; chắc chắn cao về cơ chế. | Giữ ứng viên. Là lỗi hành vi async đã có, không tự coi là tính năng mới. Ba factory hiện hữu chứa vùng thiếu override; không khẳng định method mới có trên base. Ranh giới taxonomy API/type còn có thể rà. Hai P2Pgroup2/2member đều pass. |
| Django16100 | Thiếu transaction cho vòng lưu list_editable: sau DatabaseError được test bắt, giá trị đã ghi9.0không về4. Base1fail/63pass, fixed64pass,1F2P/59P2P. | logic/value; django/contrib/admin/options.py::ModelAdmin.changelist_view, chắc chắn cao. | Giữ ứng viên. Exception do test cố ý inject để đo rollback; assertion partial-write mới là bằng chứng lỗi. Hai P2Pgroup2/4member đều pass. |

[Assessment/audit request phần1](evidence/dataset-v2-real700-django-controls4-review-part1.json) và [phần2](evidence/dataset-v2-real700-django-controls4-review-part2.json) ghim run ID, manifest hash và giải thích chi tiết. Repair/test/reference/review nằm riêng với input chẩn đoán. Stack trace là evidence hợp lệ; chưa kết luận comment gây leakage chỉ dựa từ khóa. Khả năng thấy đúng causal file/function trong V5 chỉ xác định sau export, không sửa retriever để đưa đáp án vào. Nhãn silver, xác nhận người dùng, gold và quyền train vẫn pending; chưa có lựa chọn cuối.
Audit/publication hoàn tất18:48:41:4mẫu mới,16JSONhash khớp,406mẫu cũ bất biến qua hai biên nhận. [Handoff410](evidence/dataset-v2-real700-controls4-publication-handoff.json). Trong raw V5top5, causalpair của15648 hiện diện;15747/16256/16100 vắng. Không sửainput để bù thiếu, không gọi model để chấm. Mixedwall từcampaign đầu tới publication là42.21phút, khoảng5.69V5/giờ; không nhầm23,11strict/giờ execution-only với tốc độ toànchuỗi. Nhãn và quyềntrain tiếp tục pending.

## 21/12/2026 — Hai lỗi cấu hình TOML, đã audit và xuất V5

Hai nguồn mới đạt cùng check local Setuptools75.6.0 trên baseline/fixed: base1fail → fixed1pass cho mỗi case; tổng271giây nguồn (26,57strict/giờ execution-only). Không phải log CI lịch sử hoặc chứng minh ứng dụng chạy được. Repair/testhash2/2 khớp; giấy phép gốc đã giữ. Chưa cộng vào kho410 trước audit.

| Case | Chuỗi nguyên nhân và evidence | Đề xuất và giới hạn |
| --- | --- | --- |
| livekit4089844584 (validation) | Dòng19 pyproject chứa chuỗi dependency groq bị đóng nháy sai; tomllib báo Unclosed array tại line19,column14. Bản sửa thay phần tử bằng chuỗi groq hợp lệ, cùng check pass. | dependency/configuration, pyproject.toml::<module>, chắc chắn cao. Không phải Python syntax; không import ứng dụng, cài dependency, gọi dịch vụ hoặc model. |
| PolyGraph4047926236 (test) | Header project.optional-dependencies khai báo lần hai ở dòng60; tomllib báo Cannot declare ... twice. Xóa header lặp giữ nguyên docs trong table đầu, cùng check pass. | dependency/configuration, pyproject.toml::<module>, chắc chắn cao. Không chứng minh wheel/build/tài liệu Sphinx hay ứng dụng pass. |

[Assessment và request audit](evidence/dataset-v2-real700-rootmetadata2-v4-review-request.json) chứa run ID, hash và giới hạn. Vị trí stdlib parser/test là nơi phát hiện; nguyên nhân nằm ở cấu hình gốc. Stack trace hợp lệ; repair và nhận định không đưa vào input. Visibility V5 chưa biết trước export, không sửa retriever để bù. Cả hai kiến nghị giữ ứng viên silver; xác nhận người dùng, gold và quyền train pending. Kortana4077621007 thiếu LICENSE gốc nên giữ trước trial, không tính là thất bại tái hiện.
## 22/12/2026 — Ba lỗi Django validation đã audit và xuất V5

| Case | Code → hành vi → log | Đề xuất/giới hạn |
| --- | --- | --- |
|15732|_delete_composed_index đòi đúng1uniqueconstraint nhưng cộtname vừaunique=Truevừaunique_together nên có2;ValueError tạibase/schema.py:572. Base1fail/130pass→fixed131pass,1F2P/125P2P,4group9memberđềuđạt.|logic/value,BaseDatabaseSchemaEditor._delete_composed_index;chắcchắncaovềlỗiunique-field. Không tuyênbố đãtái hiệnnhánhprimary-keykhác trongrepair.|
|16281|_alter_many_to_many chỉđưa1cặpđổifieldvào_remake_table khiđổitargettothànhself;thiếurenamepony_id→from_pony_id. Testthấy['id','pony_id','to_pony_id'];fixed135pass,1F2P/129P2P,4group9memberđềuđạt.|logic/value,DatabaseSchemaEditor._alter_many_to_many/_remake_table;SQLite-onlylocal,khônggándòngasserttestlàmnguyênnhân.|
|16315|bulk_create vàSQLInsertCompiler truyềnmodelname'name'thayvìcolumn'oTheRNaMe'vàoONCONFLICT;SQLitebáono such column:EXCLUDED.name. Base1fail/43pass→fixed44pass,1F2P/42P2P,group2memberđềuđạt.|logic/value,QuerySet.bulk_create+SQLInsertCompiler.as_sql. Khôngchỉlàkháchoa/thườngvìSQLitekhôngphânbiệthoathườngidentifier;chínhmappingname→db_columnbịsai.|

[Request phần1](evidence/dataset-v2-real700-django-next3-review-part1.json), [phần2](evidence/dataset-v2-real700-django-next3-review-part2.json) và [handoff đầy đủ](evidence/dataset-v2-real700-seven-source-five-export-handoff.json) ghimrun/hash/logvàgiớihạn. Cả3giữsource/tests/referencesnguyênbản; tấtcảcontrolmembersđạtởcảhairole. Audit3Django+2TOMLđãxuất5mẫu,20JSONhashkhớp,old410unchanged. TrongrawV5,cặpcausal15732hiệndiện;16281/16315vàhaiTOMLvắng;khôngsửainput/retrieverđểbùvàkhônggọiđâylàđộchínhxácmodel.

Pylint7080/7114chưađạtvàchưaxuất. 7080collectionthiếupy._pathởcảhairole;7114toànbộsourceRefsđạt nhưnghai testbổsungtrongwholecommandvẫnfailởcảhairole,nêngiữstrictreject. Requirements_test_mingốcghimAstroid2.11.6cho7080và2.12.2cho7114; runtimecha lầnlượt2.11.7/2.12.13. [Bằngchứng vàcorrectionđãchuẩnbị](evidence/dataset-v2-real700-pylint215-testpins-correction.json) chỉcho1lần/case,khôngbỏtest/sửaexpectation/source. Nhãnvàng,xácnhậnngườidùngvàquyềntrainpending;finalselected0.

### Kết quả hiệu chỉnh Pylint — 22/12/2026

Hai profile hiệu chỉnh đã hoàn tất, **0/2 strict, không xuất V5**,279giây thực thi nguồn. 7080 đã qua lỗi thiếu `py._path`, nhưng fixed còn1fail/123pass/1xfailed: test `test_parseable_file_path` không xóa được đường dẫn fixture ở `tests/test_self.py:504`. 7114 vẫn2fail/60pass/1xfailed, do hai test wildcard-import nhận thêm import-error cho `empty`; khôi phục Astroid gốc không đủ giải quyết lỗi này. Không suy rằng pin sai đã được chứng minh là nguyên nhân duy nhất.

[Receipt terminal](evidence/dataset-v2-real700-pylint-corrections-terminal.json) ghim manifest và log. Giữ kiến nghị **chưa đủ điều kiện xuất**, không bỏ test hay thay expectation. Cả hai đã hết một lượt correction được phép; không chạy profile thứ ba. Không đề xuất nhãn lỗi sản phẩm mới từ các lỗi môi trường này; human/gold/train vẫn pending.

## 22/12/2026 — Năm mẫu cú pháp mới đã audit và xuất V5

| Case / split | Code → hành vi → log | Vị trí đề xuất và giới hạn |
| --- | --- | --- |
|3134576870 / train|Dấu phẩy cuối khai báo nonlocal không có continuation; SyntaxError tại app/main.py:279. Xóa dấu phẩy, cùng kiểm tra pass.|syntax, main.show_main_ui. Không chạy UI, đăng nhập hoặc thiết bị in.|
|3247728001 / validation|Khối mapping bị dedent rồi tăng indent không có header; IndentationError tại gl_account_mapper.py:59. Bản sửa căn lại khối, compile pass.|syntax, map_gl_account. Chưa kiểm hành vi Frappe, cơ sở dữ liệu hoặc kế toán.|
|3750569004 / train|Dấu đóng ngoặc nhọn CSS trong f-string ở dashboard_tab.py:137 chưa escape; compiler báo tại cuối lời gọi139. Sửa thành hai dấu đóng, compile pass.|syntax, DashboardTab.__init__. Không import Qt hoặc mở UI.|
|3934547365 / validation|Biểu thức query đã đóng ở281 nhưng còn dấu đóng ngoặc thừa282; SyntaxError unmatched parenthesis. Bản sửa compile pass.|syntax, invoice_week. Repair còn đổi logic hóa đơn; phép kiểm không chứng minh các thay đổi hành vi đó.|
|3203959881 / train|Dòng tên nhánh ở cột0 chen sau if1255 làm mất suite; IndentationError tại zippy.py:1256. Xóa dòng thừa, compile pass.|syntax, extract_words_from_stardict. Không chạy trích xuất từ điển; chuỗi tên nhánh không chứng minh ai gây lỗi.|

[Assessment phần1](evidence/dataset-v2-real700-knownfirst-review-part1.json), [phần2](evidence/dataset-v2-real700-knownfirst-review-part2.json) ghim danh tính, run và hash; mỗi mẫu được phân tích từ source/diff/log đã có, không chạy lại. Cùng harness Python3.11 chỉ biên dịch, không import ứng dụng; không có F2P/P2P do nguồn cung cấp và không gọi đó là CI lịch sử. Nhãn/vị trí là đề xuất silver; xác nhận người dùng, gold và quyền train vẫn pending.

Hai audit cô lập đã xuất5mẫu;20JSONhash mới khớp, old415 không đổi, kho lên **420 (311/64/45)**. Cặp file/hàm nguyên nhân hiện diện trong raw V5 của4/5mẫu; zippy chưa có cặp chính xác. Đây là kiểm tra raw input, chưa xét cắt token hoặc suy luận model; giữ nguyên retriever và input. [Handoff và số liệu](evidence/dataset-v2-real700-knownfirst-five-publication-handoff.json).

Lô này thử10profile:5đạt,3cả base/fixed đều compile pass,2lỗi xuất source. Ba mẫu pass cả hai gồm Streamlit gọi button, SQL casts và comment-only Redis; phép kiểm không hỗ trợ xuất lỗi, cũng không bác bỏ mọi lỗi runtime. Zeek/Yara dừng ở fixture Windows trước build/test, chưa biết chính xác nguyên nhân hệ điều hành. MT5 dừng vì Git LFS object404 trước build/test; chưa chạy correction cho nguồn này. Giữ nguyên toàn bộ raw, không bỏ fixture, không sửa test hoặc tự chạy lại. [Disposition từng nguồn](evidence/dataset-v2-real700-knownfirst10-terminal-review.json).

## 22/12/2026 — Hai lỗi hành vi Pytest đã audit và xuất V5

| Case | Code → hành vi → log | Nhận định và giới hạn |
| --- | --- | --- |
|6202 / train|PyobjMixin.getmodpath thay mọi chuỗi .[ thành [, làm mất dấu chấm thực trong parameter ID. Regression đòi TestY.testmethod_two[.[] nhưng base trả TestY.testmethod_two[[]. Bỏ phép replace, fixed73pass/1xfail so với base1fail/72pass/1xfail.|logic/value, src/_pytest/python.py::PyobjMixin.getmodpath. Toàn bộ1F2P/72P2P đạt; không chạy VSCode integration.|
|7236 / train|TestCaseFunction.runtest lưu tearDown khi bật usepdb mà không xét unittest.skip; teardown sau đó vẫn gọi hàm đã lưu. Regression thấy danh sách có tearDown dù test đã skip; thêm skip gate, fixed52pass/9skip so với base1fail/51pass/9skip.|logic/value, src/_pytest/unittest.py::TestCaseFunction.runtest. Toàn bộ1F2P/51P2P đạt;9test optional Twisted/asynctest nằm ngoài reference được skip, không tuyên bố đã kiểm các tích hợp này.|

[Assessment và request audit](evidence/dataset-v2-real700-pytest-fresh2-review-request.json) liên kết từng review gốc, run/hash và giới hạn. Đây là tái hiện local trên original source/tests và recipe Python3.9 đã ghim; không phải log CI lịch sử. Source repair/tests cung cấp bằng chứng chuyển trạng thái, không tự cung cấp nhãn taxonomy, vị trí hay giải thích của đề tài. Hai vị trí trong bảng là nguyên nhân production, khác vị trí assertion phát hiện lỗi.

[Audit publication](evidence/dataset-v2-real700-pytest-two-publication-handoff.json) xác nhận8JSONhash mới, old420 bất biến, kho **422 (313/64/45)**. Cặp causal file/hàm không hiện trong raw V5 của cả hai mẫu; chưa xét tokenizer cropping, không thay input/retriever hoặc gọi model để bù. Nhãn silver và kiến nghị giữ đã được chuẩn bị; human/gold/training pending, final selected0. Hai nguồn chỉ thử một profile mỗi nguồn, không có correction hoặc retry.

## 22/12/2026 — Một lỗi tương thích metadata thuộc test đã xuất V5

AIDev3898250971(sql-loader-python): original build backend là setuptools.build_meta với setuptools>=61 và Python>=3.8 ở cả hai commit. Local checker75.6/3.11 nằm trong range đó. Dưới đúng Setuptools75.6.0, license string MIT làm schema validator báo ValueError tại project.license (one definition,2matches); original repair đổi sang bảng text và cùng test pass. Đề xuất **dependency/configuration**, pyproject.toml::<module>, chắc chắn cao trong phạm vi phiên bản đã ghim; nơi raise trong Setuptools chỉ là nơi phát hiện.

Đây không phải lỗi Python/TOML grammar, không khẳng định SPDX string sai ở mọi tooling và không xác nhận lời giải thích deprecation hoặc URL CI trong PR. Không cài ứng dụng, build wheel, chạy SQL hay lịch sử CI; bản sửa, PR explanation và assessment không vào input. [Runtime proof](evidence/dataset-v2-real700-config-license-test1-runtime-proof.json), [assessment](evidence/dataset-v2-real700-config-license-test1-review-request.json), [publication](evidence/dataset-v2-real700-config-license-publication-handoff.json).

Audit xuất1mẫu,4JSONhash mới khớp, old422 bất biến; kho **423 (313/64/46)**. Raw V5 không hiện cặp causal pyproject/module, chưa xét crop; giữ nguyên input. Nhãn silver/kiến nghị giữ đã chuẩn bị, human/gold/training pending, selected0. Từ kho415 có13profile mới,8strict và8V5 xuất; không biến tỷ lệ này thành bảo đảm thu đủ700 hoặc đủ cổng phân bổ/chống trùng.

## 22/12/2026 — Django15973: dependency của through model khác app

**Kết luận:** original regression đạt1F2P/157P2P và toàn fixed165pass; base1fail/164pass. Tại MigrationAutodetector._get_dependencies_for_foreign_key, resolve_relation dùng remote_field_model thay field.remote_field.through. Dependency trỏ target thay intermediary nên Author được tạo luôn với M2M field, thay vì tách AddField sau khi Contract tồn tại. Test phát hiện expect2migrations nhưng nhận1. Đề xuất silver **logic/value**, chắc chắn cao từ one-line repair và local assertion; không gán API/type từ AttributeError trong issue vì local test không quan sát exception đó.

[Assessment](evidence/dataset-v2-real700-django15973-review-request.json) ghim run/hash và giới hạn; [publication](evidence/dataset-v2-real700-django15973-publication-handoff.json) xác nhận4JSONhash, old423 unchanged, kho424=313/65/46. Repair/test/assessment giữ ngoài input; log là tái hiện local, không phải CI lịch sử hay actor attribution. Kiến nghị giữ prototype, human/gold/training pending, selected0. Source16136 cùng request bị hold trước trial vì reference description chưa ánh xạ duy nhất; không tính thành source đã thử hoặc retry ngầm.
## 22/12/2026 — Bốn lỗi hành vi Django mới, mỗi nguồn một profile

Lô `fab28838cbcc4e7cb180556890d529c2` hoàn tất **4/4 strict** trong597giây thực thi nguồn. Mỗi case giữ original repair/test patch, mọi F2P/P2P và toàn lệnh fixed. Đây là local reconstruction trên SQLite đã khai báo, không phải log CI lịch sử. Không suy actor hoặc nhãn từ title/exception.

|Nguồn|Quan sát trong log|Chuỗi nguyên nhân và vị trí production đề xuất|Đối chứng|
|---|---|---|---|
|16117|Assertion tên migration khác `person_person_name_unique_`; base1fail/165pass, fixed166pass|`Migration.suggest_name`, `django/db/migrations/migration.py`: giữ nguyên punctuation của tên constraint; repair chuẩn hóa chuỗi nonword thành `_`. Đề xuất logic/value, không quan sát Python SyntaxError.|1F2P/158P2P|
|15925|SQLite OperationalError: index còn tham chiếu `char_field` sau DROP COLUMN; base1fail/151pass, fixed152pass|`DatabaseSchemaEditor.remove_field`, `django/db/backends/sqlite3/schema.py`: chọn nhánh native DROP COLUMN cho field có index. Thêm điều kiện loại `db_index` để dùng table-remake fallback. Đề xuất logic/value; dòng SQLite raise chỉ là nơi phát hiện.|1F2P/145P2P|
|15993|OperationalError: `pony_riders` không có `pinkpony_id`; base1fail/132pass, fixed133pass|`RenameModel.database_forwards`, `django/db/migrations/operations/models.py`: return sớm khi tên bảng chính không đổi, bỏ qua đổi cột ở M2M table. Đề xuất logic/value; giữ ghi chú family migration/M2M để lọc trùng cuối.|1F2P/127P2P|
|16229|`assertHTMLEqual` của form hidden-initial thất bại; base1fail/22pass, fixed23pass|`BoundField.as_widget`, `django/forms/boundfield.py`: luôn dùng current value kể cả hidden original initial. Repair lấy hidden initial từ form data khi only_initial. Đề xuất logic/value; log rút gọn HTMLdiff nên không khẳng định nó in đầy đủ các giá trị sai.|1F2P/21P2P|

[Assessment group1](evidence/dataset-v2-real700-django-next4-group1-review-request.json) và [group2](evidence/dataset-v2-real700-django-next4-group2-review-request.json) ghim run/manifest hashes, cơ chế và giới hạn từng mẫu. Nhận định kỹ thuật chắc chắn cao từ original code/test và cặp base/fixed; nhãn taxonomy vẫn là silver do phân tích, không phải nhãn có sẵn trong SWE-bench. Original repair/tests và assessment nằm ngoài input chẩn đoán; stack trace trong log là evidence hợp lệ. Chưa điều chỉnh input V5 hoặc kết luận về khả năng model định vị.

Kiến nghị giữ bốn prototype sau audit; final dedup/quota/visibility và cổng dữ liệu còn riêng. Group1 đã xuất2,8JSONhash thực tế khớp, old424 unchanged, kho426=313/67/46. Group2 đang audit trong [finite queue](evidence/dataset-v2-real700-audit-screen-source-queue-handoff.json); chưa tính hai mẫu còn lại vào số export tại mốc này. Human confirmation, gold và training eligibility của cả bốn giữ pending; người dùng chưa được ghi là đã xác nhận nhãn hoặc cho phép train.
Bổ sung publication: group2 `review-a6e020ccb71a4ac9be168c5e2844b587` verified/published2 lúc06:23:57; thêm8actualJSONhash đúng và old426 unchanged. Cả lô đã xuất4/4,16hash đối chiếu, kho428=313/69/46, vẫn pending human/gold/training. [Handoff hoàn tất publication](evidence/dataset-v2-real700-django-next4-publication-handoff.json) supersede trạng thái group2pending của mốc ngay trên; không thay phân tích hay raw evidence.

## 22/12 — Pytest, SQLFluff và một smoke cú pháp Python3.11

Các bảng sau là nhận định silver từ source/patch/log local đã lưu. Không có nhãn generator hoặc suy luận ai gây lỗi; actor unknown. Giữ riêng quan sát, cơ chế đề xuất và phê duyệt: human/gold/training đều pending. Giữ prototype để tuyển chọn không đồng nghĩa đã được phép train.

| Nguồn / split | Quan sát và nguyên nhân đề xuất | Phạm vi, nhãn/vị trí và kiến nghị |
|---|---|---|
| Pytest7324 / train | Base3fail80pass, fixed83pass, đủ3F2P/58P2P. Tên matcher `True`/`False`/`None` được đưa vào AST identifier như tên thường, `compile` ném ValueError. Repair mã hóa tên rồi giải mã khi gọi matcher. | `not_expr`, `src/_pytest/mark/expression.py`; logic/value, độ chắc nhãn vừa vì API/type cũng cần thống nhất taxonomy. Cơ chế/vị trí rõ; không gọi là SyntaxError hoặc đã tái hiện debug-build crash. Giữ có điều kiện taxonomy/dedup. |
| SQLFluff5206 / train | Base1fail27pass, fixed28pass, đủ1F2P/27P2P. Quan hệ cha/con sau copy/apply_fixes sai, RF01 gọi `path_to` gặp segment thiếu position. | `BaseSegment.copy` và `BaseSegment.apply_fixes`, `src/sqlfluff/core/parser/segments/base.py`; logic/value. Original repair sửa đồng thời hai điểm; chưa có ablation để quy cho một điểm duy nhất. Các copy-test mới không fail base; oracle phân biệt là regression RF01. |
| SQLFluff3435 / train | Lượt đầu cả hai role lỗi fixture vì CWD sai; correction duy nhất đổi `/work` sang source root. Sau đó base1fail35pass, fixed36pass, đủ1F2P/35P2P. L027 thừa kết quả tại1:11 ngoài vị trí cần có1:8. | `Rule_L027._lint_references_and_aliases`, `src/sqlfluff/rules/L027.py`; logic/value. Oracle so tập rule/location, không phải thứ tự chuỗi. Chỉ std_test.py đã chạy; không nhận đã chạy các YAML ví dụ tương quan mới. Kiểm semantic family với2998 trước tuyển chọn; không correction thêm. |
| AIDev3335372341 / validation | Smoke compile Python3.11: base SyntaxError báo tại dấu đóng dòng372; fixed pass. Backslash trong biểu thức f-string tại364/367/370 là nguyên nhân, repair tính trước HTML. Không import/chạy ứng dụng Streamlit. | `<module>`, `app.py`; syntax. Hunk header nhắc `val_real` không có nghĩa code lỗi nằm trong hàm đó: module-level control flow bắt đầu lại trước vùng lỗi. README/requirements không ghim Python; giữ có điều kiện chính sách nền tảng Python3.11, không suy sang mọi phiên bản hoặc CI lịch sử. |

[Request7324](evidence/dataset-v2-real700-pytest7324-review-request.json), [request5206](evidence/dataset-v2-real700-sqlfluff5206-review-request.json), [request3435](evidence/dataset-v2-real700-sqlfluff3435-review-request.json), [request3335372341](evidence/dataset-v2-real700-syntax3335372341-review-request.json) ghim run/hash và đầy đủ limitations. Audit chain428→430→431→432 đã verified,16JSONhash của bốn mẫu khớp; [mốc432](evidence/dataset-v2-real700-pool432-milestone-handoff.json) nối với các publication trước. Input V5 không sửa: raw exact causal pair không hiện ở7324/5206; comment giải thích `BaseSegment.copy()` chỉ trong reference/test patch, không hiện input. Stack trace là evidence hợp lệ, không tự coi là lộ đáp án.

## 22/12 — Hai fault SQLFluff0.12, không dùng lại source cũ

| Nguồn / run | Kết luận ngắn và evidence | Giải thích, sử dụng và phần chưa xác nhận |
|---|---|---|
| SQLFluff3220 / `reproduce-20261222T000911564084Z` | Base1fail108pass, fixed109pass; đủ1F2P/103P2P. Case `config-file-True` thoát1 thay vì0 và không ghi SQL đã fix. Help cũ đã hứa hỗ trợ cấu hình file. | Decorator `fix` mặc định flagFalse dù không truyền; `get_config` chỉ bỏ None nên False đè True từ file. Original repair dùng defaultNone. Đề xuất logic/value ở `src/sqlfluff/cli/commands.py::fix`, chắc cao; đây là precedence của giá trị hợp lệ, không phải thiếu dependency. Chỉnh wording đi kèm không phải oracle chính. Giữ prototype;3170 đã defer vì cùng họ CLI-default. |
| SQLFluff3066 / `reproduce-20261222T001124381828Z` | Base1fail62pass, fixed63pass; đủ1F2P/52P2P. Test macro+`set a, b = 1, 2` làm slice boundary khác độ dài rendered text, assertion ởbase.py:136. | `JinjaAnalyzer.update_inside_set_or_macro`, `src/sqlfluff/core/templaters/slicers/tracer.py`, kiểm `=` ở vị trí token cố định nên nhầm assignment nhiều biến thành mở block, tắt breadcrumb phần sau. Repair dùng Jinja parser để phân biệt. Đề xuất logic/value, chắc cao; không phải invalid Python grammar hoặc TemplateSyntaxError gốc. Giữ prototype. |

[Assessment/run/hash](evidence/dataset-v2-real700-sqlfluff012-two-review-request.json). Audit `review-a436bdb42daf4c8e8ca3d0aff37ce53a` verified/published2, reportSHA`0eaa914b121d9eba21e05a8bd2e68c0cd1b124aa4de3afcdf6539f0e31dc316e`;8JSONhash mới kiểm độc lập khớp, old432unchanged. Kho434=318/70/46, final selected0. Causal exact pair hiện ở rawV5 của3220, thiếu3066; chưa đo token crop/full-causal coverage hoặc model. Input chỉ execution_log/code, reference/assessment tách riêng. Human/gold/training của cả hai pending; không tự ghi người dùng đã duyệt.

## 22/12 — Pytest5631 sau một correction, và5555 chưa đủ cổng

**5631:** lỗi collection của test có `unittest.mock.patch` với replacement object không hỗ trợ so sánh bằng theo scalar. Production `src/_pytest/compat.py::num_mock_patch_args` dùng `p.new in sentinels`, gọi `__eq__` của object; immutable upstream `NumpyLike` ném ValueError. Trace nối fixture introspection→compat.py:71→dummy.__eq__; outer assertion ở integration.py:207 chỉ phát hiện inner test không pass. Original repair chuyển sang `is` với hai sentinel, tránh gọi equality. Base1fail19pass, fixed20pass, đủ1F2P/15P2P; không nhận đã chạy NumPy thực tế hoặc recovered CI lịch sử. Đề xuất **API/type**, mức chắc nhãn vừa (logic/value do identity/equality vẫn là cách diễn giải khác cần thống nhất), cơ chế/vị trí chắc cao. Giữ prototype để tuyển chọn, human/gold/train pending.

Lượt đầu thiếu importlib_metadata ở cả hai source role là lỗi recipe local của mình; source setup.py có khai báo dependency này. Correction duy nhất thêm dependency và zipp được ghim, giữ source/test/controls. [Assessment5631](evidence/dataset-v2-real700-pytest5631-review-request.json) · [environment proof](evidence/dataset-v2-real700-pytest50-importlib-environment-review.json). Audit `review-9d56cee7783241f091b78d429e34e191` verified/published1,4JSONhash khớp, old434 giữ nguyên; kho435=319/70/46. Cặp causal file/hàm hiện ở rawV5 trước crop; không tự coi là toàn bộ nguyên nhân được giữ hoặc model định vị đúng. Input và reference tách biệt như trước.

**5555:** sau correction dependency, base vẫn không dừng stepwise khi strictXPASS; fixed vượt qua phần so stop nhưng test gốc cố xóa `__pycache__` không tồn tại trong tmpdir (runner bật PYTHONDONTWRITEBYTECODE). Fullfixed1fail7pass, **không đạt gate và không xuất**. [Receipt/defer](evidence/dataset-v2-real700-pytest5555-correction-defer.json) giữ manifest/log/hash; đã dùng hết một correction, không thử lần ba hoặc tạo cache/sửa test để làm pass. Cả cohort hai nguồn có4profiles/1strict/1export,356giây nguồn; correction không tăng số case độc lập.

Syntax screen20 sau đó không có source mới:13giấy phép chưa rõ,6HTTPerror không retry,1metadata candidate3900690181 thực tế sửa hai fileJavaScript. Không gán syntax/Python từ title hoặc đếm metadata thành mẫu. Giữ kết quả và lý do thay vì hạ gate.

## 22/12, 15:30 — Nguồn test scikit-learn25747: strict, đang chờ xuất

**Quan sát:** [request có run/hash và nhận định](evidence/dataset-v2-real700-sklearn25747-review-request.json) gắn với `reproduce-20261222T081506690955Z`. Base1fail14pass, fixed15pass; đủ1F2P/14P2P, không timeout. Cả hai revision gốc đã build native trong Docker, mất473,828 giây; không dùng wheel sklearn phát hành thay cho source subject.

**Nguyên nhân đề xuất:** `sklearn/utils/_set_output.py::_wrap_in_pandas_container` gán lại index của một DataFrame đã được transformer tạo, từ `s0/s1` thành `0/1` của input. Assertion ở test_set_output.py:294 chỉ phát hiện kết quả bị đổi; vị trí production là nhánh gán index trong helper. Original repair bỏ gán index đối với output vốn đã là DataFrame, vẫn giữ index khi tạo DataFrame từ array. Đề xuất logic/value, cơ chế/vị trí rõ; mức chắc về phạm vi sử dụng vừa.

**Giới hạn quan trọng:** docstring helper cũ vốn nói sẽ thay index, nên không nhận rằng nhánh này vi phạm chính docstring đó. Issue và regression sửa quy tắc ở mức kết quả transformer; giữ qualification về chính sách hành vi khi tuyển chọn. Test local chỉ chứng minh index bị thay khi số dòng bằng nhau, không chạy trọn ví dụ FeatureUnion aggregate khác số dòng. Kiến nghị giữ prototype có điều kiện phạm vi này, chưa tuyển chọn hay duyệt train. Mẫu **chưa xuất V5** ở mốc này; human/gold/training pending. Khi audit xong phải bổ sung receipt/hash và đánh giá visibility từ input thực tế, không đoán trước.

Bổ sung15:46: audit `review-e6ada47eb2fc4ad1909513b7ce93a41a` verified/published1 lúc15:40:09; reportSHA`9af9a80408f03594d879d2efce2c6cb6f16fe67c0aa8af381cceec9ed64b6d63`,4actualJSONhash đối chiếu đúng, old435 nguyên. Kho436=319/70/47, final selected0; human/gold/train vẫn pending. Cặp causal file/hàm **không hiện** trong rawV5 trước crop; không sửa input/retriever hoặc nhận model có đủ bằng chứng. [Publication/recovery handoff](evidence/dataset-v2-real700-pool436-recovery-handoff.json).

**Scikit26323 chưa xuất:** base1fail188pass, fixed189pass; local dtype assertion phân biệt int64 với bool đã chuyển đúng sau sửa. Tuy nhiên21P2P không map theo exact nên manifest gốc vẫn unconfirmed, không gọi đây là strict. [Original-parser proof](evidence/dataset-v2-real700-sklearn26323-parser-environment-review.json) đọc savedXML trong Docker và xác nhận mọi1F2P/188P2P theo source-parser grouping, giữ nguyênJUnit/hashes và verdict cũ. Một corrected profile đang chạy qua pipeline bình thường; không có lần3 hoặc rút bớt reference. Đây là sai mapping của runner local, không phải một lỗi dependency/configuration mới để xuất vào dataset.

Bổ sung15:49: corrected run `reproduce-20261222T084441826007Z` đã strict, mọi1F2P/188P2P khớp, vẫn chưa xuất. [Assessment có hash](evidence/dataset-v2-real700-sklearn26323-review-request.json) đề xuất logic/value ở `ColumnTransformer.set_output`. Method bỏ qua estimator remainder khi truyền pandas mode; `_hstack` thấy một output không phải DataFrame nên dùng NumPy, đổi cộtbool thànhint64. Repair truyền mode sang remainder; fixed test khôi phục cả default ndarray mode. Giới hạn: docstring cũ liệt kê transformers/transformers_, không nhận mọi estimator remainder đều đã được kiểm; oracle là regression dtype cụ thể. Một correction đã dùng hết, parent raw giữ unconfirmed và toàn bộ chi phí. Gold/human/training pending, chưa tăng kho437 khi audit chưa xong.

**Pytest5356, strict nhưng chưa xuất:** [request/run/hash](evidence/dataset-v2-real700-pytest5356-review-request.json) nối fixture discovery tại fixtures.py:1144 với `ParameterSet._parse_parametrize_args` trong `src/_pytest/mark/structures.py`. Helper cần đọc tên argument nhưng đồng thời tiêu thụ generator; lúc parametrization thật dùng lại thì đã hết giá trị, tạo một inner test bịskip thay vì3pass. Assertion ngoài ởtest_mark.py:435 chỉ phát hiện thiếu3pass. Repair tách đọc tên khỏi materialize giá trị. Base1fail74pass1xfail, fixed75pass1xfail, đủ1F2P/72P2P, fixedexit0; một xfail độc lập vẫn giữ trong cảhai log, không lấy làm controlpass. Đề xuất logic/value, chắc cao trong phạm vi regression gốc; không nhận đã kiểm mọi iterator/fixture hay CI lịch sử. Gold/human/trainpending. [Request chung2nguồn](evidence/dataset-v2-real700-native-pytest-two-pending-review-request.json) chỉ chuẩn bị audit, không đại diện hai V5 đã xuất.

## 22/12, 16:26 — Ba nguồn mới đã rà, còn chờ audit/export

| Nguồn / vai trò | Quan sát và nơi phát hiện | Cơ chế, kiến nghị và giới hạn |
|---|---|---|
| Sphinx9987 / train | Base1fail8pass, fixed9pass; đủ1F2P/8P2P. Assertion ở test_pycode.py:204 thấy tập attribute-doc rỗng thay vì `Foo.attr`. | `VariableCommentPicker.get_self`, `sphinx/pycode/parser.py`, chỉ tìm receiver trong ordinary args, bỏ `self` thuộc posonlyargs của `__init__(self, /)`. Đề xuất logic/value, chắc cao; đây là Python3.9 hợp lệ, không phải syntax. Chỉ regression constructor có self là positional-only được chứng minh, chưa bao quát mọi mixed signature. |
| Sphinx9902 / train | Base1fail47pass, fixed48pass; đủ1F2P/47P2P. Helper assertion ở sphinx/testing/util.py:70 phát hiện text `.int` thay vì `int`. | `type_to_xref`, `sphinx/domains/python.py`, dùng nguyên modifier/target làm text hiển thị. Repair tách target chuẩn hóa, text và refspecific. Đề xuất logic/value, chắc cao; oracle là doctree, không có bằng chứng browser/LaTeX/network hoặc invalid Python grammar. |
| Scikit25805 / test | Base1fail79pass, fixed80pass; đủ1F2P/79P2P. Trace đến calibration.py:312 rồi validation.py:397 báo lengths200/201; test_calibration.py:1051 là nơi gọi phát hiện. | `CalibratedClassifierCV.fit`, `sklearn/calibration.py`, ép mọi fit parameter phải theo số mẫu, dù underlying estimator chấp nhận parameter độc lập. Docstring cũ hứa forward và helper `_check_fit_params` đã có nhánh giữ parameter không sample-aligned. Repair bỏ blanket check. Đề xuất API/type với mức chắc nhãn vừa; logic/value do quy tắc validation quá chặt là lựa chọn cần thống nhất. Cơ chế/vị trí chắc cao, không suy từ tên ValueError. |

[Sphinx assessment/run/hash](evidence/dataset-v2-real700-sphinx44-two-review-request.json) · [Scikit25805 assessment/run/hash](evidence/dataset-v2-real700-sklearn25805-review-request.json). Test patch của25805 vừa thêm regression vừa bỏ test cũ ép restriction đã thay; **cùng immutable patch** áp vào cả hai role và không bỏ supplied controls. Test file SHA`a64143793e26e33b72739cfa6ab229eb4bececc8cb6fae376efef449363913c3` khớp base/fixed/manifest. Chưa nhận coverage mọi estimator, ensemble mode hoặc CI lịch sử. Cả ba chưa được cộng vào436; human/gold/train pending. Visibility/leakage phải đọc input V5 thực sau publication.

Dependency detail40 đã xong:10candidate,22license chưa rõ,6HTTPerror,2identity-family; không có source trial hoặc V5 từ lô này. [Phân loại original patches và điểm còn thiếu](evidence/dataset-v2-real700-dependency815-40-contract-followup.json) giữ rõ hai non-Python, một newline-only và các declaration cần kiểm baseline transitive closure/source contract. Git inspection3127786300/3127581233 đã xếp hàng, không tự coi title/requirements addition là lỗi thiếu dependency được chứng minh.

**Bổ sung16:29 — Scikit25570/test, chưa xuất:** base3fail184pass→fixed187pass, đủ3F2P/184P2P, no timeout. Ba cách chọn cột rỗng (list, NumPy mask, Python mask) đều fail. Trong `ColumnTransformer._hstack`, tên transformer đã bỏ lựa chọn rỗng nhưng danh sách columns vẫn giữ DataFrame rỗng; zip lệch hai danh sách tạo0tên cho output2cột. Trace tại `_column_transformer.py:872` gán columns rồi pandas báo length mismatch; pandas là nơi phát hiện, không phải lỗi thiếu dependency. Repair lọc zero-column outputs trước ghép tên. Fixed test kiểm cả prefix và non-verbose. Đề xuất **logic/value**, chắc cao; [request/run/hash](evidence/dataset-v2-real700-sklearn25570-review-request.json). Đây là cơ chế khác26323, nhưng vẫn cần semantic-family dedup trước tuyển chọn, không mặc định hai mẫu độc lập vì ID khác. Full test file SHA`0687e0f2aa5c61ad48007fd628eccacd22897ba496c2ef619ed06605561b8fa9` khớp cảhai source vàmanifest; base production hash khớp inventory. Gold/human/trainpending, kho vẫn436. [Queue handoff](evidence/dataset-v2-real700-source5-syntax15-queue-handoff.json) ghi exactjobs và worklist15heldout, không đếm title/assessment thành mẫu.

**Bổ sung16:39 — Scikit25973/test, chưa xuất:** base1fail72pass→fixed73pass, đủ1F2P/72P2P. API đã nhận iterable CV. `SequentialFeatureSelector._get_best_new_feature_score` truyền lại cùng `self.cv` generator cho từng feature; `check_cv` materialize iterator thành list ở mỗi lần, lần sau rỗng. Trace `_sequential.py:308`→`_validation.py:1950` cho thấy `scores=[]` và IndexError; aggregator là nơi phát hiện, không phải root. Repair chuẩn hóa một lần ở `fit` và dùng splitter tái sử dụng. Đề xuất logic/value, chắc cao; [request/run/hash](evidence/dataset-v2-real700-sklearn25973-review-request.json). Immutable regression dùng LeaveOneGroupOut/KNeighbors, không phải train diagnoser hoặc gọi GPU. Không mở rộng kết luận sang mọi splitter/backward mode. Full test hash`49e03f6cdf444bed9eac47a80a3fb137128ca99c8600a54c8582a12324835be1` đúng ởhairole/manifest, producthash đúnginventory; human/gold/trainpending. Cả subbatchscikit3strict/3profile,1792giây execution=6.03strict/giờ,0export ở mốc source-terminal. Tổngcampaign hiện5strict/5profile, không cộngmetadata-held25443 thành6. Chi phíbuildnative1316.514giây là phần lớn trongscikit3; tốc độ này không phải tốc độV5 end-to-end.

**Publication16:39–16:41:**26323/5356 đãxuất qua `review-3f8f4359faf34b31a756e529aba8f74f`, reportSHA`6a0e4c1eb102d96141813314d586bb7b874676963b6c2685db6d5ab725033f32`; Sphinx9987/9902 qua `review-fdd3b805293f4fb5984ba87fd0039656`, reportSHA`232eafa671764c63664d06d5ec2a50f2531f7abf89f323597cd35ecf1488f5f7`.16actualJSONhashes đã kiểm độc lập, old436 bất biến, kho440=322/70/48. Input chỉ `execution_log`/`code`, reference/assessment nằmriêng. Exactcausalpair hiện26323, thiếu5356/9987/9902 ởrawV5; chưa đo token-crop/fullcause/model và không sửa input vì thiếu retrieval. Human/gold/trainvẫn pending. Các mốc “chưa xuất” trước đây là lịch sử tại đúng thời điểm đó; ba scikit25805/25570/25973 vẫn chờaudit ởmốc16:49.

**Syntax15screen16:46:**11licenseunresolved/2HTTPerror/1family/1candidate, không gọi15là15mẫu. Candidate4040762943 sửa curlyquotes trong embeddedPython ởhai file `.sh`; existing one-production-`.py` intake không phùhợp và admitted0source, khôngđổi harness hoặc chạy shell. Source material có chỉ dẫn vận hành cho công cụ khác được xem như dữ liệu, không thực thi theo. Hai Gitdependency inspections cũng chưasource: [contract/closure gaps](evidence/dataset-v2-real700-dependency-two-git-contract-followup.json). Nltk directimport đãxácđịnh nhưng thiếu fullbaselineclosure; pygeoapi cóexternalpackage/nativeGDAL và chưachứngminh thiếuflask-cors. Không biến metadata/title hoặc thêmrequirements thànhnhãn chuẩn.

**Publication16:49–16:51:**25805/25570 đãxuất qua `review-6a43871c1ec5485fb75f7851beaf94a5`, reportSHA`05c47cc86897fcb6b04db08db47ad37c45e60d14d2bf13a2deb84d90748a9bb5`;25973 qua `review-3129ec5dd8ec42ba97722cf37f8d1b99`, reportSHA`b47195a37a58e29219761e929e2eeeffb20dca005b22e247a7de9cf3d989a64b`.12actualJSONhashes độc lập đúng, old440→442 nguyên qua hai audit, kho443=322/70/51. CặpcausalrawV5 hiện25805/25570, thiếu25973; aggregator xuất hiện trong25973 chỉ là nơi phát hiện lỗi, không được đổi nhãn location sang aggregator để làm visibility đẹp hơn. Chưađo crop/fullcause/model. [Handoff443](evidence/dataset-v2-real700-pool443-source6-metadata39-handoff.json) nối đủ7publication/28newJSONhashes; gold/human/trainvẫn pending.

### Sáu publication tiếp theo: kho449, nhãn và quyền train vẫn pending

**Publication25/12,20:34 — kho450:** scikit25500 đã xuất qua review-37fce1211d664e87b16d6d8b5dc6806a, reportSHAa7df9a70b64486c087a3bb83c85d771b89f9f6ec31e808b941e875fe796bec37. [Bốn actualJSONhash và old449invariance](evidence/dataset-v2-real700-sklearn25500-publication-r1-verification.json) đã kiểm lại; kho327/70/53, selected0/gold/human/trainpending. RawV5pair đầu là IsotonicRegression.predict, theo saufit/get_feature_names_out/transform/_check_input_data_shape. Chưachứngminh wrapper ngoài file được đưa đủ vàoinput/crop hoặc modelchẩnđoánđúng; không sửa retrieval. Requestđầu thiếu trườngrole, bịvalidate_rowschặn trướcDocker/reservation; [R1roleenvelope](evidence/dataset-v2-real700-sklearn25500-review-request-role-r1.json) chỉthêmtestrole từimmutablemanifest, assessmentkhôngđổi, request/lỗicũgiữ. Hai case26242/25744 vẫn chờaudit sauSQL3, khôngcộngtrước. [Handoff450](evidence/dataset-v2-real700-pool450-role-recovery-handoff.json) ghi supervisor mới, cácmốcchưaxuất bên dưới là lịch sử.

**Scikit subbatch mới kết thúc3/3strict, vẫn chưa xuất ởmốc20:28:**25744 base5fail485pass→fixed490pass, đủ5F2P/485P2P. Trong `BaseDecisionTree._parameter_constraints`, nhánh cho float dùng `numbers.Real`, cũng nhận integer1, vô tình bỏ qua nhánhint≥2. Bốn estimator tests yêu cầu1.0hợplệ/1bịValueError; base khôngraise tại2449. Repair thêm phân biệt `real_not_int`; test thứnăm kiểmprivatehelper mới, không phải mộtcasebug độc lập nữa. [Assessment25744](evidence/dataset-v2-real700-sklearn25744-review-request.json) đề xuấtAPI/type với độchắcvừa (logic/value làphươngánkháccho predicate), rootclassattribute biểu diễnthô`sklearn/tree/_classes.py::<module>`với exactattribute giữriêng; cầnchốt trướcgold. Không đổiroot sanggenericvalidator chỉđểcó tênhàm.8source/testrolehashes khớp,49warnings giữởhairole. [Combinedrequest2](evidence/dataset-v2-real700-sklearn-constraint2-review-request.json) chỉgộp26242/25744đãreview, chưapublication; gold/human/trainpending.

**Review ngày25/12, scikit chưa xuất:**25500 base1fail45pass→fixed46pass, đủ1F2P/45P2P. `sklearn/isotonic.py::IsotonicRegression.predict` hứa ndarray nhưng gọi `transform` đã được `_SetOutputMixin` bọc thành DataFrame theo config pandas. Return type sai được test phát hiện tại704; wrapper có chủ đích cho transform, không tự gán nó là defect. Fixed tách `_transform` để predict dùng phần chưa wrap; kiểm gốc wrapper và docstring đã đọc, test/product hashes cảhairole đúnginventory. Đề xuất API/type, chắc cao; [request/run/hash](evidence/dataset-v2-real700-sklearn25500-review-request.json). Không chứng minh toàn bộ CalibratedClassifierCV hoặc mọioutputmode; upstream estimator tinyfixture không phải train3B. Audit chỉ được xếp sau existingguardedchain, input visibility chờactualpublication.

26242 base2fail34pass→fixed36pass, đủ2F2P/34P2P. `BaseWeightBoosting._parameter_constraints` không cho None dù docstring base_estimator ghi rõ None chọn default tree; generic validator báo InvalidParameterError trước boosting. Repair còn sửa `_validate_estimator` để None vẫn default và báo deprecation. Đề xuất API/type, root `sklearn/ensemble/_weight_boosting.py::<module>` **chỉ là granularity thô cho class attribute ngoài hàm**, không giả đó là một hàm tồn tại. Vị trí chi tiếtclassattribute/lines giữtrong [assessment](evidence/dataset-v2-real700-sklearn26242-review-request.json), cầnchốt trướcgold. Không đổi root sanggenericvalidator/fit hoặc coihelperwarning đãđượcbasechạy; chưa ablation riêng. Test/product hashes6cặpđãkiểm. Chưa xếp26242export trongchuỗihiệnhành, kho449 khôngtăng từassessment. Gold/human/trainpending.

**Lô Pytest2 ngày25/12 kết thúc, 0/2strict và0xuất mới:** [review terminal và hash](evidence/dataset-v2-real700-reporting2-terminal-review.json) giữ cả194giây thực thi nguồn.7168 có lỗi thật ở fallback `_format_repr_exception`: dùng `obj.__class__` gọi lại chính `__getattribute__` bị hỏng, gây internal error trong báo cáo; fixed11pass. Tuy nhiên10test nguồn ghiF2P đãpass ởbase, còn test mới không được báo thành ordinary failure do internal error. Không chuyển10F2P thànhP2P hoặc tự tạo kết quả thiếu để đạt strict.7314 cảbase/fixed exit4, không collect được test: command chứa hai tên file chỉ sinh trong nested testdir (`test_pass_extra_reporting.py`, `test_pass_output_reporting.py`) như đường dẫn source top-level. Chưa quan sát được hành vi product; không bỏ/đổi controls hoặc chạy lại. Bốn test-file hashes và bốn product hashes khớp manifest/role; oldraw giữ nguyên. Các lỗi này không biến thành mẫu train hoặc historical CI. Scikit3 thuộc cùng campaign vẫn chạy riêng; kho449 chưa tăng từ lô này.

Đây là phân tích kỹ thuật từ original patch/code/log đã lưu; không phải xác nhận gold hoặc historical CI. [Handoff449](evidence/dataset-v2-real700-pool449-milestone-handoff.json) kiểm độc lập24actualJSONhash, bốn report verified và chuỗi bảo toàn443→448→449. Năm nguồn train mất737giây execution (302Sphinx+435Pytest), tương đương24,42strict/giờ execution; thời gian preparation/review/audit/metadata được tính riêng trong ledger, chưa có phép đo end-to-end đồng nhất. NLTK một nguồn test mất183,875giây; không gộp thành tốc độ chung hoặc tuyên bố tăng tốc/giảm usage.

| Nguồn / split | Quan sát thực thi | Nguyên nhân/vị trí đề xuất và giới hạn |
|---|---|---|
| Sphinx10097 / train | Base2fail18pass→fixed20pass, đủ2F2P/18P2P. | `sphinx/domains/std.py::Cmdoption.add_target_and_index` dùng toàn chữ ký gồm giá trị đối số làm index thay vì tên option đã parse. Logic/value, chắc cao. Oracle là doctree/index, không chứng minh lỗi hiển thị XeLaTeX. |
| Sphinx9982 / train | Base2fail15pass→fixed17pass, đủ2F2P/15P2P. | Constant prefix WARNING gắn cả ERROR/CRITICAL. Đề xuất `sphinx/util/logging.py::SphinxWarningLogRecord.prefix`, logic/value; cơ chế rõ nhưng mức hàm vừa: getter chỉ có sau sửa, trước sửa là class attribute. `missing_definitions` đã ghi, cần chốt granularity class/module trước gold; không đổi thành caller `getMessage` chỉ để có hàm tồn tại. |
| Pytest5550 / train | Base1fail67pass1skip1xfail→fixed68pass1skip1xfail, đủ1F2P/67P2P. | `src/_pytest/junitxml.py::LogXML.pytest_sessionfinish` ghi testsuite làm root thay vì wrapper testsuites. Logic/value, chắc cao; đây là XML representation, không phải syntax Python. Test không ép xunit-family hoặc dùng XSD validator; không tuyên bố đã kiểm mọi family/schema. |
| Pytest6368 / train | Base5fail114pass1xfail→fixed119pass1xfail, đủ5F2P/114P2P. | `src/_pytest/config/__init__.py::_iter_rewritable_modules` bỏ layout src/package và nhận sai setup.py. Logic/value, chắc cao. Oracle là danh sách tên module, không cài RPM/plugin hoặc chứng minh rewrite end-to-end; không phải thiếu dependency. |
| Pytest5254 / train | Base1fail172pass1xfail→fixed173pass1xfail, đủ1F2P/172P2P. | `FixtureManager.getfixtureinfo` và `getfixtureclosure`, `src/_pytest/fixtures.py`: direct param trùng tên fixture vẫn kéo dependencies/params của fixture vào closure, thành5inner cases thay vì4. Logic/value, chắc cao. Comment gốc “Only one test” không mô tả tổng4; giữ raw và giải thích. Liên hệ semantic family5356 cần dedup, không mặc định độc lập hay loại tự động. |
| AIDev3127786300 / test | Complete core35packages không có nltk; fixed39 giữ nguyên baseline và thêm nltk/defusedxml/joblib/cloudpickle. Owned test base ModuleNotFoundError→fixed1pass. Không có upstream F2P/P2P. | `pyproject.toml::<module>` thiếu nltk dù `chunker.py:7` import vô điều kiện. Dependency/configuration, chắc cao trong scope import availability; không chạy chunker/app/install subject/corpus/model/setup shell. Metadata resolution3.11.13, runtime3.11.18; không gọi historical CI hoặc generator seed. |

[Sphinx2](evidence/dataset-v2-real700-sphinx-index-log-two-review-request.json) · [Pytest2](evidence/dataset-v2-real700-pytest-junit-layout-two-review-request.json) · [Pytest5254](evidence/dataset-v2-real700-pytest5254-review-request.json) · [NLTK](evidence/dataset-v2-real700-nltk-core-review-request.json). Các assessment “chưa xuất” ghi trước publication được giữ làm lịch sử; bốn report trong handoff xác nhận trạng thái mới. Gold/human/training đều pending; kiến nghị giữ prototype để tuyển chọn sau quota/dedup, không tự duyệt dùng train. Skip/xfail ngoài reference không đếm thành pass control.5262 không có trial vì P2P gốc chứa `[100%]`, không tự bỏ/sửa reference.

**Input thực tế:** cả sáu chỉ có `execution_log` và `code`, reference/assessment nằm riêng. Cặp file/hàm nguyên nhân **không hiện trong raw V5 ở cả6/6**; NLTK thiếu chính metadata pyproject,9982 chỉ hiện logging.setup. Các vị trí test/assertion trong log là nơi phát hiện hợp lệ, không tự coi chúng là nguyên nhân. Không sửa V5, không thay vị trí nhãn để che retrieval miss; chưa đo sau token crop hoặc model accuracy. Đoạn code truy xuất về loader/model downloader chỉ được đọc như văn bản, không chạy. Đây là hạn chế quan trọng trước tuyển chọn và thí nghiệm học sau này.

## 25/12/2026, 21:27 — Core2published và SWE2reviewed; kho454

Hai nguồn core2 đã xuất với8actualJSONhashes/old452invariance: [publication proof](evidence/dataset-v2-real700-core-import2-publication-verification.json), [assessment/log/hash review](evidence/dataset-v2-real700-core-import2-execution-review.json). Đây là local complete-core import availability, không full app/plugin/client/API/model run, upstream F2P/P2P hay CI lịch sử. Root requirements.txt/pyproject.toml và production consumer tương ứng đều vắng trong rawV5retrieval; giữ nguyên input/reference, chưa có căn cứ coi localization/trainability đạt. Human/gold/training vẫn pending.

| Nguồn | Quan sát và nguyên nhân đề xuất | Nhãn/vị trí | Trạng thái |
|---|---|---|---|
| AIDev3934148075/train | Complete-core60→66; thiếuSDK, owned import fail→pass. Service/key/client branch không chạy. | dependency/configuration; requirements.txt::<module> | Publishedprototype;0/1rootpresence, approvals pending |
| AIDev3125859928/test | Complete-core34→35; thiếuplatformdirs, owned import fail→pass. Không gọi plugin/user_data_dir; README nhắc requirements.txt không tồn tại ởbase. | dependency/configuration; pyproject.toml::<module> | Publishedprototype;0/1rootpresence, approvals pending |
| SWE25370/test |1F2P/59P2P; PCA trảDataFrame theo global config rồi[:,0] failInvalidIndexError. astype thực tế thành công, đính chính hypothesisintake đãgiữ. Base1fail63pass1xfail→fixed64pass1xfail, unreferencedxfailkhôngtínhP2Ppass. | API/type; sklearn/manifold/_t_sne.py::TSNE._fit | [Technicalreview](evidence/dataset-v2-real700-sklearn25370-review-request.json), chưapublished; cùngsemanticfamilyoutputcases cầnfinaldedup |
| SWE25601/test |1F2P/266P2P; round(n_samples*max_samples)=0 tạoemptysubsample vàdownstreamIndexError. Nonevariantđãbasepass, không2F2P. Base1fail272pass→fixed273pass. | logic/value; sklearn/ensemble/_forest.py::_get_n_samples_bootstrap | [Technicalreview](evidence/dataset-v2-real700-sklearn25601-review-request.json), chưapublished; root khácdetectorclass_weight.py:55 |

[CombinedSWE2request](evidence/dataset-v2-real700-sklearn-output-bootstrap2-review-request.json) SHA6668ddda2fbfb46e25d482e17114ab2850fc33ae90dfa4cd614a144b966c9459 giữ exactassessments/parenthashes/role. Observer8532sẽaudit sauchuỗimetadata80/compile≤16. Nhữngstagechưađạt khôngđượccộngV5 hoặcngầmduyệt nhãn; newcompilepacketscầnreviewriêng.700terminalprofileslàdenominatorlượtthử/kểcorrections, khôngphải700mẫudataset. [Handoff454](evidence/dataset-v2-real700-pool454-discovery80-handoff.json).

## 26/12/2026 — Hai nguồn sparse của scikit-learn, đang chờ audit/xuất V5

Hai case nguồn test, hai profile đầu tiên, cả hai strict theo đầy đủ reference được cung cấp. Đây chưa phải hai mẫu được duyệt huấn luyện. [Request kết hợp](evidence/dataset-v2-real700-sklearn-sparse2-review-request.json) giữ nguyên từng assessment; human confirmation, gold và training eligibility đều pending. Lô source mất951giây thực thi (7,57strict/giờ); đây không phải tốc độ toàn chuỗi từ sàng lọc đến dataset được tuyển chọn.

| Nguồn | Kiểm chứng quan sát | Nhãn/vị trí đề xuất | Kiến nghị hiện tại |
|---|---|---|---|
| scikit-learn-19664 |50F2P/58P2P khớp cả hai bản; toàn lệnh166node:50fail/58pass/58skip →108pass/58skip |API/type, `BaseLabelPropagation.fit`, chắc chắn trung bình về ý định hỗ trợ input sparse trước sửa |Giữ prototype silver có điều kiện; cần giữ hạn chế contract khi tuyển chọn cuối |
| scikit-learn-24677 |7F2P/15P2P khớp; toàn lệnh7fail/15pass →22pass, không skip/error |API/type, `silhouette_samples`; thêm `_silhouette_reduce`, chắc chắn cao |Giữ prototype silver; một case có hai vị trí nguyên nhân, không phải7case |

### scikit-learn-19664: lời gọi validation không bật input sparse

**Kết luận và bằng chứng.** Run `reproduce-20261226T053047508462Z` đã kết thúc, dùng cùng image và test bytes bất biến. [Bản rà/hash](evidence/dataset-v2-real700-sklearn19664-execution-review.json), [log base](../runs/reproduce-20261226T053047508462Z/historical-base.stdout.txt), [log fixed](../runs/reproduce-20261226T053047508462Z/historical-fixed.stdout.txt). Các test truyền CSR/CSC vào fit; validator nhận `accept_sparse=False` và báo TypeError.56test theo global float32 bị tắt mặc định và2cấu hình k-NN được upstream đánh dấu không ổn định có cùng node/lý do skip ở hai bản. Toàn bộ108reference được cung cấp vẫn thực thi đúng;58skip bổ sung không được tính là pass.

**Nguyên nhân.** `BaseLabelPropagation.fit` gọi `_validate_data(X,y)` tại259 mà không khai báo sparse, sau đó đi qua `check_X_y/check_array` đến `_ensure_sparse_format` tại `utils/validation.py:522`. Repair cho phép CSR/CSC và50reference chuyển pass. Root là lời gọi validation ở fit; wrapper subclass tại480 và test tại141 chỉ là đường gọi/nơi phát hiện.

**Đánh giá sử dụng.** Cơ chế TypeError được chứng minh trực tiếp. Contract có giới hạn: fit docstring cũ chỉ ghi array-like; repair mới thêm sparse matrix. Nhánh predict_proba cũ đã hỗ trợ sparse và kernel có xử lý sparse, nhưng đoạn hướng dẫn nói về sparse graph không tự chứng minh mọi input huấn luyện sparse đã được hứa hỗ trợ. Vì vậy nhãn API/type là nhận định silver với mức trung bình về ý định trước sửa, không phải gold. Giữ thông tin này cho tuyển chọn, không thay reference root hay input để tăng khả năng định vị.

**Phần còn chờ xác nhận.** Chưa có xác nhận nhãn/vị trí chuẩn hoặc quyền train. Audit chỉ kiểm chứng và xuất proposal hiện có; không tự xóa hạn chế contract hoặc biến sự đồng ý tiếp tục goal thành phê duyệt dữ liệu.

### scikit-learn-24677: xử lý ma trận sparse bằng thao tác dense

**Kết luận và bằng chứng.** Run `reproduce-20261226T053905556875Z` đạt toàn bộ7F2P/15P2P. [Bản rà/hash](evidence/dataset-v2-real700-sklearn24677-execution-review.json), [log base](../runs/reproduce-20261226T053905556875Z/historical-base.stdout.txt), [log fixed](../runs/reproduce-20261226T053905556875Z/historical-fixed.stdout.txt). Cả22node được thực thi, không skip/error; test bytes/image/isolation/timeout/cleanup đã đối chiếu.

**Nguyên nhân.** `silhouette_samples` vốn chấp nhận CSR/CSC ở `check_X_y`, nhưng gọi `np.diagonal(X)` tại222 khi metric=precomputed. NumPy báo `diag requires an array of at least two dimensions`. Hàm `_silhouette_reduce` còn dùng `len(D_chunk)` và dense row weights; direct sparse fixture gặp lỗi độ dài sparse không xác định tại135. Repair dùng `X.diagonal()`, `shape[0]` và dữ liệu/column indices của CSR để cộng khoảng cách theo cluster. Biến `error_msg` vốn là một ValueError instance; câu `raise error_msg` trong repair không phải raise chuỗi.

**Đánh giá sử dụng.** Bốn F2P là lỗi public precomputed-sparse; ba F2P còn lại kiểm tra thông báo guard private cho non-CSR. Các parameter Euclidean-sparse mới đã pass ở base và là controls. Không diễn giải7F2P thành7lỗi độc lập. Reference đề xuất hai hàm cùng một source case; vị trí NumPy/test là detector. Đây là hồi quy local theo original patch, không phải log CI lịch sử hoặc đánh giá3B. Không gọi mô hình/dịch vụ hoặc tải dữ liệu ngoài; chỉ fixture CPU nhỏ của upstream.

**Phần còn chờ xác nhận.** Nhãn/vị trí và quyền train vẫn pending; semantic curation và visibility sau audit chưa tự coi là đã đạt. Không đổi log, source/tests, root hoặc frozen input.

## 26/12/2026 — Trạng thái xuất năm mẫu mới và giới hạn

Năm proposal dưới đây đã được audit/xuất V5, không còn ở trạng thái chờ audit của các ghi chép trước. [Bằng chứng20hashJSON](evidence/dataset-v2-real700-five-publications-verification.json) giữ nguyên old pool; human/gold/training eligibility vẫn pending.

| Case, split | Quan sát thực thi local | Nhận định và kiến nghị |
|---|---|---|
| sklearn19664, test |50F2P/58P2P matched;58skips giống nhau ngoài suppliedreferences | API/type tại BaseLabelPropagation.fit, medium về prior sparse-input intent; giữ prototype có điều kiện contract. |
| sklearn24677, test |7F2P/15P2P,22nodes fixedpass | API/type tại silhouette_samples và _silhouette_reduce, high;4public failures/3private guards là1case. |
| Django15352, validation |97nodes,1basefailure→fixed97pass; toàn bộ source descriptions resolved | logic/value: ExceptionReporter.get_traceback_data render rawCOOKIES, filter chưa che sessioncookie/HTTP_COOKIE; defensive redaction local, không claim live vulnerability. |
| Django15819, validation |20nodes,1basefailure→fixed20pass | logic/value tại Command.handle_inspection: hai FKtoPeople cần unique reverse accessor. Chỉ chứng minh generatedoutput assertion; E304 là mô tả upstream, không local generatedmodel execution. |
| Sphinx10021, train |3F2P/72P2P,75nodes fixedpass | logic/value, medium: record_typehints/PyXrefMixin.make_xref cùng sửa formatting; supplied tests chạy defaultmode, không chứng minh exact original shortmode hoặc browserlink.9997 còn familyreserve. |

Phân tích gốc: [Django2 request](evidence/dataset-v2-real700-django-cookie-relations2-review-request.json), [Sphinx request](evidence/dataset-v2-real700-sphinx10021-review-request.json), [sklearn2 request](evidence/dataset-v2-real700-sklearn-sparse2-review-request.json). Các request ghim run/manifest/hash/code→hành vi→log và evidence chưa xác định. Không có nhãn generator hoặc model inference trong đợt real này; proposed silver là nhận định kỹ thuật, không xác nhận của người dùng.

Rawretrieval có proposed causal pairs ở24677; bốn case còn lại thiếu roots. Điều này là hạn chế input định vị, không được sửa target sang testdetector hoặc thay frozeninput để tăng số đạt. Không tự suy postcrop visibility, trainability hay finalselection. Chưa cần người dùng tự phân tích lại source/log; xác nhận nhãn chuẩn/quyền train vẫn để pending cho vòng quyết định riêng.

## 26/12/2026 — Hai kiểm chứng cú pháp, một publication và một localization hold

**Yolo4078228607, validation.** [Execution review2](evidence/dataset-v2-real700-language-syntax2-execution-review.json) kiểm original Git blob/SHA256 hai role, cùng owned harness/image, mỗi role đúng1test, không skip/error/timeout và containers đã xóa. [Base log](../runs/reproduce-20261226T064331537859Z/historical-base.stdout.txt) báo expected indented block tại604 sau if602. Nguyên nhân trong app.py::start_camera là nhánh if không có body; add_log604 chỉ là nơi parser phát hiện. Original repair thêm timestamp assignment603; [fixed log](../runs/reproduce-20261226T064331537859Z/historical-fixed.stdout.txt) compilepass. Không import app hoặc gọi endpoint/camera/GPU/model.

Nhãn syntax/high và vị trí start_camera là nhận định silver. Base không parse được nên requestR1 ghi rõ unparseable_definitions, đối chiếu toàn bộ prefix1–593, bao gồm qualified header không đổi, trước vị trí sửa. [RequestR1](evidence/dataset-v2-real700-yolo4078228607-unparseable-header-r1-review-request.json) giữ nguyên nhãn/root/source evidence. [Publication proof](evidence/dataset-v2-real700-yolo4078228607-publication-verification.json) xác minh4actualJSONhashes và oldpoolunchanged; rawretrieval có đúng causalpair, chưa suy postcrop/model coverage. Đây là compile-smoke local, không upstream application regression, CI lịch sử hoặc generatorseed. Human/gold/training pending.

**Formulaic3858283340, validation — chưa xuất V5.** [Base log](../runs/reproduce-20261226T064515298479Z/historical-base.stdout.txt) báo unexpected indent tại337; [fixed log](../runs/reproduce-20261226T064515298479Z/historical-fixed.stdout.txt) compilepass. Sau return của FormulaicVisualizer.create_correlation_network vẫn còn block plotting thụt sâu không được mở bởi block nào. Original repair bỏ fragment, đồng thời xóa import và format các đoạn trước đó. Nhận định syntax/high và causalmethod gốc được giữ trong request2; không suy chức năng biểu đồ/tài chính đã đúng.

[Frozen localization hold](evidence/dataset-v2-real700-formulaic3858283340-localization-hold.json) ghi quy tắc unchanged-prefix hiện tại không chứng minh được qualified header sau khi prefix bị sửa. Không đổi target sang module/testdetector, sửa input/validator hoặc chạy lại source để tăng số mẫu. Combinedaudit đầu đã chặn cả request trướcpublication; chỉ Yolo được audit lại bằng explicit header proof, không phải source/model retry. Formulaic giữ raw/strict evidence và chờ quyết định giao thức phù hợp ở giai đoạn sau. Chưa cần người dùng tự lần code/log hoặc duyệt gold trong vòng thu thập này.

## 27/12/2026 — Rà lô compiler đã resume, giữ nguyên mẫu số và vị trí nguyên nhân

Lô prepared5 đã thử1case trước pause và4case sau resume. Bốn lượt mới có3strict local compilation/1both-pass; đây chưa phải số mẫu V5 hoặc được phép train. [Summary4](../runs/dataset-v2-20261122T190232092876Z/collection/450160479a1e44d888de8c3ced22bdd2-summary.json) giữ360giây thực thi và toàn bộ lượt không đạt. Không import ứng dụng, chạy API/game/trading/ML/GPU hoặc chấm model.

| Case/split | Code → log quan sát | Nhận định và kiến nghị |
|---|---|---|
| RunePy3271366868/train, prior terminal | Sai thụt lề tuple assignment tại190 trong Client.tile_click_event; original repair căn lại, basecompilefail→fixedcompilepass | syntax/high, có prefix/header1–126 nguyên và byte/Git/JUnit proof; proposal đã rà, chờ audit. Không chạy lại case khi resume. |
| Warpcast3070649186/validation | Orphaned self._json tại16 sau firstpoststub, baseunexpectedindent→fixedcompilepass | Syntax rõ, nhưng duplicatepost/get và repair tái cấu trúc stub làm vị trí hàm mơ hồ; giữ fine-location hold, không đổi sang module/testdetector để tăng số đạt. |
| Piphawk3135001564/test | Original patch chỉ thêm comment trước strong_cond; cả hai role1testpass/exits0, khôngerrors/skips | Không xác nhận lỗi, không gán nhãn lỗi/xuất V5; giữ failedhypothesis và chi phí. Title chỉ là tín hiệu tìm kiếm. |
| EPUB3077352480/train | epub.writestr( tại194 thiếu dấu đóng, parser báo '(' was never closed; original repair tạo opf và đóng biểu thức, fixedcompilepass | syntax/high/create_epub, prefix1–127 không đổi, fullsavedbyte/JUnit/provenanceproof; proposal đã rà, chờ audit. Lang forwarding trong cùng patch chưa được kiểm chức năng. |
| Spectre3099600574/test | Duplicate/orphaned initialization và triple quotes186–188 làm lệch lexical quoting; parser phát hiện prose apostrophe tại1602, fixedcompilepass | Không coi detector1602 là nguyên nhân. DuplicateTradingEnvironment.step và prefix thay đổi không đạt currentfine-locationproof; hold, chưa V5, không chạy RL/trading/model. |

[Request đã ràRunePy+EPUB2](evidence/dataset-v2-real700-runepy-epub2-reviewed-request.json) ghim hai proposal, hai parentrequest/hash, scope compile-only và explicitunparseabledefinitions. Observer11508 chỉ audit hai request này sau exact source/metadataqueue13604 terminal/ownerexit/noreserved, sau đó kiểm8actualJSONhashes/oldpool/rawcausalpairpresence. Trạng thái request sẵn không phải đã publication. Newwavepackets còn chờ nhận định kỹ thuật; người dùng không phải tự đọc source/log từ đầu. Human/gold/training vẫn pending.

Bằng chứng và phần còn thiếu: [RunePy execution review](evidence/dataset-v2-real700-runepy3271366868-execution-review.json), [EPUB execution review](evidence/dataset-v2-real700-epub3077352480-execution-review.json), [Warpcast hold](evidence/dataset-v2-real700-warpcast3070649186-localization-hold.json), [Piphawk both-pass](evidence/dataset-v2-real700-piphawk3135001564-nonfault-review.json), [Spectre hold](evidence/dataset-v2-real700-spectre3099600574-localization-hold.json). Comment không được dùng như bộ lọc leakage theo từ khóa; trường hợp Piphawk bị loại khỏi faultdata vì không có failure đã quan sát.

## 27/12/2026 — Chín publication sau review bốn lô, hai hold giữ nguyên

[Request9](evidence/dataset-v2-real700-wave02-05-reviewed9-request.json) và [executionproof9](evidence/dataset-v2-real700-wave02-05-execution-review.json) tách nhận định kỹ thuật khỏi evidence thực thi. Từng case dùng cùng ownedcompiler/image cho base/fixed,1test/role, basefail→fixedpass/noerrors/skips/timeouts, toàn bộ originalsourceGitblob/SHA/PR/license/patch/harness và54rawlog/XMLhashes đã đối chiếu. Đây là compilation smoke local, không upstream application regression, CI lịch sử, passing seed cho generator hay số mẫu được duyệt train.

| Case, split | Code → lỗi quan sát → original repair | Vị trí silver đề xuất |
|---|---|---|
|3160982376/train | while44 không có suite do hai dòng dưới thiếuindent; expectedblock45; sửaindent | client/update_dns.py::main |
|3217094971/train | logger1348 thụt sâu sau await mà không mởblock; unexpectedindent; căn lại | genesis_engine/core/orchestrator.py::GenesisOrchestrator.shutdown |
|3292667193/train | assignment137 thụt9spaces không khớpblock8spaces; unindentmismatch; căn lại | gui.py::MainWindow.create_document |
|3305487010/train | Defaultdict thiếucomma sau dashboard_api_token, parser phát hiện ởnmap_options100; thêmcomma | config_handler.py::<module> |
|3494748759/train | Duplicatedif591 đứng cùngindent với elif590, làm elifrỗng; bỏif thừa | app/auth.py::_store_persistent_session |
|3502068824/validation | append5441 không nằm trong elif5440; sửaindent | streamlit_app.py::render_train_stage |
|3696057569/train | DataTableassignment856 thụt thêm sau logs855; sửaindent | src/simpm/dashboard.py::build_app._render_detail |
|3699199899/train | Docstringmodule bị đóng ởline2, prose sau đó thành invalidcode, detector7invaliddecimal; bỏquote đóngsớm | lgff/eval_sc.py::<module> |
|3681055521/test | Tabs/spaces không nhất quán trongcheckout412; originalrepair chuẩn hoáindent | lemonsqueezy/lemonsqueezy/api.py::lemonsqueezy_checkout |

Các vị trí hàm được ghi explicitunparseabledefinitions và giữ qualifiedheader/prefix đã đối chiếu. Hai rootmodule là lỗi thật của dictionary/docstring cấpmodule; không suy nhãn dependency từ tênfileconfig, không lấydetectorlineprose thaynguyênnhân. Không chạy DNS/TLS/network, orchestrator/model, GUI/Excel, authsession, training/evaluation/GPU, Dashcallback hoặc payment/database/checkout. Lemonfullwhitespace-insensitivediff chỉ cònblankline; không chứng minhtransaction/APIfunctionality.

[Publicationproof9](evidence/dataset-v2-real700-wave02-05-publication9-verification.json) kiểm36actualJSONhashes vàoldpoolunchanged.8/9rawinput có causalpair, riêngrender_train_stage không có; giữ nguyêninput/reference và hạn chế, không suy postcrop/modelcoverage hoặc quyềntrain. Pool473=338/74/61 là prototype trướcfinalselection/dedup, gold/human/trainingpending.

Hai strictprofile không được xuất: [ForumService.vote_post3257456879](evidence/dataset-v2-real700-aidev-3257456879-localization-hold.json) sửa chínhindent củaheader nên frozenprefixproof không khớp; [BruteForceProtector.check_ip3774456334](evidence/dataset-v2-real700-aidev-3774456334-localization-hold.json) thiếuexcept/finally nhưng originalrepair đổi cảimport/prefix trướchàm. Không hạtarget xuốngmodule/testdetector để vượtgate, không sửavalidator/nhãn/source hoặc chạy lại. Đây là giới hạn bằng chứng định vị theo giao thức hiện hành; người dùng chưa được coi là đã xác nhậngold.

## Copilot metadata — 27/12/2026

- **Kết luận:** aidev-3867797669 (validation), local metadata check base1fail→fixed1pass; đã xuất V5 và kiểm4JSONhashes, gold/human/train pending.
- **Nguyên nhân:** dependencies array nằm dưới [project.urls] nên trở thành giá trị URL dạng list. Log xác nhận project.urls.dependencies must be string. Original repair chỉ chuyển cùng list về [project]; đề xuất silver/high, dependency/configuration, pyproject.toml::<module>. Stack frame validator/test là nơi phát hiện, không phải nguyên nhân.
- **Giới hạn:** source Hatch/Python>=3.13; bằng chứng là schema validation độc lập Setuptools75.6/Python3.11. Chưa build app, cài dependency, chạy SDK/model hoặc xác nhận CI lịch sử/actor/seed. Causal config pair không nằm trong frozen raw retrieval, giữ input/reference và giới hạn này; không tự ép coverage hoặc duyệt train.
- **Bằng chứng:** [execution proof](evidence/dataset-v2-real700-copilot-metadata1-execution-review.json), [assessment](evidence/dataset-v2-real700-copilot-metadata1-reviewed-request.json), [publication4hash](evidence/dataset-v2-real700-copilot-metadata1-publication-verification.json). Nhận định kỹ thuật để review; xác nhận người dùng vẫn pending.

## SwapLayer metadata — 27/12/2026

- **Kết luận:** aidev-3804234364 (train), Hatch1.27 static metadata base1fail→fixed1pass. Đã xuất V5/kiểm4JSONhashes; gold/human/train pending.
- **Nguyên nhân:** dependencies list thuộc nhầm [project.urls]. Hatch báo URL dependencies phải là string; original repair chuyển nguyên list về [project]. Nhãn silver/high dependency/configuration, pyproject.toml::<module>; frame Hatch/test là nơi phát hiện. [Execution proof](evidence/dataset-v2-real700-swaplayer-hatch1-execution-review.json) và [assessment](evidence/dataset-v2-real700-swaplayer-hatch1-reviewed-request.json).
- **Phạm vi:** dùng consumer Hatch/Python3.11 phù hợp source khai báo Hatch/Python>=3.10; SPDX MIT hợp lệ được giữ nguyên. Chỉ kiểm metadata tĩnh, không wheel/app build hoặc provider/SDK/network/model/GPU execution/CI lịch sử/seed sinh.
- **Giới hạn sử dụng:** [publication4hash](evidence/dataset-v2-real700-swaplayer-hatch1-publication-verification.json) xác nhận bytes; causal config không nằm trong frozen raw retrieval, giữ nguyên input/reference. Có dạng nguyên nhân tương tự Copilot khác split: cần semantic-family curation trước tuyển chọn, không mặc định hai mẫu độc lập hoặc duyệt training. Người dùng chưa xác nhận nhãn/gold/quyền train.

## 2026-12-28 — aidev-3853332972 / validation: đề xuất syntax tại main

- Kết luận: bản gốc báo IndentationError vì else không có khối lệnh; bản sửa thụt root = tk.Tk() vào nhánh else và compile pass. Đây là kiểm tra biên dịch local, chưa chạy giao diện/PDF.
- [Phân tích và giới hạn](evidence/dataset-v2-real700-pdf3853332972-reviewed-request.json); [đối chiếu Git/hash/log/header](evidence/dataset-v2-real700-pdf3853332972-execution-review.json); [bốn hash JSON đã xuất](evidence/dataset-v2-real700-pdf3853332972-publication-verification.json).
- V5 raw retrieval có cặp 19build_updated_v6.py / main; chưa chứng minh giữ sau cắt context hoặc model chẩn đoán được. Cùng repo/split với aidev-3857454812 ở load_icon; giữ nhóm repo và kiểm trùng ngữ nghĩa khi tuyển chọn.
- Kiến nghị kỹ thuật: giữ làm prototype silver có điều kiện. Xác nhận người dùng, gold và training eligibility vẫn pending; chưa phải mẫu tuyển chọn cuối.
## 2026-12-28 — aidev-3950230318 / test: đề xuất syntax tại EmailTypeAdmin.preview_view

- Câu lệnh logger.exception nằm trong dictionary của JsonResponse nên Python báo thiếu dấu hai chấm sau key; bản sửa chuyển câu lệnh ra ngoài dictionary và compile pass. Chỉ xác minh biên dịch, chưa chạy Django/email.
- [Phân tích](evidence/dataset-v2-real700-basketful3950230318-reviewed-request.json), [log/Git/hash/header](evidence/dataset-v2-real700-basketful3950230318-execution-review.json), [44role symlink blobs giữ nguyên](evidence/dataset-v2-real700-basketful3950230318-link-verification.json), [bốn hash JSON xuất](evidence/dataset-v2-real700-basketful3950230318-publication-verification.json).
- Raw retrieval có cặp apps/log/admin.py / EmailTypeAdmin.preview_view; chưa có kết luận về model/context sau cắt. Giữ liên kết semantic family với train3843855636 đang unpublished/fine-location hold; không tuyển cả hai qua hai split.
- Kiến nghị giữ prototype silver có điều kiện. Người dùng/gold/training eligibility pending; lượt lỗi môi trường ban đầu và một correction vẫn là cùng một case nguồn.

## Original Astroid1092 — subclass yield context

1. **Kết luận:** local original regression đạt1F2P/313P2P; prototype488/train, nhãn đề xuất silver `logic/value`.
2. **Bằng chứng:** [saved source/test/license/log/hash check](evidence/dataset-v2-real700-astroid1092-execution-review.json), [assessment](evidence/dataset-v2-real700-astroid1092-reviewed-request.json), [actual publication verification](evidence/dataset-v2-real700-astroid1092-publication-verification.json). Base assertion tại unittest_inference.py:6175 nhận `.A` thay vì `.B`; fixed pass. Whole-file2skips/7xfails nằm ngoài reference controls được giữ nguyên.
3. **Nguyên nhân:** Generator không giữ context của lời gọi kế thừa; consumer infer yield dưới context sau đó nên mất binding `self` của lớp B. Repair chuyển original caller context qua FunctionDef.infer_call_result→Generator.__init__→_infer_context_manager. Định vị đề xuất ba hàm này, không phải dòng assertion; độ chắc chắn cao về chuỗi, test không tách riêng ảnh hưởng từng helper. Dòng consumer thực tế507, [clarification](evidence/dataset-v2-real700-astroid1092-line-reference-followup.json).
4. **Sử dụng:** giữ prototype cho tuyển chọn pending. Input V5 không có cặp causal file/function raw literal; đây là hạn chế retrieval cần giữ để đánh giá end-to-end, không tự loại/chỉnh input. Patch/explanation/reference nằm ngoài input; không dùng issue hints làm đáp án chẩn đoán. Không suy actor gây lỗi hoặc CI lịch sử từ repair.
5. **Cần duyệt:** gold, human confirmation và training eligibility vẫn pending; thực thi đạt và nhận định kỹ thuật không thay xác nhận người dùng.


## Terratunnel3290215674 — lỗi thụt lề trong listen

Một case nguồn AIDev, vai trò test, run `reproduce-20261229T171559988780Z`. Base có đúng1test compile fail, fixed đúng1pass; không timeout/error/skip. Đây là kiểm tra biên dịch Python3.11 cục bộ, không phải log CI lịch sử hay bằng chứng ứng dụng chạy đúng.

Trong `terratunnel/client/app.py::TunnelClient.listen` (header519), lệnh gán task ở548 có24dấu cách sau lệnh request_id20dấu cách, không có dấu hai chấm mở suite. Compiler báo `IndentationError: unexpected indent` đúng548; repair gốc chỉ giảm4dấu cách tại dòng đó. Dòng6ở harness là nơi gọi compile/phát hiện; nguyên nhân thuộc code sản phẩm. Nhận định silver: **syntax**, vị trí **TunnelClient.listen**, chắc chắn cao theo diff/code/log; không phải nhãn generator hoặc gold đã duyệt.

[Đối chiếu bytes/log/hash](evidence/dataset-v2-real700-terratunnel3290215674-execution-review.json), [assessment](evidence/dataset-v2-real700-terratunnel3290215674-reviewed-request.json), [xác minh xuất V5](evidence/dataset-v2-real700-terratunnel3290215674-publication-verification.json). Input chỉ log/code; repair/assessment nằm riêng. Comment upstream mô tả xử lý HTTP đồng thời, không tự là lời giải hay lý do loại. Cặp file/hàm có trong retrieval thô là chẩn đoán coverage, không phải điểm model hoặc cổng tuyển chọn.

Kiến nghị giữ prototype silver để tuyển chọn tiếp; chưa chứng minh runtime passing seed. Pinned root MPL2 được xác minh tại base gốc; giữ license/notices/provenance, việc phân phối và quyền train vẫn cần rà riêng. Gold, người dùng xác nhận và training eligibility tiếp tục pending; không yêu cầu người dùng tự điều tra code/log từ đầu. Tổng pool489 không phải489mẫu đã chốt.


## AppTracking và Jerico — hai lỗi cú pháp gốc

| Nguồn / vai trò | Quan sát → nguyên nhân / vị trí đề xuất | Kiến nghị |
|---|---|---|
| aidev-3128405657 / test | Base1compilefail, fixed1pass. Nhánh delete trong main dùng9dấu cách, sau đó dedent về8ở250 không khớp suite; repair đưa phần thân về8và if lồng12. syntax; backend/app/scripts/manage_colis.py::main, header171. Các print được chuẩn hóa thêm không tự là lỗi độc lập. | Giữ prototype silver, chắc chắn cao trong kiểm tra grammar đã ghim; chờ tuyển chọn/phê duyệt. |
| aidev-3920130094 / train | Base1compilefail, fixed1pass. Prefix entrypoint bị lặp đóng docstring ở4; quote16mở chuỗi không đóng tớiEOF27. Repair bỏ11dòng lặp để opener2vàcloser5ởfixed bao đúng phần mô tả. syntax; app.py::<module>, không có hàm bao quanh. | Giữ prototype silver, chắc chắn cao theo toàn bộ27/16dòng và log; chờ tuyển chọn/phê duyệt. |

[AppTracking proof/log hashes](evidence/dataset-v2-real700-colis3128405657-execution-review.json), [assessment](evidence/dataset-v2-real700-colis3128405657-reviewed-request.json), [publication](evidence/dataset-v2-real700-colis3128405657-publication-verification.json). Original PR merge-base được xác minh riêng; API target base đã tiến thêm được giữ làm provenance, không tuyên bố đã test base đó. Không thay baseline của một profile cũ.

[Jerico proof/log hashes](evidence/dataset-v2-real700-jerico3920130094-execution-review.json), [assessment](evidence/dataset-v2-real700-jerico3920130094-reviewed-request.json), [publication](evidence/dataset-v2-real700-jerico3920130094-publication-verification.json). Log báo chuỗi chưa đóng, không phải một exception runtime được suy từ title. Dòng6trong harness là nơi gọi compile, khác vị trí nguyên nhân trong sản phẩm.

Hai mẫu chỉ chứng minh biên dịch Python3.11 trong Docker cô lập; không import/chạy Flask, database hoặc CLI, không phải log CI lịch sử hay seed runtime pass. Input chỉ log/code; repair và assessment nằm riêng. Comment upstream mô tả deployment/chức năng không tự là lộ đáp án; không có generator prompt phải đánh giá. Cặp file/hàm trong retrieval thô chỉ là diagnostic coverage. Gold, xác nhận người dùng và training eligibility vẫn pending; cần review kiến nghị và tuyển chọn, không yêu cầu người dùng tự điều tra lại code/log.

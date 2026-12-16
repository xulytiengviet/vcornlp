# VCorNLP — CVNSS4.0 Linguistic Data SDK

**[Trang chính thức — terminal, cài đặt và MCP](https://xulytiengviet.github.io/vcornlp/)**


## v0.5.0 | Frozen Agent Wire ABI 1.0.0 · Long Ngo

- CDCABI pinned to `443f33981627ffd95cd4675f78af923c38a363af`: 17 C exports,
  interface 0x0200, capabilities 0x7f. **CDCABI upstream remains a freeze candidate**;
  VCorNLP freezes its own wire interface, not the upstream LTS.
- Python SDK, local MCP stdio 13 tools, owner-private hosted MCP 9 common tools,
  DeepSeek function-call bridge. No private corpus or native binaries are
  redistributed in the SDK.
- 35/35 local tests passed; 829 parity cases across C/Python/JS; 3 upstream C
  tests passed; cold wheel installed and RPC smoke passed.
- [Agent SDK / install](docs/AGENT-ABI.md) · [ABI lock](abi/LOCK.sha256) ·
  [Audit](reports/agent-abi-v1-audit.json) ·
  [Terminal site / private ChatGPT plugin](https://vcornlp-cdcabi-agent-sdk.kimphatngogia.chatgpt.site).
- External platform end-to-end, independent LTS, and strict full >98% restoration remain unverified/unmet.


**v0.4.0 | One-million-sentence gate PASS · Long Ngo · MIT SDK**

- **1,005,789 usable unique source sentences** (1,146,335 raw occurrences;
  train 957,569 / dev 24,238 / test 23,982). Corpus count excludes QA and
  augmented CQN/plain/CVNSS representations.
- PAP_NER full three splits verified by Git blob SHA and source metadata;
  native labels preserved. 100 authored local FAQ, 200 algorithm-verified
  arithmetic, 1,190 XQuAD eval only. All 300 FAQ retrieval regressions passed.
- SQLite integrity OK, zero FK violations; converter 23/23; SDK 25/25.
- [Corpus audit](reports/taskbank-v0.4-final.json) · [FAQ audit](reports/faq100-v0.4.json) · [Source review](registry/catalog-v04-review.json) · [Storage audit](reports/storage-v0.4.json).
- Fresh contextual model trained on 957,569 clean train sentences, 36,367,671 bytes.
- Full held-out test, 23,933 changed sentences / 661,261 lexical units:
  Unigram 72.1949%, Bigram Viterbi 93.3476%, Context Viterbi 93.8124%.
  Strict both-over-98% gate FAIL; Unigram fixed-mapping optimistic oracle 76.8677%.
- Selective confidence thresholds calibrated only on dev: Unigram threshold 4
  -> 99.4512% accepted accuracy at 19.7158% coverage; Viterbi threshold 3
  -> 98.9518% accepted accuracy at 88.2549% coverage on deterministic 2,000
  held-out sentence sample (55,453 units), not full-test accuracy.
- [Fresh training](reports/train-v0.4.json) · [Restoration benchmark](reports/restorer-v0.4.json).
  The model is statistical, not a neural LLS.

## Historical v0.3.0 | 600k source-corpus gate + Context Viterbi

- 81/81 VCorplus shards imported and compressed/decompressed SHA-256 verified; 983,534 actual raw source occurrences (including UD-VTB), 974,890 unique usable source sentences (97.489% of 1M), 600k PASS.
- 933,789 train / 20,739 dev / 20,362 test; 226 local train QA / 1,190 held-out test QA; integrity OK, 0 FK violations.
- [Full audit](reports/taskbank-v0.3-final.json). The million target remains FAIL (25,110 sentences short).
- Strict Unigram ceiling on the original test: 78.50%; no false >90% claim.
- Contextual Viterbi: 94.1065% lexical-unit accuracy on 20,313 expanded held-out sentences, 86.2524% on original 792. Unigram: 73.5432% expanded, 65.3470% original; strict >90% gate not achieved for both.
- 26 authored general fixtures locally released by explicit user instruction; no gold relabeling.
- [Restoration benchmark](reports/restorer-v0.3-verified.json).
- [Methods, source review, reproduction](docs/RESTORE-60PCT.md) · [Unigram diagnostic](reports/unigram-ceiling-v0.3.json).

**v0.2.0 | TaskBank QA + phục hồi dấu (2026-12-16)**

- 42.910 câu nguồn duy nhất đủ điều kiện xuất, 1.190 XQuAD QA chỉ đánh giá, 200 QA số học kiểm chứng tự động; 26 QA phổ thông chờ duyệt.
- Viterbi 82,20% độ chính xác đơn vị từ chữ cái trên 792 câu test (unigram 69,67%); toàn câu 15,40%.
- Mục tiêu 1.000.000 câu chưa đạt. Builder 81 shard đã khóa manifest, chưa chạy toàn bộ.
- [Kiến trúc, nguồn và lộ trình 1M](docs/QA-RESTORE-1M.md) · [Audit](reports/taskbank-audit.json) · [A/B](reports/restorer-AB.json).

## Lõi annotation v1 (được giữ nguyên)

**v0.1.0 | Research foundation · Dai-Long Ngo-Hoàng (Long Ngo)**

Kho dữ liệu NLP dùng lâu dài cho LLS, CVNSS4.0, KIFA, ViIDE, TritLang, Ngôn ngữ V,
Vcorplus và các runtime khác. SQLite schema v1 + Python SDK/CLI, lưu nguyên CQN,
CVNSS, ID, ranh giới từ/đơn vị âm tiết, POS/XPOS, Chunk, NER, DEPREL, nguồn và giấy phép.
Không huấn luyện mô hình mới trong bản này. Không tuyên bố đầy đủ nhãn trên tất cả dữ liệu.

**Kết quả thực nghiệm trên dữ liệu thật** (2026-12-16):
- 3.323 câu UD Vietnamese-VTB, toàn bộ ba split release; 58.069 token;
  POS (17 UPOS), XPOS (55 loại), DEPREL (84 loại); không có Chunk/NER gold.
- 1.000 câu đầu tiên của một shard validation Vcorplus-20M, kiểm chứng SHA-256
  manifest: 23.899 token tách từ tự động; không có POS/Chunk/NER gold.
- Tổng 4.323 câu, 81.968 token occurrences, 100.663 whitespace units (gồm số/dấu câu),
  12.188 distinct forms (hợp từ + đơn vị), 174.207 annotation rows.
- 65 mã CVNSS trùng biểu diễn giữa các form, 662 form không reverse canonical đúng,
  1.982 form có candidate ambiguity; sidecar CQN bảo toàn từng form.
- 4 fingerprint giao nhau giữa split trong CQN và 4 trong CVNSS (không cộng thành 8
  câu; có thể là cùng nhóm). LLS export loại các nhóm này ở tất cả split; không sửa
  split nguồn. Near-duplicate contamination chưa kiểm định.
- 0 sai lệch số token/units ghi nhận, 0 vi phạm khóa ngoại, 0 span không khớp,
  SQLite integrity_check OK. 12/12 SDK unit tests; 100 câu train xuất profile thử
  thành công với mask NER=0. Converter self-test 23/23.

[Audit UD-VTB](reports/ud-vtb-audit.json) · [Audit kết hợp](reports/combined-audit.json) ·
[Nguồn khóa phiên bản](registry/seed-lock.json) · [Registry tài nguyên](registry/catalog.json) ·
[Schema](docs/SCHEMA.md) · [Giấy phép dữ liệu](docs/DATA-RIGHTS.md).

## Kiến trúc

```mermaid
flowchart TD
  A[Registry nguồn, giấy phép, SHA-256, split] --> B[Adapter CoNLL-U / Tagged / JSONL / Vcorplus]
  B --> C[Validator + converter CVNSS4.0 pinned]
  C --> D[(VCorNLP SQLite v1)]
  D --> E[SDK lookup CQN/CVNSS, token/unit, annotations]
  D --> F[LLS profiles, label masks, exact dedup]
  D --> G[Optional Underthesea teacher]
  G --> D
  F --> H[LLS Student, downstream trit/Base27]
```

## Cài đặt (Python >=3.11, Node >=18)
Không cần mô hình lớn hoặc dịch vụ cloud để đọc database; Python dùng thư viện chuẩn.
Converter 5.0.0-audit-safe là dependency bên ngoài do tác giả cung cấp, không tái công
khai trong repo. SHA-256 pin:
`8137cdf0949444f5e7cec215befc9391d768701c9dafc5f93adcf3d0e58ba708`.

```bash
git clone https://github.com/xulytiengviet/vcornlp.git
cd vcornlp
python -m pip install .
export CVNSS_CONVERTER=/absolute/path/to/converter.js
python -m unittest discover -s tests -v
```

Windows PowerShell: `$env:CVNSS_CONVERTER = "C:\path\converter.js"`.
Có thể dùng `python -m vcornlp` trực tiếp từ repo không cài package.

### Tái lập database seed từ nguồn đã khóa
Tải/checkout UD-VTB commit fa7130860b65db9db342542c51dc57badd30fa9e
và các file CoNLL-U đã phát hành; tùy chọn checkout đúng shard Vcorplus từ
commit 2ef9143d638cfe37521e3984d356a1a8cf7b27d9. Không dùng not-to-release.
Kiểm tra quyền nguồn trước khi tải. Script tự so SHA-256 trước khi ghi DB:
```bash
mkdir -p output
python tools/build_seed.py --db output/vcornlp.sqlite   --ud-dir /path/to/UD_Vietnamese-VTB   --vcorplus-shard /path/to/Vcorplus/data/v1/validation/part-00001.jsonl.gz   --converter "$CVNSS_CONVERTER" --report output/audit.json
```
Bỏ --vcorplus-shard để tạo UD-only. Không ghi đè DB cũ.
Để mở rộng, dùng manifest từng shard Vcorplus để kiểm tra SHA-256 và chạy import
từng shard; không có auto-download dữ liệu ngoài. Mẫu 1.000 câu là prefix của shard
validation, không dùng cho train. Dữ liệu SQLite thực nghiệm được cung cấp riêng,
không đưa binary lớn hoặc dữ liệu cần phê duyệt bổ sung vào Git.

### Truy vấn và xuất LLS
```bash
python -m vcornlp --db output/vcornlp.sqlite lookup "Lily Xoy"
python -m vcornlp --db output/vcornlp.sqlite audit
python -m vcornlp --db output/vcornlp.sqlite export --split train   --profile registry/lls-ud-profile.json --output output/train.jsonl
```
Export --public chỉ nhận nguồn có approved-redistribution và loại nhãn pseudo.
Train/dev/test phải được yêu cầu rõ. Mỗi trường label có mask: missing=0 không phải O.
Profile chọn scheme/kind rõ ràng, xung đột không tự chọn. Stable keys hỗ trợ xây
vocabulary số nguyên/dictionary snapshot riêng ở trainer; không hardcode ID SQLite.

```python
from vcornlp import Database
from vcornlp.lls import project, ngrams
from collections import Counter
with Database("output/vcornlp.sqlite") as db:
    print(db.lookup("Vidf"))
    print(db.audit()["counts"])
    for row in db.iter_lls("train", limit=3):
        print(row["id"], row["tokens"][0]["annotations"])
    counts = Counter(ngrams(db.iter_lls("train"), n=3))
    print(counts.most_common(10))
```

### Thêm các ngữ liệu đã gán nhãn
Tạo source manifest có id/version, URL, attribution, license, rights_evidence,
approval=approved-local hoặc approved-redistribution và annotation run.
Giữ split gốc; file khác nhau trong cùng split cần ID ổn định và không trùng
external ID (tagged adapter hiện định danh theo thứ tự câu của một file per split;
nhiều file phải dùng JSONL có ID cụ thể).
```bash
python -m vcornlp --db output/vcornlp.sqlite import train.tsv --format tagged  --split train --source reviewed-source.json --sha256 EXPECTED_SHA256  --scheme VLSP --columns word,pos,chunk,ner --converter "$CVNSS_CONVERTER"
```
PAP_NER có 5 cột theo registry Vcorplus: dùng --separator whitespace
--columns word,pos,chunk,ner,extra --scheme PAP_NER; không tự suy diễn cột 5.
Bộ gán nhãn khác cần profile/schema riêng. Dữ liệu VLSP đóng không được tải lại
hoặc phát hành thiếu phép. NER IOB2 bị orphan được ghi lỗi, không sửa ngầm.

### Teacher (tùy chọn)
Cài Underthesea từ phiên bản đã kiểm tra, cung cấp mô hình và quyền sử dụng đầu ra.
```bash
python -m vcornlp --db output/vcornlp.sqlite teacher --source-id vcorplus-20m@1.0.0   --model-version PINNED_MODEL_REVISION --limit 1000
```
Teacher nhận CQN, bổ sung một run pseudo khác lên DB chỉ khi toàn bộ token khớp
chính xác với token đã lưu; giữ lại gold. Không gán nhãn giả cho mismatch. Đường
Teacher thực tế chưa chạy tại môi trường seed vì chưa có package và model.
Muốn nhập teacher corpus đã gán nhãn dùng tagged hoặc JSONL adapter.

## Kế hoạch 500K và LLS
- V0.1: ổn định CQN/CVNSS schema, adapter, truy vấn, masked export, dữ liệu seed.
- V0.2: xác minh, nhập Vcorplus đủ train/dev/test và PAP_NER hợp lệ; mục tiêu
  500.000 câu unique được cấp quyền, không cộng nguyên các nguồn trùng nhau.
  Nhập 50K trước, báo cáo labels theo scheme/origin/split và PII/near-dup.
- V0.3: freeze vocabulary snapshot Base27 trên syllable/word form, benchmark
  canonical collisions; train 100K/250K/500K LLS multi-task; gold test độc lập.
  Không tính dữ liệu validation/test vào train. Đo WS span-F1, POS macro-F1/accuracy,
  NER/Chunk strict entity F1; phân tích confusion và coverage.
- V0.4: Python->C ABI, SQLite readonly WASM/npm, trit packing và CDCABI;
  parity tests, kiểm soát dung lượng/latency. Chưa triển khai các SDK này.

Tiêu chí nghiệm thu: 100% ID/token/nhãn nguồn được bảo toàn; không nhầm nhãn thiếu
với O; không có split overlap ở export; kiểm định quyền từng tài liệu; audit
structural PASS không đồng nghĩa mô hình NLP đã đạt độ chính xác.

SQLite v1 thích hợp làm hệ quản trị; quy mô 500k+ cần benchmark I/O, database size,
export streaming và backup. Việc chọn SQLite duy nhất, adapter Python và pin
converter là quyết định kỹ thuật v0.1 có thể thay đổi qua migration chính thức.

## VCorNLP v0.4 — Long Ngo, MIT SDK

- PAP_NER: pinned 162,801 original source records, 3 split blobs exactly
  verified by Git SHA-1, byte count, and SHA-256. The five source columns
  remain in occurrence provenance; original labels and CVNSS token views are
  accessible via `vcornlp.annotation.annotations(bank, occurrence_id, converter)`.
- 100 local FAQ fixtures are activated with `release-faq100`. CQN/plain and
  CVNSS query modes supported. User waiver is operational, not factual certification.
- A public database containing ONLY PAP_NER and UD-VTB is available at:
  https://drive.google.com/file/d/19npHEcxw2zBAQuVxgH8kx6AmhR5TAghJ/view
  SHA-256: 28eb6a3011a8880e006bb60c7cf1326966dc4dcbd2723dacf0308259c05b1473.
  40,618,601 bytes, zstd roundtrip and SQLite integrity checked.
- Full-source count and model benchmark must be read from the v0.4 reports.
  The 98% acceptance criterion is full held-out token accuracy; selective
  confidence separately reports coverage and abstentions.
- `registry/catalog-v04-review.json` distinguishes admitted datasets from
  unverified candidates or algorithm/model references. MIT applies to SDK
  source only; see `docs/DATA-RIGHTS.md`.

### Rebuild from the verified v0.3 inputs + verified PAP_NER
Run `tools/build_million.py` as described in the v0.3 checkpoint.
Fetch the three pinned PAP_NER files from the revision in its lock and
verify their complete hashes. Run:
```sh
python tools/import_pap.py --db public-v4.sqlite --input /path/to/PAP/Dataset --converter /path/to/pinned.js --lock registry/task-pap-ner-lock.json --ud-dir /path/to/ud-vtb
python tools/qa_faq100.py faq-extra.jsonl
python tools/finish_v04.py --db tasks-v4.sqlite --public-db public-v4.sqlite --converter /path/to/pinned.js --checkpoint /path/to/v03-pack --extra-faq faq-extra.jsonl --report reports/taskbank-v0.4-final.json
python tools/eval_faq100.py --db tasks-v4.sqlite --report reports/faq100-v0.4.json
python tools/train_v04.py --db tasks-v4.sqlite --model context-v4.json.gz --report reports/train-v0.4.json
python tools/eval_v04.py --db tasks-v4.sqlite --model context-v4.json.gz --report reports/restorer-v0.4.json
python -m vcornlp.task_cli --db tasks-v4.sqlite answer "Thu do cua Viet Nam la thanh pho nao?"
```

### Selective local restoration (abstentions remain in the output)

```sh
python -m vcornlp.task_cli --db tasks-v4.sqlite restore --model context-v4.json.gz --mode viterbi --confidence-threshold 3 "Toi yeu tieng Viet."
python -m vcornlp.task_cli --db tasks-v4.sqlite restore --model context-v4.json.gz --mode unigram --confidence-threshold 4 "Toi yeu tieng Viet."
python tools/export_labelled_v04.py --db public-v4.sqlite --converter /path/to/pinned.js --split train --public --output labels.jsonl
```
Thresholds are empirical, not guarantees on new domains. Label export skips
invalid BIO transitions and preserves source schemes. Corpus with no source
labels is not assigned invented gold labels.

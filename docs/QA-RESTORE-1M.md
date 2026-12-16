# VCorNLP v0.2 — QA, diacritics restoration and the one-million-sentence gate

## 1. Measured checkpoint (2026-12-16)

The original v1 linguistic annotation store remains unchanged; the v2 TaskBank
is a separate SQLite database. It does not turn unlabeled sentences into gold POS,
CHUNK or NER. CQN is retained as the authority, CVNSS4.0 as a derived view and
accent-stripped CQN as a task input. Exact source offsets are CQN code points.
The converter must match the previously pinned SHA-256.

| Measurement | Actual |
|---|---:|
| UD Vietnamese-VTB source sentences | 3,323 |
| VCorplus train + validation shards | 39,790 |
| Raw source sentence occurrences | 43,113 |
| Unique CQN normalized sentences | 42,915 |
| Usable unique after split conflict exclusion | 42,910 |
| Train / dev / test usable source sentences | 33,788 / 8,330 / 792 |
| XQuAD Vietnamese extractive QA, evaluation only | 1,190 |
| Deterministic verified arithmetic QA, training smoke only | 200 |
| Draft general QA held for human review | 26 |

No PASS at 1M. Five overlapping normalized hashes in CQN/CVNSS/noaccent
each are excluded from all exported splits (not summed as 15 unique cases).
Near-duplicate detection, human linguistic review, natural typing-error test,
answer semantic verification, and comprehensive privacy review are outstanding.
The VCorplus sentence view reconstructs spaces from the upstream segmented
text and is explicitly marked reconstructed; not verbatim gold punctuation.

See [structural audit](../reports/taskbank-audit.json) and
[restoration A/B](../reports/restorer-AB.json). Train-only unigram and bigram
Viterbi measured on 792 held-out restoration sentences (11,973 lexical units):
69.67% -> 82.20% unit accuracy; 3.54% -> 15.40% full-sentence exact match.
On dev, 52 sentences have unit alignment mismatch, conservatively penalized.
Synthetic accent removal is not a real user-typed input benchmark. No trained QA
model; exact FAQ search abstains on unseen/ambiguous inputs. No LLS trained.

## 2. Reuse priorities and licensing

| Source | Role | Decision |
|---|---|---|
| [UD Vietnamese-VTB](https://github.com/UniversalDependencies/UD_Vietnamese-VTB) | Gold POS/DEPREL baseline | Imported; keep source split, original tagset; no gold NER/CHUNK |
| [VCorplus](https://github.com/xulytiengviet/Vcorplus) | Large source corpus, per-record rights | Imported two shards. Lock contains 81 shards, 980,211 source sentence count in upstream manifest (not unique count). |
| [Underthesea](https://github.com/undertheseanlp/underthesea) / [KIFA](https://github.com/xulytiengviet/kifa) | Reuse segmentation, contextual restoration, Viterbi and trigram ideas | Compare against the same held-out data; distinguish predicted tags and source licenses. |
| [vndiacritics](https://github.com/dmoreq/vndiacritics) | Restoration comparator | MIT code; not permission for undistributed training data. |
| [XQuAD](https://github.com/google-deepmind/xquad) | Vietnamese extractive QA benchmark, CC BY-SA 4.0 | Imported 1,190; all test, never train. |
| [MLQA](https://github.com/facebookresearch/MLQA) | Multilingual QA held-out set; dataset CC BY-SA 3.0, code separate | Candidate evaluation only; verify overlap. |
| [ViQuAD, ViNewsQA, ViMMRC](https://github.com/kietnv/VietnameseDatasets) | Vietnamese QA candidate | Obtain official data terms/agreement before import; no assumed rights. |
| [VMLU](https://github.com/ZaloAI-Jaist/VMLU) | General academic MCQ evaluation | Code license not automatically data license; avoid benchmark training. |
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) | Structured CC0 facts for evidence-based FAQ | Proposed; verify facts, qualifier, source, as-of date; human review. |
| [Tatoeba](https://tatoeba.org/en/terms_of_use) | Short natural sentences | Candidate: honor sentence attribution/licenses; deduplicate against VCorplus. |
| [NLP-Vietnamese-progress](https://github.com/undertheseanlp/NLP-Vietnamese-progress/blob/master/tasks/resources.md), [GPTViet](https://github.com/VietnamAIHub/GPTViet) | Resource index and training architecture | Discovery/code reuse only, not blanket corpus rights. |
| VLSP, VNTC, VNESE, VNTQ, NewsCategory, translated instruction/CoT | Candidate registry | Rights and access must be reviewed source by source. No withdrawn Binhvq news corpus. |

An open GitHub repository does not mean that corpus, pretrained weights and
generated outputs have the same license. Local approval is not redistribution.
Unknown or withdrawn rights block ingestion. Maintain separate public-export
approval, attribution, evidence, revision, checksum and deletion/revocation list.

## 3. What to standardize before LLS

1. Immutable source CQN, Unicode NFC for comparison, source/document IDs,
   offsets, language and provenance. Preserve non-Vietnamese, identifiers,
   URLs, numerals and punctuation, ambiguity and original spelling.
2. Word boundaries distinct from syllable boundaries; stable task namespaces
   and masks; gold/predicted/synthetic annotations cannot be mixed silently.
3. Restoration pairs from clean signed text: noaccent -> original CQN ->
   versioned CVNSS4.0 representation, with sidecar for collisions. Natural
   noisy queries, unambiguous and ambiguous test examples reviewed by humans.
4. QA: question CQN, noaccent/CVNSS views, answer alternatives, evidence
   with source and date, answerability, task classification (extractive,
   factual, arithmetic, MCQ), editor/review status; separate train/eval.
5. Build knowledge retrieval and refusal first. Tiny LLS should route intents,
   restore accents and rank candidate evidence rather than memorize a million
   sentences. Compare small syllable/word/subword baselines on equivalent splits.

## 4. Reproducible build towards 1M

Lock files: registry/task-vcorplus-lock.json, registry/seed-lock.json.
At least 16,466 further true source sentences needed even before deduplication
if all 980,211 VCorplus and 3,323 UD sentences are imported; actual shortfall
will be determined after deduplication. Additional source should be independently
licensed and checked for overlap. QA pairs, augmented spellings, and
synthetic sentences are **not** counted as corpus source sentences. A source
manifest must carry approval, scope, license and attribution.

```bash
python tools/build_million.py --db data-private/tasks-v2.sqlite \
  --converter /path/to/pinned-converter.js \
  --vcorplus-root /path/to/Vcorplus/data/v1 \
  --ud-dir /path/to/ud-vtb \
  --extra-input /path/to/reviewed-sentences.jsonl \
  --extra-source /path/to/reviewed-source.json \
  --extra-sha256 REVIEWED_SHA256 \
  --report reports/million-audit.json --require-million
```

This builder is committed but the full 81-shard import has NOT been executed.
It verifies compressed and decompressed SHA-256 + counts before importing and
resumes by source/file hash. It exits nonzero below 1M usable unique sentences
or with failed structural audit. A 1M count alone is not model acceptance.

```bash
python -m vcornlp.task_cli --help
python -m vcornlp.task_cli train-restorer --help
```

### Proposed model acceptance (targets, not measured)
- 1M unique source sentences passed structurally and rights reviewed.
- 100% QA evidence traceable; 0 invalid gold answer spans; no train/eval leaks.
- Restoration: score against KIFA/Underthesea on natural + synthetic test;
  target >=95% units and >=70% exact sentences on fixed in-domain natural test.
- QA: exact match, token F1, evidence retrieval Recall@k, abstention precision,
  answer accuracy on human-reviewed Vietnamese questions. Report answers
  without evidence separately. Do not tune against XQuAD test.
- Runtime: evaluate small 0.5M, 1M and 3M parameter sizes, actual model size,
  peak RAM and p50/p95 latency on CPU/ESP32-S3 as separate acceptance gates.

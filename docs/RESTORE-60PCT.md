# VCorNLP v0.3 — corpus expansion and honest >90% restoration gate

## Final verified corpus result

81/81 VCorplus shards and all UD-VTB splits imported. 983,534 raw source
occurrences; 975,073 normalized unique; 974,890 eligible after cross-split
filtering (97.489% of 1M). 933,789 train / 20,739 dev / 20,362 test.
600k target PASS; 1M target FAIL (25,110 short). SQLite integrity OK, no
foreign key violations; exact leakage filtering excludes 183 hash groups
per view. Near-duplicate detection is outstanding.
Full audit: [taskbank-v0.3-final.json](../reports/taskbank-v0.3-final.json).

## Source acquisition

Locked upstream VCorplus revision 2ef9143d638cfe37521e3984d356a1a8cf7b27d9:
81 compressed shards comprising 980,211 upstream segmented sentences;
all acquired and verified against their compressed SHA-256.
Breakdown as directly counted from source records:
* Vietnamese Wikipedia (uvw): 909,225 sentences, CC BY-SA 4.0
* vie1934: 36,431, upstream says Public Domain (jurisdiction and rights review applies)
* Tatoeba: 32,505, CC BY 2.0 FR (preserve individual attribution)
* Kubernetes Vietnamese docs: 2,050, CC BY 4.0

These are raw occurrences, not unique eligible sentences. The 600k gate requires
actual deduplication and cross-split filtering, SQLite integrity, and no foreign
key violations. Do not count QA or stripped/CVNSS variants as new source sentences.
Upstream text may be reconstructed from its segmentation with explicit provenance.
All VCorplus records are local research approval, not public redistribution.

## Source review and model alternatives

* https://github.com/undertheseanlp/underthesea — word segmentation, POS, NER,
  diacritic restoration; separate code/data/model terms.
* https://github.com/xulytiengviet/kifa — contextual n-gram decoder; compare on same split.
* https://github.com/dmoreq/vndiacritics — MIT code bigram Viterbi, upstream training
  corpus lacks license; do not ingest its corpus. Published self-reported
  accuracy not directly comparable to VCorNLP test.
* https://github.com/Hypernating/vn-diacritics-restore — constrained candidate
  decoding, trigram and neural alternative; review data/model rights before reuse.
* https://github.com/nrl-ai/nom-vn — domain benchmarks / pretrained alternatives;
  keep independent public evaluation sets separate from training.
* https://github.com/grawwww-studio/canine-vi-diacritics — neural restoration
  comparison, code and corpus rights independent; not a tiny runtime.
* https://github.com/kietnv/VietnameseDatasets — QA data agreements required.
* https://github.com/google-deepmind/xquad — held out 1,190 QA; no training.
* https://github.com/UniversalDependencies/UD_Vietnamese-VTB — keep original gold
  split; separate linguistic annotations from predicted tags.
* https://github.com/undertheseanlp/NLP-Vietnamese-progress — source discovery.
* VLSP, VNESE, VNTQ, NewsCategory, unlicensed news/instruction collections:
  acquisition is gated on individual dataset rights, attribution and provenance.
  Withdrawn sources excluded. No claim to exhaustive review of all GitHub.

## Metric integrity

A deterministic, context-free unigram mapping cannot disambiguate the same
accent-stripped surface in distinct contexts. The original 792 held-out
sentences have 11,973 lexical spans. An optimistic gold-frequency oracle on
this evaluation only reaches 9,399 correct / 11,973 = 78.5016% (435 ambiguous
surface types). This gold-derived diagnostic is NOT a trained model and NEVER
feeds into training. Thus the strict unigram >90% gate is impossible on this
fixed test for context-free mapping.

V0.3 adds contextual left/right conditional terms and observed plain-context
trigram emissions to bigram Viterbi. Candidate keys preserve the same
accent-stripped skeleton, original punctuation, existing accents, numbers/URLs.
Only train sentences are used for statistics. Hyperparameters are selected on
a deterministic dev sample before test scoring. Report pure unigram,
baseline bigram and contextual Viterbi separately. Report exact-sentence
accuracy and original held-out intersection, including any removed conflicts.
A >90% candidate must actually exceed the threshold on the fixed common
protocol, not change the denominator or use test labels.

## Actual held-out restoration results

| Method | Original 792 (same 11,973 units) | Expanded 20,313 (535,930 units) |
|---|---:|---:|
| Unigram | 65.3470% | 73.5432% |
| Bigram Viterbi | 85.5759% | 93.6160% |
| Context Viterbi | 86.2524% | 94.1065% |
| Unigram oracle ceiling | 78.5016% | 76.8085% |

Context exact sentence: 21.9697% original and 48.0677% expanded.
220 expanded test sentences have unit alignment mismatches; counted
conservatively as errors, not dropped. 4,711 unknown units; no test
labels used for training, parameters chosen on 1,000 dev sentences.
Unigram decreases on original test compared to v0.2 because larger
training corpus has Wikipedia domain imbalance. More data does not
remove contextual ambiguity. The original benchmark remains below 90%.
Expanded Viterbi gate PASS; both methods >90% gate FAIL.
[Verified report](../reports/restorer-v0.3-verified.json).
The model is an actual compressed statistical checkpoint, not a neural LLS.

## General QA: no human-review queue

By explicit project-user instruction, the 26 authored general QA fixtures
may be exported to the LOCAL experimental train/FAQ index without waiting
for manual review. qa_release stores policy user-waived-human-review and
preserves original unverified origin/review. They are not gold facts and are
excluded from public exports. No benchmark inflation: exact stored QA
retrieval is not a free-form or independent QA benchmark.

## Reproduce

```bash
cp data-private/tasks-v2.sqlite data-private/tasks-v3.sqlite
python tools/build_available.py --db data-private/tasks-v3.sqlite \
  --root /path/to/Vcorplus/data/v1 --converter /path/to/pinned.js \
  --report reports/taskbank-v0.3.json --min-unique 600000
python tools/finalize_checkpoint.py --db data-private/tasks-v3.sqlite \
  --report reports/taskbank-v0.3-final.json
python tools/train_context.py --db data-private/tasks-v3.sqlite \
  --seed-db data-private/tasks-v2.sqlite --seed-model data-private/restorer-v2.json \
  --model data-private/context-v3.json.gz --report reports/restorer-v0.3.json
```

Source code and report only in GitHub. Model/data remain private pending
rights verification. See DATA-RIGHTS.md.

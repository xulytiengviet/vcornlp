# Seed data — origin, rights and changes
The database is a transformed collection. The UD-VTB input files are the official
released train/dev/test only, not not-to-release. Original corpus attribution:
UD Vietnamese-VTB project, Nguyễn Thị Lương; Hà Mỹ Linh; Lê Hồng Phương;
Nguyễn Thị Minh Huyền. Building a Large Syntactically-Annotated Corpus of Vietnamese,
Nguyen et al., 2009: https://aclanthology.org/W09-3035/.
Commit https://github.com/UniversalDependencies/UD_Vietnamese-VTB/tree/fa7130860b65db9db342542c51dc57badd30fa9e
Original data license: https://creativecommons.org/licenses/by-sa/4.0/.
Changes: parsed CoNLL-U to SQLite, added CVNSS forms and candidate metadata,
derived whitespace units, retained POS/XPOS/DEPREL and source partition.
No Chunk/NER gold labels have been inferred.

Vcorplus-20M, Dai-Long Ngo-Hoàng (Long Ngo); Wikipedia Vietnamese contributors and
Underthesea NLP; source URLs/attribution are retained per sentence metadata.
https://github.com/xulytiengviet/Vcorplus/tree/2ef9143d638cfe37521e3984d356a1a8cf7b27d9
https://github.com/xulytiengviet/Vcorplus/blob/main/corpus20/DATASET.md.
The sampled validation shard records are CC BY-SA 4.0, transformed from VnCoreNLP
segmented strings into word/unit rows and CVNSS forms. Original paragraph provenance
is retained; sentence text is reconstructed and flagged. Not an independent NLP gold corpus.

The derived seed data in the archive is released subject to CC BY-SA 4.0 terms for
the relevant data, with original attribution and source links; other future inputs
retain their own license and restrictions. This does not license the converter or
grant rights over unrelated data. No claim of ownership over source corpora.
Do not redistribute pseudo labels created by a teacher unless model/output rights are
verified. The default public export filters approved-local sources and pseudo labels.
Rights approval is an operator declaration, not automated legal certification.

## v0.4
MIT copyright 2026 Long Ngo applies to original SDK code only, not datasets,
third-party converter, model weights, or labels belonging to earlier authors.
PAP_NER: Dinh-Dien La, Tien-Bang Tran, Ngoc-Huy Du, Ngoc-Hung Dang,
Trung-Nghia Phung, Van-Khanh Tran. 2026. DOI 10.1371/journal.pone.0353166.
Dataset DOI 10.5281/zenodo.18044019, CC BY 4.0; 3 exact Git blobs in
registry/task-pap-ner-lock.json. Source rows retained; CQN is reconstructed
from serialized word boundaries; CVNSS/plain are derived. No inferred gold
POS/Chunk labels beyond the supplied annotations; raw fifth column retained.
Original source splits retained. Document IDs unknown; per-sentence and
input hash cross-split exclusion is not a guarantee of document-level independence.
Public corpus ZIP contains only PAP_NER and UD-VTB, each retaining its own license.
Authored FAQ100 is local operational data, user waived review; not gold or
public dataset. XQuAD evaluation only. VCorplus local-only as originally admitted.

import os
import tempfile
from pathlib import Path
import unittest
from vcornlp.taskbank import TaskBank, TextConverter, strip_vietnamese

SOURCE={"id":"test@1","revision":"1","url":"https://example.org","license":"CC0-1.0","attribution":"fixtures","evidence":"authored","approval":"local","scope":"train-eval"}
def corpus(i, text, split="train"):
    return {"id":i,"doc_id":i,"text":text,"split":split}
def qa(i,question="Tám cộng bốn?",answer="12",review="algorithm-verified",split="train"):
    return {"id":i,"doc_id":i,"question":question,"split":split,"task":"math","answerable":True,"answers":[{"text":answer}],"origin":"fixture","review":review,"evidence":[{"operator":"add","operands":[8,4],"result":12}]}

class TaskBankTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.b=TaskBank(Path(self.tmp.name)/"v2.sqlite",create=True)
        self.c=TextConverter(os.environ["CVNSS_CONVERTER"])
    def tearDown(self):
        self.c.close(); self.b.db.close(); self.tmp.cleanup()
    def test_strip(self):
        self.assertEqual(strip_vietnamese("Đặng yêu Việt Nam! A1 https://example.org/đề"),"Dang yeu Viet Nam! A1 https://example.org/đề")
    def test_count_and_replay(self):
        rows=[corpus("a","Tôi yêu tiếng Việt."),corpus("b","Tôi yêu tiếng Việt.")]
        self.b.import_corpus(SOURCE,rows,self.c,"hash1")
        self.assertTrue(self.b.import_corpus(SOURCE,rows,self.c,"hash1")["replayed"])
        a=self.b.audit()
        self.assertEqual(a["raw_occurrences"],2)
        self.assertEqual(a["usable_unique_corpus_sentences"],1)
        self.assertFalse(a["million_target_pass"])
        self.assertEqual(next(self.b.restoration("train"))["input"],"Toi yeu tieng Viet.")
        self.assertEqual(list(self.b.restoration("train",public=True)),[])
    def test_plain_split_conflict(self):
        self.b.import_corpus(SOURCE,[corpus("a","Tôi yêu."),corpus("b","Tôi yếu.","test")],self.c,"hash2")
        self.assertEqual(self.b.audit()["usable_unique_corpus_sentences"],0)
    def test_eval_only_gate(self):
        with self.assertRaises(ValueError):
            self.b.import_qa({**SOURCE,"scope":"eval-only"},[qa("a")],self.c,"hash3")
    def test_question_grounding(self):
        self.b.import_qa(SOURCE,[qa("a"),qa("b","Sai?",answer="13"),qa("c","Chưa xét?",review="needs-human-review")],self.c,"hash4")
        self.assertEqual(self.b.answer("Tam cong bon?")["answer"],"12")
        self.assertEqual(self.b.answer("Chua xet?")["status"],"abstain")
        a=self.b.audit()
        self.assertEqual(a["qa_invalid"],1)
        self.assertEqual(a["qa_needs_human_review"],1)
        self.assertEqual(a["usable_unique_corpus_sentences"],0)
    def test_extractive_spans_and_eval_duplicates(self):
        src={**SOURCE,"scope":"eval-only"}
        rows=[{"id":i,"doc_id":"d","split":"test","question":"Ai?", "task":"extractive","context":"Tôi là An.","answerable":True,"answers":[{"text":"An","start":k}],"origin":"fixture","review":"dataset"} for i,k in [("a",7),("b",7),("c",1)]]
        self.b.import_qa(src,rows,self.c,"hash5")
        self.assertEqual(len(list(self.b.questions("test"))),2)
        self.assertEqual(self.b.audit()["qa_invalid"],1)

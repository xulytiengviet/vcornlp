import os,tempfile,unittest
from pathlib import Path
from vcornlp.context_restore import ContextRestorer,unigram_oracle_ceiling
from vcornlp.taskbank import TaskBank,TextConverter,strip_vietnamese
from tools.qa_seed import rows
import json

class ContextTests(unittest.TestCase):
    def test_models_and_skeleton(self):
        train=[{"split":"train","cqn":s} for s in ["Tôi yêu tiếng Việt.","Tôi yêu tiếng Việt.","Tôi đi học.","Tôi đi học.","Tôi yếu sức.","Tôi yếu sức."]]
        m=ContextRestorer();self.assertEqual(m.fit(train),6)
        restored,_=m.restore("Toi yeu tieng Viet.")
        self.assertEqual(strip_vietnamese(restored),"Toi yeu tieng Viet.")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"m.gz";m.save(p);loaded=ContextRestorer.load(p)
            self.assertEqual(loaded.restore("Toi yeu tieng Viet."),m.restore("Toi yeu tieng Viet."))
    def test_no_test_training(self):
        with self.assertRaises(ValueError):ContextRestorer().fit([{"split":"test","cqn":"Tôi đi học."}])
    def test_unigram_oracle(self):
        r=[{"input":"ma","target_cqn":"má"},{"input":"ma","target_cqn":"mà"}]
        self.assertEqual(unigram_oracle_ceiling(r)["oracle_accuracy_upper_bound"],.5)
    def test_qa_waiver_local_only(self):
        with tempfile.TemporaryDirectory() as d,TextConverter(os.environ["CVNSS_CONVERTER"]) as c,TaskBank(Path(d)/"test.sqlite",create=True) as b:
            src=json.loads(Path("registry/task-qa-smoke.json").read_text());b.import_qa(src,[r for r in rows() if r["task"]=="general"],c,"test-release")
            self.assertEqual(len(list(b.questions("train"))),0)
            self.assertEqual(b.release_general_fixtures(),26)
            q=list(b.questions("train"));self.assertEqual(len(q),26)
            self.assertTrue(all(r["review"]=="needs-human-review" and r["review_waiver"]=="user-waived-human-review" for r in q))
            self.assertEqual(list(b.questions("train",public=True)),[])
            self.assertEqual(b.answer("Thu do cua Viet Nam la thanh pho nao?")["answer"],"Hà Nội.")
            self.assertEqual(b.audit()["qa_needs_human_review"],0)

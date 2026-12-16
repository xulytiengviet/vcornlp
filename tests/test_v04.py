import json,os,tempfile,unittest
from pathlib import Path
from collections import Counter
from vcornlp.taskbank import TaskBank,TextConverter
from vcornlp.annotation import annotations
from vcornlp.confidence import scored
from vcornlp.context_restore import ContextRestorer
from tools.qa_seed import rows as base
from tools.qa_faq100 import rows as extra
from tools.import_pap import rows as pap_rows,SOURCE

class V04Tests(unittest.TestCase):
    def test_faq100_three_views_and_private(self):
        with tempfile.TemporaryDirectory() as d,TextConverter(os.environ["CVNSS_CONVERTER"]) as c,TaskBank(Path(d)/"task.sqlite",create=True) as b:
            for src,rows in [("task-qa-smoke.json",base()),("task-faq100-extension.json",extra())]:
                b.import_qa(json.loads(Path("registry",src).read_text()),rows,c,src)
            self.assertEqual(b.release_faq100(),100)
            self.assertEqual(len([r for r in b.questions("train") if r["task"]=="general"]),100)
            for r in b.questions("train"):
                if r["task"]!="general":continue
                for k,mode in [("cqn","cqn"),("plain","cqn"),("cvnss","cvnss")]:
                    self.assertEqual(b.answer(r["question_"+k],mode)["answer"],r["answers"][0]["text"])
            self.assertEqual(list(b.questions("train",public=True)),[])
    def test_pap_columns_and_alignment(self):
        with tempfile.TemporaryDirectory() as d,TextConverter(os.environ["CVNSS_CONVERTER"]) as c,TaskBank(Path(d)/"task.sqlite",create=True) as b:
            p=Path(d)/"pap.txt"
            p.write_text("Đăng_ký N B-NP B-ĐT O\nhồ_sơ N I-NP I-ĐT X\n\n",encoding="utf8")
            ct=Counter();self.assertEqual(b.import_corpus(SOURCE,pap_rows(p,"train",ct),c,"fixture")["rows"],1)
            r=annotations(b,1,c)
            self.assertEqual(r["tokens"][0]["token_cqn"],"Đăng ký")
            self.assertEqual(r["tokens"][1]["ner"],"I-ĐT")
            self.assertEqual(r["tokens"][1]["raw_col5"],"X")
            self.assertEqual(r["tokens"][0]["token_cvnss"],c.texts(["Đăng ký"])[0])
    def test_confidence_no_unknown_accept(self):
        m=ContextRestorer();m.fit([{"split":"train","cqn":x} for x in ["Tôi yêu tiếng Việt","Tôi yêu tiếng Việt","Tôi yếu sức","Tôi yếu sức"]])
        for mode in ("unigram","viterbi"):
            out=scored(m,"Toi yeu tieng Viet",mode)
            self.assertEqual(len(out),4)
            self.assertTrue(all(margin>=0 for _,margin in out))
            self.assertEqual(scored(m,"xyz",mode)[0][1],-float("inf"))

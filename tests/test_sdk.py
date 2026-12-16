import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from vcornlp import Database,Converter
from vcornlp.adapters import conllu,tagged,vcorplus
from vcornlp.lls import project,ngrams

S={"id":"demo@1","version":"1","url":"https://example.org/demo","attribution":"synthetic fixtures",
   "license":"CC0-1.0","rights_evidence":"Authored fixtures","approval":"approved-redistribution"}
RUN={"kind":"synthetic","producer":"fixture","version":"1","description":"test only"}
def row(i="one",split="train",words=None):
    words=words or ["Hà Nội","đẹp","."]
    return {"id":i,"doc_id":i,"split":split,"text":" ".join(words),"tokens":[
        {"form":w,"labels":[{"task":"POS","scheme":"demo-pos","value":"N"},{"task":"NER","scheme":"demo-ner","value":"O"}]}
        for w in words]}

class SDKTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Database(Path(self.tmp.name)/"test.sqlite",create=True)
        self.c=Converter(os.environ["CVNSS_CONVERTER"])
    def tearDown(self):
        self.c.close();self.db.close();self.tmp.cleanup()
    def add(self,rows,source=None,run=None):
        return self.db.ingest(source or S,rows,self.c,run or RUN)
    def test_idempotence_and_integrity(self):
        self.assertEqual(self.add([row()])["inserted"],1)
        self.assertEqual(self.add([row()])["unchanged"],1)
        self.assertTrue(self.db.audit()["structural_pass"])
    def test_source_approval_gate(self):
        s={**S,"approval":"pending"}
        with self.assertRaises(ValueError): self.add([row()],s)
        self.assertEqual(self.db.audit()["counts"]["sentence"],0)
    def test_immutable_payload_rollback(self):
        self.add([row()])
        with self.assertRaises(ValueError): self.add([row("new"),row(words=["khác"])])
        self.assertEqual(self.db.audit()["counts"]["sentence"],1)
    def test_doc_split(self):
        a=row("a");b={**row("b","test"),"doc_id":"a"}
        with self.assertRaises(ValueError):self.add([a,b])
    def test_collision_preserved(self):
        self.add([row("a",words=["foo"]),row("b",words=["phơ"])])
        matches=self.db.lookup("foo")
        self.assertEqual({r["cqn"] for r in matches},{"foo","phơ"})
        self.assertEqual(self.db.audit()["collision_codes"],1)
    def test_cross_split_protection(self):
        self.add([row("a","train",["foo"]),row("b","test",["phơ"])])
        self.assertEqual(list(self.db.iter_lls("train")),[])
        self.assertEqual(list(self.db.iter_lls("test")),[])
    def test_labels_masks_and_units(self):
        self.add([row()])
        r=next(self.db.iter_lls("train"))
        self.assertEqual(r["tokens"][0]["units"][1]["ws"],"I-W")
        self.assertEqual(r["tokens"][0]["label_masks"]["CHUNK"],0)
        self.assertEqual(r["tokens"][0]["label_masks"]["NER"],1)
        p=project(r,{"POS":{"scheme":"demo-pos","kinds":["synthetic"]},"NER":{"scheme":"other","kinds":["synthetic"]}})
        self.assertEqual(p["tokens"][0]["labels"]["POS"]["value"],"N")
        self.assertEqual(p["tokens"][0]["masks"]["NER"],0)
        self.assertEqual(p["units"][0]["parent_token_id"],p["tokens"][0]["id"])
        self.assertEqual(len(list(ngrams([r]))),3)
    def test_public_filter(self):
        self.add([row()],{**S,"approval":"approved-local"})
        self.assertEqual(len(list(self.db.iter_lls("train"))),1)
        self.assertEqual(len(list(self.db.iter_lls("train",public=True))),0)
    def test_conllu_reader(self):
        p=Path(self.tmp.name)/"x.conllu"
        p.write_text("# sent_id = s\n# text = Hà Nội\n1\tHà Nội\tHà Nội\tPROPN\tNp\t_\t0\troot\t_\t_\n",encoding="utf-8")
        r=list(conllu(p,"train"))[0]
        self.assertEqual(r["tokens"][0]["form"],"Hà Nội")
        self.assertEqual(r["tokens"][0]["labels"][0]["value"],"PROPN")
    def test_tagged_bio_issues(self):
        p=Path(self.tmp.name)/"x.tsv"
        p.write_text("Hà Nội\tNp\tB-NP\tI-LOC\n",encoding="utf-8")
        r=list(tagged(p,"test"))[0]
        self.assertEqual(len(r["metadata"]["bio_issues"]),1)
        self.add([r])
        self.assertEqual(list(self.db.iter_lls("test")),[])
    def test_missing_span(self):
        self.add([{**row(),"text":"HÀ NỘI? đẹp."}])
        self.assertEqual(self.db.audit()["offsets_missing"],3)
    def test_vcorplus_adapter(self):
        import hashlib
        p=Path(self.tmp.name)/"x.jsonl"
        text="Hà Nội đẹp."
        data={"id":hashlib.sha256(text.encode()).hexdigest(),"text":text,"source":"uvw","doc_id":"uvw:1",
              "part":0,"segmented":"Hà_Nội đẹp .","split":"validation","license":"CC-BY-SA-4.0","url":"https://example.org/1","attribution":"test"}
        p.write_text(json.dumps(data,ensure_ascii=False)+"\n",encoding="utf-8")
        r=next(vcorplus(p,"validation"))
        self.assertEqual(r["tokens"][0]["form"],"Hà Nội")
        self.assertEqual(r["tokens"][0]["labels"],[])
        self.assertEqual(r["metadata"]["upstream_text"],text)

if __name__=="__main__": unittest.main()

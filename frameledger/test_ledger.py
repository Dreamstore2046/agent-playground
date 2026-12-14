from pathlib import Path
import tempfile
import json
import unittest
import cv2
import numpy as np
from ledger import Ledger,digest


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.l = Ledger(self.p/"store")
        self.addCleanup(self.l.db.close)
        self.src = self.p/"a.mp4"
        w = cv2.VideoWriter(str(self.src),cv2.VideoWriter_fourcc(*"mp4v"),24,(160,90))
        for i in range(72):
            w.write(np.full((90,160,3),0 if i<12 else 128,np.uint8))
        w.release()
        self.doc = dict(schema="fl/1",shot="A",media="a.mp4",events=[dict(start=12,end=72,text="回头")])
        self.f = self.p/"a.json"

    def add(self,parent=None):
        self.f.write_text(json.dumps(self.doc),"utf8")
        return self.l.add(self.f,parent)

class TestLedger(Fixture):
    def test_branch_restore(self):
        a = self.add()
        self.l.decide(a,"approved")
        self.add(a)
        self.add(a)
        self.assertEqual(["approved","pending","pending"],[r["status"] for r in self.l.history()])
        self.assertEqual(len(list(self.l.objects.iterdir())),1)
        self.src.unlink()
        self.l.restore(a,self.p/"back")
        self.assertEqual(digest(self.p/"back/source.mp4"),self.l.get(a)["hash"])
        self.assertRaises(FileExistsError,self.l.restore,a,self.p/"back")

    def test_invalid(self):
        a = self.add()
        self.doc["shot"]="B"
        self.assertRaises(ValueError,self.add,a)
        self.doc["events"][0]["end"]=73
        self.assertRaises(ValueError,self.add)
        self.assertEqual(len(self.l.history()),1)

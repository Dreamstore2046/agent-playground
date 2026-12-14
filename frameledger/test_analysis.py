import os
from unittest.mock import patch
import json
import test_ledger
from ledger import probe
import analysis as a


class TestAnalysis(test_ledger.Fixture):
    def test_media(self):
        rev=self.add()
        r=a.inspect_video(self.l,rev)
        self.assertEqual(["black","freeze"],[x["kind"] for x in r["issues"]])
        self.assertEqual(12,r["issues"][0]["end"])
        self.assertEqual([],a.search(self.l,"再见"))
        hit=a.search(self.l,"转头")[0]
        self.assertEqual(12,hit["start"])
        a.cut(self.l,rev,12,36,self.p/"cut.mp4")
        self.assertEqual(24,probe(self.p/"cut.mp4")["frames"])
        self.assertAlmostEqual(24,probe(self.p/"cut.mp4")["fps"],places=3)

    @patch.dict(os.environ,FL_VISION="mock",FL_EMBED="mock")
    @patch("analysis.request_model")
    def test_model_contract(self,request):
        self.doc["expect"]={"checks":["衣服是否一致"]}
        rev=self.add()
        def answer(i):
            body=dict(events=[dict(frame=i,text="回望")],results=[dict(index=0,frame=i,verdict="unknown",reason="遮挡")])
            return dict(choices=[dict(message=dict(content=json.dumps(body)))])
        request.return_value=answer(1000)
        self.assertRaises(a.jsonschema.ValidationError,a.vision,self.l,rev)
        request.return_value=answer(0)
        a.vision(self.l,rev)
        request.return_value=dict(data=[dict(index=i,embedding=v) for i,v in enumerate([[1,0],[0,1],[1,0]])])
        self.assertEqual("回望",a.search(self.l,"向后看",embed=True)[0]["text"])
        calls=request.call_count
        self.assertEqual("回望",a.search(self.l,"向后看",embed=True)[0]["text"])
        self.assertEqual(calls,request.call_count)

    def test_packet_binding(self):
        rev=self.add()
        p=a.packet(self.l,rev,str(self.p/"sheet.jpg"))
        path=self.p/"result.json"
        result=dict(rev=rev,sha="wrong",model="test",events=[],results=[])
        path.write_text(json.dumps(result))
        self.assertRaises(ValueError,a.ingest,self.l,rev,path)
        result["sha"]=p["sha"]
        path.write_text(json.dumps(result))
        a.ingest(self.l,rev,path)
        self.assertEqual("test",a.cached(self.l,rev)["model"])

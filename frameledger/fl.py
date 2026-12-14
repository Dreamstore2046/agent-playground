import argparse
import json
import sys
import jsonschema
from ledger import Ledger
from analysis import inspect_video, search, vision, cut, cached, packet, ingest


def main():
    parser = argparse.ArgumentParser(description="FrameLedger • shot operations")
    parser.add_argument("--db",default="work")
    sub = parser.add_subparsers(dest="cmd",required=True)
    for name,args in dict(add="manifest",history="",get="rev",restore="rev folder",
                          decide="rev status",qc="rev",vision="rev",find="query",
                          packet="rev output",ingest="rev report",
                          cut="rev start end output",preview="output",demo="").items():
        p = sub.add_parser(name)
        for arg in args.split():
            p.add_argument(arg,type=int if arg in ("rev","start","end") else str)
        if name in ("add","decide"):
            p.add_argument("--note",default="")
        if name == "add":
            p.add_argument("--parent",type=int)
        if name in ("history","find","preview"):
            p.add_argument("--shot")
        if name == "find":
            p.add_argument("--embed",action="store_true")
    a = parser.parse_args()
    b = Ledger(a.db)
    try:
        match a.cmd:
            case "add": return dict(rev=b.add(a.manifest,a.parent,a.note))
            case "history": return b.history(a.shot)
            case "get":
                return b.get(a.rev) | dict(decisions=[dict(r) for r in b.db.execute(
                    "SELECT * FROM decision WHERE rev=? ORDER BY id",(a.rev,))],vision=cached(b,a.rev))
            case "restore": b.restore(a.rev,a.folder)
            case "decide": b.decide(a.rev,a.status,a.note)
            case "qc":
                result = inspect_video(b,a.rev)
                report = cached(b,a.rev)
                if report:
                    result["vision"]=report
                    result["unchecked"]=[report["checks"][x["index"]] for x in report["results"] if x["verdict"]=="unknown"]
                return result
            case "vision": return vision(b,a.rev)
            case "packet": return packet(b,a.rev,a.output)
            case "ingest": return ingest(b,a.rev,a.report)
            case "find": return search(b,a.query,a.shot,a.embed)
            case "cut": return cut(b,a.rev,a.start,a.end,a.output)
            case "preview":
                from showcase import preview
                return preview(b,a.output,a.shot)
            case "demo":
                from showcase import demo
                return demo(b)
        return {"ok":True}
    finally:
        b.db.close()


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(main(),ensure_ascii=False,separators=(",",":"),allow_nan=False))
    except Exception as exc:
        msg = exc.message if isinstance(exc,jsonschema.ValidationError) else str(exc)
        print(json.dumps({"error":type(exc).__name__,"detail":msg[:250]},ensure_ascii=False))
        sys.exit(1)

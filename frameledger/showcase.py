"""Generate a small original motion-graphics fixture and offline review page."""
import base64
import json
from pathlib import Path
import tempfile
import subprocess
import cv2
import numpy as np
import imageio_ffmpeg
from analysis import inspect_video, cached


def scene(i):
    y,x = np.ogrid[:360,:640]
    rgb = np.broadcast_to(np.linspace([41,57,109],[253,158,103],360)[:,None,:],(360,640,3)).copy().astype("uint8")
    cv2.circle(rgb,(455,154),65,(255,223,150),-1)
    for k,color in enumerate([(137,95,126),(76,70,111),(35,46,76)]):
        a=np.arange(640)
        h=175+k*34+22*np.sin(a*.019+k*3+i*.008)+9*np.sin(a*.038+i*.012)
        rgb[y>=h.astype(int)[None,:]]=color
    rgb[266:]=(17,29,51)
    for j in range(10):
        cv2.line(rgb,(j*75,270),(j*75,360),(52,68,85),4)
    for j in range(5):
        cx=round(i*6.4)-j*166
        cv2.rectangle(rgb,(cx-159,214),(cx,259),(242,111,62),-1)
        cv2.rectangle(rgb,(cx-156,210),(cx-5,215),(255,191,106),-1)
        for k in range(7):
            xx=cx-150+21*k
            cv2.rectangle(rgb,(xx,221),(xx+14,237),(255,229,160),-1)
        for xx in (cx-136,cx-22):
            cv2.circle(rgb,(xx,261),6,(8,20,36),-1)
    rgb[267:271]=(226,143,80)
    for j in range(4):
        xx=round((j*215-i*2.7)%860)-90
        cv2.line(rgb,(xx,180),(xx,275),(19,29,49),3)
        cv2.line(rgb,(xx,180),(xx+25,180),(19,29,49),3)
    return rgb[:,:,::-1].copy()


def demo(book):
    if book.history("DUSK_012"):
        raise ValueError("demo exists; use another --db directory")
    folder=book.root/"demo"
    folder.mkdir(exist_ok=True)
    parent=None
    for v in (1,2):
        path=folder/f"v{v}.mp4"
        writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"mp4v"),24,(640,360))
        for i in range(120):
            frame=scene(55 if v==1 and 55<=i<76 else i)
            if v==1 and 20<=i<28:
                frame[:]=0
            writer.write(frame)
        writer.release()
        doc=dict(schema="fl/1",shot="DUSK_012",media=path.name,
                 expect=dict(width=640,height=360,fps=24,checks=["列车是否保持橙色"]),
                 events=[dict(start=0,end=48,text="列车从画面左侧驶入",source="human"),
                         dict(start=48,end=88,text="列车经过落日下方",source="human"),
                         dict(start=88,end=120,text="车头驶出右侧画框",source="human")])
        manifest=path.with_suffix(".json")
        manifest.write_text(json.dumps(doc,ensure_ascii=False,indent=2),"utf8")
        parent=book.add(manifest,parent,"初版 · 人工注入黑场和冻结" if v==1 else "修订 · 恢复连续运动")
        book.decide(parent,"rework" if v==1 else "approved","演示审核")
    return book.history("DUSK_012")


def preview(book, output, shot=None):
    rows=book.history(shot)
    if not rows or len(rows)>12:
        raise ValueError("select 1–12 revisions with --shot")
    for r in rows:
        rev=r["id"]
        row=book.get(rev)
        info=row["info"]
        if info["frames"]/info["fps"]>120:
            raise ValueError("offline preview limited to 120 seconds per revision")
        with tempfile.TemporaryDirectory() as tmp:
            proxy=Path(tmp)/"proxy.mp4"
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-nostdin","-i",str(book.path(rev)),
                "-an","-vf","scale=800:450:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-c:v","libx264","-pix_fmt","yuv420p","-crf","23",str(proxy)],check=True)
            r.update(info=info,events=row["doc"]["events"],qc=inspect_video(book,rev),vision=cached(book,rev),
                     url="data:video/mp4;base64,"+base64.b64encode(proxy.read_bytes()).decode())
    template=Path(__file__).with_name("review.html").read_text("utf8")
    html=template.replace("__ROWS__",json.dumps(rows,ensure_ascii=False).replace("<",r"\u003c"))
    with Path(output).open("x",encoding="utf8") as f:
        f.write(html)
    return dict(output=output,revisions=len(rows))

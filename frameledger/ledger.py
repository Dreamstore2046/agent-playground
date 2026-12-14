"""Local, append-only shot catalogue. Frames are zero-based, end exclusive."""
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile

import cv2
import jsonschema

SCHEMA = json.loads(Path(__file__).with_name("shot.schema.json").read_text("utf8"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def probe(path):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.read()[0]:
            raise ValueError("unreadable video")
        info = {k: cap.get(p) for k, p in zip(("width","height","fps","frames"), (3,4,5,7))}
        if min(info.values()) <= 0:
            raise ValueError("missing video metadata")
        return {k: round(v, 6) if k == "fps" else int(v) for k,v in info.items()}
    finally:
        cap.release()


class Ledger:
    def __init__(self, root):
        self.root = Path(root)
        self.objects = self.root / "objects"
        self.objects.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root / "ledger.db")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS rev(
          id INTEGER PRIMARY KEY, shot TEXT, parent INTEGER, hash TEXT,
          doc TEXT, info TEXT, note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS decision(
          id INTEGER PRIMARY KEY, rev INTEGER, status TEXT, note TEXT,
          created TEXT DEFAULT CURRENT_TIMESTAMP);
        """)

    def get(self, rev):
        row = self.db.execute("SELECT * FROM rev WHERE id=?", (rev,)).fetchone()
        if not row:
            raise ValueError("unknown revision")
        return dict(row) | {k:json.loads(row[k]) for k in ("doc","info")}

    def path(self, rev):
        return self.objects / self.get(rev)["hash"]

    def add(self, manifest, parent=None, note=""):
        file = Path(manifest)
        doc = json.loads(file.read_text("utf-8-sig"))
        jsonschema.validate(doc, SCHEMA)
        if parent is not None and self.get(parent)["shot"] != doc["shot"]:
            raise ValueError("parent belongs to another shot")
        with tempfile.TemporaryDirectory(dir=self.objects) as tmp:
            copy = Path(tmp) / "media"
            shutil.copyfile(file.parent / doc["media"], copy)
            info = probe(copy)
            for e in doc["events"]:
                if not e["start"] < e["end"] <= info["frames"]:
                    raise ValueError("invalid event range")
            sha = digest(copy)
            target = self.objects / sha
            if target.exists():
                if digest(target) != sha:
                    raise ValueError("damaged object")
            else:
                copy.replace(target)
        with self.db:
            return self.db.execute(
                "INSERT INTO rev(shot,parent,hash,doc,info,note) VALUES(?,?,?,?,?,?)",
                (doc["shot"], parent, sha, json.dumps(doc,ensure_ascii=False), json.dumps(info), note)
            ).lastrowid

    def decide(self, rev, status, note=""):
        self.get(rev)
        if status not in ("approved","rework","pending"):
            raise ValueError("invalid decision")
        with self.db:
            self.db.execute("INSERT INTO decision(rev,status,note) VALUES(?,?,?)",(rev,status,note))

    def history(self, shot=None):
        return [dict(r) for r in self.db.execute("""
        SELECT id,shot,parent,note,created,substr(hash,1,12) AS sha,
        coalesce((SELECT status FROM decision WHERE rev=rev.id ORDER BY id DESC LIMIT 1),'pending') AS status
        FROM rev WHERE ? IS NULL OR shot=? ORDER BY id""",(shot,shot))]

    def restore(self, rev, folder):
        row = self.get(rev)
        src = self.path(rev)
        if digest(src) != row["hash"]:
            raise ValueError("damaged object")
        out = Path(folder)
        out.mkdir(parents=True, exist_ok=False)
        name = "source" + Path(row["doc"]["media"]).suffix
        shutil.copyfile(src, out / name)
        (out/"shot.json").write_text(json.dumps(row["doc"] | {"media":name},ensure_ascii=False,indent=2),"utf8")

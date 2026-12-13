import sqlite3
import json
import os
import threading
from pathlib import Path
from datetime import datetime, timezone

class Store:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, body TEXT NOT NULL)")
    def connect(self):
        return sqlite3.connect(self.root/"cineagent.db",timeout=15)
    def get(self,pid):
        with self.lock,self.connect() as db:
            row=db.execute("SELECT body FROM projects WHERE id=?",(pid,)).fetchone()
        return json.loads(row[0]) if row else None
    def put(self,p):
        with self.lock,self.connect() as db:
            db.execute("INSERT INTO projects VALUES(?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body",(p["id"],json.dumps(p,ensure_ascii=False)))
    def list(self):
        with self.lock,self.connect() as db:
            return [json.loads(r[0]) for r in db.execute("SELECT body FROM projects")]
    def event(self,p,kind,detail):
        p["events"].append({"seq":len(p["events"])+1,"type":kind,"detail":detail,"time":datetime.now(timezone.utc).isoformat()})
        self.put(p)

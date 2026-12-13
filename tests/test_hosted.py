from fastapi.testclient import TestClient
from backend.hosted import app,samples,sessions

import unittest
class Hosted(unittest.TestCase):
  def test_private(self):
    with TestClient(app,base_url="https://testserver") as a, TestClient(app,base_url="https://testserver") as b:
        assert "Public test PDFs" in a.get("/app.js").text
        for c in (a,b):
            assert len(c.get("/documents").json()["documents"])==3
        assert a.post("/upload",files={"file":("mine.pdf",next(iter(samples.values()))[0])}).status_code==200
        assert b.get("/pdf/mine.pdf").status_code==404
        assert b.delete("/documents/mine.pdf").status_code==404
        assert a.get("/pdf/mine.pdf").status_code==200
        assert a.post("/index").is_success
        result=a.post("/ask",json=dict(question="annual leave",compare=True,selected=list(samples)[1:])).json()
        assert "15 days" in result["answer"] and "18 days" in result["answer"]
        assert not b.get("/documents").json()["history"]
        assert not a.post("/ask",json={"question":"xyzabc"}).json()["sources"]
        assert a.delete("/documents/mine.pdf").is_success
        assert a.post("/upload",files={"file":("bad.pdf",b"bad")}).status_code==400
        sessions[a.cookies["__Host-veritas"]]["last"]-=901
        assert a.post("/index").status_code==401

if __name__=="__main__":
    Hosted().test_private()
    print("PASS")
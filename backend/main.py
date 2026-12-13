import json
import re
import os
import time
from threading import Lock
from collections import Counter, deque
from pathlib import Path
import pymupdf
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from backend.ingestion.pdf_loader import ROOT, load_pdf
from backend.ingestion.chunker import chunk_pages
from backend.retrieval.hybrid_search import HybridSearch
from backend.retrieval.reranker import Reranker
from backend.verification.guardrails import suspicious
from backend.verification.verifier import EvidenceVerifier
from backend.verification.document_analysis import DocumentAnalyzer
from backend.generation.llm import BedrockLLM

load_dotenv(ROOT/".env")
app=FastAPI(title="Veritas AI")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost","testserver"])
folder=ROOT/"data"
folder.mkdir(exist_ok=True)
lock=Lock()
history=deque(maxlen=100)
engine=ranker=None
cloud=bool(os.getenv("BEDROCK_MODEL_ID") and os.getenv("AWS_REGION"))
stop=set("the and for from what when which who where with into have that this how much many does about compare between each both policy documents are can you explain".split())

def terms(s):
    return set(re.findall(r"\b[a-z0-9]{3,}\b",s.lower()))-stop

def files():
    return sorted(folder.glob("*.pdf"))

@app.get("/health")
def health():
    return {"ai_loaded":engine is not None,"cloud":cloud}

@app.get("/documents")
def documents():
    with lock:
        docs=[]
        for f in files():
            chunks=[c for c in engine.chunks if c["source"]==f.name] if engine else []
            words=Counter(w for c in chunks for w in terms(c["text"]))
            docs.append(dict(name=f.name,size=round(f.stat().st_size/1024,1),
                             chunks=len(chunks),topics=[t for t,_ in words.most_common(6)]))
        report=ROOT/"benchmark.json"
        return dict(documents=docs,history=list(history),**health(),
                    benchmark=json.loads(report.read_text()) if report.exists() else [])

@app.get("/pdf/{name}")
def pdf(name:str):
    if name not in [f.name for f in files()]:
        raise HTTPException(404,"Unknown PDF")
    return FileResponse(folder/name,media_type="application/pdf")

def reset():
    global engine
    if engine:
        engine.client.close()
    engine=None
    history.clear()

@app.post("/upload")
def upload(file:UploadFile):
    name=Path(file.filename or "").name
    if not re.fullmatch(r"[\w][\w .()-]{0,110}\.pdf",name,re.I) or os.path.isreserved(name):
        raise HTTPException(400,"Use a simple PDF filename starting with a letter or number.")
    name=name[:-4]+".pdf"
    content=file.file.read(20971521)
    if len(content)>20971520:
        raise HTTPException(413,"20 MB limit per PDF.")
    try:
        with pymupdf.open(stream=content,filetype="pdf") as doc:
            if not doc.is_pdf or doc.needs_pass or not 1<=len(doc)<=300 or not any(p.get_text().strip() for p in doc):
                raise ValueError()
    except Exception:
        raise HTTPException(400,"Use an unlocked, text-based PDF with up to 300 pages.")
    with lock:
        try:
            with (folder/name).open("xb") as out:
                out.write(content)
        except FileExistsError:
            raise HTTPException(409,"That filename already exists.")
        reset()
    return {"name":name}

@app.delete("/documents/{name}")
def remove(name:str):
    with lock:
        if name not in [f.name for f in files()]:
            raise HTTPException(404,"Unknown PDF")
        (folder/name).unlink()
        reset()
    return {"removed":True}

@app.post("/index")
def index():
    global engine,ranker
    with lock:
        pages=[]
        for f in files():
            pages.extend(load_pdf(f))
        chunks=chunk_pages(pages)
        if not chunks or len(chunks)>3500:
            raise HTTPException(400,"Use 1 to 3,500 readable chunks per workspace.")
        reset()
        ranker=ranker or Reranker()
        engine=HybridSearch(chunks)
        return {"chunks":len(chunks)}

class Query(BaseModel):
    question:str=Field(min_length=1,max_length=2000)
    compare:bool=False
    generate:bool=False
    selected:list[str]=Field(default_factory=list)

@app.post("/ask")
def ask(req:Query):
    q=req.question.strip()
    if not q or suspicious(q):
        raise HTTPException(400,"Enter a document question without instruction overrides.")
    with lock:
        if not engine:
            raise HTTPException(409,"Build the index first.")
        start=time.perf_counter()
        compare=req.compare or q.lower().startswith("compare ")
        candidates=engine.search(q,top_k=20)
        if req.selected:
            candidates=[c for c in candidates if c["source"] in req.selected]
        if compare or req.selected:
            names=req.selected or [f.name for f in files()]
            if compare and len(names)!=2:
                raise HTTPException(400,"Select exactly two documents to compare.")
            # Include candidates from each selected file even on skewed retrieval.
            for name in names:
                if not any(c["source"]==name for c in candidates):
                    rows=[c for c in engine.chunks if c["source"]==name]
                    candidates.extend(sorted(rows,key=lambda c:len(terms(q)&terms(c["text"])),reverse=True)[:8])
        rows=ranker.rerank(q,[c for c in candidates if not suspicious(c["text"])],top_k=40)
        if compare:
            rows=[next((r for r in rows if r["source"]==n),None) for n in names]
            if not all(rows):
                raise HTTPException(400,"Two readable sources required.")
        else:
            rows=rows[:4]
        sources={f"S{i}":r for i,r in enumerate(rows,1)}
        status="Source excerpts"
        score=None
        if not rows or (not req.generate and not any(terms(q)&terms(r["text"]) for r in rows)):
            answer="Insufficient matching evidence. Try a more specific question."
            status="Insufficient evidence"
        elif req.generate:
            if not cloud:
                raise HTTPException(400,"Configure Bedrock first.")
            try:
                llm=BedrockLLM()
                context="\n".join(f"[{k}] {v['source']} page {v['page']}: {v['text']}" for k,v in sources.items())
                answer=DocumentAnalyzer(llm).analyze(q,sources) if compare else llm.generate(q,context)
            except Exception:
                raise HTTPException(502,"Check AWS login, model access and region. Local excerpts are available.")
            check=EvidenceVerifier(engine.model).verify(answer,sources)
            status,score=check["status"],check["score"]
            if score is None:
                answer="Insufficient cited evidence. Review the excerpts below."
        else:
            answer="\n\n".join(f"[{k}] {v['text']}" for k,v in list(sources.items())[:2 if compare else 1])
        duration=round(time.perf_counter()-start,2)
        history.append(dict(seconds=duration,mode="Compare" if compare else "Ask",status=status))
        return dict(answer=answer,sources=sources,status=status,score=score,latency=duration)

app.mount("/",StaticFiles(directory=ROOT/"frontend"/"dist",html=True),name="ui")

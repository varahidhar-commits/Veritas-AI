"""Single-worker, bounded public demo. Never mount the local data directory."""
import asyncio, json, re, secrets, time, tempfile
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path
import pymupdf
from fastapi import FastAPI, Request, HTTPException, UploadFile
from fastapi.responses import Response, JSONResponse
from pydantic import BaseModel, Field
from backend.demo import create
from backend.ingestion.chunker import chunk_pages

root=Path(__file__).resolve().parents[1]
ui=root/"frontend"/"dist"
sessions={}
import os
from backend.verification.guardrails import suspicious
try:
    from backend import cloud_search as ml
except ImportError as exc:
    import logging
    logging.getLogger("uvicorn.error").warning("Missing inference package %s",exc.name)
    ml=None
compute=asyncio.Lock()
last_request=0
def mode():
    return "Hybrid + rerank" if ml and ml.models else ("BM25" if ml else "Keyword")
limit=3*1024*1024

def tokens(text):
    return set(re.findall(r"\w{3,}",text.lower()))-set(
        "the for are who when which compare what how many from with and does this policy".split())

def parse(name,raw):
    try:
        with pymupdf.open(stream=raw,filetype="pdf") as pdf:
            if not pdf.is_pdf or pdf.needs_pass or len(pdf)>60:
                raise ValueError
            pages=[]
            size=0
            for i,page in enumerate(pdf,1):
                text=page.get_text().strip()
                size+=len(text)
                if size>120000:
                    raise ValueError
                pages.append(dict(text=text,page=i,source=name))
            chunks=chunk_pages(pages)
            if not chunks:
                raise ValueError
            return raw,chunks
    except Exception:
        raise HTTPException(400,"Choose an unlocked text PDF up to 60 pages and 120,000 characters.")

with tempfile.TemporaryDirectory() as d:
    create(Path(d))
    samples={p.name:parse(p.name,p.read_bytes()) for p in sorted(Path(d).glob("*.pdf"))}

def prune():
    for key,s in list(sessions.items()):
        if time.monotonic()-s["last"]>900:
            del sessions[key]

async def clean():
    while True:
        await asyncio.sleep(30)
        prune()

def warm_and_verify():
    import logging
    log=logging.getLogger("uvicorn.error")
    ml.warm()
    if time.time()>1797184193 or not ml.enabled():
        return
    try:
        question="How many days of annual leave does the 2026 handbook give full-time employees?"
        evidence={"S1":{"text":"Effective January 2026. Full-time employees receive 18 days of annual leave."}}
        answer,status,score=ml.generate(question,evidence)
        grounded=score is not None and "18 days" in answer and "[S1]" in answer
        log.info("Veritas Bedrock live test: response received, grounded=%s, status=%s",grounded,status)
    except Exception as exc:
        code=getattr(exc,"response",{}).get("Error",{}).get("Code",type(exc).__name__)
        error=getattr(exc,"response",{}).get("Error",{}).get("Message","").lower()
        phrases=("free tier","free plan","paid plan","upgrade","inference profile","marketplace","invoke","not authorized","model access","token","expired","invalid","service control policy","subscription","account","permission","unsupported")
        hints=[phrase for phrase in phrases if phrase in error]
        log.warning("Veritas Bedrock diagnostics: %s %s",code,", ".join(hints))

@asynccontextmanager
async def lifespan(app):
    if ml and os.getenv("RENDER")=="true":
        import threading
        threading.Thread(target=warm_and_verify,daemon=True).start()
    task=asyncio.create_task(clean())
    try:
        yield
    finally:
        task.cancel()

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware("http")
async def isolate(r:Request,call_next):
    path=r.url.path
    if path in ("/","/app.js","/app.css","/health","/favicon.ico"):
        return await call_next(r)
    if r.method!="GET":
        if r.headers.get("sec-fetch-site","same-origin")!="same-origin":
            return Response(status_code=403)
        length=r.headers.get("content-length","" if path in ("/upload","/ask") else "0")
        if not length.isdecimal() or len(length)>8 or int(length)>(limit+8192 if path=="/upload" else 16384):
            return Response(status_code=413)
    prune()
    key=r.cookies.get("__Host-veritas")
    fresh=key not in sessions
    if fresh:
        if path!="/documents" or r.method!="GET":
            return JSONResponse({"detail":"Session expired. Refresh the page."},401)
        if len(sessions)>=64:
            return JSONResponse({"detail":"Demo busy. Try again later."},503)
        key=secrets.token_urlsafe(32)
        sessions[key]=dict(files=samples.copy(),history=[],ready=False)
    r.state.s=sessions[key]
    r.state.s["last"]=time.monotonic()
    res=await call_next(r)
    if fresh:
        res.set_cookie("__Host-veritas",key,secure=True,httponly=True,samesite="strict",path="/")
    res.headers["Cache-Control"]="private, no-store"
    res.headers["X-Content-Type-Options"]="nosniff"
    return res

@app.get("/health")
async def health():
    return {"mode":mode(),"cloud":bool(ml and ml.enabled())}

@app.get("/documents")
async def documents(r:Request):
    s=r.state.s
    docs=[]
    for name,(raw,rows) in s["files"].items():
        counts=Counter(t for row in rows for t in tokens(row["text"]))
        docs.append(dict(name=name,size=round(len(raw)/1024,1),chunks=len(rows) if s["ready"] else 0,
                         topics=[t for t,_ in counts.most_common(6)] if s["ready"] else []))
    return dict(documents=docs,history=s["history"],ai_loaded=s["ready"],cloud=bool(ml and ml.enabled()),
                benchmark=json.loads((root/"benchmark.json").read_text()))

@app.get("/pdf/{name}")
async def pdf(r:Request,name:str):
    if name not in r.state.s["files"]:
        raise HTTPException(404)
    return Response(r.state.s["files"][name][0],media_type="application/pdf",
                    headers={"Content-Security-Policy":"sandbox"})

@app.post("/upload")
async def upload(r:Request,file:UploadFile):
    s=r.state.s
    name=file.filename or ""
    if not re.fullmatch(r"[\w][\w .()-]{0,100}\.pdf",name,re.I):
        raise HTTPException(400,"Use a simple PDF name.")
    if name in s["files"]:
        raise HTTPException(409,"Choose a different file name.")
    raw=await file.read(limit+1)
    used=sum(len(v[0])+4*sum(len(row["text"]) for row in v[1])
             for a in sessions.values() for v in a["files"].values())
    if len(raw)>limit or len(s["files"])>=6 or used>60000000:
        raise HTTPException(413,"Demo capacity reached. Limit 3 MB per file and six documents.")
    s["files"][name]=parse(name,raw)
    s.update(ready=False,history=[],index=[],vectors={})
    return {"name":name}

@app.delete("/documents/{name}")
async def delete(r:Request,name:str):
    s=r.state.s
    if not s["files"].pop(name,None):
        raise HTTPException(404)
    s.update(ready=False,history=[],index=[],vectors={})
    return {"removed":True}

@app.post("/index")
async def index(r:Request):
    s=r.state.s
    if not s["files"]:
        raise HTTPException(400,"Add a document first.")
    s["index"]=[(row,tokens(row["text"])) for _,rows in s["files"].values() for row in rows]
    s["ready"]=True
    return {"chunks":len(s["index"])}

class Query(BaseModel):
    question:str=Field(min_length=1,max_length=2000)
    generate:bool=False
    compare:bool=False
    selected:list[str]=Field(default_factory=list,max_length=6)

@app.post("/ask")
async def ask(r:Request,q:Query):
    start=time.perf_counter()
    s=r.state.s
    if not s["ready"]:
        raise HTTPException(400,"Rebuild the index.")
    terms=tokens(q.question)
    global last_request
    if q.generate and not (ml and ml.authorized(r.headers.get("x-veritas-owner",""))):
        raise HTTPException(403,"Bedrock requires owner access.")
    if compute.locked():
        raise HTTPException(429,"Search is busy. Retry in a few seconds.")
    rows=[item for item in s["index"] if not suspicious(item[0]["text"])]
    version=s["index"]
    label=mode()
    async with compute:
        if ml:
            hits=await asyncio.to_thread(ml.rank,rows,terms,q.question,q.selected if q.compare else [],s.setdefault("vectors",{}))
        else:
            hits=[row for score,row in sorted(((len(words & terms),row) for row,words in rows),key=lambda x:-x[0]) if score]
    if version is not s["index"]:
        raise HTTPException(409,"Documents changed. Rebuild the index.")
    if q.compare:
        if len(set(q.selected))!=2 or len(q.selected)!=2:
            raise HTTPException(400,"Select two different PDFs.")
        hits=[next((row for row in hits if row["source"]==n),None) for n in q.selected]
        if not all(hits):
            hits=[]
    sources={f"S{i}":row for i,row in enumerate(hits[:4],1)}
    answer="\n\n".join(f"[{k}] {v['text']}" for k,v in list(sources.items())[:2 if q.compare else 1])
    score=None
    status=label+" excerpts" if hits else "Insufficient evidence"
    if q.generate and hits:
        if time.monotonic()-last_request<30:
            raise HTTPException(429,"Wait 30 seconds between Bedrock queries.")
        last_request=time.monotonic()
        try:
            answer,status,score=await asyncio.to_thread(ml.generate,q.question,sources)
        except Exception:
            raise HTTPException(502,"Check Bedrock region, model and access. Retry in excerpt mode.")
        if version is not s["index"]:
            raise HTTPException(409,"Documents changed. Retry.")
    elapsed=round(time.perf_counter()-start,5)
    s["history"]=(s["history"]+[dict(seconds=elapsed,status=status,mode="Compare" if q.compare else "Search")])[-100:]
    return dict(answer=answer or "No matching evidence. Try more specific terms.",sources=sources,
                status=status,score=score,latency=elapsed)

@app.get("/")
async def home():
    return Response((ui/"index.html").read_text(encoding="utf8").replace("\x07"," | "),media_type="text/html",
                    headers={"X-Frame-Options":"DENY"})

@app.get("/app.css")
async def css():
    return Response((ui/"app.css").read_bytes(),media_type="text/css")

@app.get("/app.js")
async def js():
    code=(ui/"app.js").read_text(encoding="utf8")
    code=code.replace("Local mode shows matching passages verbatim. No cloud calls.",
        "Hosted keyword search | Use public PDFs only. Sessions expire after 15 minutes idle.")
    code=code.replace("Text PDFs up to 20 MB and 300 pages each. Changes clear the current index.",
        "Public test PDFs only. Uploaded to this server for this session. 3 MB, 60 pages, 120k characters per PDF. Six files total. Expires after 15 minutes idle or server restart.")
    code=code.replace("Hosted keyword search", "Search with page citations").replace("Bedrock answer","Bedrock (owner only)")
    code=code.replace("await fetch(", "await ownerFetch(")
    code="""async function ownerFetch(path,opt){
        if(path==='/ask' && JSON.parse(opt.body).generate){
            const token=prompt('Enter your Veritas owner code. Never enter AWS credentials here.');
            if(!token)throw Error('Generation cancelled');
            opt.headers['X-Veritas-Owner']=token;
        }
        return fetch(path,opt);
    }
    """+code
    return Response(code.replace("Retrieval benchmark","Local hybrid benchmark (separate from hosted search)"),
                    media_type="application/javascript")

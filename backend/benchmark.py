import json
import time
from backend.demo import samples
from backend.retrieval.hybrid_search import HybridSearch
from backend.retrieval.reranker import Reranker
from backend.ingestion.pdf_loader import ROOT

cases=[("How many days of annual leave in 2025?",0),("2026 annual leave entitlement",4),
       ("What is the training budget?",8),("Who authorizes international travel?",5),
       ("When are mentoring sessions?",10),("How many books can I borrow?",9),
       ("Who approves domestic business travel?",1),("Course certificate reimbursement",11)]

def run():
    corpus=[dict(text=s,source=n,page=i+1,chunk_id=k)
            for k,(n,i,s) in enumerate((n,i,s) for n,lines in samples.items() for i,s in enumerate(lines))]
    engine=HybridSearch(corpus)
    ranker=Reranker()
    report=[]
    for mode in ["Vector","Hybrid","Hybrid + rerank","Rerank + lexical gate"]:
        hit=top=0
        start=time.perf_counter()
        for q,target in cases:
            if mode=="Vector":
                v=next(iter(engine.model.embed([q])))
                rows=[p.payload for p in engine.client.query_points(collection_name="documents",query=v.tolist(),limit=3).points]
            else:
                rows=engine.search(q,10)
                if mode!="Hybrid":
                    rows=ranker.rerank(q,rows,top_k=3)
                if mode.endswith("gate"):
                    rows=[r for r in rows if set(engine.tokenize(q)) & set(engine.tokenize(r["text"]))]
            ids=[r["chunk_id"] for r in rows[:3]]
            hit+=int(target in ids)
            top+=int(ids[:1]==[target])
        report.append(dict(mode=mode,top1=top,top3=hit,n=len(cases),ms=round((time.perf_counter()-start)*1000/len(cases),1)))
    engine.client.close()
    (ROOT/"benchmark.json").write_text(json.dumps(report,indent=2))
    print(report)
if __name__=="__main__":
    run()

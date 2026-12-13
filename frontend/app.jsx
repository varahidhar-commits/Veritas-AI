import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {BookOpen,Files,ChartNoAxesCombined,Network,Layers,ArrowUp,FileText,Trash2,UploadCloud,ArrowUpRight,Scale,Check,Database,Plus,ChevronRight,LoaderCircle} from 'lucide-react'
import './style.css'

const tabs=[['Research',BookOpen],['Documents',Files],['Compare',Scale],['Topic map',Network],['Analytics',ChartNoAxesCombined]]
async function api(path,opt){
 const res=await fetch(path,opt)
 if(!res.ok){const err=await res.json().catch(()=>({}));throw Error(typeof err.detail==='string'?err.detail:'Request failed. Check the backend terminal.')}
 return res.json()
}
function App(){
 const [data,set]=useState({documents:[],history:[],benchmark:[]}),[tab,T]=useState(0),[busy,B]=useState(''),[error,E]=useState(''),[q,Q]=useState(''),[chat,C]=useState([]),[selected,S]=useState([]),[cloud,G]=useState(false),[topic,P]=useState('')
 const docs=data.documents,compare=tab===2,ready=data.ai_loaded
 async function refresh(){set(await api('/documents'))}
 useEffect(()=>{refresh().catch(e=>E(e.message))},[])
 async function run(label,task){
  B(label);E('')
  try{await task()}catch(e){E(e.message)}
  finally{try{await refresh()}catch{E('Server unavailable. Restart Veritas AI.')} B('')}
 }
 function go(i){T(i);E('');C([]);Q('');P('');S(i===2?docs.slice(-2).map(d=>d.name):[])}
 function change(){C([]);S([]);P('')}
 function build(){run('Indexing pages',async()=>{await api('/index',{method:'POST'});C([])})}
 function ask(text){
  if(!text.trim()||busy)return
  run('Finding evidence',async()=>{
   if(!ready)await api('/index',{method:'POST'})
   const r=await api('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:text,selected,compare,generate:cloud})})
   C(old=>[{...r,text},...old]);Q('')
  })
 }
 const topics=[...new Set(docs.flatMap(d=>d.topics))]
 const prompts=compare?['Compare annual leave entitlements','Compare equipment allowances','Compare receipt deadlines']:['What is the training budget?','Who approves international travel?','When are mentoring sessions?']
 const history=data.history
 return <div className="shell">
 <aside><div className="brand"><Layers size={28}/>Veritas <em>AI</em></div>
 <small>WORKSPACE</small><nav>{tabs.map(([title,I],i)=><button key={title} disabled={!!busy} className={tab===i?'active':''} onClick={()=>go(i)}><I size={18}/>{title}</button>)}</nav>
 <div className="asideFoot"><Database size={18}/> {docs.length} documents<br/>{docs.reduce((a,d)=>a+d.chunks,0)} indexed passages</div></aside>
 <main><header>Workspace <ChevronRight size={14}/> <b>{tabs[tab][0]}</b><span className="pill">{busy|| (ready?'Index ready':'Index pending')}</span></header>
 <article>
 {error&&<div role="alert">{error}</div>}
 {busy&&<p className="row"><LoaderCircle className="spin"/>{busy}…</p>}
 {(tab===0||compare)&&<>
 <div className="row"><small>{compare?'VERSION REVIEW':'DOCUMENT INTELLIGENCE'}</small>{chat.length>0&&<button className="right" onClick={()=>C([])}><Plus/>New search</button>}</div>
 <h1>{compare?'Compare two sources':'Ask your documents'}</h1>
 <p>{compare?'Choose two PDFs and a specific rule to compare.':'Search your library and open the exact PDF page behind each result.'}</p>
 {compare&&<div className="row">{[0,1].map(i=><select aria-label={'Document '+(i+1)} key={i} value={selected[i]||''} onChange={e=>{const a=[...selected];a[i]=e.target.value;S(a);C([])}}>{docs.map(d=><option key={d.name}>{d.name}</option>)}</select>)}</div>}
 <form onSubmit={e=>{e.preventDefault();ask(q)}}>
 <textarea aria-label="Document question" value={q} maxLength={2000} placeholder={compare?'Which policy changed?':'Ask a question about your PDFs…'} onChange={e=>Q(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();e.currentTarget.form.requestSubmit()}}}/>
 <div className="row"><label><input type="checkbox" checked={cloud} disabled={!data.cloud} onChange={e=>G(e.target.checked)}/> Bedrock answer</label><button className="primary right" disabled={!!busy||!q.trim()||!docs.length||(compare&&(selected.length!==2||selected[0]===selected[1]))}>{compare?'Compare':'Search'} <ArrowUp size={17}/></button></div></form>
 <p className="note">{cloud?'Question and excerpts will be sent to AWS. Usage may be billed.':'Local mode shows matching passages verbatim. No cloud calls.'}</p>
 {!chat.length&&<><h3>Try a sample question</h3>{prompts.map(s=><button className="prompt" key={s} onClick={()=>Q(s)}>{s}<ArrowUpRight size={17}/></button>)}
 <h3>Document library</h3>{docs.slice(0,3).map(d=><div className="row entry" key={d.name}><FileText/>{d.name}<span className="right">{d.size} KB</span></div>)} </>}
 {chat.map((r,i)=><section key={i}><h3>{r.text}</h3><small>{r.status} · {r.latency}s {r.score!=null?' · similarity '+r.score:''}</small><p className="answer">{r.answer}</p>
 <h4>Retrieved evidence</h4>{Object.entries(r.sources).map(([id,v])=><details key={id}><summary>[{id}] {v.source} · p. {v.page}</summary><p>{v.text}</p><a target="_blank" rel="noreferrer" href={'/pdf/'+encodeURIComponent(v.source)+'#page='+v.page}>Open page ↗</a></details>)}</section>)}
 </>}
 {tab===1&&<><small>LIBRARY</small><h1>Documents</h1><p>Text PDFs up to 20 MB and 300 pages each. Changes clear the current index.</p>
 <label className="upload"><UploadCloud/> Add PDFs<input hidden type="file" multiple accept=".pdf" disabled={!!busy} onChange={e=>{const files=Array.from(e.target.files);e.target.value='';run('Uploading',async()=>{for(const f of files){const body=new FormData();body.append('file',f);await api('/upload',{method:'POST',body});change()}})}}/></label>
 {docs.map(d=><div key={d.name} className="row entry"><FileText/><a href={'/pdf/'+encodeURIComponent(d.name)} target="_blank" rel="noreferrer">{d.name}</a><span className="right">{d.chunks} passages</span><button aria-label={'Remove '+d.name} disabled={!!busy} onClick={()=>confirm('Delete '+d.name+' from this workspace?')&&run('Removing',async()=>{await api('/documents/'+encodeURIComponent(d.name),{method:'DELETE'});change()})}><Trash2 size={17}/></button></div>)}
 <button className="primary" disabled={!!busy||!docs.length} onClick={build}><Database size={17}/>Build index</button></>}
 {tab===3&&<><small>EXPLORER</small><h1>Topic map</h1><p>Pick a term to see which documents share it. Terms are ranked by passage frequency.</p>{!ready&&<button className="primary" disabled={!!busy} onClick={build}>Build index</button>}
 <div className="row wrap">{topics.map(t=><button className={topic===t?'primary':'chip'} key={t} onClick={()=>P(topic===t?'':t)}>{t}</button>)}</div>
 {docs.filter(d=>!topic||d.topics.includes(topic)).map(d=><section key={d.name}><h3>{d.name}</h3><div className="row wrap">{d.topics.map(t=><button className={topic===t?'primary':'chip'} key={t} onClick={()=>P(t)}>{t}</button>)}</div></section>)}</>}
 {tab===4&&<><small>QUALITY & PERFORMANCE</small><h1>Analytics</h1><p>Current index · last 100 requests</p><section>{history.length} queries · {history.length?(history.reduce((a,r)=>a+r.seconds,0)/history.length).toFixed(2)+'s average':'No timing data yet'}</section>
 <h3>Retrieval benchmark</h3><p>Eight synthetic questions on twelve passages. Higher first-hit counts are better. Times exclude model startup.</p>
 {data.benchmark.map(r=><section key={r.mode}><b>{r.mode}</b><p>{r.top1}/{r.n} first hit · {r.top3}/{r.n} in top three · {r.ms} ms</p><progress max={r.n} value={r.top1}/></section>)}
 <h3>Recent activity</h3>{history.slice().reverse().map((r,i)=><div className="entry" key={i}>{r.mode} · {r.status} · {r.seconds}s</div>)}</>}
 </article></main></div>
}
createRoot(document.getElementById('root')).render(<App/>)


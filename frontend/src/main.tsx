import React,{useState} from "react";
import {createRoot} from "react-dom/client";
import {Sparkles,LayoutDashboard,Cpu,FileText,ShieldCheck,Settings,Download,Zap} from "lucide-react";
import "./styles.css";

const API=import.meta.env.VITE_API_URL||"http://localhost:8000";

function App(){
 const [prompt,setPrompt]=useState("");
 const [project,setProject]=useState<any>(null);
 const [checks,setChecks]=useState<any[]>([]);
 const [tab,setTab]=useState("overview");
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");

 async function generate(){
  setBusy(true);setError("");
  try{
   const r=await fetch(API+"/api/design/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({prompt})});
   if(!r.ok)throw new Error();
   const d=await r.json();setProject(d.project);setChecks(d.checks);setTab("schematic");
  }catch(e){setError("Cannot connect to backend. Start FastAPI on port 8000.");}
  finally{setBusy(false);}
 }
 function download(){
  if(!project)return;
  const b=new Blob([JSON.stringify(project,null,2)],{type:"application/json"});
  const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="circuit-project.json";a.click();
 }
 return <div className="app">
  <aside><div className="brand"><div className="logo"><Sparkles size={18}/></div><b>CircuitAI <span>STUDIO</span></b></div>
   <nav><button className="active"><LayoutDashboard/>Design Studio</button><button><FileText/>Projects</button><button><Cpu/>Components</button><button><ShieldCheck/>Validation</button><button><Settings/>Settings</button></nav>
   <div className="side"><Zap size={17}/><b>AI Design Engine</b><p>Describe an electronics project and generate its structured design.</p></div>
  </aside>
  <main><header><div><h1>AI Circuit Designer</h1><p>Design electronics from an engineering description.</p></div><button className="secondary" onClick={download} disabled={!project}><Download size={16}/>Export JSON</button></header>
   <section className="prompt"><b>Describe your circuit</b><textarea value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="Example: Create a 12V automatic water pump controller using ESP8266, ultrasonic sensor, relay, buzzer and ACS712 current sensing. Start at 20% and stop at 80%."/>
    <div className="actions"><div className="chips">{["ESP8266 pump controller","Battery monitor","12V LED controller"].map(x=><button key={x} onClick={()=>setPrompt(x)}>{x}</button>)}</div><button className="primary" onClick={generate} disabled={busy||!prompt.trim()}><Sparkles size={17}/>{busy?"Generating...":"Generate Design"}</button></div>
    {error&&<div className="error">{error}</div>}
   </section>
   {project&&<section className="workspace"><div className="tabs">{["overview","schematic","pcb","bom","validation"].map(t=><button className={tab===t?"selected":""} onClick={()=>setTab(t)} key={t}>{t.toUpperCase()}</button>)}</div>
    {tab==="overview"&&<div className="grid"><Card t="Project"><h2>{project.name}</h2><p>{project.description}</p></Card><Card t="Board"><strong>{project.board.width_mm} × {project.board.height_mm} mm</strong><p>{project.board.layers}-layer board</p></Card><Card t="Components"><strong>{project.components.length}</strong><p>components</p></Card><Card t="Nets"><strong>{project.connections.length}</strong><p>connections</p></Card></div>}
    {tab==="schematic"&&<div className="schematic"><div className="canvas"><small>SCHEMATIC PREVIEW · REVIEW REQUIRED</small><div className="boxes"><Box a="12V POWER" b="Fuse + TVS"/><Box a="REGULATOR" b="12V → 5V"/><Box a="ESP8266" b="Controller"/><Box a="SENSORS" b="Ultrasonic / Current"/><Box a="RELAY" b="Pump"/></div></div><div className="list"><h3>Components</h3>{project.components.map((c:any)=><div className="item" key={c.ref}><b>{c.ref}</b><span>{c.name}</span><em>{c.value}</em></div>)}</div></div>}
    {tab==="pcb"&&<div className="pcb"><div className="board"><i>ESP8266</i><i>RELAY</i><i>POWER</i><i>SENSOR</i><i>PUMP</i></div><p>PCB routing adapter is the next engineering module. Project data is ready for KiCad integration.</p></div>}
    {tab==="bom"&&<div className="table"><div className="thead"><b>REF</b><b>PART</b><b>VALUE</b><b>FOOTPRINT</b><b>QTY</b></div>{project.bom.map((x:any)=><div className="trow" key={x.ref}><span>{x.ref}</span><span>{x.part}</span><span>{x.value}</span><span>{x.footprint}</span><span>{x.qty}</span></div>)}</div>}
    {tab==="validation"&&<div className="checks">{checks.map((c:any,i)=><div className="check" key={i}><b>{c.name}</b><strong className={c.status}>{c.status}</strong><p>{c.detail||"Check completed."}</p></div>)}</div>}
   </section>}
  </main>
 </div>
}
function Card(p:any){return <div className="card"><small>{p.t}</small>{p.children}</div>}
function Box(p:any){return <div className="box"><b>{p.a}</b><span>{p.b}</span></div>}
createRoot(document.getElementById("root")!).render(<App/>);

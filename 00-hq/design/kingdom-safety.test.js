// Run: node 00-hq/design/kingdom-safety.test.js  (dashboards audit, 17 Dec 2026: runs parts of kingdom-control-room.html as-is)
// 1. an unknown world id in a build doc ("HQ", "design", "b8", "b1+b4") never stops the render;
// 2. db values reach innerHTML only escaped, and only todo/doing/done count as a status;
// 3. a double tap on a quest button saves once; 4. the greeting uses IST, not the phone's zone.
const fs=require("fs"),path=require("path");
const html=fs.readFileSync(path.join(__dirname,"kingdom-control-room.html"),"utf8");
const cut=(a,b)=>{const i=html.indexOf(a);if(i<0)throw new Error("not found: "+a);const j=html.indexOf(b,i);if(j<0)throw new Error("not found: "+b);return html.slice(i,j);};
let fails=0;const t=(name,ok,got)=>{console.log(ok?"ok  ":"FAIL",name,ok?"":JSON.stringify(got));if(!ok)fails++;};

const units=cut("const UNITS=[","\n];\n")+"\n];\n";
const core=cut("const STATES=","const fmtMin=");
const K=new Function("status",units+core+"return {normUnit,unit,stateOf,esc,UNITS};")({x:"done",y:"<img src=x onerror=alert(1)>",z:"doing"});
for(const [id,want] of [["HQ","hq"],["design","hq"],["growth","hq"],["b8","hq"],["b1+b4","b1"],[" B3 ","b3"],[undefined,"hq"],[null,"hq"],[42,"hq"]])
  t(`normUnit(${JSON.stringify(id)}) = ${want}`,K.normUnit(id)===want,K.normUnit(id));
t("unit() always gives a world with a colour",["HQ","design",undefined,"b9"].every(id=>K.unit(id)&&K.unit(id).color),null);
t("stateOf keeps known states",K.stateOf("x")==="done"&&K.stateOf("z")==="doing",[K.stateOf("x"),K.stateOf("z")]);
t("stateOf turns an unknown status into todo",K.stateOf("y")==="todo"&&K.stateOf("nope")==="todo",K.stateOf("y"));
t("esc escapes quotes and tags",K.esc('"><img src=x>')==="&quot;&gt;&lt;img src=x&gt;",K.esc('"><img src=x>'));

// the live snapshots normalise before anything renders
t("build docs are normalised on the way in",/u:normUnit\(v\.u\)/.test(html),null);
t("status docs must be todo/doing/done",/STATES\.has\(v\.s\)/.test(html),null);
t("no raw build world id in markup",!/data-unit="\$\{b\.u\}"/.test(html)&&!/WORLD_ICON\[b\.u\]/.test(html),null);
t("status values reach class names only through stateOf",!/class="(?:tick|chip) \$\{(?:v|d|x)\.s\}"/.test(html),null);

// double tap: the second tap while the first save runs is ignored
(async()=>{
  const guard=cut("const saving=new Set();","async function saveState(");
  let calls=0,release;const renders=[];
  const G=new Function("saveState","render",guard+"return {setState,busy};")(
    ()=>{calls++;return new Promise(r=>release=r);},()=>renders.push(1));
  const a=G.setState("Q1","done");G.setState("Q1","done");G.setState("Q1","doing");
  t("busy() disables the quest's buttons while saving",/disabled/.test(G.busy("Q1"))&&G.busy("Q2")==="",G.busy("Q1"));
  t("double tap saves once",calls===1,calls);
  release();await a;
  t("buttons come back after the save",G.busy("Q1")===""&&renders.length===1,renders.length);
  G.setState("Q1","doing");t("a later tap saves again",calls===2,calls);release();

  // greeting in IST whatever the device zone: 20:00 UTC = 01:30 IST next day -> morning
  const greet=cut("function greeting(){","\nfunction launchHtml");
  const at=iso=>{const R=Date;const D=class extends R{constructor(...a){super(...(a.length?a:[iso]));}static now(){return new R(iso).getTime();}};
    return new Function("Date",greet+"return greeting();")(D);};
  t("20:00 UTC is morning in IST",at("2026-12-17T20:00:00Z")==="Good morning",at("2026-12-17T20:00:00Z"));
  t("08:00 UTC is afternoon in IST",at("2026-12-17T08:00:00Z")==="Good afternoon",at("2026-12-17T08:00:00Z"));
  t("13:00 UTC is evening in IST",at("2026-12-17T13:00:00Z")==="Good evening",at("2026-12-17T13:00:00Z"));
  if(fails){console.log(fails+" failed");process.exit(1);}console.log("PASS kingdom safety");
})();

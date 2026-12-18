// Optional standalone UX-09 Chromium runner. Requires Playwright in a separate local environment.
// Run: node docs/uiux-lab/verify-ux09.mjs
// No product dependencies, actual game files, or write/Export actions.
import {chromium} from "playwright";
import {mkdtemp,mkdir,writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join,dirname,resolve} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
const dir=dirname(fileURLToPath(import.meta.url));
const output=process.env.UX09_OUTPUT?resolve(process.env.UX09_OUTPUT):await mkdtemp(join(tmpdir(),"dd1-ux09-"));
await mkdir(output,{recursive:true});
const names=["index","component-gallery","design-system","appshell-wireframe","common-viewer","hero-list-card","hero-viewer","hero-build","hero-codex","hero-skin","hero-settings","hero-integration","v1-workbench"];
const browser=await chromium.launch({headless:true});
const report={browser:browser.version(),scope:"HTML prototype only",runs:[],interactions:[]};
const check=(v,n)=>{if(!v)throw Error(n)};
async function pageFor(name,width=1280,height=800,theme="dark"){
 const p=await browser.newPage({viewport:{width,height},deviceScaleFactor:1,colorScheme:theme});
 const errors=[],external=[];
 p.on("pageerror",e=>errors.push(String(e)));p.on("dialog",d=>d.dismiss());
 await p.route("**/*",r=>{let u=r.request().url();if(u.startsWith("file:")||u.startsWith("data:"))return r.continue();external.push(u);return r.abort()});
 return {p,errors,external,load:()=>p.goto(pathToFileURL(join(dir,name+".html")).href,{waitUntil:"load"})};
}
try{
 for(const name of names)for(const width of [800,1280,1920])for(const theme of ["dark","light"]){
  const height=width===800?600:width===1920?1080:800,{p,errors,external,load}=await pageFor(name,width,height,theme);
  const r={name,width,height,theme,errors,external,status:"NOT_RUN"};
  try{
   await load();
   if(await p.locator("#width").count())await p.locator("#width").evaluate((e,w)=>{e.value=String(w);e.dispatchEvent(new Event(e.type==="range"?"input":"change",{bubbles:true}))},width);
   if(await p.locator("#theme").count())await p.locator("#theme").selectOption(theme);
   if(name==="design-system"){await p.locator('input[name=theme][value="'+theme+'"]').check();await p.locator("#apply").click()}
   r.geometry=await p.evaluate(()=>{let e=document.querySelector("#app,#shell,#layout,main");if(!e)return null;let b=e.getBoundingClientRect();return{width:b.width,height:b.height,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,bodyScroll:document.body.scrollWidth,viewport:innerWidth}});
   await p.screenshot({path:join(output,name+"-"+width+"-"+theme+".png")});
   check(!errors.length,"page errors");check(!external.length,"external request");r.status="PASS";
  }catch(e){r.status="FAIL";r.error=String(e)}finally{report.runs.push(r);await p.close()}
 }
 const scenarios=[
 ["index",async p=>{await p.locator("#showWire").click();check(await p.locator("#wire").isVisible(),"wire");await p.locator("#collapse").click();check(await p.locator("#layout").evaluate(e=>e.classList.contains("collapsed")),"collapse")}],
 ["component-gallery",async p=>{check(await p.locator(".card").count()===72,"72 cards");await p.locator("#search").fill("zzzzzz");check(await p.locator(".card:visible").count()===0,"empty search");await p.locator("#reset").click();check(await p.locator(".card:visible").count()===72,"reset")}],
 ["design-system",async p=>{await p.locator("#confirmOpen").click();check(await p.locator("#confirmDialog").evaluate(e=>e.open),"modal");await p.keyboard.press("Escape");check(await p.locator("#confirmDialog").evaluate(e=>!e.open),"close");check(await p.locator("#confirmOpen").evaluate(e=>e===document.activeElement),"focus restored")}],
 ["common-viewer",async p=>{for(let v of ["loading","empty","error","unsupported","partial","stale","ok"])await p.locator("#state").selectOption(v)}],
 ["hero-viewer",async p=>{await p.locator("#resource").selectOption("missing");check(await p.locator("#shape").evaluate(e=>getComputedStyle(e).visibility==="hidden"),"missing");await p.locator("#resource").selectOption("mock");await p.locator("#shape").locator("..").focus();let a=await p.locator("#shape").evaluate(e=>e.style.transform);await p.keyboard.press("ArrowRight");check(a!==await p.locator("#shape").evaluate(e=>e.style.transform),"keyboard pan")}],
 ["hero-build",async p=>{await p.getByRole("button",{name:"사용자 구성",exact:true}).click();check(await p.getByText("VIRTUAL DRAFT",{exact:true}).count()>0,"virtual mode")}],
 ["hero-integration",async p=>{for(let n of ["영웅 뷰어","영웅 구성","영웅 도감","영웅 스킨","영웅 설정","영웅 목록"])await p.locator("#nav").getByRole("button",{name:n,exact:true}).click();await p.locator("#version").selectOption("2")}],
 ["v1-workbench",async p=>{let n=await p.locator("#nav button").count();for(let i=0;i<n;i++)await p.locator("#nav button").nth(i).click();await p.locator("#settings").click();check(await p.getByRole("heading",{name:"CFG-01~09",exact:true}).count()>0,"settings")}]
 ];
 for(const [name,fn] of scenarios){let {p,errors,external,load}=await pageFor(name),r={name,errors,external,status:"NOT_RUN"};try{await load();await fn(p);check(!errors.length,"page errors");check(!external.length,"external request");r.status="PASS"}catch(e){r.status="FAIL";r.error=String(e)}finally{report.interactions.push(r);await p.close()}}
}finally{await browser.close();await writeFile(join(output,"report.json"),JSON.stringify(report,null,2));console.log(output,JSON.stringify({runs:report.runs.length,failed:report.runs.filter(x=>x.status!=="PASS").length,interactions:report.interactions.length,failedInteractions:report.interactions.filter(x=>x.status!=="PASS").length}));if([...report.runs,...report.interactions].some(x=>x.status!=="PASS"))process.exitCode=1}
// PASS means load/targeted checks only; screenshot geometry must be reviewed by a human.
// 78 planned load/viewport/theme observations; 8 planned interaction scenarios.
// Native keyboard/IME, full accessibility, Windows Qt/DPI, product AC/TV/UAT remain separate.

if(typeof require==='function')require('./evaluation-import.js');
/* Run: node next/test-evaluation-import.js */
(function(){
const api=globalThis.OjiImport;
const r={date:"2026-12-12",venue:"中山",number:8,runners:2,surface:"ダート",distance:1800,start:"13:45"};
const horse=(n)=>({id:"H"+n,number:n,name:"馬"+n,base:"標準",pace:"標準",state:"標準",conditions:{distance:"標準",course:"標準",surface:"標準",going:"標準"},certainty:"確認済み",evidence:[],counterEvidence:[],missing:[],facts:[],interpretations:[],duplicates:[],finishEvidence:{win:null,top2:null,top3:null}});
const fixture=()=>({schemaVersion:"0.10.2",race:{...r},rules:{rulesVersion:"4.5.1",evaluationVersion:"v1"},evaluation:{status:"暫定",confirmedAt:null,storage:null},horses:[horse(1),horse(2)],marks:{"◎":["H1"],"○":["H2"],"▲":[],"△":[],"☆":[]},abilityGap:{"◎－○":"小","◎－▲":null},axisType:"馬券内型",sections:Object.fromEntries(Array.from({length:11},(_,i)=>[i+1,null])),sources:[],candidates:[],missing:[],abilityAssessment:null,axisConfidence:null,handover:null,placeConditions:null,audit:{currentMarketContact:"NO",pastMarketContact:"NO",marketUsed:"NO",timing:null},purchaseStatus:"未判定"});
const results=[];function test(name,fn){try{if(!fn())throw Error("assertion");results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}}
const reject=s=>{try{api.parse(s);return false}catch{return true}};
const check=(mut,expected=true)=>{const p=fixture();mut(p);return (api.validate(p,r).errors.length===0)===expected};
test("valid",()=>check(()=>{}));
test("raw JSON",()=>api.parse(JSON.stringify(fixture())).schemaVersion==="0.10.2");
test("fenced JSON",()=>api.parse("answer\n"+String.fromCharCode(96).repeat(3)+"json\n"+JSON.stringify(fixture())+"\n"+String.fromCharCode(96).repeat(3)).schemaVersion==="0.10.2");
for(const [n,s] of [["broken","{"],["multiple","{} {}"],["duplicate",'{"a":1,"a":2}'],["escaped duplicate",'{"a":1,"\\u0061":2}'],["danger",'{"a":{"__proto__":1}}'],["array","[]"],["oversize"," ".repeat(500001)]])test(n,()=>reject(s));
for(const [n,mut] of [["date",p=>p.race.date="2026-12-13"],["venue",p=>p.race.venue="東京"],["number",p=>p.race.number=9],["count",p=>p.horses.pop()],["duplicate horse",p=>p.horses[1].id="H1"],["duplicate number",p=>p.horses[1].number=1],["unknown mark",p=>p.marks["◎"]=["H3"]],["duplicate mark",p=>p.marks["△"]=["H1"]],["condition",p=>delete p.horses[0].conditions.going],["section",p=>delete p.sections[1]],["candidate object",p=>p.candidates={}],["candidate type",p=>p.candidates=[{type:"ワイド",horseId:"H1",reason:"x"}]],["purchase",p=>p.purchaseStatus="BUY"],["nested purchase",p=>p.evaluation.budget=1000],["nested candidate",p=>p.candidates=[{type:"単勝",horseId:"H1",reason:"x",amount:100}]],["market enum",p=>p.audit.marketUsed="使用した"],["market used",p=>p.audit.marketUsed="YES"],["schema",p=>p.schemaVersion="unknown"],["AI lock",p=>p.evaluation.confirmedAt="2026-12-12"],["invalid horse",p=>p.horses[0]=null],["invalid candidate",p=>p.candidates=[null]]])test(n,()=>check(mut,false));
test("unknown number",()=>check(p=>p.horses[0].number=null));
test("roster gap warning",()=>{const p=fixture();p.horses[1].number=3;const v=api.validate(p,r);return !v.errors.length&&v.warnings.some(x=>x.includes("取消"))});
test("tie preserved",()=>check(p=>{p.marks["◎"]=[];p.marks["○"]=["H1","H2"]}));
test("market unknown warning",()=>{const p=fixture();p.audit.marketUsed="UNKNOWN";return api.validate(p,r).warnings.some(x=>x.includes("市場"))});
test("never lock",()=>api.eligibility().canLock===false);
test("preview literal XSS",()=>{const p=fixture();p.horses[0].name="<img onerror=alert(1)>";return api.preview(p).includes(p.horses[0].name)});
const p=fixture(),raw=JSON.stringify(p),item={id:"import-1",raw,parsed:p,schemaVersion:p.schemaVersion,validation:api.validate(p,r),status:"暫定",recordedAt:"2026-12-12T00:00:00Z"};
test("legacy archive",()=>api.validArchives(r));
test("restore archive",()=>api.validArchives({...r,evaluationImports:[item]}));
test("duplicate archive",()=>!api.validArchives({...r,evaluationImports:[item,{...item,id:"import-2"}]}));
test("tampered archive",()=>!api.validArchives({...r,evaluationImports:[{...item,parsed:{}}]}));
test("legacy draft",()=>check(p=>{p.schemaVersion="0.10.1-draft";p.marks["◎"]=[1];p.marks["○"]=[2]}));
for(const [n,mut] of [["official object",p=>p.officialCheck={budget:100}],["verification object",p=>p.rules.verification={amount:100}],["version object",p=>p.evaluation.version={amount:100}],["timing object",p=>p.audit.timing={odds:2}],["legacy nested source",p=>{p.schemaVersion="0.10.1-draft";p.marks["◎"]=[1];p.marks["○"]=[2];p.sources=[{budget:100}]}]])test(n,()=>check(mut,false));
test("nonfinite",()=>reject('{"a":1e999}'));
globalThis.OjiImportTestResults=results;
if(typeof console!=="undefined"){console.log(JSON.stringify(results,null,2));if(results.some(x=>!x.pass)&&typeof process!=="undefined")process.exitCode=1}
})();

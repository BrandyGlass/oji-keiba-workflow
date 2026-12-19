(function(g){
'use strict';
const version='0.10.3',keys=['id','raw','recordedAt','raceId','kind','parserVersion','validationSnapshot','sourceSchema','audit'];
function inspect(raw,r){
 if(typeof raw!=='string'||!raw.trim()||OjiImport.bytes(raw)>OjiImport.limit)throw Error('原文容量・空欄不正');
 let p=null;const s=raw.trim();
 if(s.startsWith('{')||s.includes('```')||s.includes('{')){
 const start=s.indexOf('{'),end=s.lastIndexOf('}');
 if(start<0||end<start)throw Error('JSON形式不正');
 const prefix=s.slice(0,start),suffix=s.slice(end+1);
 if(prefix.includes('}')||suffix.includes('{')||(s.match(/```/g)||[]).length>2)throw Error('複数JSON');
 p=OjiImport.parse(s.slice(start,end+1));
 if(!p.race||['date','venue','number'].some(k=>p.race[k]!==r[k]))throw Error('対象不一致');
 for(const k of ['surface','distance','runners','start'])if(p.race[k]!=null&&p.race[k]!==r[k])throw Error('対象条件不一致');
 }
 const v=p?OjiImport.validate(p,r):{errors:['JSONなし・未解析'],warnings:[]};
 if(!v.errors.length)throw Error('厳格検査合格：暫定保存を使用');
 return {validationSnapshot:v,sourceSchema:typeof p?.schemaVersion==='string'?p.schemaVersion:null,audit:p?.audit?Object.fromEntries(['currentMarketContact','pastMarketContact','marketUsed','timing'].map(k=>[k,typeof p.audit[k]==='string'?p.audit[k]:null])):null};
}
function make(raw,r,id){return {id,raw,recordedAt:new Date().toISOString(),raceId:r.id,kind:'unreviewed-response',parserVersion:version,...inspect(raw,r)}}
function valid(r){const a=r.rawResponseArchives;if(a===undefined)return true;if(!Array.isArray(a))return false;const ids=new Set(),raws=new Set();return a.every(x=>{try{if(!x||Object.keys(x).length!==keys.length||!keys.every(k=>Object.hasOwn(x,k))||typeof x.id!=='string'||!x.id||ids.has(x.id)||raws.has(x.raw)||x.raceId!==r.id||x.kind!=='unreviewed-response'||x.parserVersion!==version||!Number.isFinite(Date.parse(x.recordedAt)))return false;const v=inspect(x.raw,r);const snap=x.validationSnapshot;if(!snap||Object.keys(snap).length!==2||!['errors','warnings'].every(k=>Array.isArray(snap[k])&&snap[k].every(s=>typeof s==='string'))||!snap.errors.length)return false;if(x.sourceSchema!==v.sourceSchema||JSON.stringify(x.audit)!==JSON.stringify(v.audit))return false;ids.add(x.id);raws.add(x.raw);return true}catch{return false}})}
g.OjiRaw={inspect,make,valid};
})(globalThis);
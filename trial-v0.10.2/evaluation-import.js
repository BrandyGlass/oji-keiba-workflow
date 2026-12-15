/* v0.10.2 provisional import; no purchase authorization */
(function(root){
'use strict';
const limit=500000, bytes=s=>new TextEncoder().encode(s).length, obj=x=>x!==null&&typeof x==='object'&&!Array.isArray(x), str=x=>typeof x==='string'&&x.trim().length>0, nullable=x=>x===null||str(x), arr=x=>Array.isArray(x)&&x.every(str), grades=['高い','標準','低い','未確認'], marks=['◎','○','▲','△','☆'], axes=['勝ち切り型','2着以内型','馬券内型','位置取り不安型','相手まで','主軸不在'];
function parse(raw,max=limit){
 if(typeof raw!=='string'||bytes(raw)>max)throw Error('入力容量超過');
 let s=raw.trim();const fenced=s.match(/^(?:[\s\S]*?\n)?\x60\x60\x60json[ \t]*\r?\n([\s\S]*?)\r?\n\x60\x60\x60[ \t]*$/i);
 if(fenced){if((s.match(/\x60\x60\x60/g)||[]).length!==2)throw Error('複数コードブロック');s=fenced[1]}
 let i=0;const ws=()=>{while(/[ \t\r\n]/.test(s[i]||'')&&i<s.length)i++};
 function string(){ws();const start=i;if(s[i++]!=='"')throw Error('文字列不正');while(i<s.length){const ch=s[i++];if(ch==='\\'){i++;continue}if(ch==='"')return JSON.parse(s.slice(start,i))}throw Error('文字列未終了')}
 function value(depth){if(depth>64)throw Error('階層過多');ws();if(s[i]==='{'){i++;ws();const seen=new Set();if(s[i]==='}'){i++;return}while(true){const k=string();if(seen.has(k)||['__proto__','constructor','prototype'].includes(k))throw Error('重複または危険キー: '+k);seen.add(k);ws();if(s[i++]!==':')throw Error('区切り不正');value(depth+1);ws();const ch=s[i++];if(ch==='}')return;if(ch!==',')throw Error('区切り不正')}}else if(s[i]==='['){i++;ws();if(s[i]===']'){i++;return}while(true){value(depth+1);ws();const ch=s[i++];if(ch===']')return;if(ch!==',')throw Error('配列不正')}}else if(s[i]==='"')string();else{const m=s.slice(i).match(/^(?:true|false|null|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?)/);if(!m)throw Error('JSON不正');if(!['true','false','null'].includes(m[0])&&!Number.isFinite(Number(m[0])))throw Error('数値範囲不正');i+=m[0].length}}
 value(0);ws();if(i!==s.length)throw Error('複数JSONまたは余分な文字');const p=JSON.parse(s);if(!obj(p))throw Error('オブジェクト必須');return p
}
function validate(p,r){
 if(!obj(p)||!obj(r))return {errors:['対象形式不正'],warnings:[]};
 const errors=[],warnings=[],bad=(ok,msg)=>{if(!ok)errors.push(msg)}, old=p.schemaVersion==='0.10.1-draft';
 bad(old||p.schemaVersion==='0.10.2','未対応契約');
 bad(obj(p.race)&&['date','venue','number'].every(k=>p.race[k]===r[k]),'対象レース不一致');
 for(const k of ['surface','distance','runners','start'])if(p.race?.[k]!=null)bad(p.race[k]===r[k],k+' 不一致');else warnings.push(k+' 未確認');
 bad(p.purchaseStatus==='未判定','購入段階混入');
 const allowed=['schemaVersion','race','rules','sources','officialCheck','evaluation','sections','horses','marks','abilityGap','axisConfidence','axisType','candidates','missing','audit','purchaseStatus','abilityAssessment','handover','placeConditions'];
 bad(Object.keys(p).every(k=>allowed.includes(k)),'未知または購入関連の項目');
 bad(p.rules?.rulesVersion==='4.5.1'&&p.rules?.evaluationVersion==='v1','ルール版不一致');
 bad(p.evaluation?.status==='暫定'&&p.evaluation?.confirmedAt===null&&p.evaluation?.storage===null,'AIによる確定・保存宣言');
 const keys=(x,ks)=>obj(x)&&Object.keys(x).every(k=>ks.includes(k));
 for(const [k,ks] of Object.entries({race:['date','venue','number','name','surface','distance','runners','start'],rules:['rulesVersion','evaluationVersion','verification'],evaluation:['version','status','confirmedAt','storage'],abilityGap:['◎－○','◎－▲'],audit:['currentMarketContact','pastMarketContact','marketUsed','timing'],sections:Array.from({length:11},(_,i)=>String(i+1))}))bad(keys(p[k],ks),'内部項目不正 '+k);
 for(const [k,v] of Object.entries({officialCheck:p.officialCheck,verification:p.rules?.verification,version:p.evaluation?.version,timing:p.audit?.timing}))bad(v===undefined||nullable(v),'監査項目形式不正 '+k);
 if(old){bad(arr(p.sources)&&arr(p.missing),'旧資料形式不正');bad(Array.isArray(p.candidates)&&p.candidates.every(x=>str(x)||keys(x,['type','horseId','reason'])&&['単勝','複勝','見送り'].includes(x.type)&&nullable(x.reason)&&(x.horseId===null||Number.isInteger(x.horseId))),'旧候補形式不正')}
 const hs=Array.isArray(p.horses)?p.horses:[];bad(hs.length===r.runners,'全馬頭数不一致');
 const ids=new Set(),nums=new Set(),names=new Set();
 for(const h of hs){if(!obj(h)){errors.push('馬形式不正');continue}const id=old?h.number:h.id;
 bad(keys(h,['id','number','name','base','conditions','pace','state','certainty','evidence','counterEvidence','missing','facts','interpretations','duplicates','finishEvidence']),'馬内部項目不正');
 bad(keys(h.conditions,['distance','course','surface','going']),'条件内部項目不正');
 bad(old?(Number.isInteger(id)||id===null):str(id),'馬識別子不正');
 if(id!==null){bad(!ids.has(id),'馬ID重複');ids.add(id)}
 bad(str(h.name)&&!names.has(h.name),'馬名不正・重複');names.add(h.name);
 if(h.number===null)warnings.push(h.name+' 馬番未定');else{bad(Number.isInteger(h.number)&&h.number>=1&&h.number<=18&&!nums.has(h.number),'馬番不正・重複');nums.add(h.number)}
 for(const g of [h.base,h.pace,h.state,...['distance','course','surface','going'].map(k=>h.conditions?.[k])]){bad(grades.includes(g),'評価区分不正');if(g==='未確認')warnings.push(h.name+' 評価未確認')}
 bad(['確認済み','一部未確認','資料不足'].includes(h.certainty),'確かさ不正');if(h.certainty!=='確認済み')warnings.push(h.name+' 資料未確認');
 for(const k of ['evidence','counterEvidence','missing'])bad(arr(h[k]),k+' 必須');
 if(!old){for(const k of ['evidence','counterEvidence','missing','facts','interpretations','duplicates'])bad(arr(h[k]),k+' 文字列配列必須');bad(keys(h.finishEvidence,['win','top2','top3'])&&['win','top2','top3'].every(k=>nullable(h.finishEvidence[k])),'着順別根拠必須')}
 }
 const used=new Set();for(const m of marks){const group=p.marks?.[m];bad(Array.isArray(group),'印群欠落 '+m);if(Array.isArray(group))for(const id of group){bad(ids.has(id)&&!used.has(id),'印参照不正・重複');used.add(id)}if(['◎','○','▲'].includes(m)&&group?.length!==1)warnings.push(m+' 単独未確定')}
 bad(obj(p.marks)&&Object.keys(p.marks).every(k=>marks.includes(k)),'未知印');
 for(const k of ['◎－○','◎－▲'])bad([null,'小','中','大'].includes(p.abilityGap?.[k]),'能力差不正');
 bad(p.axisType===null||axes.includes(p.axisType),'主軸不正');
 bad(obj(p.sections)&&Array.from({length:11},(_,i)=>String(i+1)).every(k=>nullable(p.sections[k])),'11節不足');
 bad(Array.isArray(p.sources)&&Array.isArray(p.candidates)&&Array.isArray(p.missing),'資料・候補・不足必須');
 if(!old){bad(arr(p.sources)&&arr(p.missing),'資料・不足形式');bad(nullable(p.abilityAssessment)&&nullable(p.axisConfidence)&&nullable(p.handover)&&nullable(p.placeConditions),'能力・引継ぎ形式');for(const c of Array.isArray(p.candidates)?p.candidates:[])bad(keys(c,['type','horseId','reason'])&&['単勝','複勝','見送り'].includes(c.type)&&(c.type==='見送り'?c.horseId===null:ids.has(c.horseId))&&nullable(c.reason),'候補形式不正')}
 bad(obj(p.audit)&&['currentMarketContact','pastMarketContact','marketUsed','timing'].every(k=>Object.hasOwn(p.audit,k)),'市場監査不足');
 if(!old)for(const k of ['currentMarketContact','pastMarketContact','marketUsed'])bad(['YES','NO','UNKNOWN'].includes(p.audit?.[k]),'市場監査値不正 '+k);
 if(p.audit?.marketUsed===true||['YES','使用','使用あり','はい'].includes(p.audit?.marketUsed))errors.push('市場使用あり');
 if(p.audit?.marketUsed!=='NO'||p.audit?.currentMarketContact!=='NO'||p.audit?.pastMarketContact!=='NO')warnings.push('市場隔離未確認');
 if(!p.officialCheck||!p.sources?.length||p.missing?.length)warnings.push('公式照合・不足情報を確認');
 if(nums.size&&Math.max(...nums)>r.runners)warnings.push('馬番が登録頭数を超過：取消・除外等を公式出馬表で確認');
 if(old)warnings.push('旧draft: 暫定保管のみ');
 return {errors,warnings:[...new Set(warnings)]}
}
function eligibility(){return {canLock:false,reason:'本版は暫定保管のみ。内容監査・確定・購入接続は未実装'}}
function preview(p){return ['対象 '+p.race.date+' '+p.race.venue+p.race.number+'R',...marks.map(m=>m+' '+(p.marks[m]||[]).map(id=>p.horses.find(h=>(p.schemaVersion==='0.10.1-draft'?h.number:h.id)===id)?.name||id).join(' / ')), '能力差 '+JSON.stringify(p.abilityGap),'主軸 '+(p.axisType??'未確認'),...p.horses.map(h=>h.name+'：'+[h.base,h.conditions?.distance,h.conditions?.course,h.conditions?.surface,h.conditions?.going,h.pace,h.state].join(' / '))].join('\n')}
function validArchives(r){if(r.evaluationImports===undefined)return true;if(!Array.isArray(r.evaluationImports))return false;const seen=new Set();return r.evaluationImports.every(x=>{try{if(!obj(x)||!str(x.id)||seen.has(x.id)||x.status!=='暫定'||!Number.isFinite(Date.parse(x.recordedAt)))return false;seen.add(x.id);const p=parse(x.raw),v=validate(p,r);return !v.errors.length&&x.schemaVersion===p.schemaVersion&&JSON.stringify(p)===JSON.stringify(x.parsed)&&JSON.stringify(v)===JSON.stringify(x.validation)}catch{return false}})&&new Set(r.evaluationImports.map(x=>x.raw)).size===r.evaluationImports.length}
root.OjiImport={parse,validate,preview,eligibility,validArchives,bytes,limit};
})(globalThis);

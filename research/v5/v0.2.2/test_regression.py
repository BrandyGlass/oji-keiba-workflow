import unittest, tempfile, json, sqlite3, hashlib, platform
from pathlib import Path
from copy import deepcopy
from validate import validate, Draft202012Validator
from record_run import record
S=json.loads(Path(__file__).with_name('prediction.schema.json').read_text(encoding='utf-8'))
def fixture():
    def fill(s):
        if 'const' in s:return s['const']
        if 'enum' in s:return s['enum'][0]
        t=s['type'];t=t[0] if isinstance(t,list) else t
        return { 'string':lambda:'test','null':lambda:None,'integer':lambda:1,'array':lambda:[], 'object':lambda:{k:fill(v) for k,v in s['properties'].items()}}[t]()
    p=fill(S);p['race_id']='test';p['axis_type']='馬券内型';p['handover']={k:None for k in p['handover']};p['handover']['axis_type']=p['axis_type'];p['audit'].update(current_market_contact='NO',past_market_contact='NO',market_used='NO');p['sources']=['test'];d={'race_id':'test','horses':[]}
    for i,m in enumerate(['◎','○','▲','△','△'],1):
        h=fill(S['properties']['horses']['items']);h.update(horse_id=f'H{i}',name=f'horse{i}',number=i);p['horses'].append(h);d['horses'].append(dict(horse_id=h['horse_id'],name=h['name'],number=i,past_runs=[{}]));p['marks'][m].append(h['horse_id'])
        for k in ['horses','finish_evidence']:
            q=fill(S['properties']['details']['properties'][k]['items']);q['horse_id']=h['horse_id'];p['details'][k].append(q)
    p['tie_groups']=[['H4','H5']];p['details']['axis']['refs']=[dict(horse_id='H1',index=0)];p['details']['axis']['missing']='なし';return p,d
class Checks(unittest.TestCase):
    def test_schema(self):Draft202012Validator.check_schema(S)
    def test_normal(self):self.assertEqual(validate(*fixture(),S),[])
    def test_old_format(self):p,d=fixture();del p['details'];self.assertTrue(validate(p,d,S))
    def test_registry(self):
        with tempfile.TemporaryDirectory() as t:
            a=Path(t)/'a';a.write_bytes(b'a');b=Path(t)/'b';b.write_bytes(b'b');c=Path(t)/'c';c.write_bytes(b'a');db=Path(t)/'db';raw=Path(t)/'raw';raw.write_bytes(b'answer')
            def run(id='r',inputs=None,**meta):return record(db,inputs if inputs is not None else [a,b],raw,id,'P1-v2',1,meta)
            r=run(outcome='SUCCESS');self.assertEqual(r['raw']['sha256'],hashlib.sha256(b'answer').hexdigest());self.assertIsNone(r['metadata']['input_tokens']);self.assertEqual(r['audit_verdict'],'PENDING')
            for id,inputs in [('r',[b]),('s',[b,a]),('s',[c,b])]:
                with self.subTest(id=id,inputs=inputs),self.assertRaises(sqlite3.IntegrityError):run(id,inputs)
            for meta in [dict(input_tokens=-1),dict(elapsed_seconds=-1),dict(input_tokens=True),dict(input_tokens=1.2),dict(elapsed_seconds=float('nan')),dict(elapsed_seconds=float('inf')),dict(outcome='TYPO'),dict(attempt=2,retry_of='missing'),dict(retry_of='r'),dict(attempt=True)]:
                with self.subTest(meta=meta),self.assertRaises(ValueError):run('s',**meta)
            with self.assertRaises(ValueError):run('s',[])
            for path in [None,Path(t)/'empty']:
                if path:path.touch()
                with self.assertRaises(ValueError):record(db,[a],path,'s','P1-v2',2,dict(outcome='SUCCESS'))
            run('retry',[b,c],attempt=2,retry_of='r');
            with sqlite3.connect(db) as conn:self.assertEqual(conn.execute('SELECT count(*) FROM runs').fetchone()[0],2);self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0],'ok')

def change(path,value):
    def f(p,d):
        x=p if path[0]=='p' else d
        for k in path[1:-1]:x=x[k]
        x[path[-1]]=value
    return f
cases=[('missing_section',('p','sections','1'),None),('name_id',('p','marks','◎'),['horse1']),('missing_horse',('p','horses'),[]),('duplicate_mark',('p','marks','○'),['H1']),('bad_ref',('p','details','axis','refs'),[{'horse_id':'H1','index':99}]),('missing_tie',('p','tie_groups'),[]),('fake_lock',('p','handover','confirmed_at'),'now'),('axis_refs',('p','details','axis','refs'),[]),('axis_null',('p','axis_type'),None),('purchase',('p','handover','actual_purchase'),'購入済み'),('sources',('p','sources'),[]),('axis_conflict',('p','handover','axis_type'),'主軸不在'),('gap_no_rival',('p','marks','○'),[]),('market_contact',('p','audit','past_market_contact'),'YES'),('market_unknown',('p','audit','current_market_contact'),'UNKNOWN'),('market_use',('p','audit','market_used'),'YES'),('race_mismatch',('p','race_id'),'other'),('bad_grade',('p','horses',0,'base'),'bad'),('candidate_unknown',('p','details','candidates'),[{'horse_id':'bad','type':'単勝','reason':fixture()[0]['details']['axis']}]),('details_missing',('p','details','horses'),[]),('finish_missing',('p','details','finish_evidence'),[])]
for name,path,value in cases:
    def test(self,path=path,value=value):p,d=fixture();change(path,value)(p,d);self.assertTrue(validate(p,d,S))
    setattr(Checks,'test_'+name,test)
def duplicate(self):p,d=fixture();d['horses'].append(deepcopy(d['horses'][0]));self.assertIn('duplicate roster ID',validate(p,d,S))
Checks.test_duplicate_roster=duplicate
def missing(self):p,d=fixture();p['details']['axis'].update(refs=[],missing='過去走資料なし');self.assertEqual(validate(p,d,S),[])
Checks.test_explicit_missing=missing
if __name__=='__main__':unittest.main(verbosity=2)

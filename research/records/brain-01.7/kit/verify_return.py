"""Check the original 01.6 and 01.5 returns separately from all new trials."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python -B verify_return.py RETURN16.zip RETURN15.zip')
    here=Path(__file__).resolve().parent
    inp=[Path(v).resolve() for v in sys.argv[1:]]
    expected=json.loads((here/'input-digests.json').read_text(encoding='utf-8'))
    for version,p in zip(('01.6','01.5'),inp):
        def digest(path):
            h=hashlib.sha256()
            with path.open('rb') as f:
                for data in iter(lambda:f.read(262144),b''):h.update(data)
            return h.hexdigest()
        if digest(p)!=expected[version]:
            raise SystemExit('Unexpected ZIP bytes for '+version+'. Check the manifest and file identity before continuing.')
    for k in ('recount','contrast','policy_check','dag_check','old_check','sibling_check','fork_check'):
        ids=inp if k in ('old_check','sibling_check') else inp[:1]
        r=subprocess.run([sys.executable,'-B',str(here/(k+'.py')),*map(str,ids)],
                         cwd=here,env={**os.environ,'PYTHONHASHSEED':'0','PYTHONIOENCODING':'utf-8'},
                         stdout=subprocess.PIPE,check=True,timeout=60)
        a=json.loads(r.stdout)
        b=json.loads((here/'replay'/(k+'.json')).read_text(encoding='utf-8'))
        if a!=b:raise SystemExit('Archive check differs: '+k+'. Run the individual script and preserve its output.')
        print(k,'matches the archived analysis')

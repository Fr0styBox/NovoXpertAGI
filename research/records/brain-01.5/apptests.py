import subprocess,sys,time,json
A="<WORK>/brain015/store"; T=["integration.test_world","integration.test_world_roots","integration.test_exchange","integration.test_fact_loop","integration.test_graph_commands","integration.test_guard","integration.test_v3_service","integration.test_code_admission","integration.test_real_read","privacy.test_exchange_privacy"]
out=[]
for t in T:
    s=time.time()
    try:
        p=subprocess.run([sys.executable,"-B","-m","unittest","tests."+t],cwd=A,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=170); r=p.returncode; tail=p.stderr.strip().splitlines()[-3:]
    except subprocess.TimeoutExpired: r="timeout"; tail=[]
    out.append(dict(test=t,exit=r,seconds=round(time.time()-s,1),tail=tail)); print(out[-1],flush=True)
    json.dump(out,open("<WORK>/brain015/run/apptests.json","w"),indent=1)
open("<WORK>/brain015/run/LEDGER.jsonl","a").write(json.dumps(dict(what="app tests on the repaired store",seconds=round(sum(x["seconds"] for x in out),1),cpu=None,failed=any(x["exit"]!=0 for x in out)))+"\n")

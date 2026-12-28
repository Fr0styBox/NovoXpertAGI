import sys; sys.path[:0]=["<WORK>/brain017/run"]
from common17 import *
G=load(BASE/"sealed/gold.json")["truth"]
for r in rows(HERE/"runs.jsonl"):
    if r["checker"]=="truthful" and r["first"]=="rank" and r["second"] is None and r["grade"]!="right":
        a=r["arms"]["R"]; t={str(j):v for j,v in enumerate(G[r["episode"]])}
        print(r["episode"],r["grade"],r["slots"],{j:("right" if t[j]==v else "WRONG",a["flags"].get(j)) for j,v in a["lesson"].items()},a["status"],"candidate",list(a["candidate"]),"T flags",r["arms"]["T"]["flags"],r["arms"]["C"].get("stop"),r["arms"]["C"]["status"])

"""One authorized request; inspect actual provider schema, never publish or ingest."""
import json,re,sys
from pathlib import Path
from urllib.request import Request,urlopen
cfg=json.loads(Path("config/sources.json").read_text())
s=next(s for s in cfg["sources"] if s["id"]=="hoqueihub")
with urlopen(Request(s["standings_endpoint"] if "--standings" in sys.argv else s["endpoint"],headers={"Accept":"application/json","User-Agent":"OnaCodinenca-Marcador/0.1"}),timeout=30) as r:
    print("HTTP",r.status,"Content-Type",r.headers.get("Content-Type"),flush=True)
    raw=r.read(8_000_001)
if len(raw)>8_000_000: raise ValueError("Resposta superior a 8 MB")
obj=json.loads(raw)
# Only record structure and small safe examples of sporting fields.
safe=re.compile(r"^(id|name|team_?id|competition|category|group|status|date|time|datetime|start_?at|score|goals|points|rank|position|played|home_?score|away_?score|home_?goals|away_?goals|venue|pavilion|url|link|season|updated_?at|is_?played|finished|result|group_id|is_team|wins|draws|losses|goals_for|goals_against|goal_difference|won|lost|gf|ga|gd|pj|pg|pe|pp)$",re.I)
private=re.compile(r"player|referee|email|phone|address|birth|token|password|credential|coach|licen[cs]e",re.I)
def shape(x,depth=0,key=""):
    if depth>9:return type(x).__name__
    if isinstance(x,dict):return {k:shape(v,depth+1,k) for k,v in x.items() if not private.search(k)}
    if isinstance(x,list):
        samples=[]
        # Choose first, middle and last to expose varied match states.
        for i in sorted({0,len(x)//2,len(x)-1}) if x else []:
            samples.append(shape(x[i],depth+1,key))
        return {"_count":len(x),"_samples":samples}
    if x is None:return None
    if isinstance(x,(int,float,bool)):return x if safe.fullmatch(key) else type(x).__name__
    if isinstance(x,str):return x[:180] if safe.fullmatch(key) else "string"
    return type(x).__name__
report=shape(obj)
Path("hoqueihub-standings-schema.json" if "--standings" in sys.argv else "hoqueihub-schema.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
# Logs deliberately compact; the complete structural report is available as artifact.
print(json.dumps(report,ensure_ascii=False)[:35000])

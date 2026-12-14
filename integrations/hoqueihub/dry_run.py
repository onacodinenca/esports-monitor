"""Validate the full pipeline without modifying production state or sending alerts."""
import json, tempfile, shutil
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import monitor
source=next(x for x in monitor.read(monitor.ROOT/"config/sources.json")["sources"] if x["id"]=="hoqueihub")
source["full_standings_enabled"]=True
payload=monitor.fetch(source)
assert not payload.get("standings_error"),payload.get("standings_error")
assert payload.get("group_standings"),"Cap classificació completa"
print("DIAGNÒSTIC",json.dumps(payload["diagnostics"],ensure_ascii=False))
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    shutil.copytree(monitor.ROOT/"config",root/"config")
    (root/"data").mkdir()
    cfg=monitor.read(root/"config/sources.json")
    for s in cfg["sources"]:s["enabled"]=s["id"]=="hoqueihub"
    monitor.write(root/"config/sources.json",cfg)
    for name,obj in [("manual",[]),("overrides",[]),("state",{"matches":{},"standings":{},"incidents":{},"health":{}})]:
        monitor.write(root/("data/"+name+".json"),obj)
    with patch("monitor.fetch",return_value=payload):
        state=monitor.sync(root,notify=False)
    assert state["health"]["hoqueihub"]["status"]=="ok",state["health"]
    out=monitor.read(root/"public/api/v1/matches.json")
    assert out["matches"] and len({m["id"] for m in out["matches"]})==len(out["matches"])
    print("VALIDACIÓ COMPLETA",json.dumps({"partits":len(out["matches"]),"estats":dict(Counter(m["status"] for m in out["matches"])),"classificacions":len(out["standings"]),"grups_complets":len(out["group_standings"]),"files_classificacio":sum(len(g["rows"]) for g in out["group_standings"]),"incidencies":len(state["incidents"]),"equips_amb_partits":len({tid for m in out["matches"] for tid in m["local_team_ids"]})},ensure_ascii=False))
    for m in out["matches"]:
        if m["start_at"][:10] in ("2026-12-12","2026-12-13"):
            print(m["start_at"],m["home"],m["home_score"],"-",m["away_score"],m["away"],m["status"])
    shutil.copyfile(root/"public/api/v1/matches.json","hoqueihub-dry-run.json")

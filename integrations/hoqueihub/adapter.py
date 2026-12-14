"""Adapter for the authorized HoqueiHub public v1 JSON feed."""
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import Counter

TZ=ZoneInfo("Europe/Madrid")
STATUS={"played":"final","scheduled":"scheduled","postponed":"postponed","cancelled":"cancelled","canceled":"cancelled"}

def normalize(payload, source):
    labels=source["team_labels"]
    expected={int(i) for i in labels}
    teams=payload.get("teams")
    if not isinstance(teams,list) or payload.get("not_found") or {t["id"] for t in teams}!=expected or len(teams)!=len(expected):
        raise ValueError("Cobertura dels 15 equips incompleta")
    records={}; standings=[]; missing_time=[]; incomplete_standings=[]
    counts=Counter()
    for team in teams:
        tid=team["id"]; label=labels[str(tid)]
        if team["season"]!="Temporada "+source["season"]: raise ValueError("Temporada inesperada")
        if not isinstance(team["matches"],list): raise ValueError("Partits no disponibles")
        positions=set()
        for m in team["matches"]:
            side="home" if m["is_home"] is True else "away" if m["is_home"] is False else None
            if side is None: raise ValueError("is_home invàlid")
            rank=m.get(side+"_position"); points=m.get(side+"_points")
            url=m.get("standings_url")
            if type(rank) is int and rank>0 and type(points) is int:
                positions.add((rank,points,m["competition"].strip(),m.get("group") or "",url or ""))
            status=STATUS.get(m["status"])
            if status is None: raise ValueError("Estat HoqueiHub desconegut: "+str(m["status"]))
            counts[m["status"]]+=1
            if not m.get("date") or not m.get("time"):
                missing_time.append(m["id"]); continue
            start=datetime.fromisoformat(m["date"]+"T"+m["time"])
            if start.tzinfo is None: start=start.replace(tzinfo=TZ)
            if type(m["id"]) is not int or m["id"]<=0: raise ValueError("ID invàlid")
            ident="hh:"+str(m["id"])
            scores=(m.get("home_score"),m.get("away_score"))
            if status=="final" and any(type(x) is not int or x<0 for x in scores): raise ValueError("Resultat jugat sense marcador vàlid")
            if status!="final" and any(x is not None for x in scores): raise ValueError("Resultat no definitiu amb marcador")
            row={"id":ident,"sport":"Hoquei","club":"CHP Sant Feliu","competition":m["competition"].strip(),"group":m.get("group") or "","group_id":m.get("group_id"),
                 "home":m["home"],"away":m["away"],"local_side":side,"local_team_ids":[tid],"senior":tid in source["senior_team_ids"],
                 "start_at":start.isoformat(),"status":status,"home_score":scores[0],"away_score":scores[1],"source_url":m["url"],
                 "venue":m.get("venue"),"matchday":m.get("matchday"),"team_labels":{side:label}}
            if ident in records:
                prev=records[ident]
                for k in ("home","away","start_at","status","home_score","away_score","competition","group_id"):
                    if prev[k]!=row[k]: raise ValueError("Partit duplicat contradictori: "+ident)
                if side in prev["team_labels"]: raise ValueError("Equip duplicat: "+ident)
                prev["team_labels"][side]=label; prev["local_team_ids"].append(tid); prev["senior"]|=row["senior"]
                prev["local_side"]="home" if "home" in prev["team_labels"] else "away"
            else: records[ident]=row
        # The feed exposes current position/points, not played games or the full table.
        # Publish only a consistent snapshot; never infer rank from results.
        if len(positions)==1:
            rank,points,competition,group,url=positions.pop()
            standings.append({"id":"hh-team:"+str(tid),"sport":"Hoquei","team":"CHP Sant Feliu · "+label,"competition":competition,
                              "group":group,"rank":rank,"points":points,"played":None,"source_url":url})
        else: incomplete_standings.append(tid)
    for row in records.values():
        for side,label in row["team_labels"].items(): row[side]="CHP Sant Feliu · "+label
    if missing_time: print("Partits sense data/hora (no publicats):",sorted(set(missing_time)))
    if incomplete_standings: print("Equips sense classificació coherent (no publicada):",incomplete_standings)
    if not records: raise ValueError("Cap partit normalitzable")
    return {"matches":list(records.values()),"standings":standings,"diagnostics":{"team_count":len(teams),"statuses":dict(counts),"missing_time_ids":sorted(set(missing_time)),"incomplete_standings":incomplete_standings}}

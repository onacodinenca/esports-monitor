"""Full HoqueiHub group tables, using the provider's actual v1 schema."""
def normalize_standings(payload,source):
    labels=source["team_labels"]; expected={int(x) for x in labels}
    teams=payload.get("teams")
    if not isinstance(teams,list) or payload.get("not_found") or len(teams)!=len(expected) or {t["id"] for t in teams}!=expected:
        raise ValueError("Cobertura incompleta de classificacions")
    groups={}; local={}
    for team in teams:
        tid=team["id"]
        if team["season"]!="Temporada "+source["season"]: raise ValueError("Temporada inesperada")
        if not isinstance(team["standings"],list): raise ValueError("Classificacions invàlides")
        for group in team["standings"]:
            gid=group["group_id"]
            if type(gid) is not int or gid<=0: raise ValueError("Identificador de grup invàlid")
            rows=[]; ids=set(); found=0
            for raw in group["rows"]:
                rid=raw["team_id"]
                if type(rid) is not int or rid in ids: raise ValueError("Equip duplicat o invàlid")
                ids.add(rid)
                if raw["is_team"] is True:
                    if rid!=tid: raise ValueError("Fila local incoherent")
                    found+=1
                values={k:raw[k] for k in ("position","played","won","drawn","lost","goals_for","goals_against","goal_difference","points")}
                if any(type(v) is not int for v in values.values()) or values["position"]<1 or any(values[k]<0 for k in ("played","won","drawn","lost","goals_for","goals_against")):
                    raise ValueError("Valors de classificació invàlids")
                name=raw["team"]
                if not isinstance(name,str) or not name.strip(): raise ValueError("Nom d'equip invàlid")
                row={"team_id":rid,"team":"CHP Sant Feliu · "+labels[str(rid)] if rid in expected else name.strip(),"is_local":rid in expected,**values}
                rows.append(row)
                if rid==tid:
                    local[(gid,tid)]={"id":f"hh-team:{gid}:{tid}","sport":"Hoquei","team":row["team"],"competition":group["competition"].strip(),"group":group["group"],"group_id":gid,"rank":row["position"],"played":row["played"],"points":row["points"],"source_url":group["standings_url"]}
            if found!=1: raise ValueError("No s'ha identificat la fila de l'equip")
            rows.sort(key=lambda r:r["position"])
            normalized={"id":f"hh-group:{gid}","group_id":gid,"sport":"Hoquei","competition":group["competition"].strip(),"group":group["group"],"source_name":source["name"],"source_url":group["standings_url"],"source":source["id"],"rows":rows}
            if gid in groups and groups[gid]!=normalized: raise ValueError("Classificacions duplicades contradictòries")
            groups[gid]=normalized
    if not groups or {tid for _,tid in local}!=expected: raise ValueError("Falten classificacions d'equips")
    return {"standings":list(local.values()),"group_standings":list(groups.values())}

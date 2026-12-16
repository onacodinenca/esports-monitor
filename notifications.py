"""Versioned, public-safe sports notification contract. No delivery or credentials."""
import json,re
from datetime import datetime,timedelta
from pathlib import Path
from monitor import ROOT,read,write,dt

# Own IDs, deliberately independent of competition and provider labels.
# Seasonal roster identity; successors require explicit editorial approval.
TEAM_KEYS={
 '24341':'senior_m_a','24377':'senior_f_a','25323':'senior_f_b','25350':'senior_m_b',
 '26660':'veterans','25431':'junior','25575':'juvenil_a','25562':'juvenil_b',
 '25834':'fem17_a','25833':'fem17_b','25643':'alevi','26061':'benjami_a',
 '26046':'benjami_b','26080':'prebenjami_a','26141':'prebenjami_b'}
ALLOWED={'hoqueihub'}
def catalog(cfg):
    source=next(s for s in cfg['sources'] if s['id']=='hoqueihub')
    if source['season']!='2026/27' or set(source['team_labels'])!=set(TEAM_KEYS):
        raise ValueError('Cal validar el catàleg de la nova temporada')
    result=[]
    for provider,key in TEAM_KEYS.items():
        ident='chp_sfc_2026_27_'+key
        result.append(dict(id=ident,club_id='chp_sfc',club='CHP Sant Feliu',sport='Hoquei',
          label=source['team_labels'][provider],season=source['season'],
          senior=int(provider) in source['senior_team_ids'],provider_ids={'hoqueihub':[int(provider)]},
          topic='equip_'+ident,successor=None))
    return result

def projection(row,mapping):
    if row.get('source') not in ALLOWED or row.get('internal_only') is True: return None
    ids=sorted({mapping[str(x)] for x in row['local_team_ids']})
    if not ids: raise ValueError('Partit sense equip canònic')
    # Preserve the initial provider fixture identity across changes; future adapters
    # must explicitly reconcile aliases before emitting notifications.
    if not re.fullmatch(r'hh:[0-9]+',row['id']): raise ValueError('ID de partit inesperat')
    ident='match_hh_'+row['id'][3:]
    return dict(id=ident,provider_match_id=row['id'],team_ids=ids,
        start_at=row['start_at'],status=row['status'],home=row['home'],away=row['away'],
        home_score=row['home_score'],away_score=row['away_score'],sport=row['sport'],
        competition=row['competition'],source=row['source'],source_url=row['source_url'])

def transition(old,new):
    a,b=old['status'],new['status']
    if b=='final':
        if a!='final': return 'result_final'
        if (old['home_score'],old['away_score'])!=(new['home_score'],new['away_score']): return 'result_corrected'
        return None
    if a=='final': return None
    if b=='postponed' and a!=b: return 'postponed'
    if b=='cancelled' and a!=b: return 'cancelled'
    if b=='scheduled' and (a in ('postponed','cancelled') or dt(old['start_at'])!=dt(new['start_at'])): return 'schedule_changed'
    return None

def generate(payload,cfg,previous):
    teams=catalog(cfg)
    mapping={str(t['provider_ids']['hoqueihub'][0]):t['id'] for t in teams}
    now=dt(payload['generated_at'])
    last=payload.get('source_updates',{}).get('hoqueihub')
    fresh=bool(last and dt(last)==now)
    state=previous or {'observed':{},'events':[],'last_success':None}
    observed=dict(state['observed'])
    events=list(state['events'])
    rows=[]
    for row in payload['matches']:
        new=projection(row,mapping)
        if new is None: continue
        rows.append(dict(row,canonical_match_id=new['id'],canonical_team_ids=new['team_ids']))
        if not fresh: continue
        prev=observed.get(new['id'])
        revision=prev['revision'] if prev else 0
        # First sighting is always silent, including previously played matches.
        if prev:
            if prev['snapshot']['team_ids']!=new['team_ids']: raise ValueError('Identitat de partit canviada')
            kind=transition(prev['snapshot'],new)
            if kind:
                revision+=1
                events.append(dict(id=f"{new['id']}:{kind}:{revision}",type=kind,match_id=new['id'],
                    team_ids=new['team_ids'],version=revision,at=now.isoformat(),source=new['source'],
                    match=new,previous_start_at=prev['snapshot']['start_at']))
        observed[new['id']]={'revision':revision,'snapshot':new}
    if not fresh and not state['last_success']:
        raise ValueError('Primera importació sense font validada')
    if fresh and not rows: raise ValueError('Cap partit autoritzat')
    events=[e for e in events if dt(e['at'])>=now-timedelta(days=14)]
    if len({e['id'] for e in events})!=len(events): raise ValueError('Esdeveniments duplicats')
    common=dict(schema_version=1,generated_at=payload['generated_at'],source_updated_at=last)
    # No experimental/manual rows in this app-specific feed. Keep original web feed intact.
    app_matches=dict(common,matches=rows)
    return dict(observed=observed,events=events,last_success=last if fresh else state['last_success']),dict(common,teams=teams),dict(common,events=events,retention_days=14),app_matches

def main(root=ROOT):
    out=root/'public/api/v1'
    path=root/'data/notification-state.json'
    previous=read(path) if path.exists() else None
    state,teams,events,matches=generate(read(out/'matches.json'),read(root/'config/sources.json'),previous)
    write(path,state)
    write(out/'teams.json',teams)
    write(out/'events.json',events)
    write(out/'app-matches.json',matches)
    print(f"{len(teams['teams'])} equips; {len(matches['matches'])} partits; {len(events['events'])} esdeveniments")
if __name__=='__main__': main()

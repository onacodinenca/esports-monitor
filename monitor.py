"""Marcador codinenc: safe-by-default ingestion, state, export and error-only alerts."""
import argparse, csv, io, json, os, re, sys, tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parent
STATUSES = {'scheduled','final','postponed','cancelled'}
SPORTS = {'Futbol','Hoquei','Bàsquet','Futbol sala','Altres'}
ID = re.compile(r'^[A-Za-z0-9._:-]{1,120}$')

def read(path): return json.loads(path.read_text(encoding='utf-8'))
def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as f:
        json.dump(obj,f,ensure_ascii=False,indent=2); f.write('\n'); tmp=f.name
    os.replace(tmp,path)
def now_iso(now): return now.isoformat(timespec='seconds')
def dt(s):
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    if t.utcoffset() is None: raise ValueError('Data sense fus horari')
    return t

def clean_text(v, label):
    if not isinstance(v,str) or not v.strip() or len(v)>200: raise ValueError(label)
    return v.strip()

def url_ok(v): return isinstance(v,str) and urlparse(v).scheme=='https' and bool(urlparse(v).hostname)

def match(row, source):
    if not isinstance(row,dict): raise ValueError('Partit invàlid')
    ident=row.get('id'); sport=row.get('sport',source.get('sport')); status=row.get('status')
    if not isinstance(ident,str) or not ID.fullmatch(ident) or sport not in SPORTS or status not in STATUSES: raise ValueError('ID, esport o estat invàlid')
    if source.get('sport') and sport!=source['sport']: raise ValueError('Esport inesperat')
    start=dt(row['start_at']); end=dt(row['expected_end_at']) if row.get('expected_end_at') else start+timedelta(hours=2)
    if end<start: raise ValueError('Hora final anterior a inici')
    scores=[row.get('home_score'),row.get('away_score')]
    if status=='final':
        if any(type(x) is not int or x<0 or x>999 for x in scores): raise ValueError('Marcador final invàlid')
    elif any(x is not None for x in scores): raise ValueError('Marcador no final')
    side=row.get('local_side')
    if side not in ('home','away'): raise ValueError('Falta identificar equip codinenc')
    ref=row.get('source_url') or source.get('reference') or ''
    if ref and not url_ok(ref): raise ValueError('URL de font invàlida')
    return {'id':ident,'sport':sport,'club':clean_text(row['club'],'Club'),'competition':clean_text(row['competition'],'Competició'),'home':clean_text(row['home'],'Local'),'away':clean_text(row['away'],'Visitant'),'local_side':side,'senior':row.get('senior') is True,'start_at':now_iso(start),'expected_end_at':now_iso(end),'status':status,'home_score':scores[0],'away_score':scores[1],'source':source['id'],'source_name':source['name'],'source_url':ref,
            'venue':clean_text(row['venue'],'Pavelló') if row.get('venue') else None,
            'group':row.get('group') or None,'group_id':row.get('group_id'),'matchday':row.get('matchday'),
            'local_team_ids':row.get('local_team_ids',[]),'team_labels':row.get('team_labels',{})}

def standing(row,source):
    if not isinstance(row,dict): raise ValueError('Classificació invàlida')
    ident=row.get('id'); sport=row.get('sport',source.get('sport'))
    if not isinstance(ident,str) or not ID.fullmatch(ident) or sport not in SPORTS or (source.get('sport') and sport!=source['sport']): raise ValueError('Classificació: ID/esport')
    rank=row['rank']; played=row.get('played'); points=row['points']
    if type(rank) is not int or rank<1 or (played is not None and (type(played) is not int or played<0)) or type(points) is not int: raise ValueError('Classificació: valors')
    ref=row.get('source_url') or source.get('reference') or ''
    if ref and not url_ok(ref): raise ValueError('URL invàlida')
    return {'id':ident,'sport':sport,'team':clean_text(row['team'],'Equip'),'competition':clean_text(row['competition'],'Competició'),'rank':rank,'played':played,'points':points,'source_name':source['name'],'source_url':ref,'source':source['id'],'group':row.get('group') or None,'group_id':row.get('group_id')}

def fetch(source):
    # Only use a negotiated endpoint. No scraping or bypass of restrictions.
    endpoint=source.get('endpoint','')
    if not url_ok(endpoint) or source.get('format') not in ('normalized-json','hoqueihub-v1'): raise ValueError('Endpoint JSON autoritzat no configurat')
    req=Request(endpoint,headers={'User-Agent':'OnaCodinenca-Marcador/0.1','Accept':'application/json'})
    with urlopen(req,timeout=20) as res:
        if not url_ok(res.geturl()): raise ValueError('Redirecció no HTTPS')
        limit=8_000_000 if source.get('format')=='hoqueihub-v1' else 2_000_000
        raw=res.read(limit+1)
    if len(raw)>limit: raise ValueError('Resposta massa gran')
    obj=json.loads(raw)
    if source.get('format')=='hoqueihub-v1':
        from integrations.hoqueihub.adapter import normalize
        obj=normalize(obj,source)
        if source.get('full_standings_enabled'):
            try:
                from integrations.hoqueihub.standings import normalize_standings
                endpoint=source['standings_endpoint']
                if not url_ok(endpoint): raise ValueError('URL de classificacions invàlida')
                with urlopen(Request(endpoint,headers={'User-Agent':'OnaCodinenca-Marcador/0.1','Accept':'application/json'}),timeout=20) as res:
                    if not url_ok(res.geturl()): raise ValueError('Redirecció no HTTPS')
                    raw=res.read(8_000_001)
                if len(raw)>8_000_000: raise ValueError('Resposta massa gran')
                obj.update(normalize_standings(json.loads(raw),source))
            except Exception as exc:
                obj['standings_error']=type(exc).__name__
    if not isinstance(obj,dict) or not isinstance(obj.get('matches'),list) or not isinstance(obj.get('standings',[]),list): raise ValueError('Format de resposta inesperat')
    return obj

def telegram(message):
    token=os.environ.get('TELEGRAM_BOT_TOKEN'); chat=os.environ.get('TELEGRAM_CHAT_ID')
    if not token or not chat: return False
    try:
        from urllib.parse import urlencode
        req=Request(f'https://api.telegram.org/bot{token}/sendMessage',data=urlencode({'chat_id':chat,'text':message}).encode())
        with urlopen(req,timeout=15) as res: return json.load(res).get('ok') is True
    except Exception:
        print('No s’ha pogut enviar l’avís de Telegram',file=sys.stderr); return False

def sync(root=ROOT, now=None, network=True, notify=True):
    now=now or datetime.now(timezone.utc); cfg=read(root/'config/sources.json'); state=read(root/'data/state.json'); old_inc=state.setdefault('incidents',{}); incidents={}; candidates={}; health=state.setdefault('health',{}); tables=state.setdefault('standings',{}); changed=False
    def issue(key, message):
        prior=old_inc.get(key,{})
        incidents[key]={'message':message,'opened_at':prior.get('opened_at',now_iso(now)),'sent':prior.get('sent',False)}
    # Retain previously observed fixtures: a short rolling source feed must not erase history.
    stored=state.setdefault('matches',{})
    groups=state.setdefault('group_standings',{})
    for source in cfg['sources']:
        sid=source['id']; h=health.setdefault(sid,{'failures':0})
        if not source['enabled']:
            h['status']='disabled'; continue
        if not network:
            if h.get('status')=='error' and h['failures']>=cfg['failure_threshold']: issue('source:'+sid,f"{source['name']}: {h['failures']} consultes fallides seguides.")
            continue
        try:
            payload=fetch(source); rows=[match(x,source) for x in payload['matches']]; st=[standing(x,source) for x in payload.get('standings',[])]
            if len({x['id'] for x in rows})!=len(rows): raise ValueError('IDs duplicats')
            if not rows and not payload.get('empty_ok',False): raise ValueError('Resposta buida no confirmada')
            for row in rows: candidates.setdefault(row['id'],[]).append(row)
            if 'standings' in payload and not (payload.get('standings_error') and any(v['source']==sid for v in tables.values())):
                for key in list(tables):
                    if tables[key]['source']==sid: del tables[key]
                for row in st: tables[f'{sid}:{row["id"]}']=row
            if 'group_standings' in payload:
                for key in list(groups):
                    if groups[key]['source']==sid: del groups[key]
                for group in payload['group_standings']: groups[group['id']]=group
                h.update(standings_failures=0,standings_last_success=now_iso(now))
            elif payload.get('standings_error'):
                h['standings_failures']=h.get('standings_failures',0)+1
                if h['standings_failures']>=cfg['failure_threshold']: issue('standings:'+sid,f"{source['name']}: classificacions no actualitzades.")
            h.update(status='ok',failures=0,last_success=now_iso(now))
            if 'diagnostics' in payload: h['diagnostics']=payload['diagnostics']
        except Exception as e:
            h.update(status='error',failures=h.get('failures',0)+1)
            print(f'{sid}: {type(e).__name__}',file=sys.stderr)
            if h['failures']>=cfg['failure_threshold']: issue('source:'+sid,f"{source['name']}: {h['failures']} consultes fallides seguides.")
    # Manual entries supply fixtures until providers agree on access. Corrections always win.
    manual_source={'id':'manual','name':'Redacció d’Ona Codinenca'}
    for row in read(root/'data/manual.json'):
        m=match(row,manual_source); candidates.setdefault(m['id'],[]).append(m)
    overrides={}
    for row in read(root/'data/overrides.json'):
        m=match(row,manual_source); overrides[m['id']]=m
    for ident, rows in candidates.items():
        if ident in overrides: continue
        finals=[r for r in rows if r['status']=='final']; scores={(r['home_score'],r['away_score']) for r in finals}
        if len(scores)>1:
            issue('conflict:'+ident,f"Marcadors contradictoris: {rows[0]['home']} – {rows[0]['away']}."); stored.setdefault(ident,rows[0]); continue
        selected=finals[0] if finals else rows[0]
        # Never regress a previously published final to scheduled on a stale feed.
        previous=stored.get(ident)
        if previous and previous['status']=='final' and selected['status']=='scheduled': continue
        if previous and previous['status']=='final' and selected['status']=='final' and (previous['home_score'],previous['away_score'])!=(selected['home_score'],selected['away_score']):
            issue('conflict:'+ident,f"Canvi de marcador publicat: {selected['home']} – {selected['away']}."); continue
        stored[ident]=selected
    # Keep unresolved conflicts through runs without a fresh observation, until manual correction.
    for key, old in old_inc.items():
        if key.startswith('conflict:') and key[9:] not in overrides and key not in incidents:
            issue(key,old['message'])
    stored.update(overrides)
    late_by_source={s['id']:s.get('late_hours',cfg['late_hours']) for s in cfg['sources']}
    for ident,m in stored.items():
        if m['status']=='scheduled' and now>dt(m['expected_end_at'])+timedelta(hours=late_by_source.get(m['source'],cfg['late_hours']))): issue('late:'+ident,f"Resultat pendent: {m['home']} – {m['away']} ({m['competition']}).")
    state['incidents']=incidents; state['last_run']=now_iso(now)
    for key, item in incidents.items():
        if notify and not item['sent']:
            item['sent']=telegram('⚠️ Marcador codinenc · incidència\n'+item['message'])
    write(root/'data/state.json',state)
    export(root,state,now)
    return state

def export(root,state,now):
    # Only public, validated data; no internal logs, tokens, incident keys or demo records.
    conflicts={k[9:] for k in state['incidents'] if k.startswith('conflict:')}
    rows=sorted((m for m in state['matches'].values() if m['id'] not in conflicts), key=lambda x:x['start_at'])
    payload={'schema_version':1,'generated_at':now_iso(now),'timezone':'Europe/Madrid','matches':rows,'standings':list(state['standings'].values()),'group_standings':list(state.get('group_standings',{}).values()),'source_updates':{k:v.get('last_success') for k,v in state['health'].items() if v.get('last_success')}}
    write(root/'public/api/v1/matches.json',payload)
    return payload

def main():
    p=argparse.ArgumentParser(); p.add_argument('--offline',action='store_true'); p.add_argument('--no-alerts',action='store_true'); a=p.parse_args()
    s=sync(network=not a.offline,notify=not a.no_alerts); print(f"{len(s['matches'])} partits; {len(s['incidents'])} incidències")
if __name__=='__main__': main()

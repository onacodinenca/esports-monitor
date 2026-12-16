import unittest,copy
from datetime import datetime,timedelta,timezone
from notifications import generate,TEAM_KEYS
from monitor import ROOT,read
CFG=read(ROOT/'config/sources.json')
BASE=datetime(2026,12,16,16,tzinfo=timezone.utc)
def row(**kw):
    d=dict(id='hh:1',source='hoqueihub',local_team_ids=[24341,24377],start_at='2026-12-19T15:00:00+00:00',status='scheduled',home='CHP A',away='CHP B',home_score=None,away_score=None,sport='Hoquei',competition='Prova',source_url='https://hoqueihub.cat/')
    d.update(kw);return d
def run(rows,prev=None,days=0,fresh=True):
    now=(BASE+timedelta(days=days)).isoformat()
    return generate(dict(generated_at=now,source_updates={'hoqueihub':now if fresh else BASE.isoformat()},matches=rows),CFG,prev)
class TestNotifications(unittest.TestCase):
    def test_baseline_and_catalog(self):
        s,t,e,m=run([row(status='final',home_score=2,away_score=1)])
        self.assertEqual(len(t['teams']),15)
        self.assertEqual(len({x['id'] for x in t['teams']}),15)
        self.assertFalse(e['events'])
        self.assertEqual(len(m['matches'][0]['canonical_team_ids']),2)
        self.assertIn('chp_sfc_2026_27_prebenjami_a',[x['id'] for x in t['teams']])
    def test_result_and_dedup(self):
        s,*_=run([row()])
        final=row(status='final',home_score=2,away_score=1)
        s,_,e,_=run([final],s,1)
        self.assertEqual(e['events'][0]['type'],'result_final')
        self.assertEqual(len(e['events'][0]['team_ids']),2)
        self.assertEqual(len(run([final],s,2)[2]['events']),1)
        correction=row(status='final',home_score=3,away_score=1)
        s,_,e,_=run([correction],s,3)
        self.assertEqual([x['type'] for x in e['events']],['result_final','result_corrected'])
        self.assertEqual([x['version'] for x in e['events']],[1,2])
    def test_schedule_and_postpone(self):
        s,*_=run([row()])
        changed=row(start_at='2026-12-20T15:00:00+00:00')
        s,_,e,_=run([changed],s,1)
        self.assertEqual(e['events'][-1]['type'],'schedule_changed')
        postponed=dict(changed,status='postponed')
        s,_,e,_=run([postponed],s,2)
        self.assertEqual(e['events'][-1]['type'],'postponed')
        self.assertEqual(run([changed],s,3)[2]['events'][-1]['type'],'schedule_changed')
    def test_stale_source(self):
        s,*_=run([row()])
        final=row(status='final',home_score=2,away_score=0)
        s2,_,e,_=run([final],s,1,False)
        self.assertFalse(e['events']);self.assertEqual(s2['observed'],s['observed'])
        self.assertEqual(run([final],s2,2)[2]['events'][0]['type'],'result_final')
    def test_manual_never_published(self):
        s,*_=run([row()])
        _,_,e,m=run([row(),row(id='other:1',source='manual'),row(id='hh:2',internal_only=True)],s,1)
        self.assertEqual(len(m['matches']),1);self.assertFalse(e['events'])
    def test_new_final_silent(self):
        s,*_=run([row()])
        self.assertFalse(run([row(),row(id='hh:2',status='final',home_score=1,away_score=1)],s,1)[2]['events'])
    def test_retention(self):
        s,*_=run([row()])
        final=row(status='final',home_score=2,away_score=1)
        s,*_=run([final],s,1)
        self.assertFalse(run([final],s,16)[2]['events'])
    def test_invalid_identity(self):
        s,*_=run([row()])
        with self.assertRaises(ValueError):run([row(local_team_ids=[24341])],s,1)
    def test_initial_failed_fetch(self):
        with self.assertRaises(ValueError):run([row()],days=1,fresh=False)

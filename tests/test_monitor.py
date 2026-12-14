import json, tempfile, unittest, shutil
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
from monitor import ROOT, sync, read, write, match
NOW=datetime(2026,12,13,22,tzinfo=timezone.utc)
BASE={'id':'test-1','sport':'Futbol','club':'Club de prova','competition':'Sènior de prova','home':'Local de prova','away':'Visitant de prova','local_side':'home','senior':True,'start_at':'2026-12-12T18:00:00+01:00','status':'scheduled','home_score':None,'away_score':None}
class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for f in ('config','data'): shutil.copytree(ROOT/f,self.root/f)
        self.enable()
        write(self.root/'data/state.json',{'matches':{},'incidents':{},'health':{},'standings':{}})
        write(self.root/'data/manual.json',[]);write(self.root/'data/overrides.json',[])
    def tearDown(self): self.tmp.cleanup()
    def run_sync(self): return sync(self.root,now=NOW)
    def enable(self,*ids):
        p=self.root/'config/sources.json';cfg=read(p)
        for s in cfg['sources']: s['enabled']=s['id'] in ids
        write(p,cfg)
    @patch('monitor.telegram',return_value=True)
    def test_normal_result_no_alert(self,send):
        write(self.root/'data/manual.json',[dict(BASE,status='final',home_score=0,away_score=1)])
        state=self.run_sync();self.assertEqual(len(state['matches']),1);send.assert_not_called();self.assertEqual(read(self.root/'public/api/v1/matches.json')['matches'][0]['home_score'],0)
    @patch('monitor.telegram',return_value=True)
    def test_late_once_and_resolved_silently(self,send):
        write(self.root/'data/manual.json',[BASE]);self.run_sync();self.run_sync();self.assertEqual(send.call_count,1)
        write(self.root/'data/overrides.json',[dict(BASE,status='final',home_score=2,away_score=1)])
        self.assertFalse(self.run_sync()['incidents']);self.assertEqual(send.call_count,1)
    @patch('monitor.telegram',return_value=True)
    @patch('monitor.fetch',side_effect=TimeoutError)
    def test_source_error_threshold(self,fetch,send):
        self.enable('wanafutbol');self.run_sync();self.run_sync();send.assert_not_called();self.run_sync();self.run_sync();self.assertEqual(send.call_count,1)
    @patch('monitor.telegram',return_value=True)
    @patch('monitor.fetch')
    def test_conflict_not_public_and_manual_wins(self,fetch,send):
        self.enable('wanafutbol');write(self.root/'data/manual.json',[dict(BASE,status='final',home_score=2,away_score=0)])
        fetch.return_value={'matches':[dict(BASE,status='final',home_score=3,away_score=0)]}
        self.assertIn('conflict:test-1',self.run_sync()['incidents']);self.assertEqual(read(self.root/'public/api/v1/matches.json')['matches'],[])
        write(self.root/'data/overrides.json',[dict(BASE,status='final',home_score=2,away_score=0)]);self.assertFalse(self.run_sync()['incidents']);self.assertEqual(read(self.root/'public/api/v1/matches.json')['matches'][0]['home_score'],2)
    @patch('monitor.telegram')
    def test_postponed_silent(self,send):
        write(self.root/'data/manual.json',[dict(BASE,status='postponed')]);self.run_sync();send.assert_not_called()
    def test_reject_bad_score(self):
        with self.assertRaises(ValueError):match(dict(BASE,status='final',home_score=-1,away_score=2),{'id':'manual','name':'Redacció'})
    @patch('monitor.fetch')
    def test_disabled_no_network(self,fetch): self.run_sync();fetch.assert_not_called()
if __name__=='__main__':unittest.main()

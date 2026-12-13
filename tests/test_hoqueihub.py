import unittest
from integrations.hoqueihub.adapter import normalize
from monitor import match, standing
S={"id":"hoqueihub","name":"Dades de la FECAPA a través d'HoqueiHub","sport":"Hoquei","season":"2026/27","team_labels":{"1":"Juvenil A","2":"Juvenil B"},"senior_team_ids":[]}
M={"id":123,"date":"2026-12-13","time":"17:15","status":"played","competition":"JUVENIL OR","group":"Grup 1","home":"Sant Feliu A","away":"Sant Feliu B","home_score":0,"away_score":2,"is_home":True,"home_position":1,"home_points":10,"away_position":2,"away_points":9,"url":"https://hoqueihub.cat/match/123","standings_url":"https://hoqueihub.cat/standings/123","venue":"Pavelló","matchday":4}
def payload(a=None,b=None):return {"teams":[{"id":1,"season":"Temporada 2026/27","matches":[a or M]},{"id":2,"season":"Temporada 2026/27","matches":[b or dict(M,is_home=False)]}],"not_found":[]}
class HoqueiHubTests(unittest.TestCase):
    def test_derby_deduplicated(self):
        p=normalize(payload(),S);self.assertEqual(len(p["matches"]),1)
        m=match(p["matches"][0],S);self.assertEqual(m["id"],"hh:123");self.assertEqual(m["home_score"],0);self.assertEqual(m["away_score"],2);self.assertEqual(m["team_labels"],{"home":"Juvenil A","away":"Juvenil B"});self.assertEqual(m["venue"],"Pavelló");self.assertIn("+01:00",m["start_at"])
        self.assertEqual(len(p["standings"]),2);self.assertIsNone(standing(p["standings"][0],S)["played"])
    def test_conflict(self):
        with self.assertRaises(ValueError):normalize(payload(b=dict(M,is_home=False,away_score=1)),S)
    def test_scheduled_no_score(self):
        m=dict(M,status="scheduled",home_score=None,away_score=None)
        r=normalize(payload(a=m,b=dict(m,is_home=False)),S)["matches"][0];self.assertEqual(r["status"],"scheduled");self.assertIsNone(r["home_score"])
    def test_missing_teams(self):
        p=payload();p["teams"].pop()
        with self.assertRaises(ValueError):normalize(p,S)
    def test_unknown_status(self):
        with self.assertRaises(ValueError):normalize(payload(a=dict(M,status="unknown")),S)
    def test_played_without_score(self):
        with self.assertRaises(ValueError):normalize(payload(a=dict(M,home_score=None)),S)
if __name__=="__main__":unittest.main()

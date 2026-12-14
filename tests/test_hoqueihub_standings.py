import unittest
from integrations.hoqueihub.standings import normalize_standings
S={"id":"hoqueihub","name":"Dades de la FECAPA a través d'HoqueiHub","season":"2026/27","team_labels":{"1":"Juvenil A","2":"Juvenil B"}}
def payload():
    rows=[dict(team_id=i,team="Equip "+str(i),position=i,played=2,won=1,drawn=0,lost=1,goals_for=3,goals_against=3,goal_difference=0,points=3) for i in [1,2,3]]
    return {"teams":[{"id":i,"season":"Temporada 2026/27","standings":[{"group_id":123,"competition":"Juvenil","group":"Grup 1","standings_url":"https://hoqueihub.cat/standings/123","rows":[dict(r,is_team=r["team_id"]==i) for r in rows]}]} for i in [1,2]],"not_found":[]}
class FullStandingsTests(unittest.TestCase):
    def test_group_dedup(self):
        p=normalize_standings(payload(),S)
        self.assertEqual(len(p["group_standings"]),1)
        self.assertEqual(len(p["standings"]),2)
        self.assertEqual([r["is_local"] for r in p["group_standings"][0]["rows"]],[True,True,False])
        self.assertEqual(p["standings"][0]["played"],2)
    def test_missing_local(self):
        p=payload();p["teams"][0]["standings"][0]["rows"][0]["is_team"]=False
        with self.assertRaises(ValueError):normalize_standings(p,S)
    def test_conflict(self):
        p=payload();p["teams"][1]["standings"][0]["rows"][0]["points"]=99
        with self.assertRaises(ValueError):normalize_standings(p,S)

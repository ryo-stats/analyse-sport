"""Tests de bout en bout sans réseau : les réponses des API sont simulées.

Lancer : python -m unittest discover -s tests -v
"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import app  # noqa: E402

NOW = dt.datetime(2026, 10, 11, 14, 0, tzinfo=app.PARIS)


def skater(pid, first, last, pos, gp, g, a):
    return dict(playerId=pid, firstName={"default": first}, lastName={"default": last},
                positionCode=pos, gamesPlayed=gp, goals=g, assists=a)


def goalie(pid, first, last, gs, sv):
    return dict(playerId=pid, firstName={"default": first}, lastName={"default": last},
                gamesPlayed=gs, gamesStarted=gs, savePercentage=sv)


CLUB = {
    ("WSH", 20262027): dict(skaters=[skater(1, "Tom", "Wilson", "R", 4, 2, 3), skater(2, "Jakob", "Chychrun", "D", 4, 1, 2),
                                     skater(3, "Blessé", "Absent", "C", 2, 1, 0)],
                            goalies=[goalie(10, "Logan", "Thompson", 3, .929), goalie(11, "Charlie", "Lindgren", 1, .931),
                                     goalie(12, "Gardien", "Blessé", 5, .935)]),
    ("WSH", 20252026): dict(skaters=[skater(1, "Tom", "Wilson", "R", 72, 30, 32), skater(2, "Jakob", "Chychrun", "D", 80, 26, 34)]),
    ("SEA", 20262027): dict(skaters=[skater(4, "Jared", "McCann", "L", 5, 1, 5), skater(5, "Mackie", "Samoskevich", "R", 4, 3, 0)],
                            goalies=[goalie(20, "Philipp", "Grubauer", 2, .917), goalie(21, "Joey", "Daccord", 3, .911)]),
    ("SEA", 20252026): dict(skaters=[skater(4, "Jared", "McCann", "L", 52, 20, 20)]),
}


# effectifs ESPN simulés : (id, nom, poste, matchs, minutes, buts, passes) ; Liverpool n'a pas d'effectif
# (ESPN ne répond pas) pour vérifier le repli sur le top des buteurs du championnat
SQUAD = {
    "382": [("m1", "Erling Haaland", "F", 5, 430, 5, 0), ("m2", "Phil Foden", "M", 5, 380, 1, 3),
            ("m3", "Ruben Dias", "D", 5, 450, 0, 0), ("m4", "Rayan Cherki", "M", 3, 120, 0, 1),
            ("m0", "Ederson", "G", 5, 450, 0, 0)],
}


def espn_soccer_event(eid, date, state, completed, home, away, odds=None):
    def comp(side, t):
        return dict(homeAway=side, team=dict(id=t[0], displayName=t[1], shortDisplayName=t[1]),
                    score=t[2], form="WDWWL")
    return dict(id=eid, date=date, status=dict(type=dict(state=state, completed=completed)),
                competitions=[dict(competitors=[comp("home", home), comp("away", away)], odds=odds or [])])


def fake_get_json(url, params=None):
    p = params or {}
    if "soccer/eng.1/teams/" in url and "/schedule?season=" in url:     # calendrier d'un club (Elo maison)
        start, tid = int(url.split("season=")[1]), url.split("/teams/")[1].split("/")[0]
        return dict(events=[e for e in season_events(start, 40 if start == 2026 else None)
                            if tid in [c["team"]["id"] for c in e["competitions"][0]["competitors"]]])
    if "soccer/eng.1/scoreboard" in url:
        if p.get("dates") == "20261011":
            odds = [None, dict(provider=dict(name="ESPN BET"), overUnder=2.5,
                               moneyline=dict(home=dict(close=dict(odds="+230")), away=dict(close=dict(odds="+105"))),
                               drawOdds=dict(moneyLine=275))]
            return dict(events=[espn_soccer_event("401", "2026-10-11T15:30Z", "pre", False,
                                                  ("364", "Liverpool", "0"), ("382", "Man City", "0"), odds)])
        if p.get("dates") == "20261010":
            return dict(events=[espn_soccer_event("900", "2026-10-10T14:00Z", "post", True,
                                                  ("359", "Arsenal", "2"), ("363", "Chelsea", "1"))])
        return dict(events=[])
    if "/scoreboard" in url and "soccer" in url:
        return dict(events=[])
    if "soccer/eng.1/standings" in url:
        def entry(tid, rank, gp, gf, ga, pts):
            return dict(team=dict(id=tid), stats=[dict(name="rank", value=rank), dict(name="gamesPlayed", value=gp),
                                                  dict(name="pointsFor", value=gf), dict(name="pointsAgainst", value=ga),
                                                  dict(name="points", value=pts)])
        return dict(children=[dict(standings=dict(entries=[entry("382", 1, 5, 13, 5, 15), entry("364", 7, 5, 7, 4, 9)]))])
    if "soccer/eng.1/statistics" in url:
        def lead(pid, name, tid, val):
            return dict(value=val, athlete=dict(id=pid, displayName=name, team=dict(id=tid)))
        return dict(stats=[dict(name="goalsLeaders", leaders=[lead("a1", "Erling Haaland", "382", 5), lead("a2", "Alexander Isak", "364", 4)]),
                           dict(name="assistsLeaders", leaders=[lead("a3", "Antoine Semenyo", "382", 3)])])
    if "/teams/" in url and url.endswith("/roster"):
        tid = url.split("/teams/")[1].split("/")[0]
        if tid not in SQUAD:
            return None
        return dict(season=dict(year=2026), athletes=[
            dict(id=pid, displayName=name, position=dict(abbreviation=pos),
                 defaultLeague={"$ref": "http://x/v2/sports/soccer/leagues/eng.1?lang=en"})
            for pid, name, pos, *_ in SQUAD[tid]])
    if "sports.core.api.espn.com" in url and "/leagues/eng.1/" in url and url.endswith("/statistics"):
        pid = url.split("/athletes/")[1].split("/")[0]
        for squad in SQUAD.values():
            for p_id, _, _, apps, minutes, g, a in squad:
                if p_id == pid:
                    stats = [dict(name="appearances", value=apps), dict(name="minutes", value=minutes),
                             dict(name="totalGoals", value=g), dict(name="goalAssists", value=a)]
                    return dict(splits=dict(categories=[dict(name="general", stats=stats)]))
        return None
    if "hockey/nhl/scoreboard" in url:
        comp = dict(competitors=[dict(homeAway="home", team=dict(displayName="Washington Capitals")),
                                 dict(homeAway="away", team=dict(displayName="Seattle Kraken"))],
                    odds=[dict(provider=dict(name="ESPN BET"), overUnder=6.5,
                               moneyline=dict(home=dict(close=dict(odds="-218")), away=dict(close=dict(odds="+180"))))])
        return dict(events=[dict(id="e1", date="2026-10-11T21:00Z", competitions=[comp])])
    if url.endswith("/score/2026-10-10"):
        return dict(games=[dict(id=777, gameState="OFF", homeTeam=dict(abbrev="BOS", score=5),
                                awayTeam=dict(abbrev="PHI", score=1), gameOutcome=dict(lastPeriodType="REG")),
                           dict(id=778, gameState="OFF", homeTeam=dict(abbrev="CHI", score=2),
                                awayTeam=dict(abbrev="SEA", score=5), gameOutcome=dict(lastPeriodType="REG"))])
    if "/score/" in url:
        return dict(games=[])
    if url.endswith("/schedule/2026-10-11"):
        return dict(gameWeek=[dict(date="2026-10-11", games=[dict(
            id=2026020084, season=20262027, startTimeUTC="2026-10-11T21:00:00Z", gameState="FUT",
            homeTeam=dict(abbrev="WSH"), awayTeam=dict(abbrev="SEA"))])])
    if url.endswith("/standings/now"):
        def st(abbr, name, gp, w, l, otl, gf, ga, seq, div, code, n):
            return dict(teamAbbrev={"default": abbr}, teamName={"default": name}, gamesPlayed=gp, wins=w, losses=l,
                        otLosses=otl, goalFor=gf, goalAgainst=ga, divisionSequence=seq, divisionName=div,
                        streakCode=code, streakCount=n, pointPctg=(2 * w + otl) / (2 * gp))
        return dict(standings=[st("WSH", "Washington Capitals", 4, 3, 1, 0, 14, 9, 4, "Metropolitan", "W", 2),
                               st("SEA", "Seattle Kraken", 5, 3, 2, 0, 21, 14, 4, "Pacific", "W", 1)])
    if "/club-stats/" in url:
        parts = url.split("/club-stats/")[1].split("/")
        return CLUB.get((parts[0], int(parts[1])), dict(skaters=[], goalies=[]))
    if "/club-schedule-season/" in url:
        abbr = url.split("/club-schedule-season/")[1].split("/")[0]
        gid = 55 if abbr == "WSH" else 56
        return dict(games=[dict(id=gid, gameState="OFF", startTimeUTC="2026-10-10T23:00:00Z", gameDate="2026-10-10")])
    if "/gamecenter/777/boxscore" in url:
        return dict(playerByGameStats=dict(homeTeam=dict(forwards=[dict(playerId=88, goals=0, assists=2)], defense=[]),
                                           awayTeam=dict(forwards=[], defense=[])))
    if "/gamecenter/55/boxscore" in url:
        return dict(homeTeam=dict(abbrev="WSH"), playerByGameStats=dict(homeTeam=dict(
            forwards=[dict(playerId=1)], defense=[dict(playerId=2)],
            goalies=[dict(playerId=10, toi="60:00"), dict(playerId=11, toi="00:00")])))
    if "/gamecenter/56/boxscore" in url:
        return dict(homeTeam=dict(abbrev="CHI"), playerByGameStats=dict(awayTeam=dict(
            forwards=[dict(playerId=4), dict(playerId=5)], defense=[],
            goalies=[dict(playerId=21, toi="59:10"), dict(playerId=20, toi="00:00")])))
    return None


# Elo maison simulé : saisons de Premier League à 20 clubs, le plus fort en tête (Man City 1er, Liverpool 2e)
ELO_TEAMS = ["382", "364", "359", "363"] + [f"9{i:02d}" for i in range(16)]


def season_events(start, n=None):
    out, day = [], dt.date(start, 8, 10)
    pairs = [(h, a) for h in range(20) for a in range(20) if h != a]
    for k, (h, a) in enumerate(pairs[:n]):
        gh = 1 + (h < a) + (h == 0)            # le mieux classé marque plus ; City écrase tout le monde
        ga = 1 + (a < h) + (a == 0)
        d = day + dt.timedelta(days=k // 10 * 7 // 2)
        out.append(espn_soccer_event(f"s{start}{k}", d.isoformat() + "T15:00Z", "post", True,
                                     (ELO_TEAMS[h], "H", str(gh)), (ELO_TEAMS[a], "A", str(ga))))
    return out


MP_HEAD = "team,season,name,team,position,situation,games_played,xGoalsFor,xGoalsAgainst,iceTime\n"
MONEYPUCK = {2026: MP_HEAD + "WSH,2026,WSH,WSH,Team Level,all,4,14.0,9.0,14400\nSEA,2026,SEA,SEA,Team Level,all,5,13.0,14.0,18000\n"
                            "WSH,2026,WSH,WSH,Team Level,5on5,4,10.0,7.0,11000\n",
             2025: MP_HEAD + "WSH,2025,WSH,WSH,Team Level,all,82,260,230,295200\nSEA,2025,SEA,SEA,Team Level,all,82,235,250,295200\n"}


def fake_get_text(url, headers=None, tries=3, timeout=30):
    if "moneypuck.com" in url:
        return MONEYPUCK.get(int(url.split("/seasonSummary/")[1].split("/")[0]))
    return None


class AppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        app.DATA_FILE = os.path.join(self.tmp, "data.json")
        app.HIST_FILE = os.path.join(self.tmp, "history.json")
        app.NOTES.clear()
        app.SQUADS.clear()
        app.CACHE_FILE = os.path.join(self.tmp, "squads.json")
        app.PICKS_FILE = os.path.join(self.tmp, "picks.json")
        app.LIVE_FILE = os.path.join(self.tmp, "live.json")
        app.FORM_FILE = os.path.join(self.tmp, "form.json")
        app.ELO_FILE = os.path.join(self.tmp, "elo.json")
        app.get_json = fake_get_json
        app.get_text = fake_get_text
        app.time.sleep = lambda s: None
        history = {"foot-900": dict(sport="foot", league="Premier League", date="2026-10-10", home="Arsenal",
                                    away="Chelsea", p=[0.5, 0.27, 0.23], result=None, score=None),
                   "nhl-777": dict(sport="nhl", league="NHL", date="2026-10-10", home="Boston Bruins",
                                   away="Philadelphia Flyers", p=[0.62, 0.38], result=None, score=None)}
        app.save_json(app.HIST_FILE, history)
        self.data = app.main(NOW)

    def test_foot_analysis_is_in_house(self):
        m = self.data["foot"][0]
        raw = [app.implied("+230"), app.implied(275), app.implied("+105")]
        fair = [x / sum(raw) for x in raw]
        # analyse maison (Elo + buts) recoupée avec les cotes : Liverpool à domicile, Elo 50 points sous City
        self.assertEqual(m["source"], app.SRC_FOOT_ELO + app.SRC_MIX)
        self.assertNotEqual([m["pH"], m["pD"], m["pA"]], [round(x * 100) for x in fair])
        h, d, a = app.outcome_probs(m["xgH"], m["xgA"])
        self.assertAlmostEqual(h * 100, m["pH"], delta=1)
        self.assertAlmostEqual(a * 100, m["pA"], delta=1)
        # le marché est archivé (garde-fou invisible, comparaison du Bilan), jamais affiché
        hist = app.load_json(app.HIST_FILE, {})["foot-401"]
        self.assertEqual(hist["p_mkt"], [round(x, 4) for x in fair])
        self.assertAlmostEqual(hist["lam"][0], m["xgH"], delta=0.01)
        self.assertEqual(m["second"]["src"], "marché des paris")
        self.assertNotIn("pH", m["second"])
        # cotes du bookmaker en décimal (+230 → 3,30 ; +275 → 3,75 ; +105 → 2,05), archivées pour après le coup d'envoi
        self.assertNotIn("odds", m)                                  # cotes jamais envoyées au site
        self.assertEqual(app.load_json(app.HIST_FILE, {})["foot-401"]["odds"]["a"], 2.05)
        # cote juste d'un pronostic = 1 / probabilité
        pk = m["picks"]["main"]
        self.assertAlmostEqual(pk["fair"], 1 / pk["p"], delta=0.01)
        self.assertNotIn("odds", self.data["nhl"][0])
        # Man City : effectif complet, gardien exclu, joueurs triés par chance de marquer
        city = m["squad_a"]
        self.assertEqual([p["name"] for p in city][:2], ["Erling Haaland", "Phil Foden"])
        self.assertNotIn("Ederson", [p["name"] for p in city])
        self.assertIn("Ruben Dias", [p["name"] for p in city])
        self.assertTrue(all(0 < p["p_goal"] < 100 and p["p_dec"] >= p["p_goal"] for p in city))
        self.assertEqual(city[0]["pos"], "Attaquant")
        # Liverpool : pas d'effectif ESPN, repli sur le top des buteurs du championnat
        self.assertEqual([p["name"] for p in m["squad_h"]], ["Alexander Isak"])

    def test_heavy_favourite_keeps_realistic_goals(self):
        lh, la = app.foot_lambdas(0.07, 0.83)          # Viking - Bayern : deux solutions possibles
        h, _, a = app.outcome_probs(lh, la)
        self.assertAlmostEqual(h, 0.07, delta=0.002)
        self.assertAlmostEqual(a, 0.83, delta=0.002)
        self.assertLess(lh + la, 5.5)                  # la solution à 8 buts par match est écartée

    def test_recent_form_counts_in_player_chances(self):
        # feuille de match ESPN : seuls les joueurs entrés en jeu comptent
        doc = {"rosters": [{"team": {"id": "7"}, "roster": [
            {"athlete": {"id": "1"}, "starter": True, "stats": [{"name": "totalGoals", "value": 2}, {"name": "goalAssists", "value": 0}]},
            {"athlete": {"id": "2"}, "starter": False, "subbedIn": True, "stats": [{"name": "totalGoals", "value": 0}, {"name": "goalAssists", "value": 1}]},
            {"athlete": {"id": "3"}, "starter": False, "stats": []}]}]}
        self.assertEqual(app.summary_players(doc), {"7": {"1": [2, 0], "2": [0, 1]}})
        recs = [dict(teams={"7": {"1": [1, 0], "2": [0, 1], "4": [0, 0], "5": [0, 0], "6": [0, 0]}})] * 6
        recent = app.recent_of("foot", recs, "7")
        self.assertEqual((recent["games"], recent["goals"], recent["players"]["1"]), (6, 6, [6, 6, 0]))
        players = [dict(name=f"J{i}", pos="F", apps=8, minutes=700, goals=g, assists=1, pid=str(i)) for i, g in
                   ((1, 2), (2, 2), (3, 2), (4, 1), (5, 1), (6, 1))]
        squad = dict(players=players, league="fra.1", season=2026)
        base = {r["name"]: r for r in app.squad_rows(squad, 1.6, "h", "Lyon")}
        form = {r["name"]: r for r in app.squad_rows(squad, 1.6, "h", "Lyon", recent=recent)}
        self.assertGreater(form["J1"]["p_goal"], base["J1"]["p_goal"])      # en forme : plus de chances
        self.assertLess(form["J3"]["p_goal"], base["J3"]["p_goal"] / 2)     # absent des 6 derniers matchs
        self.assertEqual(form["J1"]["l10"], dict(n=6, gp=6, g=6, a=0))
        self.assertIn("absent de ses 6 derniers matchs", app.scorer_why(form["J3"], ("Lyon", 0.5, 1.6)))
        # feuilles de match qui ne correspondent pas à l'effectif : la forme est ignorée
        odd = app.recent_of("foot", [dict(teams={"7": {"99": [1, 0]}})] * 6, "7")
        self.assertEqual(app.squad_rows(squad, 1.6, "h", "Lyon", recent=odd)[0]["p_goal"],
                         app.squad_rows(squad, 1.6, "h", "Lyon")[0]["p_goal"])

    def test_goal_line_separates_open_and_closed_games(self):
        # même favori (1N2 identique), mais le bookmaker voit un match ouvert (A) ou fermé (B)
        open_ = app.foot_lambdas(0.50, 0.25, {"line": 2.5, "p": 0.66})
        closed = app.foot_lambdas(0.50, 0.25, {"line": 2.5, "p": 0.40})
        self.assertGreater(sum(open_), sum(closed) + 0.6)
        for lh, la in (open_, closed):
            h, _, a = app.outcome_probs(lh, la)
            self.assertAlmostEqual(h, 0.50, delta=0.03)    # les chances de victoire restent proches des cotes
            self.assertAlmostEqual(a, 0.25, delta=0.03)
        self.assertAlmostEqual(app.p_over(sum(open_), 2.5), 0.66, delta=0.03)
        # lignes entières (remboursé si pile la ligne) et quarts de ligne
        self.assertAlmostEqual(app.p_over(3.0, 3.0), (1 - app.poisson.cdf(3, 3.0)) / (1 - app.poisson.pmf(3, 3.0)), places=6)
        self.assertAlmostEqual(app.p_over(2.8, 2.75), (app.p_over(2.8, 2.5) + app.p_over(2.8, 3.0)) / 2, places=6)
        # lecture des cotes ESPN : deux formats possibles, et rien si un seul côté est coté
        self.assertEqual(app.total_odds({"overUnder": 2.5, "overOdds": -150, "underOdds": 120})["line"], 2.5)
        t = app.total_odds({"total": {"over": {"close": {"line": "o3.5", "odds": "+140"}}, "under": {"close": {"line": "u3.5", "odds": "-170"}}}})
        self.assertEqual(t["line"], 3.5)
        self.assertLess(t["p"], 0.45)
        self.assertIsNone(app.total_odds({"overUnder": 2.5}))
        self.assertIsNone(app.total_odds({"overUnder": 2.5, "overOdds": -150}))
        self.assertEqual(app.foot_lambdas(0.5, 0.25, None), app.foot_lambdas(0.5, 0.25))

    def test_champions_league_uses_domestic_stats(self):
        app.SQUADS.clear()
        squad = app.espn_squad("uefa.champions", "382")
        self.assertEqual(squad["league"], "eng.1")
        self.assertEqual(len(squad["players"]), 4)          # 4 joueurs de champ, le gardien est écarté

    def test_nhl_game(self):
        g = self.data["nhl"][0]
        raw = [app.implied("-218"), app.implied("+180")]
        self.assertEqual(g["source"], app.SRC_NHL)                 # analyse maison (xG MoneyPuck)
        h, d, a = app.outcome_probs(g["xgH"], g["xgA"], n=15)
        self.assertAlmostEqual(g["winH"], (h + d * 0.52) * 100, delta=1)
        mkt = app.load_json(app.HIST_FILE, {})[g["id"]]["p_mkt"]
        self.assertAlmostEqual(mkt[0], raw[0] / sum(raw), places=3)
        names = [p["name"] for p in g["squad_h"]]
        self.assertEqual(set(names), {"Tom Wilson", "Jakob Chychrun"})   # « Blessé Absent » n'était pas aligné
        self.assertEqual({p["team"] for p in g["squad_a"]}, {"Seattle Kraken"})
        self.assertEqual(g["goalie_a"]["name"], "Philipp Grubauer")   # Seattle a joué hier, Daccord souffle
        self.assertEqual(g["goalie_h"]["name"], "Logan Thompson")     # le gardien blessé (absent de la feuille) est écarté
        self.assertTrue(any("joué hier" in c for c in g["ctx"]))
        self.assertTrue(g["squad_h"][0]["p_goal"] >= g["squad_h"][-1]["p_goal"])
        self.assertTrue(all(p["p_point"] >= p["p_goal"] for p in g["squad_h"] + g["squad_a"]))
        wilson = next(p for p in g["squad_h"] if p["name"] == "Tom Wilson")
        self.assertEqual((wilson["goals"], wilson["assists"], wilson["gp"]), (2, 3, 4))   # stats de la saison en cours

    def test_history_and_bilan(self):
        hist = app.load_json(app.HIST_FILE, {})
        self.assertEqual(hist["foot-900"]["result"], 0)
        self.assertEqual(hist["foot-900"]["score"], "2-1")
        self.assertEqual(hist["nhl-777"]["result"], 0)
        self.assertIn("foot-401", hist)
        self.assertIn("nhl-2026020084", hist)
        self.assertEqual(self.data["bilan"]["foot"]["n"], 1)
        self.assertEqual(self.data["bilan"]["foot"]["fav_rate"], 100)
        self.assertEqual(self.data["bilan"]["nhl"]["n"], 1)

    def test_finished_match_keeps_pre_match_odds(self):
        live_odds = [dict(provider=dict(name="X"), drawOdds=dict(moneyLine=1500),
                          moneyline=dict(home=dict(close=dict(odds="-5000")), away=dict(close=dict(odds="+3000"))))]
        e = espn_soccer_event("402", "2026-10-11T12:00Z", "post", True, ("1", "A", "3"), ("2", "B", "1"), live_odds)
        hist = {"foot-402": dict(sport="foot", league="L", date="2026-10-11", home="A", away="B",
                                 p=[0.4, 0.3, 0.3], source="Cotes X", result=None, score=None)}
        m = app.foot_match(e, "L", {}, 1.4, {}, hist)
        self.assertEqual([m["pH"], m["pD"], m["pA"]], [40, 30, 30])

    def test_foot_mixes_house_and_market(self):
        odds = [dict(provider=dict(name="X"), drawOdds=dict(moneyLine=250),
                     moneyline=dict(home=dict(close=dict(odds="+300")), away=dict(close=dict(odds="-110"))))]
        e = espn_soccer_event("403", "2026-12-21T20:00Z", "pre", False, ("1", "A", "0"), ("2", "B", "0"), odds)
        hist = {}
        m = app.foot_match(e, "L", {}, 1.4, {}, hist, model=dict(lam=(1.8, 0.9)))
        h = hist["foot-403"]
        self.assertEqual(h["p_house"], [round(x, 4) for x in app.outcome_probs(1.8, 0.9)])
        for i in range(3):     # 1N2 affiché = moitié maison, moitié marché
            self.assertAlmostEqual(h["p"][i], (h["p_house"][i] + h["p_mkt"][i]) / 2, places=3)
        self.assertLess(h["p"][0], h["p_house"][0])           # le marché doute de A : le mélange aussi
        self.assertIn(app.SRC_MIX, m["source"])
        self.assertNotIn(app.SRC_MIX, h["source"])            # l'historique garde l'étiquette « Analyse maison »
        old, app.MKT_WEIGHT = app.MKT_WEIGHT, 0                # réglage à 0 : analyse maison seule
        try:
            hist2 = {}
            app.foot_match(e, "L", {}, 1.4, {}, hist2, model=dict(lam=(1.8, 0.9)))
            self.assertNotIn("p_house", hist2["foot-403"])
        finally:
            app.MKT_WEIGHT = old

    def test_xg_trial_is_invisible(self):
        def game(d, h, a, xh, xa, played=True):
            return dict(id="1", isResult=played, h=dict(title=h), a=dict(title=a), goals=dict(h="1", a="1"),
                        xG=dict(h=str(xh), a=str(xa)) if played else dict(h=None, a=None), datetime=f"{d} 15:00:00")
        others = ["Arsenal", "Chelsea"]
        dates = [game("2026-09-%02d" % (i + 1), "Liverpool", others[i % 2], 2.4, 0.7) for i in range(6)]
        dates += [game("2026-09-%02d" % (i + 10), others[i % 2], "Manchester City", 0.9, 1.1) for i in range(6)]
        dates += [game("2026-10-11", "Liverpool", "Manchester City", 0, 0, played=False)]
        old = app.get_text
        app.get_text = lambda url, headers=None, tries=3, timeout=30: (
            json.dumps(dict(dates=dates, teams={}, players=[])) if "getLeagueData/EPL/2026" in url
            else fake_get_text(url, headers, tries, timeout))
        try:
            data = app.main(NOW)
        finally:
            app.get_text = old
        before, after = self.data["foot"][0], data["foot"][0]
        for k in ("pH", "pD", "pA", "xgH", "xgA", "source"):      # le site ne change pas d'un chiffre
            self.assertEqual(before[k], after[k], k)
        self.assertEqual(json.dumps(before["picks"], sort_keys=True), json.dumps(after["picks"], sort_keys=True))
        h = app.load_json(app.HIST_FILE, {})["foot-401"]
        self.assertEqual(len(h["p_xg"]), 3)
        self.assertAlmostEqual(sum(h["p_xg"]), 1, places=2)
        self.assertNotEqual(h["p_xg"], h["p_house"])
        self.assertEqual(data["second"]["xg"]["leagues"]["eng.1"], 12)
        self.assertEqual(data["second"]["xg"]["matched"], 1)       # « Man City » rapproché de « Manchester City »
        # rapprochement des noms
        rows = [dict(h="Brighton", a="Leeds", date="2026-12-20", played=False, xh=None, xa=None),
                dict(h="Inter", a="AC Milan", date="2026-12-21", played=False, xh=None, xa=None)]
        self.assertEqual(app.xg_fixture(rows, "Brighton & Hove Albion", "Leeds United", dt.date(2026, 12, 21)), ("Brighton", "Leeds"))
        self.assertEqual(app.xg_title(rows, "Internazionale"), "Inter")
        self.assertIsNone(app.xg_title(rows, "Lech Poznan"))
        self.assertIsNone(app.xg_fixture(rows, "Chelsea", "Arsenal", dt.date(2026, 12, 21)))
        # réponse illisible : aucun plantage, l'erreur est notée
        app.XG_DATA.clear()
        app.XG_STATS.clear()
        app.get_text = lambda url, headers=None, tries=3, timeout=30: "<html>bloqué</html>"
        try:
            self.assertIsNone(app.xg_lambdas("eng.1", "eng.1", "eng.1", "Liverpool", "Man City", dt.date(2026, 10, 11)))
        finally:
            app.get_text = old
        self.assertEqual(app.XG_STATS["errors"]["eng.1"], "JSONDecodeError")

    def test_relieved_goalie_is_not_projected(self):
        profile = dict(goalies=[goalie(30, "Igor", "Shesterkin", 5, .927), goalie(31, "Dylan", "Garand", 1, .971)],
                       last=dict(starter=30, relieved=30, goalies_dressed={30, 31}))
        g = app.projected_goalie(profile, back_to_back=False)
        self.assertEqual(g["name"], "Dylan Garand")
        self.assertIn("remplacé", g["note"])

    def test_squad_cache_reused_same_day(self):
        cache = app.load_json(app.CACHE_FILE, {})
        self.assertEqual(cache["date"], "2026-10-11")
        self.assertIn("eng.1|382", cache["squads"])
        app.SQUADS.clear()
        app.get_json = lambda url, params=None: None          # ESPN injoignable : le cache doit suffire
        app.load_squad_cache(dt.date(2026, 10, 11))
        self.assertEqual(app.espn_squad("eng.1", "382")["players"][0]["name"], "Erling Haaland")
        app.SQUADS.clear()
        app.load_squad_cache(dt.date(2026, 10, 12))          # le lendemain : cache ignoré
        self.assertNotIn(("eng.1", "382"), app.SQUADS)

    def test_nhl_night_belongs_to_previous_us_day(self):
        self.assertEqual(self.data["nhl_date"], "2026-10-11")
        late = dt.datetime(2026, 10, 12, 2, 30, tzinfo=app.PARIS)   # 2 h 30 à Paris : soirée NHL du 11
        self.assertEqual((late - dt.timedelta(hours=7)).date().isoformat(), "2026-10-11")

    def test_update_schedule(self):
        import horaires
        P = horaires.PARIS
        at = lambda d, h, m: dt.datetime(2026, 10, d, h, m, tzinfo=P)
        run = lambda h, m, last, ev="schedule": horaires.should_run(at(18, h, m), ev, last)
        self.assertTrue(run(20, 37, at(18, 18, 8)))     # 20 h 20 lancé avec 17 min de retard
        self.assertTrue(run(20, 56, at(18, 18, 8)))     # 20 h 20 lancé avec 36 min de retard (cas du 18/10) : rattrapé
        self.assertFalse(run(20, 52, at(18, 20, 25)))   # 20 h 20 déjà publié : rien à refaire
        self.assertFalse(run(19, 50, at(18, 18, 8)))    # aucun horaire prévu depuis 18 h 08
        self.assertFalse(run(7, 10, at(17, 23, 55)))    # nuit : publication de 23 h 50 encore valable
        self.assertTrue(run(7, 20, at(17, 23, 55)))
        self.assertTrue(run(8, 20, at(17, 21, 30)))     # 23 h 50 et 7 h 20 ratés : rattrapés au passage suivant
        self.assertTrue(run(3, 20, at(18, 3, 0), "workflow_dispatch"))   # lancement à la main : toujours
        self.assertTrue(run(12, 50, None))             # pas encore de données publiées
        winter = dt.datetime(2026, 12, 5, 19, 35, tzinfo=dt.timezone.utc)   # 20 h 35 à Paris en hiver
        self.assertTrue(horaires.should_run(winter, "schedule", dt.datetime(2026, 12, 5, 18, 10, tzinfo=P)))
        self.assertIsNotNone(horaires.published())     # le champ « generated » se relit bien
        # avant un coup d'envoi à 20 h 45 : recalcul toutes les 30 min pour suivre les compos officielles
        ko = [at(18, 20, 45)]
        self.assertTrue(horaires.should_run(at(18, 19, 52), "schedule", at(18, 19, 20), ko))   # 53 min avant
        self.assertTrue(horaires.should_run(at(18, 20, 24), "schedule", at(18, 19, 53), ko))   # 21 min avant
        self.assertFalse(horaires.should_run(at(18, 20, 24), "schedule", at(18, 20, 21), ko))  # publié il y a 3 min
        self.assertFalse(horaires.should_run(at(18, 20, 43), "schedule", at(18, 20, 24), ko))  # coup d'envoi imminent
        self.assertFalse(horaires.should_run(at(18, 19, 10), "schedule", at(18, 18, 8), ko))   # 1 h 35 avant : trop tôt
        self.assertTrue(all(k.tzinfo for k in horaires.kickoffs()))

    def test_picks_and_selection(self):
        m = self.data["foot"][0]
        pk = m["picks"]
        team_markets = ["1", "2", "1N", "N2", "o25", "u25", "btts_y", "btts_n"]
        self.assertIn(pk["main"]["market"], team_markets)
        self.assertGreaterEqual(pk["main"]["p"], pk["winner"]["p"])          # le plus sûr est au moins aussi probable
        self.assertEqual(pk["winner"]["market"], "1" if m["pH"] > m["pA"] else "2")   # le favori de l'analyse
        self.assertIn(pk["player"]["player"], ("Erling Haaland", "Alexander Isak"))   # buteur de l'un des deux favoris
        self.assertTrue(1 <= pk["main"]["stars"] <= 5)
        g = self.data["nhl"][0]["picks"]
        self.assertIn(g["main"]["market"], ["win_h", "win_a", "o55", "u55"])
        self.assertEqual(g["winner"]["market"], "win_h")
        self.assertIn("au moins 1 point", g["player"]["label"])
        sel = app.selection(self.data["foot"] + self.data["nhl"])
        self.assertNotIn("selection", self.data)                      # calculée sur le site, pas envoyée deux fois
        self.assertEqual([c["p"] for c in sel], sorted((c["p"] for c in sel), reverse=True))
        self.assertTrue(all(sum(c["id"] == x["id"] for x in sel) <= 2 for c in sel))
        store = app.load_json(app.PICKS_FILE, {})
        self.assertTrue(any(v["match"] == "foot-401" and v["result"] is None for v in store.values()))

    def test_match_stakes(self):
        T = {str(i): dict(rank=i, pts=40 - 2 * i, gp=10) for i in range(1, 19)}
        self.assertEqual(app.foot_stakes("Ligue 1", "PSG", "Lens", T["1"], T["3"], T), "Choc au sommet : 1er contre 3e.")
        s = app.foot_stakes("Ligue 1", "Nice", "Metz", T["6"], T["17"], T)
        self.assertIn("course à l'Europe", s)
        self.assertIn("zone de relégation", s)
        self.assertIn("lutte pour le maintien, 4 points d'avance", app.foot_stakes("Ligue 1", "A", "B", T["14"], T["9"], T))
        early = dict(rank=9, pts=6, gp=3)
        self.assertIn("Début de saison", app.foot_stakes("Ligue 1", "A", "B", early, dict(early, rank=10), T))
        ucl = app.foot_stakes("Ligue des champions", "Real", "Slavia", dict(rank=3, pts=6, gp=2), dict(rank=30, pts=0, gp=2), {})
        self.assertIn("top 8", ucl)
        self.assertIn("zone d'élimination", ucl)
        self.assertIn("Match de division", app.nhl_stakes("Boston", "Toronto", dict(divisionName="Atlantic", gamesPlayed=30),
                                                          dict(divisionName="Atlantic", gamesPlayed=30, wildcardSequence=5)))
        self.assertIn("stakes", self.data["foot"][0])

    def test_live_feed(self):
        live = app.load_json(app.LIVE_FILE, {})
        ids = {m["id"] for m in live["matches"]}
        self.assertIn("foot-401", ids)
        foot = next(m for m in live["matches"] if m["id"] == "foot-401")
        self.assertEqual(foot["code"], "eng.1")
        self.assertEqual(foot["edate"], "20261011")
        self.assertIn("main", foot["picks"])
        self.assertNotIn("squad_h", foot)                       # version compacte
        nhl = next(m for m in live["matches"] if m["sport"] == "nhl")
        self.assertIn("winH", nhl)
        self.assertEqual(live["summary"]["date"], "2026-10-11")
        self.assertLessEqual(len(live["summary"]["top"]), 3)

    def test_nhl_total_pick_is_json_safe(self):
        # gros total de buts attendus : « Plus de 5,5 buts » (calcul scipy) devient le pronostic le plus sûr
        pk = app.nhl_picks("A", "B", 0.5, 4.5, 4.5, {})
        self.assertEqual(pk["main"]["market"], "o55")
        json.dumps(pk)                                      # ne doit pas lever d'erreur

    def test_resolve_picks(self):
        history = {"foot-900": dict(sport="foot", score="2-1", result=0, scorers=["Bukayo Saka", "Kai Havertz"]),
                   "nhl-777": dict(sport="nhl", score="5-1", result=0)}
        def pk(match, sport, market, player=None, pid=None):
            return dict(match=match, sport=sport, market=market, player=player, pid_player=pid, result=None)
        store = {"a": pk("foot-900", "foot", "1"), "b": pk("foot-900", "foot", "o25"),
                 "c": pk("foot-900", "foot", "u25"), "d": pk("foot-900", "foot", "btts_y"),
                 "e": pk("foot-900", "foot", "scorer", "Bukayo Saka"), "f": pk("foot-900", "foot", "scorer", "Cole Palmer"),
                 "g": pk("nhl-777", "nhl", "win_a"), "h": pk("nhl-777", "nhl", "o55"),
                 "i": pk("nhl-777", "nhl", "point", "David Pastrnak", 88), "j": pk("nhl-777", "nhl", "goal", "David Pastrnak", 88)}
        app.resolve_picks(store, history)
        got = {k: v["result"] for k, v in store.items()}
        self.assertEqual(got, dict(a=True, b=True, c=False, d=True, e=True, f=False, g=False, h=True, i=True, j=False))

    def test_picks_bilan_by_day_and_league(self):
        def pk(day, sport, league, ok, p=0.7):
            return dict(match="x", sport=sport, league=league, date=day, home="A", away="B", label="L", p=p, stars=3, result=ok)
        store = {"1": pk("2026-10-17", "foot", "Ligue 1", True), "2": pk("2026-10-17", "foot", "Ligue 1", False),
                 "3": pk("2026-10-18", "foot", "LaLiga", True), "4": pk("2026-10-18", "nhl", "NHL", True),
                 "5": pk("2026-10-18", "nhl", "NHL", None)}                     # pas encore vérifié : ignoré
        b = app.picks_bilan(store)
        self.assertEqual((b["n"], b["since"]), (4, "2026-10-17"))
        self.assertEqual((b["total"]["all"]["ok"], b["total"]["foot"]["n"], b["total"]["nhl"]["ok"]), (3, 3, 1))
        self.assertEqual([d["date"] for d in b["days"]], ["2026-10-18", "2026-10-17"])       # le plus récent d'abord
        self.assertEqual((b["days"][0]["all"]["n"], b["days"][0]["nhl"]["n"]), (2, 1))
        self.assertEqual([(x["sport"], x["league"], x["n"]) for x in b["leagues"]],
                         [("foot", "Ligue 1", 2), ("foot", "LaLiga", 1), ("nhl", "NHL", 1)])
        self.assertEqual(len(b["details"]), 4)
        self.assertEqual(app.picks_bilan({}), dict(n=0))
        # les paris Fun et le score exact sont comptés à part, sans toucher au bilan des pronostics sûrs
        store["6"] = dict(pk("2026-10-18", "foot", "LaLiga", False, 0.4), kinds=["fun"])
        store["7"] = dict(pk("2026-10-18", "foot", "LaLiga", True, 0.12), kinds=["score"])
        b = app.picks_bilan(store)
        self.assertEqual(b["n"], 4)
        self.assertEqual((b["fun"]["all"]["n"], b["fun"]["all"]["ok"]), (2, 1))
        self.assertEqual(b["days"][0]["fun"]["all"]["n"], 2)
        self.assertEqual(sum(d["fun"] for d in b["details"]), 2)

    def test_fun_and_exact_score_picks(self):
        m = self.data["foot"][0]["picks"]
        self.assertEqual(m["score"]["market"], "exact")
        self.assertRegex(m["score"]["value"], r"^\d+-\d+$")
        fun = m.get("fun")
        self.assertIsNotNone(fun)
        # vrai pari fun : cote juste d'au moins ~2,4 (cote réelle ≥ 2 malgré la marge du bookmaker)
        for f in [fun] + m.get("fun_alt", []):
            self.assertTrue(app.FUN_LO <= f["p"] <= app.FUN_HI and f["fair"] >= 2.38, f)
            self.assertNotIn(f["market"], ("1", "2", "1N", "N2", "u25", "btts_y", "cs_h", "cs_a"))
        self.assertNotIn(fun["label"], (m["main"]["label"], m["winner"]["label"]))
        g = app.nhl_picks("A", "B", 0.55, 3.2, 2.9, {}, q=0.5)
        self.assertTrue(app.FUN_LO <= g["fun"]["p"] <= app.FUN_HI)
        # gros favori : il reste des paris fun (3 buts d'écart, victoire + plus de 6,5 buts)
        p_h, p_d, p_a, lh, la = app.nhl_split(0.68, 6.5)
        big = app.nhl_picks("Colorado", "Philadelphia", 0.68, lh, la, {}, q=0.6)
        self.assertTrue(big.get("fun") and all("Colorado" in f["label"] for f in [big["fun"]] + big.get("fun_alt", [])), big.get("fun"))
        # foot : buteur + victoire de son équipe, mi-temps/fin de match calculés
        lh, la = app.foot_lambdas(0.77, 0.09)
        funs = app.fun_picks("foot", "Real Madrid", "Sevilla", lh, la, 0.5, anchors=("1N", "1"),
                             scorer=dict(name="Kylian Mbappé", team="Real Madrid", side="h", p=0.6))
        self.assertTrue(1 <= len(funs) <= 3 and len({f["market"] for f in funs}) == len(funs))
        self.assertTrue(all("Sevilla gagne" not in f["label"] for f in funs))
        allc = app.fun_picks("foot", "Lyon", "Nice", *app.foot_lambdas(0.52, 0.24), 0.5, anchors=("1N", "1"))
        self.assertTrue(any(f["market"] in ("htft_h", "wh_o25", "wh_btts", "wh_nil", "o35") for f in allc), allc)
        store = app.load_json(app.PICKS_FILE, {})
        groups = {v["market"]: app.pick_group(v) for v in store.values() if v["match"] == "foot-401"}
        self.assertEqual(groups["exact"], "fun")
        self.assertEqual(groups[m["main"]["market"]], "safe")

    def test_picks_tell_one_story(self):
        # Leeds–Man United du 18/10 : Leeds légèrement favori. Avant : Fun « Nul ou Man United », score exact 1-1
        # et buteur de Man United. Tous les pronostics doivent maintenant aller dans le sens de l'analyse.
        lh, la = app.foot_lambdas(0.38, 0.33)
        p_h, p_d, p_a = app.outcome_probs(lh, la)
        scores, scorep = app.top_scores(lh, la)
        rows = {"h": [dict(name="Joël Piroe", p_goal=22, team="Leeds", side="h")],
                "a": [dict(name="Bryan Mbeumo", p_goal=28, team="Man United", side="a")]}
        pk = app.foot_picks("Leeds", "Man United", p_h, p_d, p_a, 0.45, 0.5, rows, scores, scorep, lh, la)
        self.assertEqual(pk["winner"]["label"], "Victoire Leeds")
        h, a = map(int, pk["score"]["value"].split("-"))
        self.assertGreater(h, a)                                   # score exact cohérent avec le vainqueur
        self.assertEqual(pk["player"]["team"], "Leeds")            # buteur de l'équipe annoncée gagnante
        fun = pk["fun"]
        self.assertNotIn(fun["market"], ("N2", "2", "X", "fg_a", "cs_a", "a2"))
        # règle générale : quand le Fun passe, le Safe et le Vainqueur ont au moins autant de chances de passer
        g = app.score_grid(lh, la)
        P = lambda f: sum(g[i][j] * f(i, j) for i in range(11) for j in range(11))
        f = app.market_fn("foot", fun["market"])
        for mk in (pk["main"]["market"], pk["winner"]["market"]):
            a_ = app.market_fn("foot", mk)
            self.assertGreaterEqual(P(lambda i, j: a_(i, j) * f(i, j)), P(a_) * P(f) - 1e-9, mk)
        # NHL : le Fun n'est jamais le même pari que le Safe sous un autre nom
        n = app.nhl_picks("Minnesota Wild", "Columbus", 0.63, 3.56, 2.74, {}, q=0.6)
        self.assertNotIn(n["fun"]["market"], (n["main"]["market"], "win_a", "reg_a"))

    def test_in_house_model(self):
        mu = 1.4
        strong = dict(gp=10, gf=25, ga=8)
        weak = dict(gp=10, gf=9, ga=20)
        lh, la = app.foot_model(strong, weak, None, None, mu)
        self.assertGreater(lh, 2 * la)                            # la meilleure équipe marque beaucoup plus
        # avantage du terrain : deux équipes égales, celle qui reçoit marque plus
        eh, ea = app.foot_model(dict(gp=10, gf=14, ga=14), dict(gp=10, gf=14, ga=14), None, None, mu)
        self.assertAlmostEqual(eh / ea, app.HOME_ADV ** 2, places=6)
        # les 10 derniers matchs comptent en plus de la saison : une équipe en feu monte
        hot = app.foot_model(dict(gp=10, gf=14, ga=14), dict(gp=10, gf=14, ga=14), dict(n10=10, gf10=28, ga10=8), None, mu)
        self.assertGreater(hot[0], eh)
        self.assertLess(hot[1], ea)
        # début de saison : 1 match à 5-0 ne fait pas un monstre (retour vers la moyenne)
        one = app.foot_model(dict(gp=1, gf=5, ga=0), dict(gp=1, gf=0, ga=5), None, None, mu)
        self.assertLess(one[0], 3.5)                              # (sans lissage : plus de 6 buts attendus)
        self.assertIsNone(app.foot_model(None, weak, None, None, mu))
        # coupe d'Europe : à statistiques égales, le club du championnat le plus relevé est favori
        eu = app.foot_model(dict(gp=10, gf=14, ga=14), dict(gp=10, gf=14, ga=14), None, None, mu, mu, "fra.1", "eng.1")
        self.assertLess(eu[0], eu[1] * app.HOME_ADV ** 2)
        # score ESPN : nombre, texte ou {"value": …}
        self.assertEqual([app.score_value(dict(score=x)) for x in (2, "3", dict(value=1.0))], [2, 3, 1])
        # garde-fou : aucun chiffre du marché dans les notes affichées
        picks = dict(main=app.make_pick("1N", "Lyon ou nul", 0.76))
        out = app.concord("foot", picks, (0.52, 0.24, 0.24), dict(src="marché des paris", p=(0.36, 0.24, 0.40)))
        self.assertFalse(out["agree"])
        self.assertNotIn("60", out["note"])
        self.assertEqual(set(out), {"src", "agree", "note"})
        # Bilan : l'analyse maison et le marché notés sur les mêmes matchs
        T = dict(home="A", away="B", league="Premier League")
        hist = {"a": dict(T, sport="foot", date="2026-10-01", p=[0.6, 0.25, 0.15], p_mkt=[0.5, 0.3, 0.2], result=0),
                "b": dict(T, sport="foot", date="2026-10-02", p=[0.3, 0.3, 0.4], p_mkt=[0.2, 0.3, 0.5], result=2),
                "c": dict(T, sport="foot", date="2026-10-03", p=[0.4, 0.3, 0.3], result=1)}
        vs = app.bilan(hist)["foot"]["vs_mkt"]
        self.assertEqual(vs["n"], 2)
        self.assertLess(vs["model"], vs["mkt"] + 1)
        self.assertAlmostEqual(vs["mkt"], ((0.25 + 0.09 + 0.04) + (0.04 + 0.09 + 0.25)) / 2, places=3)

    def test_elo_results_fallbacks(self):
        # résultats lus dans le calendrier de chaque club du classement
        calls, old = [], app.get_json
        evs = season_events(2025)
        def fake(url, params=None):
            calls.append((url, params))
            if "/teams/" in url and "/schedule" in url:
                tid = url.split("/teams/")[1].split("/")[0]
                return dict(events=[e for e in evs if tid in [c["team"]["id"] for c in e["competitions"][0]["competitors"]]])
            if "/standings" in url:
                return old(url, params)
            return dict(events=[])
        try:
            app.get_json = fake
            app.ELO_CACHE.clear(); app.ELO_DIAG.clear(); app.TABLES.clear()
            rows = app.league_results("eng.1", 2025, False)
        finally:
            app.get_json = old
        self.assertEqual(len(rows), 2 * 38 - 2)            # 2 clubs au classement simulé : leurs matchs, sans doublon
        self.assertEqual(app.ELO_DIAG["eng.1"], {"2025": 74})
        self.assertTrue(any("?season=2025" in u for u, _ in calls))

    def test_run_survives_a_broken_step(self):
        # une étape qui plante (format d'une source changé, bug) : le reste est publié, avec un message,
        # et la partie en panne garde les données du passage précédent du même jour
        before = self.data["nhl"]
        old_b, old_n = app.bilan, app.nhl
        app.bilan = lambda h: 1 / 0
        app.nhl = lambda d, h: {}["x"]
        try:
            d = app.main(NOW)
        finally:
            app.bilan, app.nhl = old_b, old_n
        self.assertEqual(len(d["foot"]), 1)
        self.assertEqual([m["id"] for m in d["nhl"]], [m["id"] for m in before])
        self.assertTrue(any(n.startswith("NHL : erreur inattendue") for n in d["notes"]))
        self.assertIn("foot", d["bilan"])                       # bilan du passage précédent
        self.assertTrue(os.path.exists(app.LIVE_FILE))

    def test_absents_and_why(self):
        # compo officielle : le meilleur buteur absent (10 buts sur 20) → l'équipe perd la moitié de sa part
        squad = dict(players=[dict(name="Erling Haaland", goals=10), dict(name="Phil Foden", goals=4),
                              dict(name="Rodri", goals=2), dict(name="Ruben Dias", goals=4)])
        start = {app.norm(n) for n in ("Phil Foden", "Rodri", "Ruben Dias")}
        loss, who = app.lineup_loss(squad, (start, set()))
        self.assertAlmostEqual(loss, 0.5)
        self.assertEqual(who, ["Erling Haaland"])
        bench_loss, _ = app.lineup_loss(squad, (start, {app.norm("Erling Haaland")}))
        self.assertAlmostEqual(bench_loss, 0.5 * (1 - app.BENCH_SHARE))      # remplaçant : joue un peu
        self.assertEqual(app.lineup_loss(squad, None), (0.0, []))
        # blessé depuis des semaines (aucun des 6 derniers matchs) : déjà absent des buts récents, pas compté deux fois
        squad_ids = dict(players=[dict(p, pid=i) for i, p in enumerate(squad["players"])])
        recent = dict(games=6, players={"0": [0, 0, 0], "1": [6, 2, 1], "2": [6, 1, 0], "3": [5, 0, 0]})
        self.assertEqual(app.lineup_loss(squad_ids, (start, set()), recent), (0.0, []))
        recent["players"]["0"] = [5, 4, 0]                                       # il jouait : sa part compte
        self.assertAlmostEqual(app.lineup_loss(squad_ids, (start, set()), recent)[0], 0.5)
        self.assertEqual(app.lineup_loss(dict(players=[dict(name="A", goals=2)]), (set(), set())), (0.0, []))
        self.assertEqual(min(app.ABSENT_CAP, app.ABSENT_WEIGHT * 0.9), app.ABSENT_CAP)   # plafond −25 %
        # une ligne « pourquoi » sous le Safe : derniers matchs, sinon la saison ; jamais l'Elo
        why = app.foot_why("Lazio", "Sassuolo", dict(n10=8, gf10=16, ga10=5), dict(n10=8, gf10=12, ga10=16), None, None)
        self.assertEqual(why, "8 derniers matchs : Lazio 16 marqués / 5 encaissés · Sassuolo 12 / 16")
        self.assertTrue(app.foot_why("A", "B", None, None, dict(gp=5, gf=7, ga=4), dict(gp=5, gf=13, ga=5)).startswith("Saison"))
        self.assertIsNone(app.foot_why("A", "B", None, None, None, None))
        self.assertIn("7 victoires", app.nhl_why("Edmonton", "Detroit", dict(l10Wins=7), dict(l10Wins=4)))
        self.assertIn("3,5 buts par match", app.nhl_why("WSH", "SEA", dict(gamesPlayed=4, goalFor=14), dict(gamesPlayed=5, goalFor=21)))
        for m in self.data["foot"] + self.data["nhl"]:
            main = (m.get("picks") or {}).get("main")
            if main:
                self.assertTrue(main.get("why"), m["id"])
                self.assertNotIn("Elo", main["why"])

    def test_goalie_in_nhl_model(self):
        avg = dict(shots=1000, saves=900)
        self.assertAlmostEqual(app.goalie_factor(avg), 1.0, places=6)              # gardien moyen : rien ne change
        good, bad = dict(shots=1000, saves=925), dict(shots=1000, saves=880)
        self.assertLess(app.goalie_factor(good), 1)
        self.assertGreater(app.goalie_factor(bad), 1)
        self.assertGreaterEqual(app.goalie_factor(dict(shots=50, saves=50)), 0.88)  # 50 tirs, 0 but : lissé, borné
        self.assertEqual(app.goalie_factor(None), 1.0)
        self.assertEqual(app.goalie_factor(dict(shots=0, saves=0)), 1.0)
        # sur le match du jour : les buts attendus tiennent compte des deux gardiens probables
        g = self.data["nhl"][0]
        base = app.nhl_model("WSH", "SEA", 20262027, False, True)
        exp = (base[0] * app.goalie_factor(g["goalie_a"]), base[1] * app.goalie_factor(g["goalie_h"]))
        self.assertAlmostEqual(g["xgH"], round(exp[0], 2), places=2)
        self.assertAlmostEqual(g["xgA"], round(exp[1], 2), places=2)

    def test_foot_fatigue(self):
        base = self.data["foot"][0]                               # Liverpool – Man City, 11/10 à 15 h 30 UTC
        ko = app.parse_time("2026-10-11T15:30Z")
        old = app.load_last_played
        def tired_liverpool(today):
            app.LAST_PLAYED.clear()
            app.LAST_PLAYED["364"] = ko - app.dt.timedelta(days=3)          # Liverpool a joué mercredi
            app.LAST_PLAYED["382"] = ko - app.dt.timedelta(days=7)          # City est reposé
        app.load_last_played = tired_liverpool
        try:
            m = app.main(NOW)["foot"][0]
        finally:
            app.load_last_played = old
        self.assertLess(m["xgH"], base["xgH"])
        self.assertGreater(m["xgA"], base["xgA"])
        self.assertTrue(any("Liverpool a joué il y a 3 jours" in c for c in m["ctx"]), m["ctx"])
        self.assertEqual(app.rest_hours("999", ko), None)

    def test_second_opinion(self):
        # ClubElo et MoneyPuck trouvés, d'accord avec les cotes : le Safe reste
        self.assertEqual(self.data["second"]["foot"]["ok"], 1)
        self.assertEqual((self.data["second"]["nhl"]["ok"], self.data["second"]["nhl"]["missing"]), (1, []))
        # MoneyPuck : San Jose s'écrit « SJS » dans certains fichiers, « S.J » dans d'autres
        old = app.get_text
        try:
            for code in ("SJS", "S.J"):
                csv_ = MP_HEAD + f"{code},2026,{code},{code},Team Level,all,6,15.0,20.0,21600\nTOR,2026,TOR,TOR,Team Level,all,6,19.0,14.0,21600\n"
                app.get_text = lambda url, headers=None, tries=3, timeout=30, c=csv_: c if "/2026/" in url else MP_HEAD
                app.SECOND.clear()
                self.assertIsNotNone(app.nhl_xg("TOR", "SJS", 20262027), code)
        finally:
            app.get_text = old
            app.SECOND.clear()
        foot, nhl = self.data["foot"][0], self.data["nhl"][0]
        self.assertEqual(foot["source"], app.SRC_FOOT_ELO + app.SRC_MIX)   # Elo maison calculé : il compte pour moitié
        self.assertFalse(any("Elo" in c for c in foot["ctx"]), foot["ctx"])          # jamais affiché
        self.assertEqual(foot["second"]["src"], "marché des paris")
        self.assertTrue(foot["second"]["agree"])
        self.assertEqual(self.data["second"]["foot"]["status"], "ok")
        self.assertIn("main", foot["picks"])
        self.assertTrue(nhl["second"]["agree"], nhl["second"])
        self.assertEqual(set(nhl["second"]), {"src", "agree"})       # aucun chiffre du marché transmis au site
        # Elo maison : trois saisons de résultats ESPN (rodage, puis deux saisons), City au-dessus de Liverpool
        elo = app.house_elo("eng.1", dt.date(2026, 10, 11))
        self.assertGreater(elo["382"][0], elo["364"][0])
        self.assertEqual(self.data["second"]["foot"]["elo_fetch"]["eng.1"]["2025"], 2 * 38 - 2)   # 2 clubs au classement simulé
        self.assertGreaterEqual(self.data["second"]["foot"]["elo"]["eng.1"], app.ELO_MIN)
        sec = app.elo_probs("eng.1", "eng.1", "364", "382", dt.date(2026, 10, 11))
        self.assertAlmostEqual(sum(sec["p"]), 1, places=6)
        self.assertGreater(sec["p"][2], sec["p"][0])
        # saisons terminées gardées en cache : pas relues au passage suivant
        self.assertEqual(sorted(app.load_json(app.ELO_FILE, {})["eng.1"]), ["2024", "2025", "cur"])
        # passage suivant moins de 6 h après : aucune relecture des calendriers
        calls, old = [], app.get_json
        app.get_json = lambda url, params=None: calls.append(url) or old(url, params)
        try:
            app.load_elo(); app.TABLES.clear()
            self.assertTrue(app.house_elo("eng.1", dt.date(2026, 10, 11)))
        finally:
            app.get_json = old
        self.assertFalse([u for u in calls if "/schedule" in u])
        # désaccord : les cotes voient Lyon favori, le deuxième avis voit Nice → pas de Safe
        picks = dict(main=app.make_pick("1N", "Lyon ou nul", 0.76), winner=app.make_pick("1", "Victoire Lyon", 0.52))
        out = app.concord("foot", picks, (0.52, 0.25, 0.23), dict(src="ClubElo", p=(0.30, 0.27, 0.43)))
        self.assertFalse(out["agree"])
        self.assertNotIn("main", picks)
        self.assertEqual(picks["held"]["label"], "Lyon ou nul")
        # même favori mais Safe jugé bien moins sûr (76 % contre 60 %) → pas de Safe non plus
        picks = dict(main=app.make_pick("1N", "Lyon ou nul", 0.76))
        out = app.concord("foot", picks, (0.52, 0.25, 0.23), dict(src="ClubElo", p=(0.36, 0.24, 0.40 - 0.0)))
        self.assertFalse(out["agree"])
        # avis proches : Safe gardé
        picks = dict(main=app.make_pick("1N", "Lyon ou nul", 0.76))
        self.assertTrue(app.concord("foot", picks, (0.52, 0.25, 0.23), dict(src="ClubElo", p=(0.48, 0.26, 0.26)))["agree"])
        self.assertIn("main", picks)
        # source injoignable : pas de deuxième avis, rien ne change
        self.assertIsNone(app.concord("foot", picks, (0.52, 0.25, 0.23), None))

    def test_scorer_pick(self):
        # l'analyse des joueurs n'est pas modifiée ; le buteur proposé en découle
        P = lambda name, pos, apps, mins, g, a, pid="": dict(name=name, pos=pos, apps=apps, minutes=mins, goals=g, assists=a, pid=pid)
        squad = dict(league="fra.1", season=2026, players=[
            P("Ernest Nuamah", "F", 5, 378, 3, 1, "n1"), P("Loïs Openda", "F", 5, 394, 1, 1, "o1"),
            P("Zachary Athekame", "D", 6, 540, 2, 2, "z1"), P("Corentin Tolisso", "M", 6, 471, 1, 2, "t1"),
            P("Pavel Sulc", "M", 6, 500, 0, 3, "s1")])
        rows = app.squad_rows(squad, 1.64, "h", "Lyon")
        self.assertEqual(rows[0]["name"], "Ernest Nuamah")
        self.assertEqual((rows[0]["pid"], rows[0]["stats_league"], rows[0]["season"]), ("n1", "fra.1", 2026))
        # buteur proposé : équipe favorite, réussite de la saison et analyse expliquées
        lh, la = app.foot_lambdas(0.52, 0.24)
        p_h, p_d, p_a = app.outcome_probs(lh, la)
        sc, sp = app.top_scores(lh, la)
        nice = [dict(name="Elye Wahi", pos="Attaquant", side="a", team="Nice", goals=4, assists=0, apps=6, p_goal=40, p_dec=45)]
        pk = app.foot_picks("Lyon", "Nice", p_h, p_d, p_a, 0.5, 0.5, {"h": rows, "a": nice}, sc, sp, lh, la)
        self.assertEqual(pk["player"]["player"], "Ernest Nuamah")              # Lyon favori : pas Wahi
        self.assertIn("3 buts et 1 passe en 5 matchs", pk["player"]["why"])
        self.assertIn("Lyon favori (52 %)", pk["player"]["why"])
        self.assertEqual(pk["decisive"]["player"], "Ernest Nuamah")
        self.assertEqual(pk["decisive"]["base"], [5, 3, 1])
        # composition officielle : Nuamah remplaçant → un titulaire ; un défenseur seulement s'il domine nettement
        lineup = ({app.norm(n) for n in ("Zachary Athekame", "Corentin Tolisso", "Pavel Sulc", "Loïs Openda")}, {app.norm("Ernest Nuamah")})
        rows = app.squad_rows(squad, 1.64, "h", "Lyon", lineup)
        best = app.pick_scorer(rows)
        self.assertEqual(best["lineup"], "start")
        d = max((r for r in rows if r["pos"] == "Défenseur"), key=lambda r: r["p_goal"])
        o = max((r for r in rows if r["pos"] != "Défenseur" and r.get("lineup") == "start"), key=lambda r: r["p_goal"])
        self.assertEqual(best["name"], d["name"] if d["p_goal"] >= 1.3 * o["p_goal"] else o["name"])
        # vérification « buteur ou passeur » : feuille de match, sinon buts + passes avant / après
        dec = dict(player="Corentin Tolisso", pid_player="t1", stats_league="fra.1", season=2026, base=[6, 1, 2], date="2026-10-18")
        self.assertTrue(app.decisive_result(dec, dict(scorers=["Corentin Tolisso"])))
        old = app.get_json
        try:
            stats = lambda apps, g, a: (lambda url, params=None: dict(splits=dict(categories=[dict(name="general", stats=[
                dict(name="appearances", value=apps), dict(name="totalGoals", value=g), dict(name="goalAssists", value=a)])])))
            app.get_json = stats(7, 1, 3)
            self.assertTrue(app.decisive_result(dec, dict(scorers=["Ernest Nuamah"])))     # une passe décisive
            app.get_json = stats(7, 1, 2)
            self.assertFalse(app.decisive_result(dec, dict(scorers=[])))
            app.get_json = stats(6, 1, 2)                                                  # ESPN pas encore à jour
            self.assertIsNone(app.decisive_result(dict(dec, date=dt.date.today().isoformat()), dict(scorers=[])))
        finally:
            app.get_json = old

    def test_resolve_fun_markets_v2(self):
        # Lyon 2-1 Nice, mi-temps 1-0, Lacazette 2 buts : vérification des nouveaux paris fun
        hist = {"foot-9": dict(sport="foot", score="2-1", result=0, scorers=["A. Lacazette", "T. Moffi", "A. Lacazette"], ht=[1, 0]),
                "nhl-9": dict(sport="nhl", score="5-2", result=0)}
        mk = lambda market, sport="foot", **kw: dict(match=f"{sport}-9", sport=sport, market=market, result=None, date="2026-10-20", **kw)
        store = {k: mk(k) for k in ("wh_btts", "wh_o25", "wh_nil", "wh_by1", "wa_btts", "btts_o25", "h3", "htft_h", "htft_a")}
        store["scw"] = mk("scw", player="A. Lacazette", side="h")
        store["sc2"] = mk("sc2", player="A. Lacazette")
        for k in ("h2", "h3", "wh_o55", "wh_o65", "a2"):
            store["nhl_" + k] = mk(k, "nhl")
        app.resolve_picks(store, hist)
        got = {k: v["result"] for k, v in store.items()}
        self.assertEqual(got, dict(wh_btts=True, wh_o25=True, wh_nil=False, wh_by1=True, wa_btts=False, btts_o25=True, h3=False,
                                   htft_h=True, htft_a=False, scw=True, sc2=True, nhl_h2=True, nhl_h3=True, nhl_wh_o55=True,
                                   nhl_wh_o65=True, nhl_a2=False))

    def test_europa_league(self):
        # Europa League : même format que la Ligue des champions (phase de ligue à 36)
        self.assertEqual(dict(app.LEAGUES)["Europa League"], "uefa.europa")
        st = lambda rank: dict(rank=rank, gp=3, pts=6, gf=5, ga=3)
        txt = app.foot_stakes("Europa League", "Lyon", "Porto", st(5), st(20), {})
        self.assertIn("Lyon (5e) : top 8", txt)
        self.assertIn("Porto (20e) : place de barrage", txt)

    def test_official_lineup(self):
        # Lyon–Nice : Nuamah remplaçant, Openda absent → le pronostic buteur va à un titulaire
        def roster(names_start, names_bench):
            return [dict(starter=True, athlete=dict(displayName=n)) for n in names_start] + \
                   [dict(starter=False, athlete=dict(displayName=n)) for n in names_bench]
        start = ["Rémy Descamps", "Zachary Athekame", "Ainsley Maitland", "Moussa Niakhate", "Abner", "Mathys Bidstrup",
                 "Tanner Tessmann", "Noah Nartey", "Boudache", "Pavel Sulc", "Duranville"]
        old = app.get_json
        app.get_json = lambda url, params=None: dict(rosters=[dict(homeAway="home", roster=roster(start, ["Ernest Nuamah", "Corentin Tolisso"])),
                                                             dict(homeAway="away", roster=roster(["x"] * 3, []))])
        try:
            lu = app.espn_lineup("fra.1", "401876434")
        finally:
            app.get_json = old
        self.assertEqual(set(lu), {"h"})                       # l'équipe sans 11 titulaires connus est ignorée
        rows = [dict(name="Ernest Nuamah", p_goal=32, p_dec=42), dict(name="Loïs Openda", p_goal=19, p_dec=31),
                dict(name="Pavel Šulc", p_goal=12, p_dec=25)]
        missing = app.apply_lineup(rows, lu["h"])
        got = {r["name"]: (r["lineup"], r["p_goal"]) for r in rows}
        self.assertEqual(got["Pavel Šulc"], ("start", 12))
        self.assertEqual(got["Loïs Openda"], ("out", 0))
        self.assertEqual(got["Ernest Nuamah"][0], "bench")
        self.assertLess(got["Ernest Nuamah"][1], 12)
        self.assertEqual(missing, ["Ernest Nuamah (remplaçant)", "Loïs Openda (absent)"])
        for r in rows:
            r["team"] = "Lyon"
        pk = app.foot_picks("Lyon", "Nice", 0.5, 0.26, 0.24, 0.5, 0.5, {"h": rows, "a": []}, ["1-1"], [12])
        self.assertEqual(pk["player"]["player"], "Pavel Šulc")
        self.assertEqual(pk["player"]["lineup"], "start")

    def test_resolve_fun_markets(self):
        history = {"foot-1": dict(sport="foot", score="2-0", result=0, first="h", scorers=[]),
                   "foot-2": dict(sport="foot", score="0-0", result=1, scorers=[]),
                   "nhl-1": dict(sport="nhl", score="3-2 (prol.)", result=0)}
        def pk(match, sport, market, value=None):
            return dict(match=match, sport=sport, market=market, value=value, result=None)
        store = {"a": pk("foot-1", "foot", "h2"), "b": pk("foot-1", "foot", "cs_h"), "c": pk("foot-1", "foot", "fg_h"),
                 "d": pk("foot-1", "foot", "o15"), "e": pk("foot-1", "foot", "u15"), "f": pk("foot-1", "foot", "exact", "2-0"),
                 "g": pk("foot-2", "foot", "X"), "h": pk("foot-2", "foot", "fg_a"), "i": pk("foot-2", "foot", "exact", "1-1"),
                 "j": pk("nhl-1", "nhl", "ot"), "k": pk("nhl-1", "nhl", "reg_h"), "l": pk("nhl-1", "nhl", "o55"),
                 "m": pk("nhl-1", "nhl", "u55")}
        app.resolve_picks(store, history)
        got = {k: v["result"] for k, v in store.items()}
        self.assertEqual(got, dict(a=True, b=True, c=True, d=True, e=False, f=True, g=True, h=False, i=False,
                                   j=True, k=False, l=False, m=True))

    def test_name_matching(self):
        self.assertLess(app.similarity("Paris Saint-Germain", "Paris FC"), 0.8)
        self.assertGreaterEqual(app.similarity("Olympique de Marseille", "Marseille"), 0.9)
        self.assertGreaterEqual(app.similarity("Washington Capitals", "Washington Capitals"), 1.0)

    def test_data_file_written(self):
        with open(app.DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["date"], "2026-10-11")
        self.assertEqual(len(data["foot"]), 1)
        self.assertEqual(len(data["nhl"]), 1)


if __name__ == "__main__":
    unittest.main()

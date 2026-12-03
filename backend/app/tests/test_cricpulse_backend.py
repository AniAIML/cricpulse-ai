from __future__ import annotations

import os
os.environ["DATABASE_URL"] = "sqlite:///./test_cricpulse.db"
os.environ["CRICAPI_KEY"] = ""
os.environ["CRICKET_PROVIDER"] = "demo"

from fastapi.testclient import TestClient
import pytest

from app.analytics.engine import (
    calculate_batting_strike_rate,
    calculate_bowling_economy,
    calculate_current_run_rate,
    calculate_dls_target,
    calculate_required_run_rate,
    process_delivery_event,
    win_prob_engine,
)
from app.main import app


@pytest.fixture(scope="module")
def client():
    if os.path.exists("test_cricpulse.db"):
        os.remove("test_cricpulse.db")
    with TestClient(app) as c:
        yield c
    if os.path.exists("test_cricpulse.db"):
        try:
            os.remove("test_cricpulse.db")
        except OSError:
            pass


def test_cricket_calculations_and_edge_cases():
    # CRR, RRR, SR, Economy
    assert calculate_current_run_rate(161, 98) == 9.86
    assert calculate_required_run_rate(193, 161, 22) == 8.73
    assert calculate_batting_strike_rate(54, 34) == 158.82
    assert calculate_bowling_economy(23, 24) == 5.75

    # Wide ball: does NOT increment legal_balls; stumped IS valid
    wd_stumped = process_delivery_event(
        prev_runs=100,
        prev_wickets=2,
        prev_legal_balls=60,
        runs_batter=0,
        extra_type="WD",
        extra_runs=1,
        is_wicket=True,
        wicket_type="STUMPED",
    )
    assert wd_stumped["legal_balls"] == 60
    assert wd_stumped["runs"] == 101
    assert wd_stumped["wicket_recorded"] is True
    assert wd_stumped["wickets"] == 3

    # No-ball: bowled is NOT out on a No-Ball, Run-Out IS out!
    nb_bowled = process_delivery_event(
        prev_runs=50,
        prev_wickets=1,
        prev_legal_balls=30,
        runs_batter=4,
        extra_type="NB",
        extra_runs=1,
        is_wicket=True,
        wicket_type="BOWLED",
    )
    assert nb_bowled["legal_balls"] == 30
    assert nb_bowled["runs"] == 55
    assert nb_bowled["wicket_recorded"] is False
    assert nb_bowled["wickets"] == 1

    nb_runout = process_delivery_event(
        prev_runs=55,
        prev_wickets=1,
        prev_legal_balls=30,
        runs_batter=1,
        extra_type="NB",
        extra_runs=1,
        is_wicket=True,
        wicket_type="RUN_OUT",
    )
    assert nb_runout["wicket_recorded"] is True
    assert nb_runout["wickets"] == 2

    # Super Over: 2nd wicket immediately terminates the innings
    super_over = process_delivery_event(
        prev_runs=11,
        prev_wickets=1,
        prev_legal_balls=4,
        runs_batter=0,
        is_wicket=True,
        wicket_type="CAUGHT",
        is_super_over=True,
    )
    assert super_over["wickets"] == 2
    assert super_over["innings_complete"] is True

    # DLS Rain Revision
    dls = calculate_dls_target(
        team1_score=180,
        team1_resources_used_pct=100.0,
        team2_overs_available=15.0,
        team2_wickets_lost=2,
        max_overs=20,
    )
    assert 120 <= dls["revised_target"] <= 165
    assert dls["revised_target"] == dls["par_score"] + 1

    # Abandoned match handling in Win-Probability engine
    abandoned = win_prob_engine.evaluate_match(
        match_format="ODI",
        status="ABANDONED",
        current_innings=1,
        batting_is_home=True,
        runs=84,
        wickets=2,
        legal_balls=90,
        max_overs=50,
        target_runs=None,
    )
    assert abandoned["tie_or_draw_prob"] == 100.0
    assert abandoned["home_win_prob"] == 0.0


def test_home_matches_scorecard_commentary_and_analytics_endpoints(client: TestClient):
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.json()["is_demo_mode"] is True

    home = client.get("/api/v1/home")
    assert home.status_code == 200
    payload = home.json()
    assert len(payload["live_matches"]) >= 2
    assert all(m["is_demo"] is True for m in payload["live_matches"])

    sc = client.get("/api/v1/matches/mat-ind-aus-live/scorecard")
    assert sc.status_code == 200
    assert len(sc.json()["innings"]) == 2

    comm_hi = client.get("/api/v1/matches/mat-ind-aus-live/commentary?lang=hi")
    assert comm_hi.status_code == 200
    assert len(comm_hi.json()["deliveries"]) >= 5

    an = client.get("/api/v1/matches/mat-ind-aus-live/analytics")
    assert an.status_code == 200
    assert 0.0 <= an.json()["win_probability"]["home_win_prob"] <= 100.0


def test_players_teams_tournaments_compare_and_dls_api(client: TestClient):
    cmp_res = client.post(
        "/api/v1/players/compare",
        json={"player_a_id": "pl-kohli", "player_b_id": "pl-rohit", "format": "ODI"},
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["player_a"]["full_name"] == "Virat Kohli"
    assert len(cmp_res.json()["verdict_points"]) >= 1

    trn = client.get("/api/v1/tournaments/trn-ipl")
    assert trn.status_code == 200
    assert len(trn.json()["standings"]) >= 4

    dls_api = client.post(
        "/api/v1/analytics/dls",
        json={"team1_score": 200, "team1_resources_used_pct": 100, "team2_overs_available": 16, "team2_wickets_lost": 1, "max_overs": 20},
    )
    assert dls_api.status_code == 200
    assert dls_api.json()["revised_target"] > 100


def test_multilingual_ai_assistant_and_websocket(client: TestClient):
    for lang, q in [
        ("en", "Can India win this match and what is the required run rate?"),
        ("hi", "Explain DLS in simple language"),
        ("bn", "Compare Virat Kohli and Rohit Sharma"),
    ]:
        resp = client.post("/api/v1/ai/chat", json={"question": q, "language": lang, "match_id": "mat-ind-aus-live"})
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["reply"]) > 30
        assert "match_context_tool" in body["tools_invoked"]

    with client.websocket_connect("/ws/matches/mat-ind-aus-live") as ws:
        snap = ws.receive_json()
        assert snap["type"] == "MATCH_SNAPSHOT"
        assert snap["is_demo"] is True
        ws.send_text("ping")
        pong = ws.receive_json()
        assert pong["type"] == "PONG"


def test_auth_preferences_and_admin_rbac(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "newfan@cricpulse.ai", "username": "kolkata_knight", "full_name": "Sourav Roy", "password": "Password123!"},
    )
    assert reg.status_code == 200
    fan_token = reg.json()["access_token"]

    # Regular user MUST be blocked from Admin Console
    denied = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {fan_token}"})
    assert denied.status_code == 403

    # Update preferences (Bengali + Light theme)
    pref_res = client.put(
        "/api/v1/auth/preferences",
        headers={"Authorization": f"Bearer {fan_token}"},
        json={
            "preferred_language": "bn",
            "theme": "light",
            "favorite_team_ids": ["tm-ind", "tm-kkr"],
            "favorite_player_ids": ["pl-kohli"],
            "favorite_tournament_ids": ["trn-ipl"],
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["user"]["preferences"]["preferred_language"] == "bn"

    # Admin login succeeds and accesses Admin Console
    adm_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@cricpulse.ai", "password": "Admin@CricPulse2026"},
    )
    assert adm_login.status_code == 200
    adm_token = adm_login.json()["access_token"]

    adm_ov = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {adm_token}"})
    assert adm_ov.status_code == 200
    assert adm_ov.json()["counts"]["matches"] >= 6

    # Missing match returns clean 404 error state
    not_found = client.get("/api/v1/matches/non-existent-match-xyz")
    assert not_found.status_code == 404

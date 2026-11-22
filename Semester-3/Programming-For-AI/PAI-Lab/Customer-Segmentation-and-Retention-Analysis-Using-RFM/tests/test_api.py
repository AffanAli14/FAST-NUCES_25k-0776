"""Tests for the read-only results API (src/api.py).

Results come from the tiny_project fixture (conftest.py):
C1 F=2 M=115.00 R=11 and C2 F=1 M=18.00 R=306 -> both "Needs Attention";
C3 -> "No Qualifying Purchase".
"""
import flask
import pytest

from src import api, cli
from src.config import load_settings
from src.rfm_analysis import SEGMENT_ORDER
from tests.test_cli import run_menu


@pytest.fixture
def results_dir(tiny_project):
    settings = load_settings(tiny_project)
    cli.run_batch(settings, output=lambda *_: None)
    return settings["paths"]["rfm_output"]


@pytest.fixture
def client(results_dir):
    return api.create_app(results_dir).test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "results_available": True}


def test_without_results_only_health_works(tmp_path):
    empty = api.create_app(tmp_path / "no-results").test_client()
    assert empty.get("/health").get_json()["results_available"] is False
    for path in ("/summary", "/segments", "/customers/C1", "/segments/new/customers"):
        response = empty.get(path)
        assert response.status_code == 503
        assert "main.py --batch" in response.get_json()["error"]


def test_summary(client):
    body = client.get("/summary").get_json()
    assert body["total_customers"] == 3
    assert body["customers_with_purchase"] == 2
    assert body["total_revenue"] == 133.0
    assert [row["segment"] for row in body["segments"]] == SEGMENT_ORDER
    no_buy = body["segments"][-1]
    assert no_buy["customers"] == 1 and no_buy["mean_recency_days"] is None   # NaN -> null


def test_segments_listing(client):
    body = client.get("/segments").get_json()
    assert [row["segment"] for row in body] == SEGMENT_ORDER
    slugs = {row["slug"] for row in body}
    assert {"at-risk", "needs-attention", "no-qualifying-purchase"} <= slugs
    assert all(row["suggested_action"] for row in body)


@pytest.mark.parametrize("name", ["needs-attention", "Needs Attention", "NEEDS_ATTENTION"])
def test_segment_customers_accepts_name_or_slug(client, name):
    body = client.get(f"/segments/{name}/customers").get_json()
    assert body["segment"] == "Needs Attention"
    assert body["total"] == 2
    assert [c["customer_id"] for c in body["customers"]] == ["C1", "C2"]   # highest spend first


def test_segment_customers_pagination(client):
    first = client.get("/segments/needs-attention/customers?limit=1").get_json()
    second = client.get("/segments/needs-attention/customers?limit=1&offset=1").get_json()
    assert [c["customer_id"] for c in first["customers"]] == ["C1"]
    assert [c["customer_id"] for c in second["customers"]] == ["C2"]
    assert first["limit"] == 1 and second["offset"] == 1


def test_empty_segment_returns_empty_list(client):
    body = client.get("/segments/champions/customers").get_json()
    assert body["total"] == 0 and body["customers"] == []


@pytest.mark.parametrize("query, message", [
    ("limit=abc", "whole number"),
    ("limit=0", "at least 1"),
    (f"limit={api.MAX_LIMIT + 1}", f"at most {api.MAX_LIMIT}"),
    ("offset=-1", "whole number"),
])
def test_bad_query_parameters(client, query, message):
    response = client.get(f"/segments/new/customers?{query}")
    assert response.status_code == 400
    assert message in response.get_json()["error"]


def test_unknown_segment(client):
    response = client.get("/segments/vip/customers")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Unknown segment: vip"


def test_customer_lookup(client):
    body = client.get("/customers/c1").get_json()
    assert body["customer_id"] == "C1"
    assert body["frequency"] == 2 and body["monetary"] == 115.0 and body["recency_days"] == 11
    assert body["last_order_date"] == "2026-09-20"
    assert body["segment"] == "Needs Attention"
    for field in api.INT_COLUMNS:                       # 11, not 11.0
        assert type(body[field]) is int, field
    assert body["rfm_code"] == f'{body["r_score"]}{body["f_score"]}{body["m_score"]}'


def test_customer_without_purchase_has_nulls(client):
    body = client.get("/customers/C3").get_json()
    assert body["segment"] == "No Qualifying Purchase"
    assert body["recency_days"] is None and body["r_score"] is None


def test_unknown_customer(client):
    response = client.get("/customers/C999")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Unknown customer ID: C999"


def test_api_is_read_only(client):
    for method in (client.post, client.put, client.delete):
        response = method("/summary")
        assert response.status_code == 405
        assert response.is_json


def test_unknown_route_is_json_404(client):
    response = client.get("/nope")
    assert response.status_code == 404 and response.is_json


def test_create_app_without_flask_points_to_cli(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "Flask", None)
    with pytest.raises(RuntimeError, match="CLI menu"):
        api.create_app(tmp_path)


def test_menu_option_10_exports_and_serves_on_localhost(tiny_project, monkeypatch):
    started = {}
    monkeypatch.setattr(flask.Flask, "run", lambda self, **kw: started.update(kw))

    text, app = run_menu(tiny_project, "10", "0")
    assert started["host"] == "127.0.0.1" and started["port"] == 5000
    assert "Results API running at http://127.0.0.1:5000/" in text
    assert "API stopped." in text
    assert (app.context.settings["paths"]["rfm_output"] / "customer_rfm.csv").is_file()

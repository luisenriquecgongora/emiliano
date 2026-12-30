"""The routines daemon must not take orders from websites."""

import pytest
from fastapi.testclient import TestClient

from emiliano.routines.daemon import create_daemon_app
from emiliano.routines.scheduler import RoutineScheduler
from emiliano.routines.store import RoutineStore


@pytest.fixture
def client(tmp_path):
    scheduler = RoutineScheduler(store=RoutineStore(db_path=tmp_path / "routines.db"))
    return TestClient(create_daemon_app(scheduler), base_url="http://127.0.0.1:8766")


@pytest.mark.parametrize("origin", ["https://evil.example", "null", "http://tauri.localhost.evil.example"])
def test_websites_are_refused(client, origin):
    res = client.post("/teach/start", json={}, headers={"Origin": origin})
    assert res.status_code == 403
    assert "access-control-allow-origin" not in res.headers


@pytest.mark.parametrize("origin", ["http://tauri.localhost", "chrome-extension://abcdef", "moz-extension://1b2c-3d"])
def test_the_app_and_extension_work(client, origin):
    res = client.post("/teach/start", json={}, headers={"Origin": origin})
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == origin


def test_local_programs_work_and_other_hosts_do_not(client):
    assert client.get("/health").status_code == 200
    assert client.get("/health", headers={"Host": "evil.example"}).status_code == 400

import tempfile
from pathlib import Path
import pytest
import ui.sessions as sm


@pytest.fixture
def tmp_sessions(monkeypatch):
    tmp = Path(tempfile.mkdtemp())
    monkeypatch.setattr(sm, "SESSIONS_DIR", tmp)
    return tmp


def test_save_and_load(tmp_sessions):
    sid = "test_001"
    msgs = [{"role": "user", "content": "Привет"}]
    sm.save_session(sid, msgs)
    data = sm.load_session(sid)
    assert data["messages"] == msgs
    assert data["title"] == "Привет"


def test_list_sessions(tmp_sessions):
    sm.save_session("s1", [{"role": "user", "content": "a"}])
    sm.save_session("s2", [{"role": "user", "content": "b"}])
    lst = sm.list_sessions()
    assert len(lst) == 2
    assert {s["id"] for s in lst} == {"s1", "s2"}


def test_delete_session(tmp_sessions):
    sm.save_session("s1", [{"role": "user", "content": "x"}])
    sm.delete_session("s1")
    assert sm.list_sessions() == []
    assert sm.load_session("s1") is None


def test_load_missing(tmp_sessions):
    assert sm.load_session("nope") is None

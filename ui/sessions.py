import json
from pathlib import Path
from datetime import datetime
from typing import Optional

SESSIONS_DIR = Path("data/sessions")


def _ensure_dir():
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


def new_session_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S_%f")


def list_sessions() -> list:
    _ensure_dir()
    result = []
    for f in sorted(SESSIONS_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(f.read_text())
            result.append({
                "id": f.stem,
                "title": data.get("title", "Без названия"),
                "updated_at": data.get("updated_at", ""),
                "message_count": len(data.get("messages", [])),
            })
        except Exception:
            continue
    return result


def save_session(session_id: str, messages: list, title: Optional[str] = None):
    _ensure_dir()
    path = SESSIONS_DIR / f"{session_id}.json"
    if title is None:
        first_user = next((m["content"] for m in messages if m["role"] == "user"), "")
        title = first_user[:50] if first_user else "Без названия"
    data = {
        "id": session_id,
        "title": title,
        "updated_at": datetime.now().isoformat(),
        "messages": messages,
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def load_session(session_id: str) -> Optional[dict]:
    _ensure_dir()
    path = SESSIONS_DIR / f"{session_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def delete_session(session_id: str):
    _ensure_dir()
    path = SESSIONS_DIR / f"{session_id}.json"
    if path.exists():
        path.unlink()

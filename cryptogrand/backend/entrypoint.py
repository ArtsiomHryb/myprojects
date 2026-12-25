import socket
import sys
from pathlib import Path

import uvicorn

BASE_DIR = Path(__file__).resolve().parent.parent
PORT_FILE = BASE_DIR / "data" / "port.txt"


def main() -> int:
    PORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        PORT_FILE.unlink()
    except FileNotFoundError:
        pass

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.listen(128)

    PORT_FILE.write_text(str(port), encoding="utf-8")

    config = uvicorn.Config("app.main:app", log_level="info", access_log=False)
    server = uvicorn.Server(config)
    try:
        server.run(sockets=[sock])
    finally:
        try:
            PORT_FILE.unlink()
        except FileNotFoundError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""A fake Azure DevOps server for the manual's pages: an HTTP server on this computer.

It answers what a page's commands ask of the server, from what a test states: a project's
repositories, and a Git item's content by repository and path, or 404 where none is stated, as
Azure DevOps does for a file a branch lacks. Every other request is 404 too, and is recorded,
so a page that starts asking for more shows in the test that runs it.
"""

import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


class FakeAdo:
    """The stated files, by repository and path, and every request the server was sent."""

    def __init__(self) -> None:
        self.repositories: list[str] = []
        self.files: dict[tuple[str, str], str] = {}
        self.requests: list[str] = []
        self.unanswered: list[str] = []

    def answer(self, path: str, query: dict[str, list[str]]) -> tuple[int, dict[str, object]]:
        """Return the status and the JSON body for one GET."""
        parts = path.strip("/").split("/")
        if parts[-2:] == ["git", "repositories"]:
            listed = [
                {"id": name, "name": name, "defaultBranch": "refs/heads/main"}
                for name in self.repositories
            ]
            return 200, {"count": len(listed), "value": listed}
        if "_apis" in parts and parts[-1] == "items" and "repositories" in parts:
            repository = parts[parts.index("repositories") + 1]
            wanted = query.get("path", [""])[0]
            content = self.files.get((repository.casefold(), wanted))
            if content is not None:
                return 200, {"path": wanted, "content": content}
            return 404, {"message": f"TF401174: The item '{wanted}' could not be found"}
        self.unanswered.append(path)
        return 404, {"message": "not known to the fake server"}


@contextmanager
def serving(fake: FakeAdo) -> Iterator[str]:
    """Serve the fake on a free port of 127.0.0.1; yield its collection's address."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            found = urlparse(self.path)
            fake.requests.append(self.path)
            status, body = fake.answer(found.path, parse_qs(found.query))
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/collection"
    finally:
        server.shutdown()
        server.server_close()

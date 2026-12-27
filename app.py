"""Run the assistant in your browser: python app.py"""
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import rag

HERE = Path(__file__).parent
PORT = 8000
INDEX = rag.Index(rag.load_chunks())
ONE_AT_A_TIME = threading.Lock()  # a laptop can only run one answer at once


class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind="application/json", status=200):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/document.pdf":
            pdf = HERE / "data" / "aicte_btech_ai_ds_curriculum.pdf"
            self.send(pdf.read_bytes(), "application/pdf")
        else:
            self.send({"error": "Not found"}, status=404)

    def do_POST(self):
        if self.path != "/ask":
            return self.send({"error": "Not found"}, status=404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            question = str(json.loads(self.rfile.read(size))["question"])[:500]
            with ONE_AT_A_TIME:
                self.send(rag.ask(INDEX, question))
        except rag.AssistantError as error:
            self.send({"error": str(error)}, status=503)
        except (ValueError, KeyError, TypeError):
            self.send({"error": "Bad request"}, status=400)

    def log_message(self, *args):
        pass


def main():
    try:
        # 127.0.0.1 means only this computer can open the page.
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit(f"Port {PORT} is busy. Close the other copy of this app and try again.")
    address = f"http://127.0.0.1:{PORT}"
    print(f"Assistant ready at {address}  (press Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()

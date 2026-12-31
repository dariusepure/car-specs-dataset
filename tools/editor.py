#!/usr/bin/env python3
"""Zero-dependency local web editor for car-specs-dataset JSON files.

Usage:
    python3 tools/editor.py
    python3 tools/editor.py --port 8765
"""

import argparse
import json
import os
import sys
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
LOGOS_DIR = os.path.join(ROOT_DIR, "logos")
HTML_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "editor.html")


def safe_logo_path(brand: str):
    if not brand or any(sep in brand for sep in ("/", "\\", "..")):
        return None
    if not brand.endswith(".png"):
        return None
    path = os.path.abspath(os.path.join(LOGOS_DIR, brand))
    if not path.startswith(os.path.abspath(LOGOS_DIR) + os.sep):
        return None
    return path


def safe_car_path(brand: str, model: str):
    if not brand or not model:
        return None
    if any(sep in brand or sep in model for sep in ("/", "\\", "..")):
        return None
    path = os.path.abspath(os.path.join(DATA_DIR, brand, f"{model}.json"))
    if not path.startswith(os.path.abspath(DATA_DIR) + os.sep):
        return None
    return path


def build_index():
    index = {}
    if not os.path.isdir(DATA_DIR):
        return index
    for brand in sorted(os.listdir(DATA_DIR)):
        bdir = os.path.join(DATA_DIR, brand)
        if not os.path.isdir(bdir):
            continue
        models = sorted(
            os.path.splitext(fn)[0]
            for fn in os.listdir(bdir)
            if fn.endswith(".json") and os.path.isfile(os.path.join(bdir, fn))
        )
        if models:
            index[brand] = models
    return index


class EditorHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write(f"[editor] {fmt % args}\n")

    def _send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            with open(HTML_PATH, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path.startswith("/logos/"):
            fname = urllib.parse.unquote(parsed.path[len("/logos/"):])
            lpath = safe_logo_path(fname)
            if not lpath or not os.path.isfile(lpath):
                self.send_response(404)
                self.end_headers()
                return
            with open(lpath, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=3600")
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/index":
            self._send_json(200, build_index())
            return

        if parsed.path == "/api/car":
            qs = urllib.parse.parse_qs(parsed.query)
            brand = qs.get("brand", [""])[0]
            model = qs.get("model", [""])[0]
            path = safe_car_path(brand, model)
            if not path or not os.path.isfile(path):
                self._send_json(404, {"error": "File not found"})
                return
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._send_json(200, data)
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/car":
            self._send_json(404, {"error": "Not found"})
            return

        qs = urllib.parse.parse_qs(parsed.query)
        brand = qs.get("brand", [""])[0]
        model = qs.get("model", [""])[0]
        path = safe_car_path(brand, model)
        if not path:
            self._send_json(400, {"error": "Invalid brand/model"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            self._send_json(400, {"error": f"Invalid JSON: {exc}"})
            return

        if not isinstance(data, dict) or "generations" not in data:
            self._send_json(400, {"error": "JSON must be an object with 'generations'"})
            return

        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

        self._send_json(200, {"ok": True, "path": f"data/{brand}/{model}.json"})


def main():
    parser = argparse.ArgumentParser(description="Visual JSON editor for car-specs-dataset")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), EditorHandler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Car Specs Editor running at {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

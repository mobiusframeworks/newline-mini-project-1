"""STEP 3 (phone version): the same blind human labeling as step3_human_label.py, as a tap-through web page.

Same items (same round-robin pick across categories, same seed), same rubric text, same output:
every label is validated through the Pydantic LabelRecord and appended to
data/<run>/step3_human_labels.jsonl, so Steps 5 and 6 read it unchanged. The CLI and this page
can be mixed: whatever is already labeled is skipped. The judge's labels are never sent to the page.

Usage:
    python -m pipeline.step3_label_server --run baseline --limit 20
    # then open http://<this machine's Tailscale IP>:8795 on your phone
"""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from pydantic import ValidationError

from pipeline import config
from pipeline.rubric import RUBRIC
from pipeline.schemas import LabelRecord
from pipeline.step3_human_label import pick_items
from pipeline.utils import append_jsonl, now, read_jsonl

PAGE = Path(__file__).with_name("label_app.html")


def make_handler(run_name: str, limit: int, seed: int):
    run_dir = config.DATA_DIR / run_name
    out_path = run_dir / "step3_human_labels.jsonl"
    passed = read_jsonl(run_dir / "step2_passed.jsonl")
    if not passed:
        raise SystemExit(f"No gated items in {run_dir}. Run Step 2 first.")
    by_id = {r["trace_id"]: r for r in passed}
    # Labeled items count toward the target and sit outside the queue, as in the CLI.
    order = [r["trace_id"] for r in pick_items(passed, len(passed), seed)]

    def done_ids() -> set[str]:
        return {r["trace_id"] for r in read_jsonl(out_path)}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj) -> None:
            self._send(code, json.dumps(obj).encode(), "application/json")

        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if url.path == "/api/rubric":
                return self._json(200, {"run": run_name, "limit": limit,
                                        "dimensions": [{"id": d} | r for d, r in RUBRIC.items()]})
            if url.path == "/api/next":
                skip = set(parse_qs(url.query).get("skip", [""])[0].split(","))
                done = done_ids()
                nxt = next((t for t in order if t not in done and t not in skip), None)
                payload = {"labeled": len(done), "limit": limit, "item": None}
                if nxt and len(done) < limit:
                    r = by_id[nxt]  # item content only: no judge labels, no gate details
                    payload["item"] = {"trace_id": nxt, "category": r["category"],
                                       "difficulty": r.get("difficulty"), **r["item"]}
                return self._json(200, payload)
            self._json(404, {"error": "not found"})

        def do_POST(self):
            if urlparse(self.path).path != "/api/label":
                return self._json(404, {"error": "not found"})
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                tid = body["trace_id"]
                if tid not in by_id:
                    return self._json(400, {"error": f"unknown trace_id {tid}"})
                if tid in done_ids():
                    return self._json(409, {"error": "already labeled"})
                record = LabelRecord(trace_id=tid, labeler="human", timestamp=now(),
                                     **{d: int(body["labels"][d]) for d in config.DIMENSIONS})
            except (KeyError, ValueError, TypeError, ValidationError) as e:
                return self._json(400, {"error": str(e)})
            note = (body.get("note") or "").strip() or None
            append_jsonl(out_path, record.model_dump() | {"category": by_id[tid]["category"], "note": note})
            print(f"saved {tid}  overall {'PASS' if record.overall_pass else 'FAIL'}")
            self._json(200, {"ok": True, "overall_pass": record.overall_pass})

    return Handler


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--limit", type=int, default=20, help="how many items to label (spec minimum: 20)")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--host", default="127.0.0.1", help="use your Tailscale IP to reach it from a phone")
    p.add_argument("--port", type=int, default=8795)
    a = p.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(a.run, a.limit, a.seed))
    print(f"Labeling {a.run} -> http://{a.host}:{a.port}  (Ctrl+C to stop)")
    srv.serve_forever()

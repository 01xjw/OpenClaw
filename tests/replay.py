"""Loopback contract test with deterministic fixtures. Never contacts Strata."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import workshop


class Handler(BaseHTTPRequestHandler):
    def send(self, obj, stream=False):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream" if stream else "application/json")
        self.end_headers()
        if stream:
            for data in obj:
                self.wfile.write(f"data: {json.dumps(data)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
        else:
            self.wfile.write(json.dumps(obj).encode())

    def do_GET(self):
        self.send({"data": [{"id": "fixture"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["model"] == "fixture"
        msgs = body["messages"]
        prompt = str(msgs[-1]["content"])
        answer = "OK"
        call = None
        if msgs[-1]["role"] == "tool":
            answer = "RC719 LOWEST=M3"
        elif prompt == "Reply OK":
            answer = "OK"
        elif "Call lookup" in prompt:
            call = ("lookup", {"id": 7})
        elif "Reply only" in prompt:
            answer = prompt.split()[-1]
        elif "decoder.md" in prompt:
            source = workshop.ROOT / ".challenge/escape-claw-text/temp_decoder/temperature.py"
            code = source.read_text(encoding="utf8").replace(" // 100", " / 100")
            call = ("write", dict(path="temperature.py", content=code))
        elif "corrected" in prompt:
            name = "typing_stats.py" if "typing_stats.py" in prompt else "stats.py"
            path = "solutions/typing_stats.py" if name.startswith("typing") else "open_type_faster/stats.py"
            code = (workshop.ROOT / path).read_text(encoding="utf8")
            call = ("write", dict(path=name, content=code.replace(
                "correct // (total_typed + 1)", "correct / total_typed")))
        elif "receipt.txt" in prompt:
            answer = "CORNER CAFE 2026-0918-0457 380.00"
        else:
            answer = "Fixture only. Review build_report and summarize for repeated string concatenation."
        message = dict(role="assistant", content=answer)
        if call:
            message = dict(role="assistant", content=None, tool_calls=[dict(
                id="call_demo", type="function", index=0,
                function=dict(name=call[0], arguments=json.dumps(call[1])))])
        finish = "tool_calls" if call else "stop"
        meta = dict(id="chatcmpl-test", model="fixture", created=1)
        if body.get("stream"):
            self.send([dict(meta, object="chat.completion.chunk", choices=[dict(
                index=0, delta=delta, finish_reason=reason)])
                for delta, reason in [(message, None), ({}, finish)]], True)
        else:
            self.send(dict(meta, object="chat.completion", choices=[dict(
                index=0, message=message, finish_reason=finish)]))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    os.environ.update(STRATA_MODEL="fixture", STRATA_API_KEY="fake",
                      STRATA_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1")
    print("MOCK REPLAY ONLY")
    if sys.argv[1:] == ["check"]:
        workshop.check()
    else:
        workshop.main()

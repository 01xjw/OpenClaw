"""OpenAI-compatible Strata preflight. No credential logging or redirects."""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parent


class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def settings():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.strip().partition("=")
            if key in ("STRATA_BASE_URL", "STRATA_API_KEY", "STRATA_MODEL", "STRATA_CONTEXT"):
                os.environ.setdefault(key, value.strip())
    base, key, model = [os.getenv("STRATA_" + k, "").strip() for k in
                        ("BASE_URL", "API_KEY", "MODEL")]
    url = urlsplit(base)
    if not url.hostname or url.username or url.query or url.fragment or (
        url.scheme != "https" and not (url.scheme == "http" and url.hostname in
                                      ("localhost", "127.0.0.1", "::1"))):
        raise ValueError("Set STRATA_BASE_URL to the HTTPS endpoint ending in /v1")
    if not key or not model or not base.rstrip("/").endswith("/v1"):
        raise ValueError("Check STRATA_API_KEY, STRATA_MODEL and /v1 base URL")
    return base.rstrip("/"), key, model


def request(path, **payload):
    base, key, model = settings()
    data = json.dumps(dict(model=model, **payload)).encode() if payload else None
    req = Request(base + path, data, {"Authorization": "Bearer " + key,
                                     "Content-Type": "application/json"})
    return build_opener(Direct).open(req, timeout=120)


def chat(messages, **args):
    with request("/chat/completions", messages=messages, **args) as response:
        result = json.load(response)
        print("tokens", result.get("usage", {}).get("total_tokens", "n/a"))
        return result["choices"][0]["message"]


def user(content):
    return {"role": "user", "content": content}


def stream(marker):
    start = time.monotonic()
    output = ""
    first = None
    with request("/chat/completions", messages=[user("Reply only " + marker)],
                 stream=True) as response:
        for raw in response:
            if not raw.startswith(b"data:"):
                continue
            event = raw[5:].strip()
            if event == b"[DONE]":
                if marker in output:
                    return dict(first_text_s=round(first - start, 3),
                                total_s=round(time.monotonic() - start, 3))
                break
            for choice in json.loads(event)["choices"]:
                output += choice["delta"].get("content") or ""
                if first is None and output:
                    first = time.monotonic()
    raise RuntimeError("Incomplete or incorrect SSE response")


def streamed_lookup(messages, tool):
    """Collect split tool names and JSON arguments before checking the call."""
    name, arguments, call_id = "", "", ""
    with request("/chat/completions", messages=messages, tools=[tool],
                 stream=True) as response:
        for raw in response:
            if not raw.startswith(b"data:"):
                continue
            event = raw[5:].strip()
            if event == b"[DONE]":
                if call_id and name == "lookup" and json.loads(arguments) == {"id": 7}:
                    return
                break
            for choice in json.loads(event)["choices"]:
                for call in choice["delta"].get("tool_calls") or []:
                    fn = call.get("function") or {}
                    name += fn.get("name") or ""
                    arguments += fn.get("arguments") or ""
                    call_id += call.get("id") or ""
    raise RuntimeError("Incomplete streamed tool call")


def check():
    model = settings()[2]
    with request("/models") as response:
        ids = [row["id"] for row in json.load(response)["data"]]
    if model not in ids:
        raise ValueError(f"Model unavailable. Advertised IDs {ids}")
    print("Model", model)
    if "OK" not in chat([user("Reply OK")])["content"]:
        raise RuntimeError("Chat failed")
    tool = dict(type="function", function=dict(name="lookup",
                description="Return workshop code", parameters={"type": "object",
                "properties": {"id": {"type": "integer"}}, "required": ["id"]}))
    messages = [user("Call lookup with id 7. Repeat the returned code verbatim.")]
    streamed_lookup(messages, tool)
    msg = chat(messages, tools=[tool])
    call, = msg["tool_calls"]
    fn = call["function"]
    if fn["name"] != "lookup" or json.loads(fn["arguments"]) != {"id": 7}:
        raise RuntimeError("Incorrect tool call")
    messages.extend([msg, dict(role="tool", tool_call_id=call["id"], content="RC719")])
    if "RC719" not in chat(messages, tools=[tool])["content"]:
        raise RuntimeError("Tool result was lost")
    with ThreadPoolExecutor(2) as pool:
        print("Concurrent SSE seconds", list(pool.map(stream, ["RC11", "RC22"])))


if __name__ == "__main__":
    check()

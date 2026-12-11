"""Minimal MCP client for the Figma remote MCP server.

Use when the figma MCP tools are not in the current session's registry (a server added
mid-session only reaches sessions started afterwards) or when scripting many calls in one
kernel. Credentials are the ones `hermes mcp add --auth oauth` cached.

    from figma_mcp import FigmaMCP
    f = FigmaMCP()
    f.call("get_metadata", {"fileKey": KEY})
    f.call("use_figma", {"fileKey": KEY, "sessionId": SESS, "code": js,
                        "description": "...", "skillNames": "resource:figma-use"})

`call()` returns the JSON payload the server put in content[0] (content[1] is boilerplate
instructions). `resource(uri)` reads an MCP resource such as
skill://figma/figma-use/SKILL.md.
"""
import json
import os
import urllib.error
import urllib.request

URL = "https://mcp.figma.com/mcp"
TOKEN_PATH = os.path.expanduser("~/.hermes/mcp-tokens/figma.json")


def _token():
    with open(TOKEN_PATH) as f:
        return json.load(f)["access_token"]


class FigmaMCP:
    def __init__(self, url=URL, token_path=TOKEN_PATH):
        self.url = url
        self.token_path = token_path
        self.tok = _token() if token_path == TOKEN_PATH else json.load(open(token_path))["access_token"]
        self.sid = None
        self._connect()

    def _post(self, payload):
        headers = {
            "Authorization": f"Bearer {self.tok}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode(), headers=headers, method="POST"
        )
        try:
            r = urllib.request.urlopen(req, timeout=180)
            return r.status, dict(r.headers), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode()

    def _connect(self):
        _, hd, _ = self._post(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "hermes", "version": "1.0"},
                },
            }
        )
        self.sid = hd.get("Mcp-Session-Id")
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    @staticmethod
    def _parse(body):
        frames = [json.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]
        return frames[-1] if frames else {}

    def rpc(self, method, params=None, rid=10):
        _, _, body = self._post(
            {"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}
        )
        return self._parse(body)

    def call(self, tool, args=None, rid=20):
        r = self.rpc("tools/call", {"name": tool, "arguments": args or {}}, rid)
        if "error" in r:
            return {"error": r["error"]}
        parts = [c["text"] for c in r.get("result", {}).get("content", []) if c.get("type") == "text"]
        if not parts:
            return {"text": ""}
        try:
            return json.loads(parts[0])
        except json.JSONDecodeError:
            return {"text": parts[0], "notes": parts[1:]}

    def resource(self, uri):
        r = self.rpc("resources/read", {"uri": uri}, rid=41)
        return "\n".join(c.get("text", "") for c in r.get("result", {}).get("contents", []))

    def screenshot(self, file_key, node_id, session_id=None, path=None):
        args = {"fileKey": file_key, "nodeId": node_id}
        if session_id:
            args["sessionId"] = session_id
        meta = self.call("get_screenshot", args, rid=81)
        url = meta["image_url"]
        if path:
            urllib.request.urlretrieve(url, path)
        return url, path

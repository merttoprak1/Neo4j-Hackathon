## For coding agents

Owners paste this into their own Codex configuration file, as described in the Codex MCP documentation. Codex never edits configuration outside the repo (`AGENTS.md`, "Stay inside the repo").

Claude Code reads `.mcp.json` from the repo root. It starts `relate serve` on `./data/kitwise.rl` with `--read-only` and `--mcp stdio`, and sets `DO_NOT_TRACK=1`. The server speaks stdio to the agent. It does not bind a public host.

```toml
[mcp_servers.kitwise-graph]
command = "relate"
args = ["serve", "--database", "/ABSOLUTE/PATH/TO/repo/data/kitwise.rl", "--read-only", "--mcp", "stdio"]
env = { DO_NOT_TRACK = "1" }
```

**Verified behavior.** In read-only mode the server exposes two tools:
- `read_cypher`, with arguments `{"statement": str, "parameters": object}`;
- `get_schema`, with argument `{"sample_size": int}`.

Example questions:
- "Which adapters let Canon EF lenses work on mirrorless bodies?"
- "Which bodies can use a Nikon AF 50mm f/1.8D, and do they autofocus?"

### Neo4j Browser

Relate speaks Bolt, so Neo4j Browser can draw `data/kitwise.rl` with nothing uploaded. Relate 1.2.0 agrees to Bolt 5.4. Start the loopback server with `bash scripts/serve_bolt.sh`, then paste a query from `docs/browser-queries.cypher`. While it is running, `python scripts/check_bolt.py --port 7687` checks the handshake.

- Connect with the URL `bolt://localhost:7687`, user `relate`, password `kitwise-demo`.
- If the hosted Browser can't reach localhost in your web browser, use Neo4j Desktop's Browser instead.
- If a strict tool rejects the server, add `--bolt-identity Neo4j/5.26.0` to the `relate serve` line. That's a documented Relate flag. Tools then accept the server without it claiming full Neo4j feature parity.
- Without `--auth`, Relate generates a token and saves it as `<store>.auth-token`. The script always passes `--auth`, and `.gitignore` excludes `*.auth-token`.
- Never pass `--host 0.0.0.0`: `serve` has no TLS.

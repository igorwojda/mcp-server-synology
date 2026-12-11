# 💾 Synology MCP Server

![Synology MCP Server](assets/banner.png)

Let an AI agent run your Synology NAS. This [Model Context Protocol](https://modelcontextprotocol.io) server gives Claude, Cursor, Codex and other MCP clients more than 110 tools for files, downloads, health, DSM updates, containers, iSCSI, NFS, users and the reverse proxy, with confirmation before anything destructive.

- **Built for agents.** Every tool has a title, a description that names related tools, a JSON schema and safety annotations. The server tells the model where to start and which calls are expensive.
- **Safe by default.** Destructive calls ask you first, deletes go to a trash folder, every call lands in an audit log, and you can confine writes to chosen folders or run read-only.
- **Current MCP.** Speaks MCP `2026-07-28` over stdio and Streamable HTTP. Older clients still work through the `initialize` fallback.

## 🚀 Quick start

You need [uv](https://docs.astral.sh/uv/) and a DSM 7 account for the server (a dedicated, non-admin user is best).

1. Create `~/.config/synology-mcp/settings.json`:

   ```json
   {
     "synology": {
       "home": {
         "host": "192.168.1.100",
         "port": 5000,
         "username": "mcp",
         "password": "your_password"
       }
     }
   }
   ```

2. Lock it down (the server refuses to read it otherwise):

   ```bash
   chmod 600 ~/.config/synology-mcp/settings.json
   ```

3. Add the server to your client:

   ```bash
   claude mcp add synology -- uvx --from git+https://github.com/igorwojda/mcp-server-synology mcp-server-synology
   ```

4. Ask: *"How healthy is my NAS?"* The agent calls `health_summary`.

> [!NOTE]
> The `mcp-server-synology` package on PyPI is the [upstream project](https://github.com/atom2ueki/mcp-server-synology), not this fork. Install from Git as shown, or from a clone.

## 🔌 Connect a client

**Command-line clients:**

```bash
# Claude Code (add --scope user to use it in every project)
claude mcp add synology -- uvx --from git+https://github.com/igorwojda/mcp-server-synology mcp-server-synology

# OpenAI Codex CLI
codex mcp add synology -- uvx --from git+https://github.com/igorwojda/mcp-server-synology mcp-server-synology
```

**Clients with a JSON config:** add this entry:

```json
{
  "mcpServers": {
    "synology": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/igorwojda/mcp-server-synology", "mcp-server-synology"]
    }
  }
}
```

| Client | Config file |
|---|---|
| Claude Desktop | macOS `~/Library/Application Support/Claude/claude_desktop_config.json`, Windows `%APPDATA%\Claude\claude_desktop_config.json` |
| Cursor | Settings → MCP |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` |
| Continue (VS Code) | `.continue/config.json` |

**Remote clients** (Claude connectors, anything that takes a URL): run the server in HTTP mode behind HTTPS and add `https://<your-host>/mcp`. See [docs/remote-http.md](docs/remote-http.md).

## 📦 Other ways to run it

**From a clone:**

```bash
git clone https://github.com/igorwojda/mcp-server-synology.git
cd mcp-server-synology
uv venv && uv pip install -e .
python main.py                 # stdio
MCP_HTTP=true python main.py   # Streamable HTTP on :8765/mcp
```

**With Docker:**

```bash
docker compose up -d --build                              # stdio, for local clients
docker compose -f docker-compose.http.yml up -d --build   # Streamable HTTP
```

For a local client, use `docker compose -f /path/to/mcp-server-synology/docker-compose.yml run --rm synology-mcp` as the command. The compose files mount `~/.config/synology-mcp` into the container. Images for `linux/amd64` and `linux/arm64` are published to `ghcr.io/igorwojda/mcp-server-synology` on each release.

**With Xiaozhi:** set `ENABLE_XIAOZHI=true` and `XIAOZHI_TOKEN` (or `xiaozhi` in settings.json) and the server serves Xiaozhi over a `wss://` WebSocket next to stdio. See [docs/xiaozhi.md](docs/xiaozhi.md).

## 🛠️ What it can do

| Area | Tools | Highlights |
|---|---|---|
| Session | 4 | `session_status`, `nas_list`; `session_login` and `session_logout` when auto-login is off |
| File Station | 20 | list, search, read, create, copy, move, delete to trash, folder size, MD5, thumbnails, archives, sharing links |
| Download Station | 8 | create, pause, resume and delete download tasks |
| Health | 13 | `health_summary`, disks and SMART, volumes, storage pools, UPS, network, logs |
| Updates & security | 9 | `update_status`, `security_posture`, SSH/Telnet, auto-block, HTTPS redirect, DSM update |
| iSCSI | 8 | create and delete LUNs and targets, map LUNs |
| Container Manager | 33 | containers, Compose projects, images, registries, networks |
| NFS | 4 | NFS service and per-share permissions |
| Shared folders | 1 | `share_create` |
| Users & groups | 11 | users, groups, membership, per-share permissions |
| Reverse proxy | 6 | Login Portal reverse proxy entries and access profiles |

Every tool and its arguments: [docs/tools.md](docs/tools.md).

File Station paths are share-relative: `/photo/2024`, not `/volume1/photo/2024`.

## 🛡️ Safety

- **Confirmation.** Destructive calls (deletes, overwrites, public sharing links, password changes, and anything that grants access: new users, admin group membership, reverse-proxy entries, iSCSI targets, auto-block exemptions) show you a form that says what will happen, and run only after you approve. Clients that can't show a form get `confirmation_required` and nothing runs.
- **Strict arguments.** A call with an argument the tool doesn't declare, or of the wrong type, is refused before it reaches the NAS.
- **Trash.** `file_delete` moves files to `<share>/#trash/<date>/` when it can, so a mistake is recoverable.
- **Audit log.** Every call is appended to `logs/audit.jsonl` with secrets masked. A destructive call that can't be logged is refused.
- **Write roots.** `MCP_FILESTATION_WRITE_PATHS=/volume1/media` confines File Station writes to those folders.
- **Profiles.** `MCP_TOOL_PROFILE=read_only` or `no_destructive` removes tools from the catalog; `MCP_DISABLED_TOOL_DOMAINS=container,nfs` removes whole areas. A misspelled safety setting stops the server instead of falling back to `full`.
- **HTTP token.** `MCP_HTTP_TOKEN` makes the HTTP endpoint require `Authorization: Bearer <token>`.

Details, settings and caveats (including why Container Manager inventory calls are expensive): [docs/safety.md](docs/safety.md).

## ⚙️ Configuration

`~/.config/synology-mcp/settings.json` holds one or more NAS units, server options and the Xiaozhi settings. Highlights:

- **Several NAS units:** add more entries under `synology`; tools take `nas_name` to pick one.
- **No password in the file:** `"password_env": "NAS_PASSWORD"` reads it from an environment variable.
- **2FA:** a one-time `otp_code` on first login, then a long-lived `device_id`.
- **Reverse-proxied NAS:** `"url": "https://nas.example.com"` instead of `host`/`port`.
- **TLS:** set `"verify_ssl": true` (per NAS, or under `server`) when the NAS has a valid certificate.

Every field, the `.env` fallback, Windows file permissions and the 2FA steps: [docs/configuration.md](docs/configuration.md).

## 🔗 MCP protocol

| Version | How a client talks to it |
|---|---|
| `2026-07-28` | No handshake. Each request carries its version in `params._meta` (over HTTP also in the `MCP-Protocol-Version`, `Mcp-Method` and `Mcp-Name` headers); `server/discover` returns versions, capabilities and instructions |
| `2025-11-25` and earlier | `initialize` handshake first, handled by the SDK fallback |

What a client gets:

- **Results** as one JSON object, twice: `structuredContent`, which starts with an `untrusted_data_notice`, and JSON text wrapped in `<untrusted-data>` tags, because both carry NAS-written strings. Lists come back under `items`.
- **Failures** with `isError: true` and `{"success": false, "error": {"code": "...", "message": "..."}}`, for example `authentication_failed`, `path_outside_roots`, `confirmation_required`.
- **No `outputSchema`.** DSM payloads differ by API and DSM version, so the only schema true for every tool is "an object"; declaring it on every tool would cost tokens and tell the model nothing.

Built on the official [`mcp` Python SDK](https://github.com/modelcontextprotocol/python-sdk) 2.3. The Xiaozhi bridge speaks Xiaozhi's own `2024-11-05` dialect.

## 🧠 Agent skills

Two [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills) ship with the server:

- [`skills/synology-nas/`](skills/synology-nas/) teaches an agent to pick the right tool, target the right NAS and prefer aggregate calls such as `health_summary`.
- [`skills/synology-recovery/`](skills/synology-recovery/) is a runbook for restoring files from Btrfs snapshots after an accidental delete.

Install: copy or symlink the folder into `~/.claude/skills/` (Claude Code), or upload it in the Skills settings (Claude.ai, Claude Desktop).

## 🧑‍💻 Development

```bash
uv venv && uv pip install -e ".[test]"
pytest -m "not real_nas and not destructive"
ruff check src/ tests/ && mypy src/
```

Tests need no NAS. How to add a tool, and the rules the server relies on: [AGENTS.md](AGENTS.md). Changes: [CHANGELOG.md](CHANGELOG.md).

## 🙏 Credits

This project is a fork of [atom2ueki/mcp-server-synology](https://github.com/atom2ueki/mcp-server-synology) by Tony Li, released under the [MIT License](LICENSE). Thanks to Tony and every contributor to the original repository.

# Remote deployment over Streamable HTTP

By default the server speaks **stdio**, which means the MCP client has to spawn the process locally (or via a bridge such as SSH/docker exec). For setups where the NAS is remote (different machine from where Claude/Cursor runs), set `MCP_HTTP=true` and the server serves **native Streamable HTTP** from uvicorn in the same process — no `mcp-proxy` sidecar and no separate `/sse` endpoint. This makes it consumable by any MCP client that supports URL-based connectors — exactly like `ha-mcp` or other "remote" MCP servers.

## Architecture

```
[Claude Desktop / Cursor / ...]
        │
        │ HTTPS (URL connector)
        ▼
[Reverse proxy: DSM / Nginx / Traefik / Caddy]
        │  (TLS termination + auth)
        │ HTTP localhost:8765
        ▼
[Docker container]
  └─ python main.py
       └─ uvicorn → Streamable HTTP at /mcp
```

## Deploy

1. All dependencies come from `pyproject.toml`: `mcp>=2.3.0` ships starlette,
   uvicorn, and sse-starlette, so the same image serves both stdio and
   Streamable HTTP — no extra build arg or separate requirements file.
2. Use the provided `docker-compose.http.yml`:

```bash
# Edit credentials in docker-compose.http.yml first
docker compose -f docker-compose.http.yml up -d --build
docker logs -f synology-mcp-http
```

You should see the server log `Starting Streamable HTTP MCP server on http://0.0.0.0:8765/mcp` and the auto-login succeed. uvicorn's own `Uvicorn running on …` banner is *not* printed at the compose file's defaults — it is INFO on the `uvicorn.error` logger, which the server pins to `warning` unless `DEBUG=true`.

### Pre-built image

Instead of building locally, you can pull the image published to GitHub Container Registry on every release (`linux/amd64` and `linux/arm64`, so it also runs on ARM-based NAS models):

```bash
docker pull ghcr.io/igorwojda/mcp-server-synology:latest   # or pin a release tag, e.g. :X.Y.Z
```

Tags: `X.Y.Z` and `X.Y` per stable release, `latest` for the newest stable release (pre-releases only get their own version tag, never `latest`), and `edge` for manual builds from a branch. This fork has not published a release yet, so build locally (above) until it does. To use it with `docker-compose.http.yml`, replace `build: .` with `image: ghcr.io/igorwojda/mcp-server-synology:latest` (or a pinned `X.Y.Z`). Like the locally built image, it contains no credentials; pass them at run time as described above.

GHCR creates the package as **private** on first publish; the maintainer makes it public once (Packages → mcp-server-synology → Package settings → Change visibility). Until then, `docker pull` fails anonymously — you can still pull after `docker login ghcr.io` with a GitHub token that has `read:packages`.

## Reverse proxy

Most MCP clients require HTTPS, so the HTTP endpoint must be fronted by a TLS-terminating reverse proxy. For DSM users, the built-in **Login Portal → Reverse Proxy** does the job:

- **Source**: `HTTPS`, hostname `synology-mcp.example.com`, port `443`
- **Destination**: `HTTP`, `localhost`, port `8765`
- **Custom Headers**: none required — Streamable HTTP is plain POST/GET on a single endpoint, not a WebSocket upgrade. The *Create → WebSocket* preset is harmless if you already apply it elsewhere (it sets `Connection: upgrade` only for real upgrade requests), but it is not what keeps a stream open

For Nginx, the equivalent is:

```nginx
location / {
    proxy_pass http://localhost:8765;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    # Responses may stream as long-lived text/event-stream
    proxy_buffering off;
    proxy_cache off;
    proxy_read_timeout 24h;
}
```

## Client configuration

In Claude Desktop (or any MCP client that supports remote connectors), add a custom connector pointing at:

```
https://synology-mcp.example.com/mcp
```

## Require a token

Anyone who reaches the endpoint can run every tool with the NAS credentials. Set a long random token and the server refuses any request without it (`401`):

```bash
MCP_HTTP_TOKEN=$(openssl rand -hex 32)
```

Clients send it as a header, for example `claude mcp add --transport http synology https://synology-mcp.example.com/mcp --header "Authorization: Bearer <token>"`. The server logs a warning at startup when it binds to anything but loopback without a token.

The path is whatever `MCP_HTTP_PATH` is set to (default `/mcp`). No `command`, no `args`, no local Python — just a URL.

## Security

The server does **not** implement any application-level authentication — anything that can reach the HTTP endpoint can call every tool. It does enable the MCP SDK's DNS-rebinding protection, which rejects requests whose `Host`/`Origin` headers are not on an allowlist (`MCP_HTTP_ALLOWED_HOSTS` / `MCP_HTTP_ALLOWED_ORIGINS`, defaulting to loopback). Behind a reverse proxy set both, minding the differing formats — hosts are bare (`synology-mcp.example.com`), origins are scheme-qualified (`https://synology-mcp.example.com`), as in the commented examples in `docker-compose.http.yml`. That guards browsers against rebinding attacks; it is **not** authentication. Mitigations:

- Keep it on a private network or behind a VPN
- Leave the published port on loopback (`docker-compose.http.yml` binds `127.0.0.1:8765`) so only a same-host reverse proxy can reach it
- Use the reverse proxy to enforce an IP allow-list
- Add Basic Auth / mTLS / OAuth2 proxy at the reverse proxy layer
- Use a dedicated low-privilege DSM user (see [configuration.md](configuration.md))

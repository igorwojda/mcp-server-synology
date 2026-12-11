# Safety: confirmation, audit trail, write roots, profiles, trash

Every tool call appends a JSON result record to `logs/audit.jsonl` — the tool, its risk class, the path it acted on, redacted arguments, the outcome and the duration. It is deliberately independent of DSM: reading Log Center needs an admin account, and the MCP account is not one (`SYNO.Core.SyslogClient.Log` returns error 105).

```json
{"ts":"2026-10-23T01:25:36.412+00:00","event":"tool_call","run":"9f3c1a2b8d4e","pid":7,
 "tool":"file_delete","risk":"destructive","target":"/media/library/Movies/Old/Movie.mkv",
 "args":{"path":"/media/library/Movies/Old/Movie.mkv"},"outcome":"ok","duration_ms":41}
```

- **Fail closed for destructive calls.** Before a tool classified `destructive` runs, the server persists and flushes a `tool_intent` record. If it cannot, the call is refused with `audit_unavailable` — an unrecorded destructive action is not allowed to happen. Set `MCP_AUDIT=false` only if you deliberately want no trail (and no such protection).
- **`duration_ms` is a measurement or `null`.** Records that are not timed calls carry `null`: the `tool_intent` marker, `delete_placement`, the refusals decided during validation (`unknown_tool`, `rejected_unknown_argument`, `rejected_by_profile`, the `confirmation_*` refusals), and `confirmation_requested`, which asks the client for consent rather than refusing. The `_record_audit` paths among those used to record the monotonic clock's absolute reading — a `duration_ms` of ~1.1e9 on a machine with 12.8 days of uptime — while the two direct writes used `0`, which reads as "took no time". The `ok`/`error` record of a completed call still reports a measured duration.
- **Best effort after the fact.** If the append fails after an action already ran, the loss is reported on stderr and the tool result is unchanged.
- **Secrets are masked by key name** (`password`, `passwd`, `token`, `api_key`, `session`, `sid`, `chap_password`, …); long values such as file bodies are truncated to 512 characters.
- **Rotation** is size-based: `audit.jsonl` → `.1` … `.5` by default.

Tools also carry **MCP annotations** (`readOnlyHint`, `destructiveHint`, plus `idempotentHint` on writes that can be safely repeated and `openWorldHint: true` only on the few tools that make the NAS reach the internet — registry pulls and searches, download tasks, DSM update downloads) and a human-readable **`title`**, declared on each tool's `ToolSpec` in `src/tools/` next to its description, JSON schema and handler. A spec cannot be constructed without a classification, so no tool can ship unannotated. They let a client with approval UI prompt on the calls that matter, but they are **hints**: a client may ignore them. The server separately derives its own tier from the same declared annotations with `tool_policy.risk_for` — including the `overwrite`/`password` escalations — and enforces the confirmation gate and audit preflight with that tier.

At `initialize` the server also returns **instructions** for the model (`SERVER_INSTRUCTIONS` in `src/mcp_server.py`): how to target a NAS, where to start, how confirmation and the untrusted-data fence work, and which calls are expensive. The reported server version is the installed package version (override with `MCP_SERVER_VERSION`).

## Destructive calls need confirmation

A tool is **destructive** when it deletes, overwrites, renames or replaces data or config, interrupts a running service, or takes away access, and also when it **grants access or weakens security**: `user_create`, `group_member_add`, `autoblock_allow_add`, `reverse_proxy_create`, `iscsi_target_create` and `iscsi_target_map_luns`. Those are the writes an injected instruction would aim for. `file_create`, `file_copy`, `file_move` and `user_update` are always destructive; `archive_extract` becomes destructive with `overwrite: true`.

Every destructive call goes through the same checks, in order:

1. **Arguments.** An argument the tool does not declare is refused (`unknown_argument`), and so is one that breaks the tool's JSON schema (`invalid_argument`), for example `"false"` where a boolean belongs. Nothing reaches a handler with arguments it would read differently from the schema.
2. **`confirm: true`.** Tools that declare `confirm` refuse a call without it (`confirm_flag_required`). The model sets it only when the user asked for the change.
3. **The user approves.** The server sends a form that names the tool, says in one line what it will do (for example "Deletes the LUN and everything stored on it. This cannot be undone." or, for `group_member_add` to `administrators`, that the user gets full control of the NAS), and lists the arguments. Secrets are masked; file content is shown up to 1,500 characters with its size and SHA-256; invisible control characters are shown escaped, so a crafted path cannot hide what it is.
   - **MCP `2026-07-28` clients** get an `InputRequiredResult` with HMAC-signed `requestState`. The client collects consent and retries the exact call. State has a fresh nonce, expires, is consumed once, and does not survive a restart.
   - **Earlier clients** (`2025-11-25` and before) that declare form elicitation get an `elicitation/create` request during the call. It times out after `MCP_CONFIRM_TTL_SECONDS`.
   - **Clients that can do neither** get `confirmation_required`, and nothing runs. There is no model-callable token and no fallback.
4. **Audit pre-flight** (below), then the call.

A declined form returns `confirmation_declined`; a dismissed one returns `confirmation_cancelled`. Neither changes anything. Audit records carry `confirmation: round-trip | elicitation | none`.

The client's UI is responsible for the human part: a server cannot tell a person's answer from a client that accepts forms automatically. In Claude Code, keep destructive tools on "ask" rather than "always allow" so the client's own prompt stays in front of them as well.

`MCP_CONFIRM=off` turns the form off, so destructive tools run without asking anyone; the server logs a warning at startup when it is set. Use it only for unattended automation you trust, and combine it with `MCP_TOOL_PROFILE` or write roots.

```json
{"event":"tool_call","tool":"file_delete","risk":"destructive",
 "target":"/media/library/a.mkv","outcome":"ok","confirmation":"round-trip"}
```

### Error codes an agent sees

| Code | Meaning |
|---|---|
| `unknown_argument` | An argument the tool does not declare. Nothing ran. |
| `invalid_argument` | The call does not match the tool's schema (nothing ran), or the tool rejected a value before acting. |
| `confirm_flag_required` | `confirm: true` missing. Nothing ran. |
| `confirmation_required` | The client cannot show a confirmation form. Nothing ran. |
| `confirmation_declined`, `confirmation_cancelled` | The user said no, or dismissed the form. Nothing ran. |
| `path_outside_roots` | A File Station write outside `MCP_FILESTATION_WRITE_PATHS`. Nothing ran. |
| `operation_still_running` | A copy, move, delete (also the move into the trash), extract or compress is still running on the NAS after its wait. It was **not** stopped; check the paths before doing anything else. |
| `already_exists`, `not_found`, `permission_denied`, `timeout`, `invalid_response` | What DSM or the file system reported; `invalid_response` means the reply was not JSON. |

## Confining File Station writes

`MCP_FILESTATION_WRITE_PATHS` confines writes to chosen subtrees, and a NAS entry overrides it per device:

```bash
MCP_FILESTATION_WRITE_PATHS=/volume1/media,/volume1/backups
```

```json
{
  "synology": {
    "nas1": {
      "host": "192.168.1.10",
      "filestation_write_paths": ["/volume1/docker/app/config"]
    }
  }
}
```

It applies to `folder_create`, `file_create`, `file_copy`, `file_move`, `file_rename`, `file_delete`, `archive_extract` and `archive_compress`; with file copies only the destination is checked, while a move checks both ends because removing the source is a write too. A structurally valid path outside the list fails with `path_outside_roots` before any NAS call. Roots are canonicalized at startup and a malformed entry aborts startup rather than silently widening access; leaving the setting empty keeps today's behaviour. Independently of the list, a write whose target is a share, volume or filesystem root is always refused.

## Least privilege: tool profiles

`MCP_TOOL_PROFILE` decides which tools exist at all: `full` (default), `no_destructive` (read-only + additive only) or `read_only`. Dispatch applies the profile a second time: a listed additive tool that a call's arguments make destructive (today `archive_extract` with `overwrite: true`) is refused under `no_destructive` before anything else runs. Filtering happens at registration, so a withheld tool is not listed and cannot be called — stronger than a client-side deny list, and useful when an agent should monitor a NAS without changing it. The startup log names the profile and the number of withheld tools, split by which filter withheld them (`MCP_TOOL_PROFILE` or `MCP_DISABLED_TOOL_DOMAINS`), so `full` with a domain disabled does not read as a contradiction. Session tools (`session_login`/`session_logout`) stay available in every profile: they change no NAS data and are the only way to read anything when auto-login is off.

**`MCP_DISABLED_TOOL_DOMAINS`** drops whole domains of tools from the catalog, for a deployment that manages part of the NAS another way and does not want the client able to reach it at all. Values are `tools/<domain>.py` module names, comma-separated:

```bash
MCP_DISABLED_TOOL_DOMAINS=container,nfs
```

| Domain | Tools | Covers |
|---|---|---|
| `session` | 4 | `session_status`, `nas_list`, `session_login`, `session_logout` |
| `file_station` | 20 | File Station: files, folders, archives, thumbnails, sharing links |
| `download_station` | 8 | Download Station tasks |
| `health` | 13 | system health, storage, DSM/package status, **`iscsi_lun_list`/`iscsi_lun_get`** |
| `update_security` | 9 | DSM update and hardening settings |
| `iscsi` | 8 | LUN create/delete, and targets |
| `container` | 33 | Container Manager: containers, projects, images, registries |
| `nfs` | 4 | NFS exports |
| `shares` | 1 | shared folders |
| `reverse_proxy` | 6 | Login Portal reverse proxy |
| `users` | 11 | users and groups |

Withheld means absent from `tools/list` and uncallable, same as a profile. The two filters compose: a tool must pass both. An unknown domain name aborts startup rather than silently filtering nothing, so a typo cannot leave the domain exposed.

Two cautions. Disabling `session` also removes `session_login`/`session_logout`. Those are registered whenever auto-login is off **or** no credentials are stored, so the breakage is broader than it looks: a default `AUTO_LOGIN` deployment with no stored credentials is fully bricked too. Leave `session` out unless you know you want that. And disabling a domain is not a safety measure against a destructive tool in it — that is what the profiles and the confirmation gate are for.

The case this exists for is a NAS where part of the stack is managed elsewhere and the Container Manager tools are an expensive, disruptive reach into it — see the note below.

Container details are sanitized regardless of profile: `container_get` keeps environment variable **names** (`env_keys`) and drops their values, because DSM returns database passwords and tokens in `Config.Env` and `profile.env_variables`.

### Container Manager inventory is not a cheap read

`container_health_summary`, `container_disk_usage` and the image-prune inventory each ask DSM for its **whole** container list (`SYNO.Docker.Container` `list`, unbounded). On a large installation that is expensive and DSM-side: against ~90 containers a report observed DSM regenerating Container Manager profiles — including for containers created outside Container Manager — for 77 seconds and continuing after the 60-second client timeout, alongside DNS timeouts on the NAS.

Three things follow.

- These tools are classified read-only and are reachable even under `MCP_TOOL_PROFILE=read_only`. Their cost does not show in their risk tier.
- The container client has a 60-second timeout and normally reissues a request once after a session-lifecycle error (106/107/119). The container and image inventories — `container_list`, `container_image_list`, `container_health_summary`, `container_disk_usage`, the image-prune inventory, and `container_image_delete` via its image lookup — opt out of that **reissue** only. A relogin is still attempted, so on a healthy connection the caller gets the failure back with a live session; if the relogin itself fails — an unreachable NAS, the case in the report above — the SID stays expired and the failure is returned as-is. The small lookup lists (`list_projects`, `list_networks`, `list_registries`) keep the retry.
- If you manage containers another way (Portainer, compose on the host), disable the domain rather than relying on the model not to call it:

```bash
MCP_DISABLED_TOOL_DOMAINS=container
```

We have not established that a bounded or paginated request avoids the regeneration, so this is a warning about observed DSM behaviour rather than a fix for it. Prefer `container_get` for one container over an inventory call.

## Deletes go to a trash folder when the share can host one

`file_delete` moves the target into `<share>/#trash/<date>/` first — a same-share move, so no extra space — and only unlinks when the share cannot host a trash folder. Nothing is assumed about the layout: `MCP_TRASH=auto` probes, falls back to a normal delete if the folder cannot be created, and records the placement (`event: "delete_placement"`, `outcome: soft|hard`) in the audit trail. `always` refuses instead of falling back; `never` deletes directly. The result reports `soft_delete`, `trash_path`, `trash_root`, and `original_path`. Use the recorded paths to restore; the trash layout does not mirror the source tree.

If the MCP account cannot write the share root, point the trash inside the library with an absolute template: `MCP_TRASH_DIR=/media/library/.trash/{share}`.

This is **not** DSM's Recycle Bin and does not require it to be enabled. Share roots and ambiguous traversal paths are always refused. Once a move has been attempted, any failure stops deletion; it never triggers a hard-delete retry. Name collisions use a unique subdirectory, preserving previous trash entries. Trash must stay in the source share. There is no automatic purge or retention schedule; remove retained items only through an explicitly approved operation.

| Env var | Default | Meaning |
|---|---|---|
| `MCP_AUDIT` | `true` | `false` disables the trail and the destructive pre-flight |
| `MCP_AUDIT_LOG` | `logs/audit.jsonl` | Trail path (`./logs` is mounted in Docker) |
| `MCP_AUDIT_MAX_BYTES` | `10485760` | Rotate at this size (`0` disables rotation) |
| `MCP_AUDIT_KEEP` | `5` | Rotated files to keep |
| `MCP_CONFIRM` | `mrtr` | `mrtr` (ask the user) or `off` (never ask; logged as a warning). Any other value stops the server. |
| `MCP_CONFIRM_TTL_SECONDS` | `300` | Confirmation state lifetime |
| `MCP_CONFIRM_SECRET` | — | HMAC key; otherwise generated once at `logs/.confirm-secret` |
| `MCP_TRASH` | `auto` | `auto`, `always`, or `never`. Any other value stops the server. |
| `MCP_TRASH_DIR` | `#trash` | Folder under the share, or an absolute `{share}` template |

The same settings can live in `settings.json` under `server.audit` (`enabled`, `path`, `max_bytes`, `keep`), `server.confirm` (`mode`, `ttl_seconds`) and `server.trash` (`mode`, `dir`).

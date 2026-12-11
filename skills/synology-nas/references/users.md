# User & group management

## Tools

| Tool | Purpose |
|------|---------|
| `user_list` | List all DSM users |
| `user_get` | Get one user's details |
| `user_create` | Create a new user |
| `user_update` | Update an existing user |
| `user_delete` | Delete a user |
| `group_list` | List all groups |
| `group_member_list` | Members of a specific group |
| `group_member_add` | Add a user to a group |
| `group_member_remove` | Remove a user from a group |
| `user_share_permission_get` | Get a user's share-level permissions |
| `user_share_permission_set` | Set a user's share-level permissions |

All accept `nas_name` / `base_url`.

### Identifier parameter — `name` vs `username`

The tools are **inconsistent** about what the user-identifier parameter is called. Getting this wrong is a schema validation error, not a silent no-op:

| Tool | Identifier param |
|------|------------------|
| `user_get` | `name` |
| `user_create` | `name` |
| `user_update` | `name` (plus `new_name` to rename) |
| `user_delete` | `name` |
| `user_share_permission_get` | `name` |
| `user_share_permission_set` | `name` |
| `group_member_add` | **`username`** |
| `group_member_remove` | **`username`** |

The two group-membership tools are the exception — they take `username`, everything else takes `name`. `group_member_list` takes `group` (not `group_name`).

## When to use this domain

User management is **admin-level**. The MCP must be authenticated as a user with admin rights for these calls to succeed. If the user is connecting with a non-admin account (recommended for safety), most of these tools will fail with permission errors — surface that clearly rather than retrying.

The README warns against running the MCP as a primary admin account. If user-management actions are needed, the user should temporarily authenticate with an admin account, do the work, and switch back. Don't try to elevate from inside Claude.

### When error 105 comes back

Error 105 is DSM's "the logged-in session does not have permission". Report it and stop — don't retry with a different password, a different group, or a tweaked parameter name; no argument change will turn a privilege verdict around. Route the user to DSM Control Panel → User & Group to do the work by hand.

Don't read 105 into every failed write, though — DSM returns distinct codes for distinct causes, and the ones that look like permission failures often aren't. Verified on DSM 7.3.2-86009 Update 4 with an account in `administrators`:

| Call | Condition | Code |
|------|-----------|------|
| `user_delete` | username doesn't exist | `3101` |
| `user_get` | username doesn't exist | `3106` |

Both mean "no such user" — the argument is wrong, not the privileges. Read the code that actually came back before concluding anything: 105 is a privilege verdict, `3101` and `3106` are not.

Don't generalize in either direction from a single session. Mutating `SYNO.Core.User` calls have been observed returning 105 on this DSM version with an admin-group account, and later re-testing over the same MCP process, same account, could not reproduce it — `create` and `file_delete` both succeeded. The trigger for the earlier refusals isn't understood. So report a 105 and stop, as above, but don't assume from one clean run that writes can never be refused.

## Read before write

- Before `user_update`: call `user_get` to see the current settings, so updates merge cleanly instead of overwriting fields unintentionally.
- Before `group_member_add` / `group_member_remove`: `group_member_list` to confirm the current state.
- Before `user_share_permission_set`: `user_share_permission_get` to see what's already granted.

DSM's user model is additive (group membership grants permissions, plus per-user overrides). Reading first prevents accidental privilege escalation/demotion.

### Group writes are verified, not just queued

`group_member_add` / `group_member_remove` submit an async DSM batch task and then poll the group listing to confirm the change landed. The response carries a `verified` boolean:

- `verified: true` — the membership change is visible in the group listing; it applied.
- `verified: false` with a `warning` and `unverified_groups` — the change was **not confirmed**. That can mean DSM hasn't applied the batch task yet (it can land after the polling window), the group listing was unreadable, or the task was refused — the response can't tell these apart. Treat `success: true` as **queued, not applied**, and re-check with `group_member_list` before telling the user anything succeeded. Don't blind-retry; re-check first and investigate (DSM's task log) if the change stays absent.

### `group_member_list` lists DSM users only

The underlying `SYNO.Core.Group.Member` endpoint enumerates DSM user accounts, nothing else. Non-user members — service accounts like `Virtualization` that appear in the group's `/etc/group` line — are **omitted**. If you need an authoritative answer to "who is in this privileged group" (e.g. `administrators`), say so and suggest checking `/etc/group` over SSH; the tool's listing under-reports by design.

## Workflow patterns

### Creating a new user

`user_create` requires `name` and `password`. The complete set of accepted fields:

- `name` — username (required).
- `password` — required.
- `email` — for password recovery and notifications.
- `description` — surface this when listing users.
- `cannot_chg_passwd` — boolean, default `false`.
- `passwd_never_expire` — boolean, default `true`. (Note the abbreviated `passwd`, not `password`.)
- `nas_name` / `base_url`.

**There is no `groups` parameter on `user_create`.** Group membership is a separate call — create the user first, then `group_member_add(username=..., groups=[...])`. Putting someone in `administrators` gives them full control of the NAS. `user_create` and `group_member_add` both ask the user to approve in a confirmation form, and the form says so for `administrators`.

To disable an account, use `user_update(name=..., expired="now")`; `"normal"` re-enables it. `expired` is an enum on `set_user`, not a date, and it does not exist on `create_user`.

### Setting share permissions

`user_share_permission_set(name=..., permissions=[...])` controls per-share access. Each permission entry is:

```json
{
  "name": "Photos",
  "is_writable": true,
  "is_deny": false
}
```

Only `name` (the shared folder name) is required per entry; `is_writable` and `is_deny` are booleans. There is no `share_name` key and no `"rw"`/`"ro"`/`"no_access"` string values — that grammar is:

| Intent | Entry |
|--------|-------|
| Read/write | `{"name": "Photos", "is_writable": true}` |
| Read-only | `{"name": "Photos", "is_writable": false}` |
| Deny | `{"name": "Photos", "is_deny": true}` |

Pass an array of entries; not-mentioned shares retain their existing permission. To revoke access, send an explicit `is_deny: true` entry — don't just omit the share.

### Deleting users

`user_delete` is permanent. The user's home directory may or may not be removed depending on DSM's "preserve home" setting. Ask the user whether they want home-folder cleanup as a separate step (using `file_delete` against `/homes/<user>`).

## Gotchas

- **Built-in users**: `admin`, `guest`, and any DSM-built-in accounts behave specially. Don't try to delete `admin` (DSM may refuse). Don't change `guest`'s group memberships unless the user knows what they're doing.
- **Password requirements**: DSM enforces minimum length and complexity. If `user_create` fails with a password error, surface DSM's specific requirements rather than retrying with a slightly different password.
- **Group changes don't always take effect immediately for active sessions** — a user logged in when added to a group may need to log out and back in to see new permissions on shares.
- **Deleting a user doesn't revoke active sessions automatically.** If you're removing access urgently, also tell the user to invalidate sessions in DSM Control Panel → Security → Account → Online Users.
- **Quota** is a separate feature managed via shared-folder quota or volume quota — not directly exposed in user-management tools here.

## Examples

### "Create a user 'photographer' with read-only access to Photos"

```
user_create(
  name="photographer",
  password="<strong-pass>",
  description="Read-only photo access",
)
group_member_add(              # groups are a separate call
  username="photographer",
  groups=["users"],
)
user_share_permission_set(
  name="photographer",
  permissions=[{"name": "Photos", "is_writable": false}]
)
```

### "Who's in the administrators group?"

```
group_member_list(group="administrators")
```

Remember the limitation above: this lists DSM users only. Service accounts in the group (like `Virtualization`) won't appear — for a privileged-group audit, cross-check `/etc/group` over SSH.

### "Remove user 'temp-contractor'"

```
user_get(name="temp-contractor")            # confirm it's the right one
user_delete(name="temp-contractor")         # permanent
# optionally:
file_delete(path="/homes/temp-contractor")                # cleanup home dir
```

Confirm both steps with the user before running.

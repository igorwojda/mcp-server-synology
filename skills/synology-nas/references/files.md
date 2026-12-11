# File Station: files & directories

## Tools

| Tool | Purpose | Required |
|------|---------|----------|
| `share_list` | List top-level shares (Photos, video, homes, …) | — |
| `file_list` | List contents of a path | `path` |
| `file_info` | Detailed metadata for one file/dir | `path` |
| `file_read` | Read strict UTF-8 text or lossless base64 | `path` |
| `file_search` | Case-insensitive name substring search under a path | `path`, `pattern` |
| `file_create` | Create a new file with content | `path` |
| `folder_create` | Make a new folder | `folder_path`, `name` |
| `file_rename` | Rename in-place | `path`, `new_name` |
| `file_move` | Move (or rename across paths) | `source_path`, `destination_path` |
| `file_copy` | Copy one regular file server-side into an existing folder | `source_path`, `destination_folder` |
| `file_delete` | Delete file or directory (auto-detects type) | `path` |
| `folder_size` | Total bytes and counts under paths (what uses space) | `paths` |
| `file_md5` | MD5 computed on the NAS (verify a copy, find duplicates) | `path` |
| `file_thumbnail` | See a photo: thumbnail as image content | `path` |
| `archive_list` | Entries inside an archive | `path` |
| `archive_extract` | Extract into an existing folder | `file_path`, `dest_folder_path` |
| `archive_compress` | Create a new zip/7z | `paths`, `dest_file_path` |
| `share_link_list` / `share_link_create` / `share_link_delete` | Public sharing links (create: set `password` and `date_expired` unless the user wants an open link) | — / `paths` / `ids` |

All accept the optional `nas_name` / `base_url` target.

## Path conventions

- Every path **must start with `/`**. Relative paths are rejected.
- The root `/` is empty for file operations — it's the share index. Use `share_list` to enumerate.
- Real data lives under `/volume1/...` (or `/volume2/...`, etc., on multi-volume systems). The shares like `Photos`, `homes`, `video` are accessible at `/Photos`, `/homes`, `/video` — they're symlinks/mounts for the underlying `/volume1/Photos` etc.
- When in doubt, `file_list` the parent before constructing a child path. NAS layouts vary by user.

## Workflow patterns

### Search before you operate

If the user says "delete all the .DS_Store files in Photos", don't try to walk the tree manually. Use `file_search`:

```
file_search(path="/Photos", pattern=".DS_Store")
```

Then summarize what you found and confirm before bulk-deleting.

### Create a directory tree

`folder_create` accepts `force_parent: true` to create intermediate parents. Use it when the user gives you a deep path that doesn't exist yet — saves multiple round-trips:

```
folder_create(folder_path="/volume1/projects", name="2026/q2/budgets", force_parent=true)
```

### Reading file content

`file_read` defaults to strict UTF-8 text with a 1 MiB limit. For binary data, use `encoding: "base64"`; the result includes the raw size, MIME type, SHA-256 and lossless base64 content. Raise `max_bytes` only when needed, up to the 8 MiB hard limit. For larger files, use `file_info` if the user only wants metadata, or `file_copy` when the bytes should stay on the NAS. Don't dump file content to chat unless the user asked to see it.

### Move vs. rename

- `file_rename` keeps the file in the same directory. Use for "rename foo.txt to bar.txt".
- `file_move` changes the path. It also handles renaming across directories — so for "move foo.txt to /archive/foo-old.txt", use `file_move`, not `file_rename` followed by `file_move`.
- `file_copy` preserves the source name and copies only regular files into an existing destination directory. It verifies the resulting path and byte count without sending the file through the model.

## Gotchas

- **`file_delete` is recursive on directories.** It auto-detects file vs. directory. Confirm with the user before deleting anything that looks like a folder, especially if it's not empty.
- **Overwrite is opt-in.** `file_create`, `file_move` and `file_copy` default `overwrite: false`. If the user says "replace the existing one", set `overwrite: true` explicitly — don't silently fail and retry.
- **A server-side copy is not a database snapshot.** `file_copy` is byte-correct after completion, but a live SQLite database can change while it is copied. Use SQLite's online backup mechanism when consistency matters.
- **Confirmation is required for deletion and overwrites.** The user approves each one in the client's confirmation form; clients without form support are refused. `confirm: true` flags on other tools are an intent check, not the approval.
- **A slow copy, move, delete, extract or compress is not stopped.** When the wait runs out the call returns `operation_still_running` and the task keeps going on the NAS. Check both paths with `file_info`; do not repeat the call.
- **`file_create` without `overwrite` refuses an existing file** (`already_exists`).
- **Trash is probed, not assumed.** `file_delete` tries a same-share MCP trash folder independently of DSM Recycle Bin. `auto` may permanently delete when trash setup is unavailable; `always` requires trash; `never` deletes directly. Inspect `soft_delete` and record `trash_path` and `original_path`. Once a move is attempted, a failure stops deletion. Share roots and traversal paths are refused in every mode.
- **Case sensitivity** depends on the underlying filesystem (Btrfs/ext4 are case-sensitive, eCryptfs may differ). Don't assume.
- **Path encoding**: paths with spaces, accents, or non-ASCII characters work fine; just pass them as-is in the JSON. Don't URL-encode.

## Examples

### "What's in my Photos folder?"

```
file_list(path="/Photos")
```

### "Find all PDFs in /volume1/documents"

```
file_search(path="/volume1/documents", pattern=".pdf")
```

### "Save these notes to my homes folder"

```
file_create(
  path="/homes/<user>/notes/2026-04-29.md",
  content="...",
  overwrite=false
)
```

If the parent dir doesn't exist, you'll get an error — fall back to `folder_create(force_parent=true)` first, then retry.

### "Move last month's photos into the archive"

```
file_search(path="/Photos", pattern=".jpg") # to find them
# then per-file:
file_move(source_path="/Photos/2026-03-01.jpg", destination_path="/Photos/archive/2026-03/2026-03-01.jpg", overwrite=false)
```

For batch moves, surface a summary first and confirm before iterating.

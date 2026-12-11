# Tool reference

Every tool, grouped by area. Names follow `<object>_<verb>`. Destructive tools ask for confirmation before they run (see [safety.md](safety.md)).

## 🔐 Authentication
- **`session_status`** - Check authentication status and active sessions
- **`nas_list`** - List all configured NAS units from settings.json
- **`session_login`** - Authenticate with Synology NAS *(conditional)*
- **`session_logout`** - Logout from session *(conditional)*

## 📁 File System Operations
- **`share_list`** - List all available NAS shares
- **`file_list`** - List one folder's entries with metadata, and DSM's `total`
  - `path` (required): Directory path starting with `/`
  - `offset`, `limit` (optional): Page through large folders (`limit: 0` lists all)
  - `sort_by`, `sort_direction`, `pattern` (glob), `filetype` (`file`/`dir`/`all`) (optional)
- **`file_info`** - Get detailed file/directory information
  - `path` (required): File path starting with `/`
- **`file_read`** - Read strict UTF-8 text or lossless base64 content
  - `path` (required): File path starting with `/`
  - `encoding` (optional): `text` (default) or `base64`
  - `max_bytes` (optional): Maximum raw bytes to read (default 1 MiB, hard limit 8 MiB)
- **`file_search`** - Recursively search for files and folders by name
  - `path` (required): Search directory
  - `pattern` (required): Case-insensitive substring of the name (e.g., `invoice`, `.pdf`). Wildcards are not special — DSM matches `report` and `*report*` identically.
- **`file_create`** - Create new files with content
  - `path` (required): Full file path starting with `/`
  - `content` (optional): File content (default: empty string)
  - `overwrite` (optional): Overwrite existing files (default: false)
  - `encoding` (optional): `text` (default) or strict `base64`; decoded content is limited to 8 MiB
- **`folder_create`** - Create new directories
  - `folder_path` (required): Parent directory path starting with `/`
  - `name` (required): New directory name
  - `force_parent` (optional): Create parent directories if needed (default: false)
- **`file_delete`** - Delete files or directories (auto-detects type)
  - `path` (required): File/directory path starting with `/`
- **`file_rename`** - Rename files or directories
  - `path` (required): Current file path
  - `new_name` (required): New filename
- **`file_move`** - Move files to new location
  - `source_path` (required): Source file path
  - `destination_path` (required): Destination path
  - `overwrite` (optional): Overwrite existing files
- **`file_copy`** - Copy a regular file inside the NAS without sending its bytes through the MCP client
  - `source_path` (required): Source file path
  - `destination_folder` (required): Existing destination directory; the filename is preserved
  - `overwrite` (optional): Overwrite an existing same-named file (default: false)

- **`folder_size`** - Total bytes, file count and folder count under one or more paths (`paths`)
- **`file_md5`** - MD5 of a file, computed on the NAS (`path`)
- **`file_thumbnail`** - Thumbnail of a photo or indexed video, returned as image content (`path`, optional `size`: `small`/`medium`/`large`/`original`)
- **`archive_list`** - Entries inside a zip, gz, tar, tgz, tbz, bz2, rar, 7z or iso (`path`)
- **`archive_extract`** - Extract into an existing folder (`file_path`, `dest_folder_path`; optional `overwrite`, `keep_dir`, `create_subfolder`, `password`). `overwrite: true` needs confirmation
- **`archive_compress`** - Create a new zip or 7z (`paths`, `dest_file_path`; optional `format`, `level`, `password`). Refused when the archive exists
- **`share_link_list`** - The MCP account's sharing links with url, expiry and status
- **`share_link_create`** - **Needs confirmation.** Public download link per path (`paths`; optional `password`, `date_expired`, `date_available` as `YYYY-MM-DD`)
- **`share_link_delete`** - **Needs confirmation.** Delete links by `ids`

`file_copy` verifies the destination path and byte count. It is not a consistent
backup method for a live SQLite database; use SQLite's online backup mechanism
for databases that may be changing during the copy.

## 📥 Download Station Management
- **`download_info`** - Get Download Station information
- **`download_task_list`** - List download tasks with status, 100 at a time; page with `offset` against `total`
  - `offset` (optional): Pagination offset
  - `limit` (optional): Max tasks to return (default 100)
- **`download_task_create`** - Create new download task
  - `uri` (required): Download URL or magnet link
  - `destination` (optional): Download folder path
- **`download_task_pause`** - Pause download tasks
  - `task_ids` (required): Array of task IDs
- **`download_task_resume`** - Resume paused tasks
  - `task_ids` (required): Array of task IDs  
- **`download_task_delete`** - **Needs confirmation.** Delete download tasks. Files a finished task saved stay in place
  - `task_ids` (required): Array of task IDs
  - `force_complete` (optional): Move an unfinished task's partial files to the destination instead of discarding them
- **`download_stats`** - Get download/upload statistics
- **`download_file_list`** - List files in the Download Station destination folder
  - `destination` (optional): Folder to list (default: Download Station's destination)

## 🏥 Health Monitoring
- **`system_info`** - Get system model, serial, DSM version, uptime, temperature
- **`system_utilization`** - Get real-time CPU, memory, swap, and disk I/O utilization
- **`disk_list`** - List all physical disks with SMART status, model, temp, size
- **`disk_smart`** - Get detailed SMART attributes for a specific disk
- **`volume_list`** - List all volumes with status, size, usage, filesystem type
- **`storage_pool_list`** - List RAID/storage pools with level, status, member disks
- **`iscsi_lun_list`** - List all iSCSI LUNs with name, UUID, size, type, status and backing volume. To see which target a LUN is attached to, use `iscsi_target_list` - DSM does not report mappings on the LUN side.
- **`iscsi_lun_get`** - Get details for a single iSCSI LUN
  - `name` (required): LUN name or UUID from `iscsi_lun_list` output
- **`network_status`** - Get network interface status and transfer rates
- **`ups_status`** - Get UPS status, battery level, power readings
- **`package_list`** - List installed packages and their running status
- **`system_log`** - Get recent system log entries
- **`health_summary`** - Aggregate system info, utilization, disk health, and volume status

## 🔄 DSM Updates & Security Posture
- **`update_status`** - Read-only: installed DSM version, available update (version, security release, whether it reboots), download/install state, packages with pending updates, auto-update policy
- **`security_posture`** - Read-only: QuickConnect, auto-block and its allow list, Telnet/SSH, HTTPS redirect, firewall, 2FA enforcement, admin/guest account state, administrators, Security Advisor findings
- **`terminal_set`** - Turn Telnet/SSH on or off *(confirm=true)*
- **`autoblock_set`** - Configure auto-block; enabling with an empty allow list is refused *(confirm=true)*
- **`autoblock_allow_add`** / **`autoblock_allow_remove`** - Manage the never-block allow list *(confirm=true; needs confirmation, since an exemption weakens brute-force protection)*
- **`https_redirect_set`** - Toggle DSM's HTTP→HTTPS redirect; restarts the web server *(confirm=true)*
- **`dsm_update_download`** - Download the available DSM update; installs nothing *(confirm=true)*
- **`dsm_update_install`** - Dry-run DSM's pre-install checks, or install with blockers/warnings/EULA each explicitly accepted; the NAS may reboot *(confirm=true to install)*

## SAN Manager (iSCSI provisioning)

Wraps `SYNO.Core.ISCSI.LUN` and `SYNO.Core.ISCSI.Target`. Verified against DSM
7.3.2-86009 Update 4 on an RS1221+; other DSM builds may differ, and DSM's own
refusal is reported as given rather than second-guessed.

- **`iscsi_lun_create`** - Create a LUN on a volume; returns its `uuid` and `lun_id`
  - `name`, `location` (e.g. `/volume2`), `size` (**in bytes**) required
  - `type` (optional): `thin` (default, DSM `BLUN`), `advanced`, `file`, or a raw
    DSM type name. Note `thin` and `THIN` are **different**: lowercase is the
    friendly alias for `BLUN`, uppercase is DSM's distinct legacy type. Thick
    types were refused on the btrfs volume this was tested against.
  - `description` (optional)
- **`iscsi_lun_delete`** - **DESTRUCTIVE.** Delete a LUN and everything on it
  - `uuid` and `confirm: true` required
- **`iscsi_target_list`** - List targets with IQN, auth type, and the LUNs mapped to each
- **`iscsi_target_get`** - Get one target by `target_id`
- **`iscsi_target_create`** - **Needs confirmation.** Create a target; returns its `target_id`
  - `name` required; `iqn` defaults to `iqn.2000-01.com.synology:<name>`
  - `chap_user` + `chap_password` enable CHAP. **Supply both or neither** -
    one alone, or an empty string, is refused rather than quietly producing a
    target with no authentication. **With neither, the target accepts any
    initiator that can reach it.**
  - `max_sessions` (optional, 0 = DSM default)
- **`iscsi_target_delete`** - **DESTRUCTIVE.** Delete a target; mapped LUNs survive but become unreachable over iSCSI (`target_id`, `confirm: true`)
- **`iscsi_target_map_luns`** - **Needs confirmation.** Map LUNs to a target, which exposes them to its initiators (`target_id`, `lun_uuids`)
- **`iscsi_target_unmap_luns`** - **DESTRUCTIVE.** Unmap LUNs, disconnecting any
  initiator using them (`target_id`, `lun_uuids`, `confirm: true`)

These tools reject any argument they do not declare, rather than ignoring it: a
misspelled `chap_user` would otherwise create an unauthenticated target, and a
misspelled `type` would silently take the default.

## 🐳 Container Manager
- **`container_list`** - List Container Manager containers
  - `offset` (optional): Pagination offset
  - `limit` (optional): Maximum containers to return
  - `container_type` (optional): Container filter (default: `all`)
- **`container_health_summary`** - Summarize container status, health, restart counts, and images
- **`container_disk_usage`** - Show the read-only disk-usage summary available through Container Manager APIs
- **`container_get`** - Get a Container Manager container
  - `name` (required): Container name
- **`container_start`** - Start a Container Manager container
  - `name` (required): Container name
- **`container_stop`** - Stop a Container Manager container
  - `name` (required): Container name
- **`container_restart`** - Restart a Container Manager container
  - `name` (required): Container name
- **`container_delete`** - Delete a Container Manager container
  - `name` (required): Container name
  - `force` (optional): Force deletion (default: false)
  - `preserve_profile` (optional): Preserve Synology container profile (default: true)
- **`container_logs`** - Get Container Manager container logs
  - `name` (required): Container name
  - `since` (optional): Log start time/filter
  - `offset` (optional): Pagination offset (default: 0)
  - `limit` (optional): Maximum log lines to return (default: 1000)
- **`container_resource`** - Get real-time resource usage for a Container Manager container
  - `name` (required): Container name
- **`container_project_list`** - List Container Manager projects
- **`container_project_get`** - Get a Container Manager project (Compose, environment, and secret fields are omitted)
  - `name` (required): Project name
- **`container_project_create`** - Create and save a Container Manager project definition
  - `name` (required): Project name
  - `share_path` (required): Project folder path on the NAS
  - `content` (required): Docker Compose YAML content
  - `enable_service_portal` (optional): Enable Synology service portal (default: false)
  - `service_portal_name` (optional): Service portal name
  - `service_portal_port` (optional): Service portal port
  - `service_portal_protocol` (optional): Service portal protocol (default: `http`)
  - Saves the Compose definition; call `container_project_build` to materialize it.
- **`container_project_update`** - Update a Container Manager project
  - `name` (required): Project name
  - `content` (required): Docker Compose YAML content
  - `enable_service_portal` (optional): Enable Synology service portal
  - `service_portal_name` (optional): Service portal name
  - `service_portal_port` (optional): Service portal port
  - `service_portal_protocol` (optional): Service portal protocol
- **`container_project_start`** - Start a Container Manager project
  - `name` (required): Project name
- **`container_project_stop`** - Stop a Container Manager project
  - `name` (required): Project name
- **`container_project_restart`** - Restart a Container Manager project
  - `name` (required): Project name
- **`container_project_build`** - Materialize or rebuild a saved Container Manager project
  - `name` (required): Project name
- **`container_project_clean`** - Clean a Container Manager project
  - `name` (required): Project name
- **`container_project_delete`** - Delete a Container Manager project
  - `name` (required): Project name
- **`container_image_list`** - List Container Manager images
  - `offset` (optional): Pagination offset
  - `limit` (optional): Maximum images to return
  - `show_dsm` (optional): Include DSM images (default: false)
- **`container_image_get`** - Get a Container Manager image
  - `name` (required): Image repository name
  - `tag` (optional): Image tag (default: `latest`)
- **`container_image_delete`** - Delete a Container Manager image
  - `name` (required): Image repository name
  - `tag` (optional): Image tag (default: `latest`)
- **`container_image_prune`** - Remove images unused by any container
  - **`container_image_prune_preview`** provides a read-only candidate list before cleanup
  - Uses only Container Manager APIs to delete safely identifiable unused tagged images and reports dangling images it cannot remove through DSM
  - Does not remove containers, networks, or build cache
- **`container_image_pull`** - Pull a Container Manager image
  - `repository` (required): Image repository name
  - `tag` (optional): Image tag (default: `latest`)
- **`container_registry_list`** - List Container Manager registries
- **`container_registry_search`** - Search Container Manager registries
  - `query` (required): Image search query
  - `offset` (optional): Pagination offset
  - `limit` (optional): Maximum results to return
- **`container_registry_tags`** - List tags for a registry image
  - `repository` (required): Image repository name
  - `offset` (optional): Pagination offset
  - `limit` (optional): Maximum tags to return
- **`container_network_list`** - List Container Manager networks
- **`container_network_get`** - Get a Container Manager network
  - `name` (required): Network name
- **`container_network_create`** - Create a Container Manager network
  - `name` (required): Network name
  - `driver` (optional): Network driver (default: `bridge`)
  - `subnet` (optional): Subnet CIDR
  - `gateway` (optional): Gateway IP
  - `ip_range` (optional): Allocatable IP range CIDR
  - `enable_ipv6` (optional): Enable IPv6 (default: false)
- **`container_network_delete`** - Delete a Container Manager network
  - `name` (required): Network name

## 📦 NFS Management
- **`nfs_status`** - Get NFS service status and configuration
- **`nfs_set`** - Enable or disable the NFS service
- **`nfs_share_list`** - List all shared folders with their NFS permissions
- **`nfs_share_permission_set`** - Set NFS client access permissions on a shared folder

## 🗂️ Shared Folders
- **`share_create`** - Create a shared folder on a volume
  - `share_name`, `vol_path` (e.g. `/volume1`) required
  - `description`, `enable_recycle_bin` (default: true), `recycle_bin_admin_only` (optional)

## 👥 Users and Groups
- **`user_list`** / **`user_get`** - List local users, or get one by name
- **`user_create`** - **Needs confirmation.** Create a local user (`name`, `password`; optional `description`, `email`, `cannot_chg_passwd`, `passwd_never_expire`)
- **`user_update`** - Rename, change password, description or email, or disable (`expired: "now"`) / enable (`expired: "normal"`) a user. A password change is treated as destructive.
- **`user_delete`** - **DESTRUCTIVE.** Delete a local user
- **`group_list`** / **`group_member_list`** - List groups, or the DSM user accounts in one (service accounts are omitted, so this is not an authoritative privileged-group audit)
- **`group_member_add`** / **`group_member_remove`** - **Needs confirmation.** Change group membership; the form says so when the group is `administrators`. DSM applies it as an async task; check `verified` in the result, since `success` only means it was queued.
- **`user_share_permission_get`** / **`user_share_permission_set`** - Read or set a user's per-share access: `[{"name": "media", "is_writable": true, "is_deny": false}]`

## 🔀 Login Portal Reverse Proxy
- **`reverse_proxy_list`** - List reverse proxy entries (Control Panel → Login Portal → Advanced → Reverse Proxy) with source, destination, HSTS, WebSocket, custom headers and access control profile
- **`reverse_proxy_get`** - Get one entry by UUID or description
- **`access_control_profile_list`** - List the access control profiles an entry can reference
- **`reverse_proxy_create`** - **Needs confirmation**, since it publishes a service. Create an entry; refused if the description is already in use
- **`reverse_proxy_update`** - Change some fields of an entry, keeping the rest
- **`reverse_proxy_delete`** - **DESTRUCTIVE.** Delete an entry *(requires `confirm=true`)*
- Every write makes DSM rebuild and reload its nginx configuration, which can take a minute on small NAS models. A write that times out is reported with `outcome_unknown: true` — list before retrying.

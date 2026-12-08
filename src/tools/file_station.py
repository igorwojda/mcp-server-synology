"""File Station tools: reads, writes, deletes.

Declarative tool catalog: description, JSON schema, handler and MCP safety
annotations live on one object, so a tool cannot ship without a classification.
"""

from tools._common import ADDITIVE, DESTRUCTIVE, READ_ONLY, ToolSpec, nas_props, nas_required

TOOLS = (
    ToolSpec(
        name="share_list",
        title="List Shared Folders",
        description="List the shared folders on the NAS. Their paths (e.g. /homes, /photo) are the roots every File Station path starts from; call this first when you do not know the layout.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
            },
            "required": [],
        },
        handler="_handle_list_shares",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_list",
        title="List Directory",
        description="List one folder's entries (name, type, size, timestamps, owner, permissions). Returns `total` so a page with `limit` shows whether more entries exist. Use file_search for a recursive search by name.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {
                    "type": "string",
                    "description": "Directory path to list (must start with /)",
                },
                "offset": {"type": "integer", "minimum": 0, "description": "Entries to skip (default: 0)"},
                "limit": {"type": "integer", "minimum": 0, "description": "Max entries to return; 0 lists all (default: 0)"},
                "sort_by": {
                    "type": "string",
                    "enum": ["name", "size", "user", "group", "mtime", "atime", "ctime", "crtime", "posix", "type"],
                    "description": "Field to sort on (default: name)",
                },
                "sort_direction": {"type": "string", "enum": ["asc", "desc"], "description": "Sort order (default: asc)"},
                "pattern": {"type": "string", "description": "Glob on the entry name, e.g. '*.pdf'"},
                "filetype": {"type": "string", "enum": ["file", "dir", "all"], "description": "Only files, only folders, or both (default: all)"},
            },
            "required": ["path"],
        },
        handler="_handle_list_directory",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_info",
        title="Get File Info",
        description="Get metadata (type, size, timestamps) for one file or directory without reading its content.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {
                    "type": "string",
                    "description": "File or directory path (must start with /)",
                },
            },
            "required": ["path"],
        },
        handler="_handle_get_file_info",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_search",
        title="Search Files by Name",
        description="Recursively search a directory for files and folders whose name contains the given text (case-insensitive substring match). Wildcards are not special - searching for 'report' and '*report*' return the same matches.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {
                    "type": "string",
                    "description": "Directory path to search in (must start with /)",
                },
                "pattern": {
                    "type": "string",
                    "description": "Text to look for in the name, e.g. 'invoice' or "
                    "'.pdf' (case-insensitive substring)",
                },
            },
            "required": ["path", "pattern"],
        },
        handler="_handle_search_files",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_read",
        title="Read File",
        description="Read a file as strict UTF-8 text or lossless structured base64",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {"type": "string", "description": "File path (must start with /)"},
                "encoding": {
                    "type": "string",
                    "enum": ["text", "base64"],
                    "description": "Return strict UTF-8 text (default) or structured "
                    "lossless base64",
                },
                "max_bytes": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 8388608,
                    "description": "Maximum raw bytes to read (default: 1048576; "
                    "hard maximum: 8388608)",
                },
            },
            "required": ["path"],
        },
        handler="_handle_get_file_content",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_rename",
        title="Rename File or Folder",
        description="Rename a file or directory in place. To change its folder, use file_move.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {
                    "type": "string",
                    "description": "Full path to the file/directory to rename (must start with /)",
                },
                "new_name": {
                    "type": "string",
                    "description": "New name for the file/directory (just the name, not full path)",
                },
            },
            "required": ["path", "new_name"],
        },
        handler="_handle_rename_file",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="file_move",
        title="Move File or Folder",
        description="Move a file or directory to another folder on the NAS. For a name change in the same folder, use file_rename.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "source_path": {
                    "type": "string",
                    "description": "Full path to the file/directory to move (must start with /)",
                },
                "destination_path": {
                    "type": "string",
                    "description": "Where to move it (must start with /): an "
                    "existing directory to move into, or a "
                    "full path whose last segment is the new "
                    "name",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Whether to overwrite existing files at "
                    "destination (default: false)",
                },
            },
            "required": ["source_path", "destination_path"],
        },
        handler="_handle_move_file",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="file_copy",
        title="Copy File",
        description="Copy one regular file server-side into an existing NAS directory and verify target path and byte count; not a transactionally consistent backup of a live database",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "source_path": {
                    "type": "string",
                    "description": "Full path to the regular file to copy (must start with /)",
                },
                "destination_folder": {
                    "type": "string",
                    "description": "Existing destination directory (must "
                    "start with /); the filename is "
                    "preserved",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Whether to overwrite an existing same-named file "
                    "(default: false)",
                },
            },
            "required": ["source_path", "destination_folder"],
        },
        handler="_handle_copy_file",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="file_create",
        title="Create File",
        description="Create a UTF-8 text or lossless base64-encoded file on the Synology NAS",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {
                    "type": "string",
                    "description": "Full path where the file should be created (must start with /)",
                },
                "content": {
                    "type": "string",
                    "description": "Text or strict base64 content (default: empty string)",
                },
                "encoding": {
                    "type": "string",
                    "enum": ["text", "base64"],
                    "description": "Interpret content as UTF-8 text (default) or "
                    "strict base64; decoded content is limited to "
                    "8388608 bytes",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Whether to overwrite existing file (default: false)",
                },
            },
            "required": ["path"],
        },
        handler="_handle_create_file",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="folder_create",
        title="Create Folder",
        description="Create a directory inside an existing parent folder. Set force_parent=true to create missing parents too.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "folder_path": {
                    "type": "string",
                    "description": "Parent directory path where the new folder "
                    "should be created (must start with /)",
                },
                "name": {"type": "string", "description": "Name of the new directory to create"},
                "force_parent": {
                    "type": "boolean",
                    "description": "Whether to create parent directories if they "
                    "don't exist (default: false)",
                },
            },
            "required": ["folder_path", "name"],
        },
        handler="_handle_create_directory",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="file_delete",
        title="Delete File or Folder",
        description="Delete a file or directory (directories recursively). When the share can host a trash folder the item is moved to `<share>/#trash/<date>/` instead of being erased; the result reports `soft_delete` and `trash_path` for restoring it.",
        schema={
            "type": "object",
            "properties": {
                "nas_name": {
                    "type": "string",
                    "description": "NAS identifier from settings.json (e.g. 'nas1', 'nas2')",
                },
                "base_url": {
                    "type": "string",
                    "description": "Synology NAS base URL (alternative to nas_name)",
                },
                "path": {
                    "type": "string",
                    "description": "Full path to the file/directory to delete (must start with /)",
                },
            },
            "required": ["path"],
        },
        handler="_handle_delete",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="folder_size",
        title="Folder Size",
        description="Total size in bytes, file count and folder count under one or more files or folders, computed on the NAS. Use it to find what takes space; it can take minutes on large trees.",
        schema=nas_required(
            {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Files or folders to measure (each must start with /)",
                }
            },
            ["paths"],
        ),
        handler="_handle_folder_size",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_md5",
        title="File MD5",
        description="MD5 checksum of one file, computed on the NAS without downloading it. Use it to verify a copy or find duplicates.",
        schema=nas_required(
            {"path": {"type": "string", "description": "File path (must start with /)"}},
            ["path"],
        ),
        handler="_handle_file_md5",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="file_thumbnail",
        title="File Thumbnail",
        description="A thumbnail image of a photo (jpg, png, heic, raw formats, ...) or of a video in an indexed folder, returned as image content so you can see it. Videos have thumbnails only in the photo share or home folders.",
        schema=nas_required(
            {
                "path": {"type": "string", "description": "Image or video path (must start with /)"},
                "size": {
                    "type": "string",
                    "enum": ["small", "medium", "large", "original"],
                    "description": "Thumbnail size (default: medium)",
                },
            },
            ["path"],
        ),
        handler="_handle_file_thumbnail",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="archive_list",
        title="List Archive Contents",
        description="List the entries inside an archive (zip, gz, tar, tgz, tbz, bz2, rar, 7z, iso) without extracting it.",
        schema=nas_required(
            {
                "path": {"type": "string", "description": "Archive path (must start with /)"},
                "offset": {"type": "integer", "minimum": 0, "description": "Entries to skip (default: 0)"},
                "limit": {"type": "integer", "description": "Max entries; -1 lists all (default: -1)"},
            },
            ["path"],
        ),
        handler="_handle_archive_list",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="archive_extract",
        title="Extract Archive",
        description="Extract an archive (zip, gz, tar, tgz, tbz, bz2, rar, 7z, iso) into an existing folder and wait until DSM finishes. Existing files are kept unless overwrite=true. Use archive_list first to see what it contains.",
        schema=nas_required(
            {
                "file_path": {"type": "string", "description": "Archive path (must start with /)"},
                "dest_folder_path": {"type": "string", "description": "Existing folder to extract into (must start with /)"},
                "overwrite": {"type": "boolean", "description": "Replace files that already exist (default: false)"},
                "keep_dir": {"type": "boolean", "description": "Keep the archive's folder structure (default: true)"},
                "create_subfolder": {"type": "boolean", "description": "Extract into a new subfolder named after the archive (default: false)"},
                "password": {"type": "string", "description": "Archive password, if it has one"},
            },
            ["file_path", "dest_folder_path"],
        ),
        handler="_handle_archive_extract",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="archive_compress",
        title="Compress to Archive",
        description="Compress files and folders into a new zip or 7z archive on the NAS and wait until DSM finishes. Refused when the archive already exists.",
        schema=nas_required(
            {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Files or folders to compress (each must start with /)",
                },
                "dest_file_path": {"type": "string", "description": "Archive to create, including its name (e.g. /backups/docs.zip)"},
                "format": {"type": "string", "enum": ["zip", "7z"], "description": "Archive format (default: zip)"},
                "level": {
                    "type": "string",
                    "enum": ["moderate", "store", "fastest", "best"],
                    "description": "Compression level (default: moderate)",
                },
                "password": {"type": "string", "description": "Protect the archive with this password"},
            },
            ["paths", "dest_file_path"],
        ),
        handler="_handle_archive_compress",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="share_link_list",
        title="List Sharing Links",
        description="List the File Station sharing links of the MCP account: id, url, path, expiry, password protection and status (valid, invalid, expired).",
        schema=nas_props(
            {
                "offset": {"type": "integer", "minimum": 0, "description": "Links to skip (default: 0)"},
                "limit": {"type": "integer", "minimum": 0, "description": "Max links; 0 lists all (default: 0)"},
            }
        ),
        handler="_handle_share_link_list",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="share_link_create",
        title="Create Sharing Links",
        description="Create a public sharing link per file or folder. Anyone with the link can download it, so set password and date_expired unless the user asked for an open link. Returns each link's url and id.",
        schema=nas_required(
            {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Files or folders to share (each must start with /)",
                },
                "password": {"type": "string", "maxLength": 16, "description": "Password visitors must enter (max 16 characters)"},
                "date_expired": {
                    "type": "string",
                    "pattern": "^\\d{4}-\\d{2}-\\d{2}$",
                    "description": "Last day the link works, YYYY-MM-DD on the NAS clock (default: never expires)",
                },
                "date_available": {
                    "type": "string",
                    "pattern": "^\\d{4}-\\d{2}-\\d{2}$",
                    "description": "First day the link works, YYYY-MM-DD (default: immediately)",
                },
            },
            ["paths"],
        ),
        handler="_handle_share_link_create",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="share_link_delete",
        title="Delete Sharing Links",
        description="Delete sharing links by id (from share_link_list). Anyone using them loses access.",
        schema=nas_required(
            {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Sharing link ids",
                }
            },
            ["ids"],
        ),
        handler="_handle_share_link_delete",
        annotations=DESTRUCTIVE,
    ),
)

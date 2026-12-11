"""Download Station tools: tasks, statistics, downloaded files.

Declarative tool catalog: description, JSON schema, handler and MCP safety
annotations live on one object, so a tool cannot ship without a classification.
"""

from tools._common import ADDITIVE, DESTRUCTIVE, READ_ONLY, ToolSpec

TOOLS = (
    ToolSpec(
        name="download_info",
        title="Download Station Info",
        description="Get Download Station version and settings. Use it to check the package is installed and running before creating tasks.",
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
        handler="_handle_ds_get_info",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="download_task_list",
        title="List Download Tasks",
        description="List Download Station tasks with their status. The task ids feed download_task_pause, download_task_resume and download_task_delete.",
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
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Starting offset for pagination (default: 0)",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of tasks to return (default and "
                    "values below 1: 100). Compare `total` in the result to page on.",
                },
            },
            "required": [],
        },
        handler="_handle_ds_list_tasks",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="download_task_create",
        title="Create Download Task",
        open_world=True,
        description="Start a download on the NAS from an HTTP(S)/FTP URL or a magnet link. The NAS fetches it itself; check progress with download_task_list.",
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
                "uri": {"type": "string", "description": "Download URL or magnet link"},
                "destination": {
                    "type": "string",
                    "description": "Destination folder path (optional)",
                },
                "username": {
                    "type": "string",
                    "description": "Username for protected downloads (optional)",
                },
                "password": {
                    "type": "string",
                    "description": "Password for protected downloads (optional)",
                },
            },
            "required": ["uri"],
        },
        handler="_handle_ds_create_task",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="download_task_pause",
        title="Pause Download Tasks",
        idempotent=True,
        description="Pause one or more download tasks",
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
                "task_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of task IDs to pause",
                },
            },
            "required": ["task_ids"],
        },
        handler="_handle_ds_pause_tasks",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="download_task_resume",
        title="Resume Download Tasks",
        idempotent=True,
        description="Resume one or more paused download tasks",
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
                "task_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of task IDs to resume",
                },
            },
            "required": ["task_ids"],
        },
        handler="_handle_ds_resume_tasks",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="download_task_delete",
        title="Delete Download Tasks",
        description="Remove one or more Download Station tasks by task id (from download_task_list). Files a finished task already saved stay in the destination; an unfinished task's partial files are discarded unless force_complete=true.",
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
                "task_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of task IDs to delete",
                },
                "force_complete": {
                    "type": "boolean",
                    "description": "Move the partly downloaded files of unfinished tasks "
                    "to the destination folder instead of discarding them (default: false)",
                },
            },
            "required": ["task_ids"],
        },
        handler="_handle_ds_delete_tasks",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="download_stats",
        title="Download Station Statistics",
        description="Get Download Station download/upload statistics",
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
        handler="_handle_ds_get_statistics",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="download_file_list",
        title="List Downloaded Files",
        description="List files in the Download Station destination folder",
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
                "destination": {
                    "type": "string",
                    "description": "Destination folder to list (optional, defaults "
                    "to download station's default)",
                },
            },
            "required": [],
        },
        handler="_handle_ds_list_downloaded_files",
        annotations=READ_ONLY,
    ),
)

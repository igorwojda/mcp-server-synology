"""System health: hardware, storage, network, logs, services.

Declarative tool catalog: description, JSON schema, handler and MCP safety
annotations live on one object, so a tool cannot ship without a classification.
"""

from tools._common import READ_ONLY, ToolSpec

TOOLS = (
    ToolSpec(
        name="system_info",
        title="System Info",
        description="Get Synology NAS system information: model, serial, DSM version, uptime, temperature",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "system_info"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="system_utilization",
        title="CPU and Memory Utilization",
        description="Get real-time CPU, memory, swap, and disk I/O utilization",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "utilization"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="disk_list",
        title="Disk Health",
        description="List all physical disks with SMART health status, model, temperature, and capacity",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "disk_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="disk_smart",
        title="Disk S.M.A.R.T. Details",
        description="Get detailed S.M.A.R.T. attributes for a specific physical disk",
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
                "disk_id": {
                    "type": "string",
                    "description": "Disk identifier from disk_list output — "
                    "either the disk id (e.g. 'sata1', 'sda', "
                    "'nvme0n1') or its device path (e.g. "
                    "'/dev/sata1')",
                },
            },
            "required": ["disk_id"],
        },
        handler="_handle_disk_smart",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="volume_list",
        title="Volume Status",
        description="List all volumes/filesystems with status, total size, used space, and RAID info",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "volume_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="storage_pool_list",
        title="Storage Pools",
        description="List RAID/storage pools with RAID level, status, and member disks",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "storage_pool_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="iscsi_lun_list",
        title="List iSCSI LUNs",
        description="List all iSCSI LUNs with name, UUID, size, type, status and backing volume. To see which target a LUN is attached to, use iscsi_target_list.",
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
        handler="_handle_iscsi_call",
        handler_kwargs={"method_name": "lun_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="iscsi_lun_get",
        title="Get iSCSI LUN",
        description="Get details for a single iSCSI LUN by name or UUID",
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
                "name": {
                    "type": "string",
                    "description": "LUN name or UUID from iscsi_lun_list output",
                },
            },
            "required": ["name"],
        },
        handler="_handle_lun_get",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="network_status",
        title="Network Interfaces",
        description="Get network interface status and transfer rates",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "network_info"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="ups_status",
        title="UPS Status",
        description="Get UPS (uninterruptible power supply) status, battery level, and power info",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "ups_info"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="package_list",
        title="Installed Packages",
        description="List installed packages/services and their running status",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "package_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="system_log",
        title="System Log",
        description="Get recent system log entries for diagnosing issues",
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
                "offset": {"type": "integer", "description": "Starting offset (default: 0)"},
                "limit": {"type": "integer", "description": "Max entries to return (default: 50)"},
            },
            "required": [],
        },
        handler="_handle_system_log",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="health_summary",
        title="Health Summary",
        description="Get a combined health overview: system info, CPU/memory utilization, disk health, volume status, storage pools, network, and UPS — all in one call",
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
        handler="_handle_health_call",
        handler_kwargs={"method_name": "health_summary"},
        annotations=READ_ONLY,
    ),
)

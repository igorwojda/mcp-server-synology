"""Container Manager: containers, Compose projects, images, registries, networks.

Declarative tool catalog: description, JSON schema, handler and MCP safety
annotations live on one object, so a tool cannot ship without a classification.
"""

from tools._common import ADDITIVE, DESTRUCTIVE, READ_ONLY, ToolSpec

TOOLS = (
    ToolSpec(
        name="container_list",
        title="List Containers",
        description="List Container Manager containers. Inventory call: slow on NAS units with many containers, so prefer container_get for one known container.",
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
                "offset": {"type": "integer", "description": "Pagination offset"},
                "limit": {"type": "integer", "description": "Maximum containers to return"},
                "container_type": {
                    "type": "string",
                    "description": "Container filter (default: all)",
                },
            },
            "required": [],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_health_summary",
        title="Container Health Summary",
        description="Summarize container status, health, restart counts, and images",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "health_summary"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_disk_usage",
        title="Docker Disk Usage",
        description="Show Docker disk usage without changing anything",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "disk_usage"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_get",
        title="Get Container",
        description="Get one container's configuration and state by name. Environment variable values are dropped; only their names (`env_keys`) are returned.",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "get"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_start",
        title="Start Container",
        idempotent=True,
        description="Start a stopped container by name (names come from container_list).",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "start"},
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="container_stop",
        title="Stop Container",
        idempotent=True,
        description="Stop a running container by name. Services it provides go offline until it is started again.",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "stop"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_restart",
        title="Restart Container",
        description="Restart a container by name (stop, then start). Its services drop briefly.",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "restart"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_delete",
        title="Delete Container",
        description="Permanently delete a container by name. Its image is kept; recreate the container from the image or its Compose project.",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
                "force": {
                    "type": "boolean",
                    "description": "Stop and delete the container even if it is running (default: false)",
                },
                "preserve_profile": {
                    "type": "boolean",
                    "description": "Keep Container Manager's saved settings for the container (default: true)",
                },
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "delete"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_logs",
        title="Container Logs",
        description="Read a container's log lines, paginated with offset/limit.",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
                "since": {
                    "type": "string",
                    "description": "Return logs since this timestamp (optional)",
                },
                "offset": {
                    "type": "integer",
                    "description": "Pagination offset (default: 0)",
                    "minimum": 0,
                },
                "limit": {
                    "type": "integer",
                    "description": "Max lines to return (default: 1000)",
                    "minimum": 1,
                },
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "logs"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_resource",
        title="Container Resource Usage",
        description="Get a container's current CPU, memory and network usage.",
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
                "name": {"type": "string", "description": "Container name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "resource"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_project_list",
        title="List Compose Projects",
        description="List Container Manager Compose projects. Project names feed the other synology_container_project_* tools.",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_project_get",
        title="Get Compose Project",
        description="Get Docker Compose project details with Compose, environment, and secret fields omitted",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_get"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_project_create",
        title="Create Compose Project",
        description="Create and save a Docker Compose project definition; run project_build to materialize it",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
                "content": {"type": "string", "description": "Docker Compose YAML content"},
                "share_path": {
                    "type": "string",
                    "description": "Share path where the compose file is stored",
                },
                "enable_service_portal": {
                    "type": "boolean",
                    "description": "Enable Synology service portal (default: false)",
                },
                "service_portal_name": {
                    "type": "string",
                    "description": "Optional service portal name",
                },
                "service_portal_port": {
                    "type": "integer",
                    "description": "Optional service portal port",
                },
                "service_portal_protocol": {
                    "type": "string",
                    "description": "Service portal protocol (default: http)",
                },
            },
            "required": ["name", "share_path", "content"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_create"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_project_update",
        title="Update Compose Project",
        idempotent=True,
        description="Replace a Compose project's YAML. Run container_project_build afterwards to apply it to the running containers.",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
                "content": {"type": "string", "description": "New Docker Compose YAML content"},
                "enable_service_portal": {
                    "type": "boolean",
                    "description": "Enable or disable the Synology service portal (default: unchanged)",
                },
                "service_portal_name": {
                    "type": "string",
                    "description": "Service portal name (default: unchanged)",
                },
                "service_portal_port": {
                    "type": "integer",
                    "description": "Service portal port (default: unchanged)",
                },
                "service_portal_protocol": {
                    "type": "string",
                    "description": "Service portal protocol, http or https (default: unchanged)",
                },
            },
            "required": ["name", "content"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_update"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_project_start",
        title="Start Compose Project",
        idempotent=True,
        description="Start every service of a Compose project.",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_start"},
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="container_project_stop",
        title="Stop Compose Project",
        idempotent=True,
        description="Stop every service of a Compose project. Its services go offline until started again.",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_stop"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_project_restart",
        title="Restart Compose Project",
        description="Restart every service of a Compose project. Its services drop briefly.",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_restart"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_project_build",
        title="Build Compose Project",
        description="Materialize or rebuild a saved Docker Compose project",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_build"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_project_clean",
        title="Clean Compose Project",
        description="Run Container Manager's Clean action on a Compose project: removes the containers it built while keeping the saved project definition, so it can be built again.",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_clean"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_project_delete",
        title="Delete Compose Project",
        description="Delete a Compose project definition from Container Manager.",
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
                "name": {"type": "string", "description": "Project name (e.g. 'watchtower')"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "project_delete"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_image_list",
        title="List Docker Images",
        description="List Docker images on the NAS. Inventory call: slow on NAS units with many containers.",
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
                "offset": {"type": "integer", "description": "Pagination offset (default: 0)"},
                "limit": {
                    "type": "integer",
                    "description": "Max images to return (default: -1 for all)",
                },
                "show_dsm": {
                    "type": "boolean",
                    "description": "Include images DSM itself uses (default: false)",
                },
            },
            "required": [],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "image_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_image_get",
        title="Get Docker Image",
        description="Get one Docker image's details by repository and tag.",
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
                "name": {"type": "string", "description": "Image repository name (e.g. 'nginx')"},
                "tag": {"type": "string", "description": "Image tag (default: latest)"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "image_get"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_image_delete",
        title="Delete Docker Image",
        description="Delete a Docker image by repository and tag.",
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
                "name": {"type": "string", "description": "Image repository name (e.g. 'nginx')"},
                "tag": {"type": "string", "description": "Image tag (default: latest)"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "image_delete"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_image_prune_preview",
        title="Preview Image Prune",
        description="Preview unused Docker images without deleting anything",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "image_prune_preview"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_image_prune",
        title="Prune Unused Images",
        description="Remove Docker images unused by any container; preserves containers, networks, and build cache",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "image_prune"},
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="container_image_pull",
        title="Pull Docker Image",
        idempotent=True,
        open_world=True,
        description="Pull a Docker image from a configured registry onto the NAS. Starts the pull and returns; check the result with container_image_list.",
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
                "repository": {
                    "type": "string",
                    "description": "Image repository name (e.g. 'nginx')",
                },
                "tag": {"type": "string", "description": "Image tag (default: latest)"},
            },
            "required": ["repository"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "image_pull"},
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="container_registry_list",
        title="List Docker Registries",
        description="List the Docker registries Container Manager is configured to use.",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "registry_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_registry_search",
        title="Search Docker Registry",
        open_world=True,
        description="Search the configured Docker registry for images by name.",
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
                "query": {"type": "string", "description": "Search query for image name"},
                "offset": {"type": "integer", "description": "Pagination offset (default: 0)"},
                "limit": {"type": "integer", "description": "Max results to return (default: 50)"},
            },
            "required": ["query"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "registry_search"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_registry_tags",
        title="List Registry Image Tags",
        open_world=True,
        description="List the tags a repository has in the configured Docker registry, to pick one for container_image_pull.",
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
                "repository": {
                    "type": "string",
                    "description": "Image repository name (e.g. 'nginx')",
                },
                "offset": {"type": "integer", "description": "Pagination offset (default: 0)"},
                "limit": {"type": "integer", "description": "Max tags to return (default: 50)"},
            },
            "required": ["repository"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "registry_tags"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_network_list",
        title="List Docker Networks",
        description="List Docker networks on the NAS.",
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
        handler="_handle_container_call",
        handler_kwargs={"method_name": "network_list"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_network_get",
        title="Get Docker Network",
        description="Get one Docker network's configuration by name.",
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
                "name": {"type": "string", "description": "Network name"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "network_get"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="container_network_create",
        title="Create Docker Network",
        description="Create a Docker network (bridge by default) with an optional subnet, gateway and IP range.",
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
                "name": {"type": "string", "description": "Network name"},
                "driver": {"type": "string", "description": "Network driver (default: bridge)"},
                "subnet": {"type": "string", "description": "Subnet CIDR (optional)"},
                "gateway": {"type": "string", "description": "Gateway IP (optional)"},
                "ip_range": {"type": "string", "description": "IP range (optional)"},
                "enable_ipv6": {"type": "boolean", "description": "Enable IPv6 (default: false)"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "network_create"},
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="container_network_delete",
        title="Delete Docker Network",
        description="Delete a Docker network by name.",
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
                "name": {"type": "string", "description": "Network name"},
            },
            "required": ["name"],
        },
        handler="_handle_container_call",
        handler_kwargs={"method_name": "network_delete"},
        annotations=DESTRUCTIVE,
    ),
)

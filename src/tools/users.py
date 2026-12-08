"""Local users, groups, membership and shared-folder permissions.

Declarative tool catalog: description, JSON schema, handler and MCP safety
annotations live on one object, so a tool cannot ship without a classification.
"""

from tools._common import ADDITIVE, DESTRUCTIVE, READ_ONLY, ToolSpec

TOOLS = (
    ToolSpec(
        name="user_list",
        title="List Users",
        description="List local DSM user accounts. Names feed user_get and the other user tools.",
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
        handler="_handle_usermgr_call",
        handler_kwargs={"method_name": "list_users"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="user_get",
        title="Get User",
        description="Get one local DSM user's details by name.",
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
                "name": {"type": "string", "description": "Username to look up"},
            },
            "required": ["name"],
        },
        handler="_handle_usermgr_get_user",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="user_create",
        title="Create User",
        description="Create a local DSM user account. Grant share access afterwards with user_share_permission_set and groups with group_member_add.",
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
                "name": {"type": "string", "description": "Username for the new account"},
                "password": {"type": "string", "description": "Password for the new account"},
                "description": {"type": "string", "description": "User description (optional)"},
                "email": {"type": "string", "description": "User email address (optional)"},
                "cannot_chg_passwd": {
                    "type": "boolean",
                    "description": "Prevent user from changing password (default: false)",
                },
                "passwd_never_expire": {
                    "type": "boolean",
                    "description": "Password never expires (default: true)",
                },
            },
            "required": ["name", "password"],
        },
        handler="_handle_usermgr_create_user",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="user_update",
        title="Modify User",
        description="Modify an existing user (rename, change password, enable/disable)",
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
                "name": {"type": "string", "description": "Target username to modify"},
                "new_name": {"type": "string", "description": "Rename the user (optional)"},
                "password": {"type": "string", "description": "New password (optional)"},
                "description": {"type": "string", "description": "New description (optional)"},
                "email": {"type": "string", "description": "New email (optional)"},
                "expired": {
                    "type": "string",
                    "enum": ["normal", "now"],
                    "description": "'normal' = active, 'now' = disabled",
                },
            },
            "required": ["name"],
        },
        handler="_handle_usermgr_set_user",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="user_delete",
        title="Delete User",
        description="Permanently delete a local DSM user account.",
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
                "name": {"type": "string", "description": "Username to delete"},
            },
            "required": ["name"],
        },
        handler="_handle_usermgr_delete_user",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="group_list",
        title="List Groups",
        description="List local DSM groups.",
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
        handler="_handle_usermgr_call",
        handler_kwargs={"method_name": "list_groups"},
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="group_member_list",
        title="List Group Members",
        description="List members of a specific group. Only DSM user accounts are enumerated — non-user members (e.g. service accounts like 'Virtualization' that appear in /etc/group) are omitted, so do not treat this as an authoritative privileged-group audit",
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
                "group": {"type": "string", "description": "Group name to list members of"},
            },
            "required": ["group"],
        },
        handler="_handle_usermgr_list_group_members",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="group_member_add",
        title="Add User to Groups",
        description="Add a user to one or more groups. DSM applies this as an async batch task; the tool polls the group listing and reports `verified` — check it, since `success` alone only means the task was queued",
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
                "username": {"type": "string", "description": "Username to add to groups"},
                "groups": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of group names to join",
                },
            },
            "required": ["username", "groups"],
        },
        handler="_handle_usermgr_add_to_group",
        annotations=ADDITIVE,
    ),
    ToolSpec(
        name="group_member_remove",
        title="Remove User from Groups",
        description="Remove a user from one or more groups. DSM applies this as an async batch task; the tool polls the group listing and reports `verified` — check it, since `success` alone only means the task was queued",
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
                "username": {"type": "string", "description": "Username to remove from groups"},
                "groups": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of group names to leave",
                },
            },
            "required": ["username", "groups"],
        },
        handler="_handle_usermgr_remove_from_group",
        annotations=DESTRUCTIVE,
    ),
    ToolSpec(
        name="user_share_permission_get",
        title="Get User Share Permissions",
        description="Get a user's access (read/write/deny) to each shared folder.",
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
                "name": {"type": "string", "description": "Username to check permissions for"},
            },
            "required": ["name"],
        },
        handler="_handle_usermgr_get_permissions",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="user_share_permission_set",
        title="Set User Share Permissions",
        idempotent=True,
        description="Set a user's access per shared folder: read/write (is_writable=true), read-only (is_writable=false) or no access (is_deny=true). Each entry names one folder.",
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
                "name": {"type": "string", "description": "Username to set permissions for"},
                "permissions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Shared folder name"},
                            "is_writable": {"type": "boolean", "description": "Grant write access"},
                            "is_deny": {"type": "boolean", "description": "Deny access entirely"},
                        },
                        "required": ["name"],
                    },
                    "description": "List of folder permission objects",
                },
            },
            "required": ["name", "permissions"],
        },
        handler="_handle_usermgr_set_permissions",
        annotations=DESTRUCTIVE,
    ),
)

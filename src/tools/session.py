"""Session and connection tools: status, configured NAS units, and the conditional login/logout pair.

Declarative tool catalog: description, JSON schema, handler and MCP safety
annotations live on one object, so a tool cannot ship without a classification.
"""

from tools._common import ADDITIVE, READ_ONLY, ToolSpec

TOOLS = (
    ToolSpec(
        name="session_status",
        title="Session Status",
        description="Show which configured NAS units have a live DSM session. Call this first when unsure whether a NAS is reachable or logged in.",
        schema={"type": "object", "properties": {}, "required": []},
        handler="_handle_status",
        annotations=READ_ONLY,
    ),
    ToolSpec(
        name="nas_list",
        title="List Configured NAS Units",
        description="List the NAS units configured in settings.json with their names, URLs and connection status. Pass a returned name as `nas_name` to target that NAS in other tools.",
        schema={"type": "object", "properties": {}, "required": []},
        handler="_handle_list_nas",
        annotations=READ_ONLY,
    ),
)

# Registered only when auto-login is off or no stored credentials exist.
# Kept outside TOOLS so the unconditional catalog stays 106 entries.
LOGIN_TOOL = ToolSpec(
    name="session_login",
    title="Log In to NAS",
    description="Authenticate with Synology NAS and establish session.\n\n2FA/OTP accounts: pass `otp_code` on the first login only; DSM will issue a `device_id` in the response, which you can persist into settings.json to skip OTP on future logins. If you already have a `device_id`, pass it instead of `otp_code` — DSM treats trusted devices as already authenticated.",
    schema={
        "type": "object",
        "properties": {
            "base_url": {
                "type": "string",
                "description": "Synology NAS base URL (e.g., https://192.168.1.100:5001)",
            },
            "username": {"type": "string", "description": "Username for authentication"},
            "password": {"type": "string", "description": "Password for authentication"},
            "otp_code": {
                "type": "string",
                "description": "One-time 6-digit code from the user's "
                "authenticator. Required only on the first 2FA "
                "login for a new device. Ignored when `device_id` "
                "is also given.",
            },
            "device_id": {
                "type": "string",
                "description": "Long-lived trusted-device token previously "
                "issued by DSM (returned as `did` in a successful "
                "2FA login). When supplied, DSM skips the OTP "
                "step. Preferred over `otp_code` for repeated "
                "logins.",
            },
        },
        "required": ["base_url", "username", "password"],
    },
    handler="_handle_login",
    annotations=ADDITIVE,
)

LOGOUT_TOOL = ToolSpec(
    name="session_logout",
    title="Log Out of NAS",
    description="End the DSM session for one NAS. Listed only when auto-login is off or no credentials are stored.",
    schema={
        "type": "object",
        "properties": {"base_url": {"type": "string", "description": "Synology NAS base URL"}},
        "required": ["base_url"],
    },
    handler="_handle_logout",
    annotations=ADDITIVE,
)

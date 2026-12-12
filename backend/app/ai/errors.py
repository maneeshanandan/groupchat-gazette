from __future__ import annotations


class AIError(RuntimeError):
    """Categorised AI failure. `message` is safe to show to users (no secrets, no chat content)."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


NOT_CONFIGURED = "ai_not_configured"
AUTH = "ai_auth_failed"
RATE_LIMITED = "ai_rate_limited"
QUOTA = "ai_quota_exceeded"
TIMEOUT = "ai_timeout"
SERVER = "ai_server_error"
NETWORK = "ai_network_error"
BAD_REQUEST = "ai_bad_request"
BLOCKED = "ai_safety_blocked"
INVALID_OUTPUT = "ai_invalid_output"
NO_IMAGE = "ai_no_image"


def not_configured() -> AIError:
    return AIError(
        NOT_CONFIGURED,
        "AI analysis isn't configured yet: GEMINI_API_KEY is missing on the server. Parsing and statistics still work.",
    )

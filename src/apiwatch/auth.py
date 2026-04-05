"""Authentication handlers for apiwatch HTTP requests."""

import base64

from .models import AuthConfig, AuthType


class AuthError(Exception):
    """Raised when authentication configuration is invalid."""
    pass


class AuthHandler:
    """Prepares authentication for HTTP requests.

    Inspects the provided AuthConfig and produces the appropriate HTTP
    headers and/or query parameters for the configured auth scheme.
    """

    def __init__(self, auth_config: AuthConfig) -> None:
        self.config = auth_config

    def get_headers(self) -> dict[str, str]:
        """Return auth headers to merge into an HTTP request.

        Raises:
            AuthError: If required credentials are missing for the
                configured auth type.
        """
        if self.config.auth_type == AuthType.NONE:
            return {}

        if self.config.auth_type == AuthType.BEARER:
            if not self.config.token:
                raise AuthError("Bearer token is required but not provided")
            return {"Authorization": f"Bearer {self.config.token}"}

        if self.config.auth_type == AuthType.BASIC:
            if not self.config.username:
                raise AuthError("Username is required for basic auth")
            password = self.config.password or ""
            credentials = base64.b64encode(
                f"{self.config.username}:{password}".encode()
            ).decode()
            return {"Authorization": f"Basic {credentials}"}

        if self.config.auth_type == AuthType.API_KEY:
            if not self.config.api_key_value:
                raise AuthError("API key value is required")
            if self.config.api_key_in == "header":
                key_name = self.config.api_key_name or "X-API-Key"
                return {key_name: self.config.api_key_value}
            return {}  # query param handled in get_query_params

        if self.config.auth_type == AuthType.CUSTOM_HEADER:
            if not self.config.header_name:
                raise AuthError("Custom header name is required")
            return {self.config.header_name: self.config.header_value or ""}

        return {}

    def get_query_params(self) -> dict[str, str]:
        """Return auth query parameters (used for API-key-in-query mode)."""
        if (
            self.config.auth_type == AuthType.API_KEY
            and self.config.api_key_in == "query"
        ):
            key_name = self.config.api_key_name or "api_key"
            return {key_name: self.config.api_key_value or ""}
        return {}

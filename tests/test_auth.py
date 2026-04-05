"""Tests for apiwatch.auth — AuthHandler header/query-param generation."""
import base64

import pytest

from apiwatch.auth import AuthError, AuthHandler
from apiwatch.models import AuthConfig, AuthType


class TestNoAuth:
    def test_no_auth_returns_empty_headers(self):
        handler = AuthHandler(AuthConfig(auth_type=AuthType.NONE))
        assert handler.get_headers() == {}

    def test_no_auth_returns_empty_query_params(self):
        handler = AuthHandler(AuthConfig(auth_type=AuthType.NONE))
        assert handler.get_query_params() == {}


class TestBearerAuth:
    def test_bearer_auth(self):
        handler = AuthHandler(AuthConfig(auth_type=AuthType.BEARER, token="tok123"))
        headers = handler.get_headers()
        assert headers == {"Authorization": "Bearer tok123"}

    def test_bearer_missing_token_raises(self):
        handler = AuthHandler(AuthConfig(auth_type=AuthType.BEARER, token=""))
        with pytest.raises(AuthError, match="Bearer token"):
            handler.get_headers()


class TestBasicAuth:
    def test_basic_auth(self):
        handler = AuthHandler(
            AuthConfig(auth_type=AuthType.BASIC, username="admin", password="secret")
        )
        headers = handler.get_headers()
        expected_cred = base64.b64encode(b"admin:secret").decode()
        assert headers == {"Authorization": f"Basic {expected_cred}"}

    def test_basic_auth_empty_password(self):
        handler = AuthHandler(
            AuthConfig(auth_type=AuthType.BASIC, username="admin", password="")
        )
        headers = handler.get_headers()
        expected_cred = base64.b64encode(b"admin:").decode()
        assert headers == {"Authorization": f"Basic {expected_cred}"}

    def test_basic_missing_username_raises(self):
        handler = AuthHandler(
            AuthConfig(auth_type=AuthType.BASIC, username="", password="pass")
        )
        with pytest.raises(AuthError, match="Username"):
            handler.get_headers()


class TestApiKeyAuth:
    def test_api_key_in_header(self):
        handler = AuthHandler(
            AuthConfig(
                auth_type=AuthType.API_KEY,
                api_key_name="X-API-Key",
                api_key_value="key-value-123",
                api_key_in="header",
            )
        )
        headers = handler.get_headers()
        assert headers == {"X-API-Key": "key-value-123"}
        assert handler.get_query_params() == {}

    def test_api_key_in_query(self):
        handler = AuthHandler(
            AuthConfig(
                auth_type=AuthType.API_KEY,
                api_key_name="api_key",
                api_key_value="qval",
                api_key_in="query",
            )
        )
        assert handler.get_headers() == {}
        assert handler.get_query_params() == {"api_key": "qval"}

    def test_api_key_missing_value_raises(self):
        handler = AuthHandler(
            AuthConfig(
                auth_type=AuthType.API_KEY,
                api_key_name="X-API-Key",
                api_key_value="",
                api_key_in="header",
            )
        )
        with pytest.raises(AuthError, match="API key value"):
            handler.get_headers()


class TestCustomHeaderAuth:
    def test_custom_header(self):
        handler = AuthHandler(
            AuthConfig(
                auth_type=AuthType.CUSTOM_HEADER,
                header_name="X-Custom-Auth",
                header_value="custom-val",
            )
        )
        headers = handler.get_headers()
        assert headers == {"X-Custom-Auth": "custom-val"}

    def test_custom_header_missing_name_raises(self):
        handler = AuthHandler(
            AuthConfig(
                auth_type=AuthType.CUSTOM_HEADER,
                header_name="",
                header_value="value",
            )
        )
        with pytest.raises(AuthError, match="Custom header name"):
            handler.get_headers()

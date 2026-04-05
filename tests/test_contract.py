"""Tests for apiwatch.contract — YAML contract parser."""
import os
from pathlib import Path

import pytest

from apiwatch.contract import ContractParser, ContractParseError
from apiwatch.models import AuthType, HttpMethod


@pytest.fixture
def parser():
    return ContractParser()


# ── File parsing ─────────────────────────────────────────────────────────


class TestParseFileValid:
    def test_parse_file_valid(self, parser, sample_contract_path):
        config = parser.parse_file(sample_contract_path)
        assert config.name == "Test API Contract"
        assert config.version == "1.0"
        assert config.description == "Contract for unit testing"
        assert config.base_url == "http://localhost:9999"
        assert config.default_timeout_seconds == 10.0
        assert config.default_retries == 0
        assert config.auth.auth_type == AuthType.BEARER
        assert config.auth.token == "test-token-123"
        assert len(config.endpoints) == 6

    def test_parse_file_variable_in_url(self, parser, sample_contract_path):
        config = parser.parse_file(sample_contract_path)
        users_ep = next(ep for ep in config.endpoints if ep.name == "Get Users")
        assert "/v1/users" in users_ep.url

    def test_parse_file_not_found(self, parser):
        with pytest.raises(ContractParseError, match="not found"):
            parser.parse_file("nonexistent.yml")

    def test_parse_file_wrong_extension(self, parser, fixtures_dir):
        txt_path = fixtures_dir / "bad.txt"
        txt_path.write_text("name: test")
        try:
            with pytest.raises(ContractParseError, match=".yml or .yaml"):
                parser.parse_file(txt_path)
        finally:
            txt_path.unlink(missing_ok=True)

    def test_parse_invalid_yaml(self, parser, fixtures_dir):
        bad_yaml = fixtures_dir / "malformed.yml"
        bad_yaml.write_text(":\n  - :\n  bad: [unterminated")
        try:
            with pytest.raises(ContractParseError, match="Invalid YAML"):
                parser.parse_file(bad_yaml)
        finally:
            bad_yaml.unlink(missing_ok=True)

    def test_parse_invalid_contract(self, parser, invalid_contract_path):
        with pytest.raises(ContractParseError):
            parser.parse_file(invalid_contract_path)


# ── String parsing ───────────────────────────────────────────────────────


class TestParseStringValid:
    def test_parse_string_valid(self, parser, minimal_contract_yaml):
        config = parser.parse_string(minimal_contract_yaml)
        assert config.name == "Minimal Contract"
        assert config.base_url == "http://localhost:9999"
        assert len(config.endpoints) == 1
        assert config.endpoints[0].name == "Health"
        assert config.endpoints[0].method == HttpMethod.GET

    def test_parse_string_with_variables(self, parser, sample_contract_yaml):
        config = parser.parse_string(sample_contract_yaml)
        assert config.name == "Test API Contract"
        assert config.version == "1.0"
        users_ep = next(ep for ep in config.endpoints if ep.name == "Get Users")
        assert "/v1/users" in users_ep.url

    def test_parse_string_defaults(self, parser, sample_contract_yaml):
        config = parser.parse_string(sample_contract_yaml)
        assert config.default_timeout_seconds == 10.0
        assert config.default_retries == 0


# ── Variable resolution ─────────────────────────────────────────────────


class TestVariableResolution:
    def test_variable_replacement(self, parser):
        yaml_str = """\
name: "Var Test"
base_url: "https://api.example.com"
variables:
  ver: "v3"
endpoints:
  - name: "Test"
    path: "/${ver}/resource"
    method: GET
"""
        config = parser.parse_string(yaml_str)
        assert config.endpoints[0].url == "https://api.example.com/v3/resource"

    def test_env_variable_resolution(self, parser, monkeypatch):
        monkeypatch.setenv("APIWATCH_TEST_TOKEN", "env-secret-token")
        yaml_str = """\
name: "Env Test"
base_url: "https://api.example.com"
auth:
  type: bearer
  token: "$ENV{APIWATCH_TEST_TOKEN}"
endpoints:
  - name: "Test"
    path: "/test"
    method: GET
"""
        config = parser.parse_string(yaml_str)
        assert config.auth.token == "env-secret-token"

    def test_unresolved_env_variable_left_as_is(self, parser, monkeypatch):
        monkeypatch.delenv("NONEXISTENT_VAR_12345", raising=False)
        yaml_str = """\
name: "Test"
base_url: "https://api.example.com"
auth:
  type: bearer
  token: "$ENV{NONEXISTENT_VAR_12345}"
endpoints:
  - name: "Test"
    path: "/test"
    method: GET
"""
        config = parser.parse_string(yaml_str)
        assert config.auth.token == "$ENV{NONEXISTENT_VAR_12345}"


# ── Auth parsing ─────────────────────────────────────────────────────────


class TestParseAuth:
    def test_parse_auth_bearer(self, parser, auth_bearer_yaml):
        config = parser.parse_string(auth_bearer_yaml)
        assert config.auth.auth_type == AuthType.BEARER
        assert config.auth.token == "my-secret-token"

    def test_parse_auth_basic(self, parser, auth_basic_yaml):
        config = parser.parse_string(auth_basic_yaml)
        assert config.auth.auth_type == AuthType.BASIC
        assert config.auth.username == "admin"
        assert config.auth.password == "secret"

    def test_parse_auth_apikey(self, parser, auth_apikey_yaml):
        config = parser.parse_string(auth_apikey_yaml)
        assert config.auth.auth_type == AuthType.API_KEY
        assert config.auth.api_key_name == "X-API-Key"
        assert config.auth.api_key_value == "key-12345"
        assert config.auth.api_key_in == "header"


# ── Endpoint edge cases ─────────────────────────────────────────────────


class TestEndpointEdgeCases:
    def test_endpoint_with_absolute_url(self, parser):
        yaml_str = """\
name: "Abs URL Test"
base_url: "http://localhost:9999"
endpoints:
  - name: "External"
    url: "https://other-api.example.com/status"
    method: GET
"""
        config = parser.parse_string(yaml_str)
        assert config.endpoints[0].url == "https://other-api.example.com/status"

    def test_endpoint_disabled(self, parser, sample_contract_path):
        config = parser.parse_file(sample_contract_path)
        disabled_ep = next(ep for ep in config.endpoints if ep.name == "Disabled Endpoint")
        assert disabled_ep.enabled is False

    def test_parse_expected_defaults(self, parser, minimal_contract_yaml):
        config = parser.parse_string(minimal_contract_yaml)
        expected = config.endpoints[0].expected
        assert expected.status_code == 200
        assert expected.max_response_time_ms == 5000.0
        assert expected.content_type is None
        assert expected.json_schema is None
        assert expected.headers == {}
        assert expected.body_contains is None
        assert expected.body_not_contains is None

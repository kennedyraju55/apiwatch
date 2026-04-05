"""Shared pytest fixtures for apiwatch tests."""
import os
import pytest
from pathlib import Path

# Fixtures directory
FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir():
    """Return the path to the test fixtures directory."""
    return FIXTURES_DIR


@pytest.fixture
def sample_contract_path():
    """Return the path to the sample contract YAML file."""
    return FIXTURES_DIR / "sample_contract.yml"


@pytest.fixture
def invalid_contract_path():
    """Return the path to the invalid contract YAML file."""
    return FIXTURES_DIR / "invalid_contract.yml"


@pytest.fixture
def sample_contract_yaml():
    """Return the sample contract as a YAML string."""
    return (FIXTURES_DIR / "sample_contract.yml").read_text()


@pytest.fixture
def minimal_contract_yaml():
    """Return a minimal valid contract as a YAML string."""
    return '''
name: "Minimal Contract"
base_url: "http://localhost:9999"
endpoints:
  - name: "Health"
    path: "/health"
    method: GET
    expected:
      status_code: 200
'''


@pytest.fixture
def auth_bearer_yaml():
    """Return a contract with bearer auth."""
    return '''
name: "Auth Test"
base_url: "http://localhost:9999"
auth:
  type: bearer
  token: "my-secret-token"
endpoints:
  - name: "Protected"
    path: "/protected"
    method: GET
    expected:
      status_code: 200
'''


@pytest.fixture
def auth_basic_yaml():
    """Return a contract with basic auth."""
    return '''
name: "Basic Auth Test"
base_url: "http://localhost:9999"
auth:
  type: basic
  username: "admin"
  password: "secret"
endpoints:
  - name: "Protected"
    path: "/protected"
    method: GET
    expected:
      status_code: 200
'''


@pytest.fixture
def auth_apikey_yaml():
    """Return a contract with API key auth."""
    return '''
name: "API Key Test"
base_url: "http://localhost:9999"
auth:
  type: api_key
  api_key_name: "X-API-Key"
  api_key_value: "key-12345"
  api_key_in: "header"
endpoints:
  - name: "Protected"
    path: "/protected"
    method: GET
    expected:
      status_code: 200
'''

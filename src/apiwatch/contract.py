"""YAML contract file parser for apiwatch."""
import os
import re
from pathlib import Path
from typing import Any

import yaml

from .models import (
    AuthConfig,
    AuthType,
    ContractConfig,
    ContractEndpoint,
    ExpectedResponse,
    HttpMethod,
)


class ContractParseError(Exception):
    """Raised when a contract file cannot be parsed."""
    pass


class ContractParser:
    """Parses YAML contract files into ContractConfig objects."""

    def parse_file(self, filepath: str | Path) -> ContractConfig:
        """Parse a YAML contract file from disk.

        Args:
            filepath: Path to a .yml or .yaml contract file.

        Returns:
            A fully-populated ContractConfig.

        Raises:
            ContractParseError: If the file is missing, has a wrong extension,
                or contains invalid YAML / contract structure.
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise ContractParseError(f"Contract file not found: {filepath}")
        if filepath.suffix not in ('.yml', '.yaml'):
            raise ContractParseError(
                f"Contract file must be .yml or .yaml: {filepath}"
            )

        try:
            with open(filepath, 'r') as f:
                data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ContractParseError(f"Invalid YAML in {filepath}: {e}")

        if not isinstance(data, dict):
            raise ContractParseError("Contract file must contain a YAML mapping")

        return self._parse_contract(data)

    def parse_string(self, content: str) -> ContractConfig:
        """Parse a YAML contract from an in-memory string.

        Args:
            content: Raw YAML text.

        Returns:
            A fully-populated ContractConfig.

        Raises:
            ContractParseError: If the string is not valid YAML or has an
                invalid contract structure.
        """
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as e:
            raise ContractParseError(f"Invalid YAML: {e}")

        if not isinstance(data, dict):
            raise ContractParseError("Contract must be a YAML mapping")

        return self._parse_contract(data)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _parse_contract(self, data: dict) -> ContractConfig:
        """Parse a raw dict into a ContractConfig."""
        variables = data.get('variables', {})
        config = ContractConfig(
            name=data.get('name', 'API Contract'),
            base_url=self._resolve_variables(
                data.get('base_url', ''), variables
            ),
            version=str(data.get('version', '1.0')),
            description=data.get('description', ''),
            default_timeout_seconds=float(data.get('default_timeout', 30.0)),
            default_retries=int(data.get('default_retries', 0)),
            variables=variables,
        )

        if 'auth' in data:
            config.auth = self._parse_auth(data['auth'], variables)

        endpoints_data = data.get('endpoints', [])
        if not isinstance(endpoints_data, list):
            raise ContractParseError("'endpoints' must be a list")

        for i, ep_data in enumerate(endpoints_data):
            try:
                endpoint = self._parse_endpoint(ep_data, config, variables)
                config.endpoints.append(endpoint)
            except (KeyError, ValueError, TypeError) as e:
                raise ContractParseError(
                    f"Error parsing endpoint #{i + 1}: {e}"
                )

        return config

    def _parse_auth(self, auth_data: dict, variables: dict) -> AuthConfig:
        """Parse the ``auth`` section of a contract."""
        auth_type_str = auth_data.get('type', 'none').lower()
        try:
            auth_type = AuthType(auth_type_str)
        except ValueError:
            raise ContractParseError(
                f"Invalid auth type: {auth_type_str}. "
                f"Valid: {[a.value for a in AuthType]}"
            )

        return AuthConfig(
            auth_type=auth_type,
            token=self._resolve_variables(
                auth_data.get('token', ''), variables
            ),
            username=self._resolve_variables(
                auth_data.get('username', ''), variables
            ),
            password=self._resolve_variables(
                auth_data.get('password', ''), variables
            ),
            header_name=auth_data.get('header_name', ''),
            header_value=self._resolve_variables(
                auth_data.get('header_value', ''), variables
            ),
            api_key_name=auth_data.get('api_key_name', 'X-API-Key'),
            api_key_value=self._resolve_variables(
                auth_data.get('api_key_value', ''), variables
            ),
            api_key_in=auth_data.get('api_key_in', 'header'),
        )

    def _parse_endpoint(
        self,
        data: dict,
        config: ContractConfig,
        variables: dict,
    ) -> ContractEndpoint:
        """Parse a single endpoint definition."""
        if 'name' not in data:
            raise ContractParseError("Each endpoint must have a 'name'")
        if 'url' not in data and 'path' not in data:
            raise ContractParseError(
                f"Endpoint '{data['name']}' must have 'url' or 'path'"
            )

        # Build full URL from base_url + path, or use absolute url
        if 'url' in data:
            url = self._resolve_variables(data['url'], variables)
        else:
            path = self._resolve_variables(data['path'], variables)
            url = config.base_url.rstrip('/') + '/' + path.lstrip('/')

        method_str = data.get('method', 'GET').upper()
        try:
            method = HttpMethod(method_str)
        except ValueError:
            raise ContractParseError(f"Invalid HTTP method: {method_str}")

        expected = self._parse_expected(data.get('expected', {}))

        headers = {
            k: self._resolve_variables(str(v), variables)
            for k, v in data.get('headers', {}).items()
        }
        query_params = {
            k: self._resolve_variables(str(v), variables)
            for k, v in data.get('query_params', {}).items()
        }

        return ContractEndpoint(
            name=data['name'],
            url=url,
            method=method,
            headers=headers,
            query_params=query_params,
            body=data.get('body'),
            expected=expected,
            tags=data.get('tags', []),
            description=data.get('description', ''),
            enabled=data.get('enabled', True),
            retries=int(data.get('retries', config.default_retries)),
            timeout_seconds=float(
                data.get('timeout', config.default_timeout_seconds)
            ),
        )

    def _parse_expected(self, data: dict) -> ExpectedResponse:
        """Parse the ``expected`` block of an endpoint."""
        return ExpectedResponse(
            status_code=int(
                data.get('status_code', data.get('status', 200))
            ),
            max_response_time_ms=float(
                data.get('max_response_time_ms', data.get('max_time_ms', 5000))
            ),
            content_type=data.get('content_type'),
            json_schema=data.get('json_schema'),
            headers={
                k: str(v) for k, v in data.get('headers', {}).items()
            },
            body_contains=data.get('body_contains'),
            body_not_contains=data.get('body_not_contains'),
        )

    def _resolve_variables(self, value: str, variables: dict) -> str:
        """Resolve ``${VAR}`` and ``$ENV{VAR}`` placeholders.

        * ``${var_name}``  — replaced from the contract-level *variables* map.
        * ``$ENV{VAR_NAME}`` — replaced from the process environment.

        Unresolved placeholders are left as-is.
        """
        if not isinstance(value, str):
            return value

        # Resolve ${var_name} from contract variables
        def replace_var(match: re.Match) -> str:
            var_name = match.group(1)
            if var_name in variables:
                return str(variables[var_name])
            return match.group(0)

        value = re.sub(r'\$\{(\w+)\}', replace_var, value)

        # Resolve $ENV{VAR_NAME} from environment variables
        def replace_env(match: re.Match) -> str:
            env_name = match.group(1)
            return os.environ.get(env_name, match.group(0))

        value = re.sub(r'\$ENV\{(\w+)\}', replace_env, value)

        return value

"""Response validators for apiwatch contract testing.

Each validator class checks one aspect of an HTTP response against an
:class:`ExpectedResponse` contract.  The :class:`CompositeValidator`
orchestrates all individual validators and returns a unified list of
:class:`ValidationError` instances.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any, Optional

import jsonschema

from .models import ExpectedResponse, Severity, ValidationError


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------


class BaseValidator(ABC):
    """Abstract base class every response validator must implement."""

    @abstractmethod
    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        """Validate a single aspect of the response.

        Parameters
        ----------
        expected:
            The contract definition describing what the response should
            look like.
        status_code:
            HTTP status code returned by the server.
        headers:
            Response headers (keys may be mixed-case).
        body:
            Raw response body as a string.
        json_body:
            Parsed JSON body, or ``None`` if the body is not valid JSON.
        response_time_ms:
            Round-trip time of the request in milliseconds.

        Returns
        -------
        list[ValidationError]
            A (possibly empty) list of validation errors found.
        """


# ---------------------------------------------------------------------------
# Individual validators
# ---------------------------------------------------------------------------


class StatusCodeValidator(BaseValidator):
    """Validates that the HTTP status code matches the expected value."""

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        errors: list[ValidationError] = []
        if status_code != expected.status_code:
            errors.append(
                ValidationError(
                    field="status_code",
                    expected=expected.status_code,
                    actual=status_code,
                    message=f"Expected status {expected.status_code}, got {status_code}",
                    severity=Severity.CRITICAL,
                )
            )
        return errors


class ResponseTimeValidator(BaseValidator):
    """Validates that the response time is within the SLA threshold."""

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        errors: list[ValidationError] = []
        if response_time_ms > expected.max_response_time_ms:
            errors.append(
                ValidationError(
                    field="response_time",
                    expected=f"<= {expected.max_response_time_ms}ms",
                    actual=f"{response_time_ms:.2f}ms",
                    message=(
                        f"Response time {response_time_ms:.2f}ms exceeds "
                        f"SLA of {expected.max_response_time_ms}ms"
                    ),
                    severity=Severity.HIGH,
                )
            )
        return errors


class ContentTypeValidator(BaseValidator):
    """Validates that the ``Content-Type`` header matches the expected value."""

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        errors: list[ValidationError] = []
        if expected.content_type:
            actual_ct = headers.get("Content-Type", headers.get("content-type", ""))
            if expected.content_type.lower() not in actual_ct.lower():
                errors.append(
                    ValidationError(
                        field="content_type",
                        expected=expected.content_type,
                        actual=actual_ct,
                        message=(
                            f"Expected Content-Type '{expected.content_type}', "
                            f"got '{actual_ct}'"
                        ),
                        severity=Severity.HIGH,
                    )
                )
        return errors


class JsonSchemaValidator(BaseValidator):
    """Validates the response body against a JSON Schema definition."""

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        errors: list[ValidationError] = []

        if expected.json_schema and json_body is not None:
            try:
                jsonschema.validate(instance=json_body, schema=expected.json_schema)
            except jsonschema.ValidationError as exc:
                errors.append(
                    ValidationError(
                        field="json_schema",
                        expected="Valid against schema",
                        actual=str(exc.message)[:200],
                        message=f"JSON Schema validation failed: {exc.message}",
                        severity=Severity.CRITICAL,
                    )
                )
            except jsonschema.SchemaError as exc:
                errors.append(
                    ValidationError(
                        field="json_schema",
                        expected="Valid schema definition",
                        actual=str(exc.message)[:200],
                        message=f"Invalid JSON Schema definition: {exc.message}",
                        severity=Severity.MEDIUM,
                    )
                )
        elif expected.json_schema and json_body is None:
            errors.append(
                ValidationError(
                    field="json_schema",
                    expected="JSON response body",
                    actual="Non-JSON response",
                    message=(
                        "Expected JSON body for schema validation but "
                        "response is not valid JSON"
                    ),
                    severity=Severity.HIGH,
                )
            )

        return errors


class HeaderValidator(BaseValidator):
    """Validates that expected response headers are present with correct values.

    Header name matching is **case-insensitive** per HTTP/1.1 and HTTP/2 specs.
    A wildcard value (``"*"``) means "header must exist, any value is fine".
    """

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        errors: list[ValidationError] = []

        for header_name, expected_value in expected.headers.items():
            # Case-insensitive header lookup
            actual_value: Optional[str] = None
            for key, val in headers.items():
                if key.lower() == header_name.lower():
                    actual_value = val
                    break

            if actual_value is None:
                errors.append(
                    ValidationError(
                        field=f"header.{header_name}",
                        expected=expected_value,
                        actual="(missing)",
                        message=f"Expected header '{header_name}' not found in response",
                        severity=Severity.MEDIUM,
                    )
                )
            elif expected_value != "*" and expected_value.lower() not in actual_value.lower():
                errors.append(
                    ValidationError(
                        field=f"header.{header_name}",
                        expected=expected_value,
                        actual=actual_value,
                        message=(
                            f"Header '{header_name}' expected '{expected_value}', "
                            f"got '{actual_value}'"
                        ),
                        severity=Severity.MEDIUM,
                    )
                )

        return errors


class BodyContainsValidator(BaseValidator):
    """Validates that the response body contains (or excludes) specific strings."""

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        errors: list[ValidationError] = []

        if expected.body_contains:
            for text in expected.body_contains:
                if text not in body:
                    errors.append(
                        ValidationError(
                            field="body_contains",
                            expected=f"Body contains '{text}'",
                            actual=f"'{text}' not found in response body",
                            message=f"Expected response body to contain '{text}'",
                            severity=Severity.HIGH,
                        )
                    )

        if expected.body_not_contains:
            for text in expected.body_not_contains:
                if text in body:
                    errors.append(
                        ValidationError(
                            field="body_not_contains",
                            expected=f"Body does not contain '{text}'",
                            actual=f"'{text}' found in response body",
                            message=f"Response body should not contain '{text}'",
                            severity=Severity.HIGH,
                        )
                    )

        return errors


# ---------------------------------------------------------------------------
# Composite
# ---------------------------------------------------------------------------


class CompositeValidator:
    """Runs all registered validators and aggregates their results.

    By default every built-in validator is included.  Custom validators can be
    added via :meth:`add_validator`.
    """

    def __init__(self) -> None:
        self.validators: list[BaseValidator] = [
            StatusCodeValidator(),
            ResponseTimeValidator(),
            ContentTypeValidator(),
            JsonSchemaValidator(),
            HeaderValidator(),
            BodyContainsValidator(),
        ]

    def add_validator(self, validator: BaseValidator) -> None:
        """Append a custom validator to the pipeline."""
        self.validators.append(validator)

    def validate(
        self,
        expected: ExpectedResponse,
        status_code: int,
        headers: dict[str, str],
        body: str,
        json_body: Any,
        response_time_ms: float,
    ) -> list[ValidationError]:
        """Run all validators and return a combined list of errors.

        Parameters are the same as :meth:`BaseValidator.validate`.
        """
        all_errors: list[ValidationError] = []
        for validator in self.validators:
            all_errors.extend(
                validator.validate(
                    expected, status_code, headers, body, json_body, response_time_ms
                )
            )
        return all_errors

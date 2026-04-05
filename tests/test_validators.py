"""Tests for apiwatch.validators — individual and composite validators."""
import pytest

from apiwatch.models import ExpectedResponse, Severity, ValidationError
from apiwatch.validators import (
    BodyContainsValidator,
    CompositeValidator,
    ContentTypeValidator,
    HeaderValidator,
    JsonSchemaValidator,
    ResponseTimeValidator,
    StatusCodeValidator,
)

# Shared defaults for validator.validate() calls
_DEFAULTS = dict(
    headers={},
    body="",
    json_body=None,
    response_time_ms=100.0,
)


# ── StatusCodeValidator ──────────────────────────────────────────────────


class TestStatusCodeValidator:
    def setup_method(self):
        self.v = StatusCodeValidator()

    def test_status_code_pass(self):
        expected = ExpectedResponse(status_code=200)
        errors = self.v.validate(expected, status_code=200, **_DEFAULTS)
        assert errors == []

    def test_status_code_fail(self):
        expected = ExpectedResponse(status_code=200)
        errors = self.v.validate(expected, status_code=500, **_DEFAULTS)
        assert len(errors) == 1
        assert errors[0].severity == Severity.CRITICAL
        assert errors[0].field == "status_code"


# ── ResponseTimeValidator ────────────────────────────────────────────────


class TestResponseTimeValidator:
    def setup_method(self):
        self.v = ResponseTimeValidator()

    def test_response_time_pass(self):
        expected = ExpectedResponse(max_response_time_ms=1000.0)
        errors = self.v.validate(
            expected, status_code=200, headers={}, body="",
            json_body=None, response_time_ms=500.0,
        )
        assert errors == []

    def test_response_time_fail(self):
        expected = ExpectedResponse(max_response_time_ms=100.0)
        errors = self.v.validate(
            expected, status_code=200, headers={}, body="",
            json_body=None, response_time_ms=250.0,
        )
        assert len(errors) == 1
        assert errors[0].severity == Severity.HIGH
        assert errors[0].field == "response_time"


# ── ContentTypeValidator ─────────────────────────────────────────────────


class TestContentTypeValidator:
    def setup_method(self):
        self.v = ContentTypeValidator()

    def test_content_type_pass(self):
        expected = ExpectedResponse(content_type="application/json")
        errors = self.v.validate(
            expected, status_code=200,
            headers={"Content-Type": "application/json; charset=utf-8"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert errors == []

    def test_content_type_fail(self):
        expected = ExpectedResponse(content_type="application/json")
        errors = self.v.validate(
            expected, status_code=200,
            headers={"Content-Type": "text/html"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert errors[0].field == "content_type"

    def test_content_type_not_checked_when_none(self):
        expected = ExpectedResponse(content_type=None)
        errors = self.v.validate(
            expected, status_code=200,
            headers={"Content-Type": "text/plain"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert errors == []


# ── JsonSchemaValidator ──────────────────────────────────────────────────


class TestJsonSchemaValidator:
    def setup_method(self):
        self.v = JsonSchemaValidator()

    def test_json_schema_pass(self):
        schema = {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}},
        }
        expected = ExpectedResponse(json_schema=schema)
        errors = self.v.validate(
            expected, status_code=200, headers={}, body='{"name":"Alice"}',
            json_body={"name": "Alice"}, response_time_ms=50.0,
        )
        assert errors == []

    def test_json_schema_fail(self):
        schema = {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}},
        }
        expected = ExpectedResponse(json_schema=schema)
        errors = self.v.validate(
            expected, status_code=200, headers={}, body='{"age":30}',
            json_body={"age": 30}, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert errors[0].severity == Severity.CRITICAL
        assert errors[0].field == "json_schema"

    def test_json_schema_non_json(self):
        schema = {"type": "object"}
        expected = ExpectedResponse(json_schema=schema)
        errors = self.v.validate(
            expected, status_code=200, headers={}, body="not json",
            json_body=None, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert errors[0].field == "json_schema"
        assert "Non-JSON" in errors[0].actual


# ── HeaderValidator ──────────────────────────────────────────────────────


class TestHeaderValidator:
    def setup_method(self):
        self.v = HeaderValidator()

    def test_header_present(self):
        expected = ExpectedResponse(headers={"X-Request-Id": "abc"})
        errors = self.v.validate(
            expected, status_code=200,
            headers={"X-Request-Id": "abc-123"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert errors == []

    def test_header_missing(self):
        expected = ExpectedResponse(headers={"X-Request-Id": "abc"})
        errors = self.v.validate(
            expected, status_code=200, headers={},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert "not found" in errors[0].message

    def test_header_wrong_value(self):
        expected = ExpectedResponse(headers={"X-Request-Id": "abc"})
        errors = self.v.validate(
            expected, status_code=200,
            headers={"X-Request-Id": "xyz-999"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert errors[0].field == "header.X-Request-Id"

    def test_header_wildcard(self):
        expected = ExpectedResponse(headers={"X-Request-Id": "*"})
        errors = self.v.validate(
            expected, status_code=200,
            headers={"X-Request-Id": "any-value-here"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert errors == []

    def test_header_case_insensitive(self):
        expected = ExpectedResponse(headers={"x-request-id": "abc"})
        errors = self.v.validate(
            expected, status_code=200,
            headers={"X-Request-Id": "abc-123"},
            body="", json_body=None, response_time_ms=50.0,
        )
        assert errors == []


# ── BodyContainsValidator ────────────────────────────────────────────────


class TestBodyContainsValidator:
    def setup_method(self):
        self.v = BodyContainsValidator()

    def test_body_contains_pass(self):
        expected = ExpectedResponse(body_contains=["hello", "world"])
        errors = self.v.validate(
            expected, status_code=200, headers={},
            body="hello beautiful world", json_body=None, response_time_ms=50.0,
        )
        assert errors == []

    def test_body_contains_fail(self):
        expected = ExpectedResponse(body_contains=["missing_text"])
        errors = self.v.validate(
            expected, status_code=200, headers={},
            body="actual body content", json_body=None, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert errors[0].field == "body_contains"

    def test_body_not_contains_pass(self):
        expected = ExpectedResponse(body_not_contains=["forbidden"])
        errors = self.v.validate(
            expected, status_code=200, headers={},
            body="clean body content", json_body=None, response_time_ms=50.0,
        )
        assert errors == []

    def test_body_not_contains_fail(self):
        expected = ExpectedResponse(body_not_contains=["secret"])
        errors = self.v.validate(
            expected, status_code=200, headers={},
            body="this contains secret data", json_body=None, response_time_ms=50.0,
        )
        assert len(errors) == 1
        assert errors[0].field == "body_not_contains"


# ── CompositeValidator ───────────────────────────────────────────────────


class TestCompositeValidator:
    def test_composite_validator_all_pass(self):
        cv = CompositeValidator()
        expected = ExpectedResponse(
            status_code=200,
            max_response_time_ms=1000.0,
        )
        errors = cv.validate(
            expected, status_code=200, headers={}, body="ok",
            json_body=None, response_time_ms=100.0,
        )
        assert errors == []

    def test_composite_validator_multiple_failures(self):
        cv = CompositeValidator()
        expected = ExpectedResponse(
            status_code=200,
            max_response_time_ms=100.0,
            body_contains=["required_text"],
        )
        errors = cv.validate(
            expected, status_code=500, headers={}, body="nothing here",
            json_body=None, response_time_ms=250.0,
        )
        # At least status_code (CRITICAL), response_time (HIGH), body_contains (HIGH)
        assert len(errors) >= 3
        fields = {e.field for e in errors}
        assert "status_code" in fields
        assert "response_time" in fields
        assert "body_contains" in fields

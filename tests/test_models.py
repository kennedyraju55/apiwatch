"""Tests for apiwatch.models — enums, dataclasses, and computed properties."""
import pytest

from apiwatch.models import (
    AuthConfig,
    AuthType,
    ContractConfig,
    ContractEndpoint,
    ExpectedResponse,
    HttpMethod,
    ScanReport,
    Severity,
    TestResult,
    TestStatus,
    ValidationError,
)


# ── Enum values ──────────────────────────────────────────────────────────


class TestSeverityEnum:
    def test_values(self):
        assert Severity.CRITICAL.value == "critical"
        assert Severity.HIGH.value == "high"
        assert Severity.MEDIUM.value == "medium"
        assert Severity.LOW.value == "low"
        assert Severity.INFO.value == "info"

    def test_member_count(self):
        assert len(Severity) == 5


class TestHttpMethodEnum:
    def test_values(self):
        assert HttpMethod.GET.value == "GET"
        assert HttpMethod.POST.value == "POST"
        assert HttpMethod.PUT.value == "PUT"
        assert HttpMethod.PATCH.value == "PATCH"
        assert HttpMethod.DELETE.value == "DELETE"
        assert HttpMethod.HEAD.value == "HEAD"
        assert HttpMethod.OPTIONS.value == "OPTIONS"

    def test_member_count(self):
        assert len(HttpMethod) == 7


class TestAuthTypeEnum:
    def test_values(self):
        assert AuthType.NONE.value == "none"
        assert AuthType.BEARER.value == "bearer"
        assert AuthType.API_KEY.value == "api_key"
        assert AuthType.BASIC.value == "basic"
        assert AuthType.CUSTOM_HEADER.value == "custom_header"

    def test_member_count(self):
        assert len(AuthType) == 5


class TestTestStatusEnum:
    def test_values(self):
        assert TestStatus.PASSED.value == "passed"
        assert TestStatus.FAILED.value == "failed"
        assert TestStatus.ERROR.value == "error"
        assert TestStatus.SKIPPED.value == "skipped"

    def test_member_count(self):
        assert len(TestStatus) == 4


# ── Dataclass defaults ───────────────────────────────────────────────────


class TestAuthConfigDefaults:
    def test_default_auth_type(self):
        cfg = AuthConfig()
        assert cfg.auth_type == AuthType.NONE

    def test_default_strings_empty(self):
        cfg = AuthConfig()
        assert cfg.token == ""
        assert cfg.username == ""
        assert cfg.password == ""
        assert cfg.header_name == ""
        assert cfg.header_value == ""

    def test_default_api_key_fields(self):
        cfg = AuthConfig()
        assert cfg.api_key_name == "X-API-Key"
        assert cfg.api_key_value == ""
        assert cfg.api_key_in == "header"


class TestExpectedResponseDefaults:
    def test_defaults(self):
        exp = ExpectedResponse()
        assert exp.status_code == 200
        assert exp.max_response_time_ms == 5000.0
        assert exp.content_type is None
        assert exp.json_schema is None
        assert exp.headers == {}
        assert exp.body_contains is None
        assert exp.body_not_contains is None


class TestContractEndpointDefaults:
    def test_defaults(self):
        ep = ContractEndpoint(name="Test", url="http://example.com")
        assert ep.method == HttpMethod.GET
        assert ep.headers == {}
        assert ep.query_params == {}
        assert ep.body is None
        assert isinstance(ep.expected, ExpectedResponse)
        assert ep.tags == []
        assert ep.description == ""
        assert ep.enabled is True
        assert ep.retries == 0
        assert ep.timeout_seconds == 30.0


class TestContractConfigDefaults:
    def test_defaults(self):
        cfg = ContractConfig()
        assert cfg.name == "API Contract"
        assert cfg.base_url == ""
        assert cfg.version == "1.0"
        assert cfg.description == ""
        assert isinstance(cfg.auth, AuthConfig)
        assert cfg.default_timeout_seconds == 30.0
        assert cfg.default_retries == 0
        assert cfg.endpoints == []
        assert cfg.variables == {}


class TestValidationErrorDefaults:
    def test_default_severity(self):
        err = ValidationError(
            field="test", expected="a", actual="b", message="mismatch"
        )
        assert err.severity == Severity.HIGH


# ── Computed properties ──────────────────────────────────────────────────


class TestTestResultPassed:
    def test_passed_when_status_is_passed(self):
        ep = ContractEndpoint(name="ep", url="http://x")
        result = TestResult(endpoint=ep, status=TestStatus.PASSED)
        assert result.passed is True

    def test_not_passed_when_status_is_failed(self):
        ep = ContractEndpoint(name="ep", url="http://x")
        result = TestResult(endpoint=ep, status=TestStatus.FAILED)
        assert result.passed is False

    def test_not_passed_when_status_is_error(self):
        ep = ContractEndpoint(name="ep", url="http://x")
        result = TestResult(endpoint=ep, status=TestStatus.ERROR)
        assert result.passed is False

    def test_not_passed_when_status_is_skipped(self):
        ep = ContractEndpoint(name="ep", url="http://x")
        result = TestResult(endpoint=ep, status=TestStatus.SKIPPED)
        assert result.passed is False


class TestScanReportSuccessRate:
    def test_success_rate_all_passed(self):
        report = ScanReport(
            contract_name="Test", total_endpoints=4, passed=4
        )
        assert report.success_rate == 100.0

    def test_success_rate_half_passed(self):
        report = ScanReport(
            contract_name="Test", total_endpoints=4, passed=2
        )
        assert report.success_rate == 50.0

    def test_success_rate_none_passed(self):
        report = ScanReport(
            contract_name="Test", total_endpoints=4, passed=0, failed=4
        )
        assert report.success_rate == 0.0

    def test_success_rate_zero_total(self):
        report = ScanReport(contract_name="Test", total_endpoints=0)
        assert report.success_rate == 0.0


class TestScanReportAllPassed:
    def test_all_passed_true(self):
        report = ScanReport(
            contract_name="T", total_endpoints=3, passed=3, failed=0, errors=0
        )
        assert report.all_passed is True

    def test_all_passed_false_with_failure(self):
        report = ScanReport(
            contract_name="T", total_endpoints=3, passed=2, failed=1
        )
        assert report.all_passed is False

    def test_all_passed_false_with_error(self):
        report = ScanReport(
            contract_name="T", total_endpoints=3, passed=2, errors=1
        )
        assert report.all_passed is False

    def test_all_passed_with_skipped(self):
        report = ScanReport(
            contract_name="T", total_endpoints=3, passed=2, skipped=1
        )
        assert report.all_passed is True

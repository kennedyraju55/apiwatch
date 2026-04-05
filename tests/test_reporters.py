"""Tests for apiwatch reporters — JSON, HTML, and JUnit XML."""
import json
import xml.etree.ElementTree as ET

import pytest

from apiwatch.models import (
    ContractEndpoint,
    ExpectedResponse,
    HttpMethod,
    ScanReport,
    Severity,
    TestResult,
    TestStatus,
    ValidationError,
)
from apiwatch.reporters.json_reporter import JsonReporter
from apiwatch.reporters.html_reporter import HtmlReporter
from apiwatch.reporters.junit_reporter import JunitReporter


# ── Helpers ──────────────────────────────────────────────────────────────


def _make_sample_report() -> ScanReport:
    """Build a ScanReport with one passed and one failed result."""
    ep1 = ContractEndpoint(name="Health", url="http://localhost/health")
    ep2 = ContractEndpoint(
        name="Users", url="http://localhost/users", method=HttpMethod.POST,
    )

    result1 = TestResult(
        endpoint=ep1, status=TestStatus.PASSED,
        response_time_ms=50.0, status_code=200,
    )
    result2 = TestResult(
        endpoint=ep2, status=TestStatus.FAILED,
        response_time_ms=150.0, status_code=500,
        validation_errors=[
            ValidationError(
                field="status_code", expected=200, actual=500,
                message="Wrong status", severity=Severity.CRITICAL,
            ),
        ],
    )

    return ScanReport(
        contract_name="Test",
        total_endpoints=2, passed=1, failed=1,
        total_time_ms=200.0,
        results=[result1, result2],
    )


# ── JSON Reporter ───────────────────────────────────────────────────────


class TestJsonReporter:
    def setup_method(self):
        self.reporter = JsonReporter()
        self.report = _make_sample_report()

    def test_json_reporter_output(self):
        output = self.reporter.generate(self.report)
        data = json.loads(output)
        assert "contract_name" in data
        assert data["contract_name"] == "Test"
        assert "summary" in data
        assert "results" in data
        assert "timestamp" in data

    def test_json_reporter_includes_results(self):
        output = self.reporter.generate(self.report)
        data = json.loads(output)
        results = data["results"]
        assert len(results) == 2
        assert results[0]["status"] == "passed"
        assert results[0]["passed"] is True
        assert results[1]["status"] == "failed"
        assert results[1]["passed"] is False
        assert len(results[1]["validation_errors"]) == 1

    def test_json_reporter_summary_fields(self):
        output = self.reporter.generate(self.report)
        data = json.loads(output)
        summary = data["summary"]
        assert summary["total_endpoints"] == 2
        assert summary["passed"] == 1
        assert summary["failed"] == 1
        assert summary["success_rate"] == 50.0
        assert summary["all_passed"] is False


# ── HTML Reporter ────────────────────────────────────────────────────────


class TestHtmlReporter:
    def setup_method(self):
        self.reporter = HtmlReporter()
        self.report = _make_sample_report()

    def test_html_reporter_output(self):
        output = self.reporter.generate(self.report)
        assert "<!DOCTYPE html>" in output
        assert "<html" in output
        assert "</html>" in output
        assert "Test" in output  # contract name

    def test_html_reporter_has_styles(self):
        output = self.reporter.generate(self.report)
        assert "<style>" in output
        assert "font-family" in output

    def test_html_reporter_contains_endpoints(self):
        output = self.reporter.generate(self.report)
        assert "Health" in output
        assert "Users" in output

    def test_html_reporter_status_badges(self):
        output = self.reporter.generate(self.report)
        assert "passed" in output.lower()
        assert "failed" in output.lower()


# ── JUnit Reporter ───────────────────────────────────────────────────────


class TestJunitReporter:
    def setup_method(self):
        self.reporter = JunitReporter()
        self.report = _make_sample_report()

    def test_junit_reporter_output(self):
        output = self.reporter.generate(self.report)
        # Verify valid XML
        root = ET.fromstring(output)
        assert root.tag == "testsuite"

    def test_junit_reporter_testsuite(self):
        output = self.reporter.generate(self.report)
        root = ET.fromstring(output)
        assert root.get("name") == "Test"
        assert root.get("tests") == "2"
        assert root.get("failures") == "1"
        assert root.get("errors") == "0"

    def test_junit_reporter_testcases(self):
        output = self.reporter.generate(self.report)
        root = ET.fromstring(output)
        testcases = root.findall("testcase")
        assert len(testcases) == 2
        names = {tc.get("name") for tc in testcases}
        assert "Health" in names
        assert "Users" in names

    def test_junit_reporter_failures(self):
        output = self.reporter.generate(self.report)
        root = ET.fromstring(output)
        failures = root.findall(".//failure")
        assert len(failures) == 1
        assert "validation error" in failures[0].get("message", "").lower()

    def test_junit_reporter_properties(self):
        output = self.reporter.generate(self.report)
        root = ET.fromstring(output)
        props = root.findall(".//property")
        prop_names = {p.get("name") for p in props}
        assert "status_code" in prop_names
        assert "response_time_ms" in prop_names
        assert "method" in prop_names
        assert "url" in prop_names

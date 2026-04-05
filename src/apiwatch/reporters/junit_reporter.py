"""JUnit XML report generator for CI/CD integration."""
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from ..models import ScanReport, TestResult, TestStatus


class JunitReporter:
    """Generates a JUnit-compatible XML report from a ScanReport."""

    def __init__(self) -> None:
        pass

    def generate(self, report: ScanReport) -> str:
        """Generate a JUnit XML string from the given ScanReport.

        Args:
            report: The completed scan report to convert.

        Returns:
            A JUnit XML string compatible with Jenkins, GitHub Actions, etc.
        """
        ts = datetime.fromtimestamp(report.timestamp, tz=timezone.utc)

        testsuite = ET.Element("testsuite")
        testsuite.set("name", report.contract_name)
        testsuite.set("tests", str(report.total_endpoints))
        testsuite.set("failures", str(report.failed))
        testsuite.set("errors", str(report.errors))
        testsuite.set("skipped", str(report.skipped))
        testsuite.set("time", f"{report.total_time_ms / 1000:.3f}")
        testsuite.set("timestamp", ts.isoformat())

        for result in report.results:
            self._add_testcase(testsuite, result)

        ET.indent(testsuite, space="  ")
        xml_str = ET.tostring(testsuite, encoding="unicode", xml_declaration=True)
        return xml_str

    @staticmethod
    def _add_testcase(parent: ET.Element, result: TestResult) -> None:
        """Append a <testcase> element for a single TestResult."""
        testcase = ET.SubElement(parent, "testcase")
        testcase.set("name", result.endpoint.name)
        testcase.set("classname", f"{result.endpoint.method.value} {result.endpoint.url}")
        testcase.set("time", f"{result.response_time_ms / 1000:.3f}")

        if result.status == TestStatus.FAILED:
            failure = ET.SubElement(testcase, "failure")
            failure.set("message", _failure_summary(result))
            failure.set("type", "AssertionError")
            failure.text = _failure_detail(result)

        elif result.status == TestStatus.ERROR:
            error = ET.SubElement(testcase, "error")
            error.set("message", result.error_message or "Unknown error")
            error.set("type", "Error")
            error.text = result.error_message

        elif result.status == TestStatus.SKIPPED:
            skipped = ET.SubElement(testcase, "skipped")
            if result.error_message:
                skipped.set("message", result.error_message)

        # Attach useful properties
        props = ET.SubElement(testcase, "properties")
        _add_prop(props, "status_code", str(result.status_code))
        _add_prop(props, "response_time_ms", f"{result.response_time_ms:.2f}")
        _add_prop(props, "method", result.endpoint.method.value)
        _add_prop(props, "url", result.endpoint.url)


# ------------------------------------------------------------------
# Module-level helpers
# ------------------------------------------------------------------

def _add_prop(parent: ET.Element, name: str, value: str) -> None:
    """Append a <property name="…" value="…"/> element."""
    prop = ET.SubElement(parent, "property")
    prop.set("name", name)
    prop.set("value", value)


def _failure_summary(result: TestResult) -> str:
    """Build a concise failure message for the failure/@message attribute."""
    if result.validation_errors:
        count = len(result.validation_errors)
        return f"{count} validation error{'s' if count != 1 else ''}"
    return result.error_message or "Test failed"


def _failure_detail(result: TestResult) -> str:
    """Build a human-readable failure body listing each validation error."""
    lines: list[str] = []
    for ve in result.validation_errors:
        lines.append(
            f"[{ve.severity.value}] {ve.field}: {ve.message}\n"
            f"  Expected: {ve.expected}\n"
            f"  Actual:   {ve.actual}"
        )
    if result.error_message:
        lines.append(f"Error: {result.error_message}")
    return "\n\n".join(lines)

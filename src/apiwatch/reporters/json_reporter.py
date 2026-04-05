"""JSON report generator for apiwatch scan results."""
import json
from datetime import datetime, timezone

from ..models import ScanReport, TestResult, ValidationError


class JsonReporter:
    """Generates a structured JSON report from a ScanReport."""

    def __init__(self) -> None:
        pass

    def generate(self, report: ScanReport) -> str:
        """Generate a JSON string from the given ScanReport.

        Args:
            report: The completed scan report to serialize.

        Returns:
            A pretty-printed JSON string with indent=2.
        """
        data = {
            "contract_name": report.contract_name,
            "timestamp": datetime.fromtimestamp(
                report.timestamp, tz=timezone.utc
            ).isoformat(),
            "summary": {
                "total_endpoints": report.total_endpoints,
                "passed": report.passed,
                "failed": report.failed,
                "errors": report.errors,
                "skipped": report.skipped,
                "success_rate": round(report.success_rate, 2),
                "all_passed": report.all_passed,
                "total_time_ms": round(report.total_time_ms, 2),
            },
            "results": [self._serialize_result(r) for r in report.results],
        }
        return json.dumps(data, indent=2, default=str)

    def _serialize_result(self, result: TestResult) -> dict:
        """Serialize a single TestResult to a dictionary."""
        return {
            "endpoint": {
                "name": result.endpoint.name,
                "url": result.endpoint.url,
                "method": result.endpoint.method.value,
                "description": result.endpoint.description,
                "tags": result.endpoint.tags,
            },
            "status": result.status.value,
            "passed": result.passed,
            "response_time_ms": round(result.response_time_ms, 2),
            "status_code": result.status_code,
            "response_body": result.response_body,
            "response_headers": dict(result.response_headers),
            "validation_errors": [
                self._serialize_validation_error(e)
                for e in result.validation_errors
            ],
            "error_message": result.error_message,
            "timestamp": datetime.fromtimestamp(
                result.timestamp, tz=timezone.utc
            ).isoformat(),
        }

    @staticmethod
    def _serialize_validation_error(error: ValidationError) -> dict:
        """Serialize a single ValidationError to a dictionary."""
        return {
            "field": error.field,
            "expected": str(error.expected),
            "actual": str(error.actual),
            "message": error.message,
            "severity": error.severity.value,
        }

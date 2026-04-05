"""Self-contained HTML report generator for apiwatch scan results."""
from datetime import datetime, timezone
from html import escape

from ..models import ScanReport, TestResult, TestStatus


class HtmlReporter:
    """Generates a self-contained HTML report with embedded CSS."""

    def __init__(self) -> None:
        pass

    def generate(self, report: ScanReport) -> str:
        """Generate a complete HTML document from the given ScanReport.

        Args:
            report: The completed scan report to render.

        Returns:
            A self-contained HTML string (no external dependencies).
        """
        ts = datetime.fromtimestamp(report.timestamp, tz=timezone.utc)
        formatted_time = ts.strftime("%Y-%m-%d %H:%M:%S UTC")

        result_rows = "\n".join(
            self._render_result_row(r, idx)
            for idx, r in enumerate(report.results)
        )

        detail_sections = "\n".join(
            self._render_detail_section(r, idx)
            for idx, r in enumerate(report.results)
            if r.validation_errors or r.error_message
        )

        status_class = "pass" if report.all_passed else "fail"
        status_label = "ALL PASSED" if report.all_passed else "FAILURES DETECTED"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>apiwatch — {escape(report.contract_name)}</title>
<style>
  :root {{
    --green: #22c55e; --red: #ef4444; --yellow: #eab308;
    --gray: #6b7280; --bg: #f9fafb; --card: #ffffff;
    --border: #e5e7eb; --text: #111827; --text-muted: #6b7280;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
    sans-serif; background: var(--bg); color: var(--text); line-height: 1.6;
    padding: 2rem; max-width: 1200px; margin: 0 auto; }}
  .header {{ background: var(--card); border-radius: 12px; padding: 2rem;
    margin-bottom: 1.5rem; border: 1px solid var(--border);
    box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
  .header h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  .header .meta {{ color: var(--text-muted); font-size: .875rem; }}
  .summary {{ display: grid; grid-template-columns: repeat(auto-fit,
    minmax(140px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }}
  .summary .card {{ background: var(--card); border-radius: 10px;
    padding: 1.25rem; text-align: center; border: 1px solid var(--border);
    box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
  .summary .card .value {{ font-size: 2rem; font-weight: 700; }}
  .summary .card .label {{ font-size: .75rem; text-transform: uppercase;
    color: var(--text-muted); letter-spacing: .05em; }}
  .badge {{ display: inline-block; padding: .2rem .6rem; border-radius: 6px;
    font-size: .75rem; font-weight: 600; text-transform: uppercase; }}
  .badge.pass {{ background: #dcfce7; color: #166534; }}
  .badge.fail {{ background: #fee2e2; color: #991b1b; }}
  .badge.error {{ background: #fef9c3; color: #854d0e; }}
  .badge.skipped {{ background: #f3f4f6; color: #374151; }}
  table {{ width: 100%; border-collapse: collapse; background: var(--card);
    border-radius: 10px; overflow: hidden; border: 1px solid var(--border);
    box-shadow: 0 1px 3px rgba(0,0,0,.06); margin-bottom: 1.5rem; }}
  th, td {{ padding: .75rem 1rem; text-align: left; border-bottom: 1px solid
    var(--border); font-size: .875rem; }}
  th {{ background: #f3f4f6; font-weight: 600; font-size: .75rem;
    text-transform: uppercase; letter-spacing: .05em; color: var(--text-muted); }}
  tr:last-child td {{ border-bottom: none; }}
  .details {{ background: var(--card); border-radius: 10px; padding: 1.25rem;
    margin-bottom: 1rem; border: 1px solid var(--border); }}
  .details summary {{ cursor: pointer; font-weight: 600; font-size: .875rem; }}
  .details .errors {{ margin-top: .75rem; }}
  .details .error-item {{ background: #fef2f2; border-left: 3px solid var(--red);
    padding: .5rem .75rem; margin-bottom: .5rem; border-radius: 4px;
    font-size: .8125rem; }}
  .details .error-item .field {{ font-weight: 600; }}
  .status-banner {{ text-align: center; padding: .6rem; border-radius: 8px;
    font-weight: 700; font-size: .875rem; margin-bottom: 1.5rem; }}
  .status-banner.pass {{ background: #dcfce7; color: #166534; }}
  .status-banner.fail {{ background: #fee2e2; color: #991b1b; }}
  .toggle {{ cursor: pointer; color: #2563eb; font-size: .8125rem; }}
</style>
</head>
<body>
<div class="header">
  <h1>apiwatch &mdash; {escape(report.contract_name)}</h1>
  <p class="meta">{formatted_time} &bull; Total time: {report.total_time_ms:.0f} ms</p>
</div>

<div class="status-banner {status_class}">{status_label}</div>

<div class="summary">
  <div class="card"><div class="value">{report.total_endpoints}</div>
    <div class="label">Total</div></div>
  <div class="card"><div class="value" style="color:var(--green)">{report.passed}</div>
    <div class="label">Passed</div></div>
  <div class="card"><div class="value" style="color:var(--red)">{report.failed}</div>
    <div class="label">Failed</div></div>
  <div class="card"><div class="value" style="color:var(--yellow)">{report.errors}</div>
    <div class="label">Errors</div></div>
  <div class="card"><div class="value" style="color:var(--gray)">{report.skipped}</div>
    <div class="label">Skipped</div></div>
  <div class="card"><div class="value">{report.success_rate:.1f}%</div>
    <div class="label">Success Rate</div></div>
</div>

<table>
<thead>
  <tr><th>#</th><th>Endpoint</th><th>Method</th><th>Status</th>
    <th>HTTP Code</th><th>Response Time</th><th>Details</th></tr>
</thead>
<tbody>
{result_rows}
</tbody>
</table>

{detail_sections}

</body>
</html>"""

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _status_badge(status: TestStatus) -> str:
        """Return an HTML badge span for the given test status."""
        css = {
            TestStatus.PASSED: "pass",
            TestStatus.FAILED: "fail",
            TestStatus.ERROR: "error",
            TestStatus.SKIPPED: "skipped",
        }
        cls = css.get(status, "skipped")
        return f'<span class="badge {cls}">{status.value}</span>'

    def _render_result_row(self, result: TestResult, idx: int) -> str:
        """Render a single <tr> for the results table."""
        badge = self._status_badge(result.status)
        has_details = bool(result.validation_errors or result.error_message)
        detail_link = (
            f'<a class="toggle" href="#detail-{idx}">view</a>'
            if has_details
            else "&mdash;"
        )
        return (
            f"<tr>"
            f"<td>{idx + 1}</td>"
            f"<td>{escape(result.endpoint.name)}</td>"
            f"<td><code>{result.endpoint.method.value}</code></td>"
            f"<td>{badge}</td>"
            f"<td>{result.status_code}</td>"
            f"<td>{result.response_time_ms:.0f} ms</td>"
            f"<td>{detail_link}</td>"
            f"</tr>"
        )

    @staticmethod
    def _render_detail_section(result: TestResult, idx: int) -> str:
        """Render an expandable <details> block for failures/errors."""
        items: list[str] = []

        if result.error_message:
            items.append(
                f'<div class="error-item">'
                f'<span class="field">Error:</span> {escape(result.error_message)}'
                f"</div>"
            )

        for ve in result.validation_errors:
            items.append(
                f'<div class="error-item">'
                f'<span class="field">{escape(ve.field)}</span> '
                f"[{ve.severity.value}]: {escape(ve.message)}<br>"
                f"Expected: <code>{escape(str(ve.expected))}</code> &bull; "
                f"Actual: <code>{escape(str(ve.actual))}</code>"
                f"</div>"
            )

        errors_html = "\n".join(items)
        return (
            f'<details class="details" id="detail-{idx}">'
            f"<summary>{escape(result.endpoint.name)} &mdash; "
            f"{result.status.value}</summary>"
            f'<div class="errors">{errors_html}</div>'
            f"</details>"
        )

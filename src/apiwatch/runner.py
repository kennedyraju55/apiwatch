"""Test runner engine for apiwatch — orchestrates contract testing."""

import asyncio
import time
from pathlib import Path
from typing import Optional, Callable

from .models import (
    ContractConfig,
    ContractEndpoint,
    TestResult,
    TestStatus,
    ScanReport,
    ValidationError,
)
from .contract import ContractParser, ContractParseError
from .client import AsyncHttpClient, HttpClientError
from .validators import CompositeValidator


class RunnerError(Exception):
    """Raised when the test runner encounters a fatal error."""


class TestRunner:
    """Orchestrates API contract testing.

    Loads contract files, executes HTTP requests against each endpoint,
    validates responses, and collects results into a ScanReport.
    """

    def __init__(
        self,
        on_result: Optional[Callable[[TestResult], None]] = None,
        on_progress: Optional[Callable[[int, int], None]] = None,
        parallel: bool = True,
        max_concurrency: int = 10,
        tags_filter: Optional[list[str]] = None,
    ):
        self.on_result = on_result
        self.on_progress = on_progress
        self.parallel = parallel
        self.max_concurrency = max_concurrency
        self.tags_filter = tags_filter
        self.validator = CompositeValidator()
        self.parser = ContractParser()

    async def run_contract_file(self, filepath: str | Path) -> ScanReport:
        """Load a contract file from disk and run all its endpoints.

        Raises:
            RunnerError: If the contract file cannot be parsed.
        """
        try:
            config = self.parser.parse_file(filepath)
        except ContractParseError as e:
            raise RunnerError(f"Failed to parse contract: {e}") from e
        return await self.run_contract(config)

    async def run_contract(self, config: ContractConfig) -> ScanReport:
        """Run all endpoints in a contract config and return a report."""
        endpoints = self._filter_endpoints(config.endpoints)

        report = ScanReport(
            contract_name=config.name,
            total_endpoints=len(endpoints),
        )

        start_time = time.perf_counter()

        async with AsyncHttpClient(auth_config=config.auth) as client:
            if self.parallel and len(endpoints) > 1:
                results = await self._run_parallel(client, endpoints)
            else:
                results = await self._run_sequential(client, endpoints)

        report.total_time_ms = (time.perf_counter() - start_time) * 1000

        for result in results:
            report.results.append(result)
            if result.status == TestStatus.PASSED:
                report.passed += 1
            elif result.status == TestStatus.FAILED:
                report.failed += 1
            elif result.status == TestStatus.ERROR:
                report.errors += 1
            elif result.status == TestStatus.SKIPPED:
                report.skipped += 1

        return report

    def _filter_endpoints(
        self, endpoints: list[ContractEndpoint]
    ) -> list[ContractEndpoint]:
        """Filter endpoints by enabled status and tags."""
        filtered = [ep for ep in endpoints if ep.enabled]
        if self.tags_filter:
            filtered = [
                ep
                for ep in filtered
                if any(tag in ep.tags for tag in self.tags_filter)
            ]
        return filtered

    async def _run_parallel(
        self,
        client: AsyncHttpClient,
        endpoints: list[ContractEndpoint],
    ) -> list[TestResult]:
        """Run endpoints in parallel with concurrency limit."""
        semaphore = asyncio.Semaphore(self.max_concurrency)
        completed = 0
        total = len(endpoints)

        async def run_with_semaphore(ep: ContractEndpoint) -> TestResult:
            nonlocal completed
            async with semaphore:
                result = await self._test_endpoint(client, ep)
                completed += 1
                if self.on_progress:
                    self.on_progress(completed, total)
                if self.on_result:
                    self.on_result(result)
                return result

        tasks = [run_with_semaphore(ep) for ep in endpoints]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return list(results)

    async def _run_sequential(
        self,
        client: AsyncHttpClient,
        endpoints: list[ContractEndpoint],
    ) -> list[TestResult]:
        """Run endpoints one at a time in order."""
        results: list[TestResult] = []
        for i, ep in enumerate(endpoints):
            result = await self._test_endpoint(client, ep)
            results.append(result)
            if self.on_progress:
                self.on_progress(i + 1, len(endpoints))
            if self.on_result:
                self.on_result(result)
        return results

    async def _test_endpoint(
        self,
        client: AsyncHttpClient,
        endpoint: ContractEndpoint,
    ) -> TestResult:
        """Test a single endpoint against its contract expectations."""
        try:
            response = await client.execute(endpoint)

            validation_errors = self.validator.validate(
                expected=endpoint.expected,
                status_code=response.status_code,
                headers=response.headers,
                body=response.body,
                json_body=response.json_body,
                response_time_ms=response.response_time_ms,
            )

            status = (
                TestStatus.PASSED if not validation_errors else TestStatus.FAILED
            )

            return TestResult(
                endpoint=endpoint,
                status=status,
                response_time_ms=response.response_time_ms,
                status_code=response.status_code,
                response_body=response.json_body or response.body,
                response_headers=response.headers,
                validation_errors=validation_errors,
            )

        except HttpClientError as e:
            return TestResult(
                endpoint=endpoint,
                status=TestStatus.ERROR,
                error_message=str(e),
            )
        except Exception as e:
            return TestResult(
                endpoint=endpoint,
                status=TestStatus.ERROR,
                error_message=f"Unexpected error: {type(e).__name__}: {e}",
            )


def run_contract_sync(filepath: str | Path, **kwargs) -> ScanReport:
    """Synchronous wrapper for running a contract file.

    Convenience function that creates a TestRunner and executes the
    contract file using asyncio.run(). Accepts the same keyword
    arguments as TestRunner.__init__.
    """
    runner = TestRunner(**kwargs)
    return asyncio.run(runner.run_contract_file(filepath))

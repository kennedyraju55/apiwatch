"""Async HTTP client for apiwatch with retry and timeout support."""

import asyncio
import json
import time
from typing import Any, Optional

import aiohttp

from .auth import AuthHandler
from .models import AuthConfig, ContractEndpoint, HttpMethod


class HttpClientError(Exception):
    """Raised when an HTTP request fails after all retries."""
    pass


class HttpResponse:
    """Represents an HTTP response with timing metadata.

    Attributes:
        status_code: HTTP status code.
        headers: Response headers as a plain dict.
        body: Raw response body text.
        response_time_ms: Round-trip time in milliseconds.
        json_body: Parsed JSON body, or ``None`` if parsing failed.
    """

    def __init__(
        self,
        status_code: int,
        headers: dict[str, str],
        body: str,
        response_time_ms: float,
        json_body: Any = None,
    ) -> None:
        self.status_code = status_code
        self.headers = headers
        self.body = body
        self.response_time_ms = response_time_ms
        self.json_body = json_body

    def __repr__(self) -> str:
        return (
            f"HttpResponse(status={self.status_code}, "
            f"time={self.response_time_ms}ms, "
            f"body_len={len(self.body)})"
        )


class AsyncHttpClient:
    """Async HTTP client with retry, timeout, and auth support.

    Use as an async context manager::

        async with AsyncHttpClient(auth_config) as client:
            response = await client.execute(endpoint)
    """

    def __init__(self, auth_config: Optional[AuthConfig] = None) -> None:
        self.auth_handler = AuthHandler(auth_config) if auth_config else None
        self._session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self) -> "AsyncHttpClient":
        self._session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args: Any) -> None:
        if self._session:
            await self._session.close()
            self._session = None

    async def execute(self, endpoint: ContractEndpoint) -> HttpResponse:
        """Execute an HTTP request for *endpoint* with retry logic.

        Retries use exponential back-off (0.5 s × 2^attempt, capped at
        10 s).  The total number of attempts is ``endpoint.retries + 1``.

        Args:
            endpoint: The contract endpoint definition to call.

        Returns:
            An :class:`HttpResponse` with status, headers, body, and
            timing information.

        Raises:
            HttpClientError: If the session is not initialised or if all
                retry attempts fail.
        """
        if not self._session:
            raise HttpClientError(
                "Client session not initialized. Use 'async with' context manager."
            )

        last_error: Optional[Exception] = None
        max_attempts = endpoint.retries + 1

        for attempt in range(max_attempts):
            try:
                return await self._do_request(endpoint)
            except Exception as exc:
                last_error = exc
                if attempt < max_attempts - 1:
                    wait_time = min(2 ** attempt * 0.5, 10.0)
                    await asyncio.sleep(wait_time)

        raise HttpClientError(
            f"Request failed after {max_attempts} attempt(s): {last_error}"
        )

    async def _do_request(self, endpoint: ContractEndpoint) -> HttpResponse:
        """Perform a single HTTP request."""
        assert self._session is not None

        headers = dict(endpoint.headers)
        query_params = dict(endpoint.query_params)

        # Merge authentication headers / query params
        if self.auth_handler:
            headers.update(self.auth_handler.get_headers())
            query_params.update(self.auth_handler.get_query_params())

        kwargs: dict[str, Any] = {
            "headers": headers,
            "params": query_params if query_params else None,
            "timeout": aiohttp.ClientTimeout(total=endpoint.timeout_seconds),
            "ssl": False,  # permissive for dev/test; production should verify
        }

        # Attach body for methods that support it
        if endpoint.body is not None and endpoint.method in (
            HttpMethod.POST,
            HttpMethod.PUT,
            HttpMethod.PATCH,
        ):
            if isinstance(endpoint.body, (dict, list)):
                kwargs["json"] = endpoint.body
                if "Content-Type" not in headers:
                    headers["Content-Type"] = "application/json"
            else:
                kwargs["data"] = str(endpoint.body)

        method_str = endpoint.method.value.lower()
        start_time = time.perf_counter()

        async with getattr(self._session, method_str)(
            endpoint.url, **kwargs
        ) as response:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            body = await response.text()
            response_headers = {k: v for k, v in response.headers.items()}

            # Attempt JSON parse
            json_body = None
            try:
                json_body = json.loads(body)
            except (json.JSONDecodeError, ValueError):
                pass

            return HttpResponse(
                status_code=response.status,
                headers=response_headers,
                body=body,
                response_time_ms=round(elapsed_ms, 2),
                json_body=json_body,
            )

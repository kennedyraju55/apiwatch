"""Core data models for apiwatch."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
import time


class Severity(Enum):
    """Severity levels for validation errors."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class HttpMethod(Enum):
    """Supported HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class AuthType(Enum):
    """Supported authentication types."""
    NONE = "none"
    BEARER = "bearer"
    API_KEY = "api_key"
    BASIC = "basic"
    CUSTOM_HEADER = "custom_header"


class TestStatus(Enum):
    """Possible outcomes for a contract test."""
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    SKIPPED = "skipped"


@dataclass
class AuthConfig:
    """Authentication configuration for API requests."""
    auth_type: AuthType = AuthType.NONE
    token: str = ""
    username: str = ""
    password: str = ""
    header_name: str = ""
    header_value: str = ""
    api_key_name: str = "X-API-Key"
    api_key_value: str = ""
    api_key_in: str = "header"  # "header" or "query"


@dataclass
class ExpectedResponse:
    """Defines the expected response for a contract endpoint."""
    status_code: int = 200
    max_response_time_ms: float = 5000.0
    content_type: Optional[str] = None
    json_schema: Optional[dict] = None
    headers: dict = field(default_factory=dict)
    body_contains: Optional[list[str]] = None
    body_not_contains: Optional[list[str]] = None


@dataclass
class ContractEndpoint:
    """A single API endpoint definition within a contract."""
    name: str
    url: str
    method: HttpMethod = HttpMethod.GET
    headers: dict = field(default_factory=dict)
    query_params: dict = field(default_factory=dict)
    body: Optional[Any] = None
    expected: ExpectedResponse = field(default_factory=ExpectedResponse)
    tags: list[str] = field(default_factory=list)
    description: str = ""
    enabled: bool = True
    retries: int = 0
    timeout_seconds: float = 30.0


@dataclass
class ContractConfig:
    """Top-level contract configuration parsed from a YAML file."""
    name: str = "API Contract"
    base_url: str = ""
    version: str = "1.0"
    description: str = ""
    auth: AuthConfig = field(default_factory=AuthConfig)
    default_timeout_seconds: float = 30.0
    default_retries: int = 0
    endpoints: list[ContractEndpoint] = field(default_factory=list)
    variables: dict = field(default_factory=dict)


@dataclass
class ValidationError:
    """Describes a single validation failure for a response field."""
    field: str
    expected: Any
    actual: Any
    message: str
    severity: Severity = Severity.HIGH


@dataclass
class TestResult:
    """The outcome of testing a single contract endpoint."""
    endpoint: ContractEndpoint
    status: TestStatus
    response_time_ms: float = 0.0
    status_code: int = 0
    response_body: Any = None
    response_headers: dict = field(default_factory=dict)
    validation_errors: list[ValidationError] = field(default_factory=list)
    error_message: str = ""
    timestamp: float = field(default_factory=time.time)
    retries_used: int = 0

    @property
    def passed(self) -> bool:
        """Return True if the test passed."""
        return self.status == TestStatus.PASSED


@dataclass
class ScanReport:
    """Aggregated report for all endpoints in a contract scan."""
    contract_name: str
    total_endpoints: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    total_time_ms: float = 0.0
    results: list[TestResult] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    @property
    def success_rate(self) -> float:
        """Return the percentage of endpoints that passed."""
        if self.total_endpoints == 0:
            return 0.0
        return (self.passed / self.total_endpoints) * 100

    @property
    def all_passed(self) -> bool:
        """Return True if no endpoints failed or errored."""
        return self.failed == 0 and self.errors == 0

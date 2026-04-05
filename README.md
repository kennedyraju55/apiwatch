<p align="center">
  <h1 align="center">🔍 apiwatch</h1>
  <p align="center">
    <strong>API Contract Testing & Health Monitor CLI</strong>
  </p>
  <p align="center">
    Continuously validate your APIs against YAML contracts.<br/>
    Detect breaking changes, performance degradation, and contract violations — before your users do.
  </p>
  <p align="center">
    <a href="#installation">Installation</a> •
    <a href="#quick-start">Quick Start</a> •
    <a href="#features">Features</a> •
    <a href="#contract-format">Contract Format</a> •
    <a href="#cicd-integration">CI/CD</a> •
    <a href="#reports">Reports</a>
  </p>
</p>

---

## The Problem

In 2026, AI generates 70-80% of routine code — including API endpoints. But APIs break silently:

- **Contract drift**: Response schemas change without notice
- **Performance degradation**: Response times creep up until SLAs are missed  
- **Silent failures**: Status codes change, headers disappear, fields go missing
- **Documentation rot**: API docs don't match actual behavior

Existing tools (Postman, Swagger) are heavy, manual, and GUI-dependent. There's no lightweight, CI-native CLI tool for continuous API contract testing.

## The Solution

**apiwatch** is a production-grade Python CLI that tests your live API endpoints against YAML contract definitions. Define what your API *should* do, and apiwatch continuously verifies it *actually does*.

```
$ apiwatch scan contract.yml

╭──────────────────────────────────────────────────────╮
│ 🔍 apiwatch v1.0.0 — API Contract Testing & Health  │
╰──────────────────────────────────────────────────────╯
📄 Loading contract: contract.yml

              Test Results
┏━━━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┓
┃ Endpoint        ┃ Method ┃ Status   ┃ Time     ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━┩
│ Health Check    │  GET   │ ✅ PASSED │    45ms  │
│ Get Users       │  GET   │ ✅ PASSED │   120ms  │
│ Create User     │  POST  │ ❌ FAILED │   350ms  │
│ Rate Limit      │  GET   │ ✅ PASSED │    80ms  │
└─────────────────┴────────┴──────────┴──────────┘

❌ Create User — POST /v1/users
   [critical] Expected status 201, got 500
      Expected: 201
      Actual:   500

╭─────────── Summary ───────────╮
│ Total: 4 │ ✅ 3 │ ❌ 1 │ 75% │
╰───────────────────────────────╯
```

## Installation

```bash
pip install -e .

# Or with dev dependencies for testing:
pip install -e ".[dev]"
```

### Requirements

- Python 3.10+
- No external services or API keys needed

## Quick Start

### 1. Generate a sample contract

```bash
apiwatch init my-api.yml
```

### 2. Edit the contract with your API endpoints

```yaml
name: "My API"
base_url: "https://api.myservice.com"

endpoints:
  - name: "Health Check"
    path: "/health"
    method: GET
    expected:
      status_code: 200
      max_response_time_ms: 1000
```

### 3. Run the tests

```bash
apiwatch scan my-api.yml
```

### 4. Validate contract syntax (without hitting APIs)

```bash
apiwatch validate my-api.yml
```

## Features

| Feature | Description |
|---------|-------------|
| 📋 **YAML Contracts** | Define API expectations in simple, readable YAML |
| ✅ **Status Code Validation** | Verify exact HTTP status codes |
| 📐 **JSON Schema Validation** | Validate response bodies against JSON Schema |
| ⏱️ **Response Time SLAs** | Fail tests when endpoints exceed time thresholds |
| 🔒 **Auth Support** | Bearer, Basic, API Key, Custom Header authentication |
| 📊 **Multiple Reports** | Terminal (Rich), JSON, HTML, JUnit XML output |
| 🏷️ **Tag Filtering** | Run subsets of tests by tag (e.g., `--tags smoke`) |
| ⚡ **Parallel Execution** | Test endpoints concurrently with configurable limits |
| 🔄 **Retry Logic** | Automatic retries with exponential backoff |
| 🔗 **Variable Substitution** | Use `${var}` and `$ENV{VAR}` in contracts |
| 🚀 **CI/CD Ready** | GitHub Actions workflow, JUnit reports, exit codes |
| 📦 **Zero Config** | Works out of the box — just point at a YAML file |

## Contract Format

### Full Example

```yaml
name: "Production API Contract"
version: "1.0"
description: "Contract tests for production API"
base_url: "https://api.example.com"

# Variable substitution
variables:
  api_version: "v2"
  app_id: "myapp"

# Authentication
auth:
  type: bearer             # none | bearer | basic | api_key | custom_header
  token: $ENV{API_TOKEN}   # Read from environment variable

# Defaults
default_timeout: 30
default_retries: 1

endpoints:
  - name: "Health Check"
    path: "/health"
    method: GET
    tags: [smoke, health]
    description: "Verify the API is alive"
    expected:
      status_code: 200
      max_response_time_ms: 500
      body_contains: ["ok", "healthy"]

  - name: "List Users"
    path: "/${api_version}/users"
    method: GET
    query_params:
      page: "1"
      limit: "10"
    tags: [users, read]
    expected:
      status_code: 200
      content_type: "application/json"
      max_response_time_ms: 2000
      headers:
        X-RateLimit-Limit: "*"   # Wildcard: just check header exists
      json_schema:
        type: object
        required: ["data", "total"]
        properties:
          data:
            type: array
            items:
              type: object
              required: ["id", "name", "email"]
          total:
            type: integer

  - name: "Create User"
    path: "/${api_version}/users"
    method: POST
    headers:
      Content-Type: "application/json"
      X-Request-ID: "test-123"
    body:
      name: "Test User"
      email: "test@example.com"
    tags: [users, write]
    retries: 2
    timeout: 15
    expected:
      status_code: 201
      content_type: "application/json"
      max_response_time_ms: 5000
      body_not_contains: ["error", "failed"]

  - name: "Disabled Test"
    path: "/skip-me"
    method: GET
    enabled: false    # Skip this endpoint
```

### Authentication Types

```yaml
# Bearer Token
auth:
  type: bearer
  token: "your-jwt-token"
  # Or from environment: token: $ENV{API_TOKEN}

# Basic Auth
auth:
  type: basic
  username: "admin"
  password: $ENV{API_PASSWORD}

# API Key (in header)
auth:
  type: api_key
  api_key_name: "X-API-Key"
  api_key_value: $ENV{API_KEY}
  api_key_in: "header"       # or "query"

# Custom Header
auth:
  type: custom_header
  header_name: "X-Custom-Auth"
  header_value: "custom-token-value"
```

### Validation Options

| Field | Description | Severity |
|-------|-------------|----------|
| `status_code` | Expected HTTP status code | 🔴 CRITICAL |
| `json_schema` | JSON Schema for response body | 🔴 CRITICAL |
| `max_response_time_ms` | Maximum response time in ms | 🟠 HIGH |
| `content_type` | Expected Content-Type header | 🟠 HIGH |
| `body_contains` | Strings that must be in response | 🟠 HIGH |
| `body_not_contains` | Strings that must NOT be in response | 🟠 HIGH |
| `headers` | Expected response headers (use `"*"` for existence check) | 🟡 MEDIUM |

## CLI Commands

### `apiwatch scan`

Run contract tests against live endpoints.

```bash
# Basic scan
apiwatch scan contract.yml

# JSON output to file
apiwatch scan contract.yml -f json -o results.json

# HTML report
apiwatch scan contract.yml -f html -o report.html

# JUnit XML for CI/CD
apiwatch scan contract.yml -f junit -o results.xml

# Filter by tags
apiwatch scan contract.yml -t smoke -t health

# Sequential execution
apiwatch scan contract.yml --sequential

# Limit concurrency
apiwatch scan contract.yml -c 5

# Quiet mode (just pass/fail)
apiwatch scan contract.yml -q
```

### `apiwatch validate`

Check contract YAML syntax without making HTTP requests.

```bash
apiwatch validate contract.yml
```

### `apiwatch init`

Generate a sample contract file to get started.

```bash
apiwatch init my-api.yml
```

## Reports

### Terminal (Default)
Rich-formatted tables with color-coded pass/fail status, response times, and detailed failure information.

### JSON (`-f json`)
Machine-readable JSON with full results, validation errors, and summary statistics. Perfect for custom integrations.

### HTML (`-f html`)
Self-contained HTML report with embedded CSS styling. No external dependencies. Great for sharing with stakeholders.

### JUnit XML (`-f junit`)
Standard JUnit XML format compatible with:
- GitHub Actions test reporting
- Jenkins test results
- Azure DevOps test publishing
- Any CI/CD system that supports JUnit

## CI/CD Integration

### GitHub Actions

```yaml
name: API Contract Tests
on:
  schedule:
    - cron: '0 */6 * * *'  # Every 6 hours
  pull_request:

jobs:
  api-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -e .
      - run: apiwatch scan contract.yml -f junit -o results.xml
        env:
          API_TOKEN: ${{ secrets.API_TOKEN }}
```

### Exit Codes

| Code | Meaning |
|------|---------|
| `0` | All tests passed |
| `1` | One or more tests failed |
| `2` | Fatal error (bad contract, parse error, etc.) |

## Architecture

```
apiwatch/
├── src/apiwatch/
│   ├── models.py        # Data models (dataclasses + enums)
│   ├── contract.py      # YAML contract parser with variable resolution
│   ├── auth.py          # Authentication handlers (5 auth types)
│   ├── client.py        # Async HTTP client (aiohttp + retry)
│   ├── validators.py    # Response validators (6 validators + composite)
│   ├── runner.py        # Test execution engine (parallel + sequential)
│   ├── cli.py           # Click CLI with Rich output
│   └── reporters/
│       ├── json_reporter.py   # JSON report generator
│       ├── html_reporter.py   # Self-contained HTML reports
│       └── junit_reporter.py  # JUnit XML for CI/CD
├── tests/               # 90 tests, <1s execution
├── examples/            # Ready-to-use contract examples
└── .github/workflows/   # CI pipeline
```

## Development

```bash
# Clone and install
git clone https://github.com/kennedyraju55/apiwatch.git
cd apiwatch
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=apiwatch --cov-report=term-missing

# Try against a real API
apiwatch scan examples/github_api.yml
apiwatch scan examples/rest_api.yml
```

## Tech Stack

- **Python 3.10+** — Modern Python with type hints
- **Click** — CLI framework
- **Rich** — Beautiful terminal output
- **aiohttp** — Async HTTP client
- **jsonschema** — JSON Schema validation
- **PyYAML** — Contract file parsing
- **pytest** — Testing framework (90 tests, <1s)

## Why apiwatch?

| Feature | apiwatch | Postman | curl scripts | Dredd |
|---------|----------|---------|--------------|-------|
| YAML contracts | ✅ | ❌ JSON | ❌ | ✅ |
| CLI-native | ✅ | ❌ GUI | ✅ | ✅ |
| Parallel testing | ✅ | ❌ | ❌ | ❌ |
| JSON Schema validation | ✅ | ✅ | ❌ | ✅ |
| Response time SLAs | ✅ | ✅ | ❌ | ❌ |
| Multiple auth types | ✅ | ✅ | Manual | ❌ |
| CI/CD reports (JUnit) | ✅ | Export | ❌ | ✅ |
| Zero dependencies* | ✅ | Heavy | ✅ | Heavy |
| Self-contained HTML | ✅ | ❌ | ❌ | ❌ |
| Variable substitution | ✅ | ✅ | ❌ | ❌ |

*\* No external services or accounts needed*

## License

MIT License — see [LICENSE](LICENSE) for details.

## Author

**Nrk Raju Guthikonda** — Senior Software Engineer at Microsoft  
Copilot Search Infrastructure (Semantic Indexing, RAG)

- GitHub: [@kennedyraju55](https://github.com/kennedyraju55)
- LinkedIn: [Nrk Raju Guthikonda](https://www.linkedin.com/in/nrk-raju-guthikonda-504066a8/)

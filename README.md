# 🔍 apiwatch

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Click](https://img.shields.io/badge/Click-CLI-000000?style=for-the-badge&logo=python&logoColor=white)](https://click.palletsprojects.com)
[![Rich](https://img.shields.io/badge/Rich-Terminal-FF4B4B?style=for-the-badge&logo=python&logoColor=white)](https://rich.readthedocs.io)
[![async/await](https://img.shields.io/badge/async-aiohttp-009688?style=for-the-badge&logo=python&logoColor=white)](https://docs.aiohttp.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**API Contract Testing & Health Monitor CLI**

[Features](#-features) • [Quick Start](#-quick-start) • [Architecture](#-architecture) • [Tech Stack](#-tech-stack) • [CI/CD](#cicd-integration)

</div>

---

## 🎯 One-Liner

Production-grade Python CLI that continuously validates your live APIs against YAML contract definitions. Detect breaking changes, performance degradation, and contract violations before your users do.

---

## 🏗️ Architecture

```
┌────────────────────────────────┐
│   Click CLI Interface          │
│   - scan, validate, init cmds  │
│   - Rich formatted output      │
└────────────────┬───────────────┘
                 │
┌────────────────▼───────────────┐
│   Contract Parser              │
│   - YAML contract loading      │
│   - Variable substitution      │
│   - Schema validation          │
└────────────────┬───────────────┘
                 │
┌────────────────▼───────────────┐
│   Async Test Runner            │
│   - Parallel execution         │
│   - Retry logic                │
│   - Timeout handling           │
└────────────────┬───────────────┘
                 │
┌────────────────▼───────────────┐
│   Multi-Format Reporters       │
│   - Terminal (Rich)            │
│   - JSON, HTML, JUnit XML      │
│   - CI/CD integration          │
└────────────────────────────────┘
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📋 **YAML Contracts** | Define API expectations in readable YAML |
| ✅ **Status Code Validation** | Verify exact HTTP status codes |
| 📐 **JSON Schema Validation** | Validate response bodies against JSON Schema |
| ⏱️ **Response Time SLAs** | Fail tests when endpoints exceed thresholds |
| 🔒 **Auth Support** | Bearer, Basic, API Key, Custom Header authentication |
| 📊 **Multiple Reports** | Terminal (Rich), JSON, HTML, JUnit XML output |
| 🏷️ **Tag Filtering** | Run subsets of tests by tag (e.g., `--tags smoke`) |
| ⚡ **Parallel Execution** | Test endpoints concurrently with configurable limits |
| 🔄 **Retry Logic** | Automatic retries with exponential backoff |
| 🔗 **Variable Substitution** | Use `${var}` and `$ENV{VAR}` in contracts |
| 🚀 **CI/CD Ready** | GitHub Actions, JUnit reports, proper exit codes |
| 📦 **Zero Config** | Works out of the box — just point at a YAML file |

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- No external services or API keys needed

### Installation

```bash
# Clone the repository
git clone https://github.com/kennedyraju55/apiwatch.git
cd apiwatch

# Install (development mode)
pip install -e .

# Or with dev dependencies
pip install -e ".[dev]"
```

### First Run

```bash
# Initialize a sample contract
apiwatch init my-api.yml

# Edit my-api.yml with your API endpoints
# Then run tests
apiwatch scan my-api.yml

# Validate syntax without hitting APIs
apiwatch validate my-api.yml
```

---

## 📚 CLI Reference

### Commands

```bash
# Run contract tests
apiwatch scan contract.yml

# JSON output
apiwatch scan contract.yml -f json -o results.json

# HTML report
apiwatch scan contract.yml -f html -o report.html

# JUnit XML for CI/CD
apiwatch scan contract.yml -f junit -o results.xml

# Filter by tags
apiwatch scan contract.yml -t smoke -t health

# Limit concurrency
apiwatch scan contract.yml -c 5

# Validate contract syntax
apiwatch validate contract.yml

# Generate sample contract
apiwatch init my-api.yml
```

---

## 📝 Contract Format Example

```yaml
name: "Production API Contract"
version: "1.0"
base_url: "https://api.example.com"

# Variables and auth
variables:
  api_version: "v2"
auth:
  type: bearer
  token: $ENV{API_TOKEN}

endpoints:
  - name: "Health Check"
    path: "/health"
    method: GET
    tags: [smoke, health]
    expected:
      status_code: 200
      max_response_time_ms: 500

  - name: "List Users"
    path: "/${api_version}/users"
    method: GET
    expected:
      status_code: 200
      content_type: "application/json"
      json_schema:
        type: object
        required: ["data", "total"]
```

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.10+ |
| **CLI Framework** | Click |
| **Terminal UI** | Rich |
| **HTTP Client** | aiohttp (async) |
| **Schema Validation** | jsonschema |
| **Config Format** | PyYAML |
| **Testing** | pytest (90 tests, <1s) |
| **Reporting** | Custom JSON, HTML, JUnit XML generators |

---

## 📂 Project Structure

```
apiwatch/
├── src/apiwatch/
│   ├── models.py               # Data models & enums
│   ├── contract.py             # YAML parser
│   ├── auth.py                 # Auth handlers
│   ├── client.py               # Async HTTP client
│   ├── validators.py           # Response validators
│   ├── runner.py               # Test execution
│   ├── cli.py                  # Click CLI
│   └── reporters/              # Report generators
├── tests/                       # 90 tests
├── examples/                    # Sample contracts
└── pyproject.toml              # Project config
```

---

## 🔄 CI/CD Integration

### GitHub Actions Example

```yaml
name: API Contract Tests
on:
  schedule:
    - cron: '0 */6 * * *'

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

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=apiwatch --cov-report=term-missing

# Try against real APIs
apiwatch scan examples/github_api.yml
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👤 Author

**Nrk Raju Guthikonda**  
Senior Software Engineer @ Microsoft • Copilot Search Infrastructure

- 🔗 [GitHub](https://github.com/kennedyraju55)
- 💼 [LinkedIn](https://linkedin.com/in/nrk-raju-guthikonda-504066a8/)
- ✍️ [dev.to](https://dev.to/kennedyraju55)
- 📧 [Email](mailto:rajug058@gmail.com)

---

<div align="center">

**Contract-driven API testing for the modern era — lightweight, CI-native, extensible**

[⬆ Back to Top](#-apiwatch)

</div>

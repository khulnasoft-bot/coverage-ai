# CoverAgent Feature Flags

## Test Generation Scenarios

Test generation considers scenario classes that are relevant to the source code:

- Happy paths and representative inputs
- Boundary values, empty and single-item collections, and minimum/maximum values
- Invalid inputs, malformed data, missing values, and validation failures
- Exceptions, error returns, fallback behavior, and cleanup
- State transitions and repeated or order-dependent calls
- Mocked external dependencies and side effects
- Asynchronous behavior and timeouts
- Concurrency only when explicitly supported by the source code
- Parameterized or table-driven cases
- Local integration behavior

Generated tests are kept deterministic and self-contained. The agent uses the existing test framework, mocks clocks or external services when appropriate, avoids duplicate scenarios, and omits scenarios that cannot be tested safely from the available context.

## Features Overview

### 1. Diff-Based Coverage
Generates targeted tests for changes between branches, helping ensure new code is adequately tested without re-running all tests.

- **Options**:
  - `--diff-coverage`: Enables diff-based test generation.
  - `--branch=<branch_name>`: Specifies a branch for comparison (default: `main`).
- **Usage**:
  ```bash
  python src/coveragent/main.py --diff-coverage --branch=develop
  ```
  This example compares the current branch with `develop`, generating tests for new changes.

- **Note**: `--diff-coverage` cannot be used with `--use-report-coverage-feature-flag`.

### 2. Report-Based Coverage
Accepts tests if they increase coverage for any file in the report, regardless of the specific source file.

- **Option**:
  - `--use-report-coverage-feature-flag`: Activates this feature to accept any coverage increase as sufficient.
- **Usage**:
  ```bash
  python src/coveragent/main.py --use-report-coverage-feature-flag
  ```
  This example accepts tests that improve coverage anywhere in the report.

- **Note**: This flag is mutually exclusive with `--diff-coverage`.
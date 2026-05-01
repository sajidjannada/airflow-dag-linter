# airflow-dag-linter

Static analysis tool that catches common Apache Airflow DAG mistakes **before they hit production**. Runs in CI via GitHub Actions. Zero Airflow installation required.

---

## Why this exists

When reviewing Airflow DAGs in pull requests, the same 4 structural mistakes appeared repeatedly:

- `catchup` not set to `False` — triggers mass backfill from `start_date`, can queue hundreds of runs and crash the Airflow scheduler
- Missing `default_args` — no retries, no owner, no email on failure. Tasks die silently
- Duplicate `task_id` — Airflow silently drops the first task with no error or warning
- Hardcoded credentials — passwords in DAG files end up in Git history permanently, even after deletion

These are not logic errors. They are structural mistakes any static analyzer can catch. This tool catches them in CI before any DAG reaches a running Airflow instance.

---

## How it works

```
dag-lint my_dag.py
```

The tool reads the DAG file as **plain text** and parses it into an Abstract Syntax Tree (AST) using Python's built-in `ast` module. No code is executed. No Airflow is imported. The AST is then walked to detect the 4 check patterns. This means the tool works on any Python file regardless of what packages it imports.

---

## Install

```bash
git clone https://github.com/sajidjannada/airflow-dag-linter.git
cd airflow-dag-linter
pip install -e .
```

No other dependencies. Works on Python 3.8+.

---

## Usage

**Lint a single file:**
```bash
dag-lint examples/bad_dag.py
```

**Lint an entire DAGs folder:**
```bash
dag-lint dags/
```

**Strict mode (warnings also fail CI):**
```bash
dag-lint dags/ --strict
```

---

## Example output

Running against the included `bad_dag.py`:

```
dag-linter v1.0.0 - scanning: examples/bad_dag.py

============================================================
FILE: examples/bad_dag.py
============================================================
  ERROR [line 24]: Duplicate task_id 'load_data' - first defined at line 18
  ERROR [line 10]: DAG() called without 'default_args' - no retries or owner defined
  ERROR [line 7]: Possible hardcoded credential in variable 'db_password'
  WARN  [line 10]: DAG() does not set catchup - defaults to True, can trigger mass backfill

  RESULT: FAILED (3 error(s), 1 warning(s))

============================================================
SUMMARY: 1 file(s) scanned
  Passed : 0
  Failed : 1
  Errors : 3
  Warnings: 1
============================================================
```

Running against `good_dag.py`:
```
FILE: examples/good_dag.py
  PASS: No issues found
```

---

## The 4 checks

| Check | Severity | Why it matters |
|---|---|---|
| Duplicate `task_id` | ERROR | Airflow silently drops the first task — data loss with no warning |
| Missing `default_args` | ERROR | No retries, no owner, no alert on failure |
| `catchup` not `False` | WARN | Defaults to True — can trigger hundreds of backfill runs at once |
| Hardcoded credentials | ERROR | Passwords in Git history are permanent, even after deletion |

---

## Add to GitHub Actions CI

Create `.github/workflows/lint.yml` in your DAG repository:

```yaml
name: DAG Lint

on: [push, pull_request]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: "3.10"
      - run: pip install airflow-dag-linter
      - run: dag-lint dags/
```

Every pull request will now be blocked if any DAG has structural errors.

---

## Project structure

```
airflow-dag-linter/
  dag_linter/
    checks.py     # 4 check functions — each detects one pattern in the AST
    linter.py     # reads file, parses AST, runs all checks, returns results
    cli.py        # terminal interface, argument parsing, exit codes for CI
    __init__.py   # makes this a pip-installable package
  tests/
    test_checks.py  # 14 unit tests, one per check scenario
  examples/
    bad_dag.py    # DAG with all 4 mistakes — for demo and testing
    good_dag.py   # clean DAG that passes all checks
  setup.py        # packaging config, creates dag-lint terminal command
```

---

## Running tests

```bash
pip install pytest
pytest tests/ -v
```

---

## Built by

Sajid Jannada
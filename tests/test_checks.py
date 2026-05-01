import ast
import pytest

# We import ONLY our check functions — nothing else needed
# No Airflow, no DAG files, no pip installs beyond our own package
from dag_linter.checks import (
    check_duplicate_task_ids,
    check_missing_default_args,
    check_catchup_not_false,
    check_hardcoded_connections,
)


# ── HOW TESTING WORKS HERE ─────────────────────────────────────────────────
# Each test writes a tiny Python snippet as a string.
# We parse it with ast.parse() to get a tree.
# We pass that tree to the check function.
# We assert whether errors were found or not.
# This tests the check function in complete isolation — no files, no CLI.
# ───────────────────────────────────────────────────────────────────────────


def parse(code):
    """Helper: turn a code string into an AST tree."""
    return ast.parse(code)


# ── CHECK 1: DUPLICATE TASK IDS ────────────────────────────────────────────

def test_duplicate_task_id_detected():
    """Two tasks with the same task_id should produce one error."""
    code = """
PythonOperator(task_id="load_data")
PythonOperator(task_id="load_data")
"""
    errors = check_duplicate_task_ids(parse(code))
    assert len(errors) == 1
    assert "load_data" in errors[0]
    assert "Duplicate" in errors[0]


def test_unique_task_ids_pass():
    """Two tasks with different task_ids should produce no errors."""
    code = """
PythonOperator(task_id="extract")
PythonOperator(task_id="load")
"""
    errors = check_duplicate_task_ids(parse(code))
    assert len(errors) == 0


def test_three_tasks_two_duplicates():
    """If task_id appears 3 times, we should get 2 duplicate errors."""
    code = """
PythonOperator(task_id="step")
PythonOperator(task_id="step")
PythonOperator(task_id="step")
"""
    errors = check_duplicate_task_ids(parse(code))
    assert len(errors) == 2


# ── CHECK 2: MISSING DEFAULT ARGS ──────────────────────────────────────────

def test_dag_without_default_args_flagged():
    """A DAG() call missing default_args should be flagged."""
    code = """
dag = DAG("my_dag", schedule_interval="@daily")
"""
    errors = check_missing_default_args(parse(code))
    assert len(errors) == 1
    assert "default_args" in errors[0]


def test_dag_with_default_args_passes():
    """A DAG() call with default_args should not be flagged."""
    code = """
dag = DAG("my_dag", default_args={"owner": "sajid"}, schedule_interval="@daily")
"""
    errors = check_missing_default_args(parse(code))
    assert len(errors) == 0


# ── CHECK 3: CATCHUP NOT FALSE ─────────────────────────────────────────────

def test_dag_without_catchup_flagged():
    """A DAG() with no catchup argument should produce a warning."""
    code = """
dag = DAG("my_dag", start_date=datetime(2024, 1, 1))
"""
    warnings = check_catchup_not_false(parse(code))
    assert len(warnings) == 1
    assert "catchup" in warnings[0]


def test_dag_catchup_true_flagged():
    """A DAG() with catchup=True should produce a warning."""
    code = """
dag = DAG("my_dag", catchup=True)
"""
    warnings = check_catchup_not_false(parse(code))
    assert len(warnings) == 1


def test_dag_catchup_false_passes():
    """A DAG() with catchup=False should produce no warnings."""
    code = """
dag = DAG("my_dag", catchup=False)
"""
    warnings = check_catchup_not_false(parse(code))
    assert len(warnings) == 0


# ── CHECK 4: HARDCODED CREDENTIALS ─────────────────────────────────────────

def test_hardcoded_password_variable_flagged():
    """A variable named 'password' with a string value should be flagged."""
    code = """
db_password = "supersecret123"
"""
    errors = check_hardcoded_connections(parse(code))
    assert len(errors) == 1
    assert "db_password" in errors[0]


def test_hardcoded_api_key_flagged():
    """A variable named 'api_key' with a string value should be flagged."""
    code = """
api_key = "sk-abc123xyz"
"""
    errors = check_hardcoded_connections(parse(code))
    assert len(errors) == 1


def test_env_variable_reference_passes():
    """Reading from os.environ should NOT be flagged — that is the correct pattern."""
    code = """
import os
db_password = os.environ.get("DB_PASSWORD")
"""
    errors = check_hardcoded_connections(parse(code))
    assert len(errors) == 0


def test_hardcoded_password_in_function_call_flagged():
    """Passing password= directly in a function call should be flagged."""
    code = """
connect(host="localhost", password="hunter2")
"""
    errors = check_hardcoded_connections(parse(code))
    assert len(errors) == 1
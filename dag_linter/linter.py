import ast
from dag_linter.checks import (
    check_duplicate_task_ids,
    check_missing_default_args,
    check_catchup_not_false,
    check_hardcoded_connections,
)


def lint_file(filepath):
    """
    Entry point for linting a single DAG file.

    WHY a separate linter.py instead of putting this in checks.py?
    Single Responsibility Principle — checks.py only knows HOW to check.
    linter.py knows WHAT to check and how to report results.
    This is the design decision you can explain in any interview.
    """
    results = {
        "file": filepath,
        "errors": [],
        "warnings": [],
        "passed": False,
    }

    # Step 1: Read the file as raw text
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except FileNotFoundError:
        results["errors"].append(f"ERROR: File not found — {filepath}")
        return results
    except Exception as e:
        results["errors"].append(f"ERROR: Could not read file — {e}")
        return results

    # Step 2: Parse into AST — this is the key step
    # If the file has a syntax error, ast.parse() raises SyntaxError
    # We catch it and report it cleanly instead of crashing
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        results["errors"].append(
            f"ERROR [line {e.lineno}]: Syntax error in DAG file — {e.msg}"
        )
        return results

    # Step 3: Run all checks — collect everything, never stop early
    all_issues = []
    all_issues += check_duplicate_task_ids(tree)
    all_issues += check_missing_default_args(tree)
    all_issues += check_catchup_not_false(tree)
    all_issues += check_hardcoded_connections(tree)

    # Step 4: Split into errors vs warnings
    for issue in all_issues:
        if issue.startswith("ERROR"):
            results["errors"].append(issue)
        elif issue.startswith("WARN"):
            results["warnings"].append(issue)

    # Only PASS if zero errors (warnings are allowed)
    results["passed"] = len(results["errors"]) == 0

    return results


def lint_directory(dirpath):
    """
    Lint every .py file in a directory.
    Returns a list of result dicts, one per file.
    """
    import os
    all_results = []

    for root, _, files in os.walk(dirpath):
        for fname in files:
            if fname.endswith(".py"):
                full_path = os.path.join(root, fname)
                all_results.append(lint_file(full_path))

    return all_results
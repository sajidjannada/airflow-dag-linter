import sys
import argparse
from dag_linter.linter import lint_file, lint_directory
import os


def print_results(results):
    """Print results for one file in a clean, readable format."""
    print(f"\n{'=' * 60}")
    print(f"FILE: {results['file']}")
    print(f"{'=' * 60}")

    if not results["errors"] and not results["warnings"]:
        print("  PASS: No issues found")
        return

    for issue in results["errors"]:
        print(f"  {issue}")

    for issue in results["warnings"]:
        print(f"  {issue}")

    if results["passed"]:
        print(f"\n  RESULT: PASSED (with {len(results['warnings'])} warning(s))")
    else:
        print(f"\n  RESULT: FAILED ({len(results['errors'])} error(s), {len(results['warnings'])} warning(s))")


def main():
    parser = argparse.ArgumentParser(
        prog="dag-lint",
        description="Static analysis tool for Apache Airflow DAG files",
        epilog="Example: dag-lint my_dag.py   or   dag-lint dags/"
    )
    parser.add_argument(
        "target",
        help="Path to a DAG file (.py) or a directory of DAG files"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors (exit code 1 if any warnings found)"
    )

    args = parser.parse_args()
    target = args.target

    print(f"\ndag-linter v1.0.0 — scanning: {target}")

    # Determine if target is file or directory
    if os.path.isfile(target):
        all_results = [lint_file(target)]
    elif os.path.isdir(target):
        all_results = lint_directory(target)
        if not all_results:
            print("No Python files found in directory.")
            sys.exit(0)
    else:
        print(f"ERROR: '{target}' is not a valid file or directory")
        sys.exit(1)

    # Print results
    total_errors = 0
    total_warnings = 0
    total_files = len(all_results)
    passed_files = 0

    for result in all_results:
        print_results(result)
        total_errors += len(result["errors"])
        total_warnings += len(result["warnings"])
        if result["passed"]:
            passed_files += 1

    # Summary
    print(f"\n{'=' * 60}")
    print(f"SUMMARY: {total_files} file(s) scanned")
    print(f"  Passed : {passed_files}")
    print(f"  Failed : {total_files - passed_files}")
    print(f"  Errors : {total_errors}")
    print(f"  Warnings: {total_warnings}")
    print(f"{'=' * 60}\n")

    # Exit code — important for CI: exit 1 means GitHub Actions marks the step as failed
    if total_errors > 0:
        sys.exit(1)
    if args.strict and total_warnings > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
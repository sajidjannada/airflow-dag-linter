import ast


# ── WHAT IS AST? ──────────────────────────────────────────────────────────────
# ast.parse() reads a Python file as TEXT and converts it into a tree of nodes.
# No code is executed. No Airflow is imported. It is purely structural analysis.
# Think of it like reading an X-ray of the code without running the patient.
# ──────────────────────────────────────────────────────────────────────────────


def check_duplicate_task_ids(tree):
    """
    WHY: Airflow identifies tasks by task_id. If two tasks share the same id,
    Airflow silently drops the first one. No error. No warning. Data just vanishes.
    HOW: Walk the AST and collect every keyword argument named 'task_id'.
    If we see the same value twice, flag it.
    """
    errors = []
    seen_ids = {}

    for node in ast.walk(tree):
        # We are looking for function calls like PythonOperator(task_id="load")
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if keyword.arg == "task_id":
                    # The value must be a plain string (ast.Constant)
                    if isinstance(keyword.value, ast.Constant):
                        tid = keyword.value.value
                        if tid in seen_ids:
                            errors.append(
                                f"ERROR [line {keyword.value.lineno}]: "
                                f"Duplicate task_id '{tid}' — first defined at line {seen_ids[tid]}"
                            )
                        else:
                            seen_ids[tid] = keyword.value.lineno

    return errors


def check_missing_default_args(tree):
    """
    WHY: default_args sets retries, owner, email_on_failure for the whole DAG.
    Without it, a failing task silently dies — no retries, no alert, no owner.
    HOW: Look for a DAG() call. Check if it has a 'default_args' keyword.
    """
    errors = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            # Get the function name from the call
            func_name = ""
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                func_name = node.func.attr

            if func_name == "DAG":
                keyword_names = [kw.arg for kw in node.keywords]
                if "default_args" not in keyword_names:
                    errors.append(
                        f"ERROR [line {node.lineno}]: "
                        f"DAG() called without 'default_args' — no retries or owner defined"
                    )

    return errors


def check_catchup_not_false(tree):
    """
    WHY: catchup defaults to True in older Airflow versions. If start_date is
    6 months ago and catchup=True, Airflow will try to run 180 DAG runs at once.
    This has taken down production clusters. Always set catchup=False explicitly.
    HOW: Find DAG() call, check if catchup keyword exists and is False.
    """
    errors = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func_name = ""
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                func_name = node.func.attr

            if func_name == "DAG":
                catchup_kwarg = None
                for kw in node.keywords:
                    if kw.arg == "catchup":
                        catchup_kwarg = kw

                if catchup_kwarg is None:
                    errors.append(
                        f"WARN  [line {node.lineno}]: "
                        f"DAG() does not set catchup — defaults to True, can trigger mass backfill"
                    )
                elif isinstance(catchup_kwarg.value, ast.Constant):
                    if catchup_kwarg.value.value is not False:
                        errors.append(
                            f"WARN  [line {catchup_kwarg.value.lineno}]: "
                            f"catchup is not False — set catchup=False to prevent backfill storms"
                        )

    return errors


def check_hardcoded_connections(tree):
    """
    WHY: Developers sometimes hardcode passwords or connection strings directly
    in DAG files. These end up in Git history forever, even after deletion.
    HOW: Scan all string constants in the file for patterns that look like
    credentials — passwords, connection URIs, secret keys.
    """
    errors = []
    SUSPICIOUS_KEYWORDS = [
        "password", "passwd", "secret", "api_key", "token",
        "conn_str", "connection_string", "private_key"
    ]

    for node in ast.walk(tree):
        # Check string assignments: password = "abc123"
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    var_name = target.id.lower()
                    if any(kw in var_name for kw in SUSPICIOUS_KEYWORDS):
                        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                            errors.append(
                                f"ERROR [line {node.lineno}]: "
                                f"Possible hardcoded credential in variable '{target.id}'"
                            )

        # Check keyword arguments: password="abc123"
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg and any(s in kw.arg.lower() for s in SUSPICIOUS_KEYWORDS):
                    if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        if len(kw.value.value) > 3:  # ignore empty or placeholder strings
                            errors.append(
                                f"ERROR [line {kw.value.lineno}]: "
                                f"Possible hardcoded credential in argument '{kw.arg}'"
                            )

    return errors
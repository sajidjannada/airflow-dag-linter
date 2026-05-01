# This DAG contains intentional mistakes for demonstration purposes.
# Run: dag-lint examples/bad_dag.py to see all errors caught.

from datetime import datetime

# Mistake 1: hardcoded password sitting in the DAG file
db_password = "supersecret123"

# Mistake 2: no default_args, no catchup=False on the DAG
dag = DAG(
    "sales_pipeline",
    start_date=datetime(2023, 1, 1),
    schedule_interval="@daily",
)

# Mistake 3 & 4: two tasks with the same task_id
load_task = PythonOperator(
    task_id="load_data",
    python_callable=lambda: None,
    dag=dag,
)

duplicate_task = PythonOperator(
    task_id="load_data",   # DUPLICATE — Airflow silently drops the first one
    python_callable=lambda: None,
    dag=dag,
)
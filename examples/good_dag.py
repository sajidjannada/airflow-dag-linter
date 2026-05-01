# This DAG passes all dag-linter checks.
# Run: dag-lint examples/good_dag.py

from datetime import datetime, timedelta

# Credentials always come from environment variables or Airflow Connections
# Never hardcoded here

default_args = {
    "owner": "sajid",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": True,
    "email": ["sajid.jannada@gmail.com"],
}

dag = DAG(
    "sales_pipeline_v2",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule_interval="@daily",
    catchup=False,   # explicit — no backfill storms
)

load_task = PythonOperator(
    task_id="load_data",
    python_callable=lambda: None,
    dag=dag,
)

transform_task = PythonOperator(
    task_id="transform_data",   # different id — no duplicate
    python_callable=lambda: None,
    dag=dag,
)

load_task >> transform_task
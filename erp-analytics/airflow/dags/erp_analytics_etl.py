"""Two ETL DAGs:
  - erp_analytics_incremental_etl  (hourly)  — delta load via watermarks + upsert
  - erp_analytics_full_reload       (weekly)  — TRUNCATE + full re-insert
"""

import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

from common import (
    DEFAULT_ARGS,
    DEFAULT_START_DATE,
    DOMAIN_ORDER,
    check_erp_services_health,
    run_domain_etl,
    run_mart_build,
)


def _make_etl_dag(dag_id: str, schedule: str, incremental: bool) -> DAG:
    with DAG(
        dag_id=dag_id,
        default_args=DEFAULT_ARGS,
        schedule=schedule,
        start_date=DEFAULT_START_DATE,
        catchup=False,
        max_active_runs=1,
        tags=["erp", "analytics", "etl"],
    ) as dag:
        health_check = PythonOperator(
            task_id="health_check_erp_services",
            python_callable=check_erp_services_health,
            retries=3,
            retry_delay=datetime.timedelta(minutes=2),
        )

        domain_tasks = [
            PythonOperator(
                task_id=f"extract_{domain}",
                python_callable=run_domain_etl,
                op_kwargs={"domain": domain, "incremental": incremental},
            )
            for domain in DOMAIN_ORDER
        ]

        build_marts_task = PythonOperator(
            task_id="build_marts",
            python_callable=run_mart_build,
            op_kwargs={"incremental": incremental},
        )

        # Sequential chain — prevents multiple Spark JVMs from racing in Docker
        prev = health_check
        for task in domain_tasks:
            prev >> task
            prev = task
        prev >> build_marts_task
    return dag


# Hourly incremental (default)
erp_analytics_incremental_etl = _make_etl_dag(
    dag_id="erp_analytics_incremental_etl",
    schedule="@hourly",
    incremental=True,
)

# Weekly full reload (Sunday 02:00 UTC)
erp_analytics_full_reload = _make_etl_dag(
    dag_id="erp_analytics_full_reload",
    schedule="0 2 * * 0",
    incremental=False,
)

# Slim Apache Airflow + JRE + PySpark for ERP ETL DAGs.
# https://hub.docker.com/r/apache/airflow/tags (slim-* variants)
# https://airflow.apache.org/docs/docker-stack/build.html
ARG AIRFLOW_VERSION=2.10.4
ARG PYTHON_VERSION=3.12
FROM apache/airflow:slim-${AIRFLOW_VERSION}-python${PYTHON_VERSION}

ARG AIRFLOW_VERSION
ARG PYTHON_VERSION
ARG CONSTRAINT_URL=https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless curl \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s "$(dirname "$(dirname "$(readlink -f "$(which java)")")")" /usr/lib/jvm/java-default

ENV JAVA_HOME=/usr/lib/jvm/java-default

USER airflow
ENV PYTHONPATH=/opt/erp-analytics
ENV SPARK_PACKAGES=org.postgresql:postgresql:42.7.4

COPY --chown=airflow:root requirements-airflow-etl.txt /tmp/requirements-airflow-etl.txt
RUN pip install --no-cache-dir -r /tmp/requirements-airflow-etl.txt --constraint "${CONSTRAINT_URL}"

COPY --chown=airflow:root extractor_loader /opt/erp-analytics/extractor_loader
COPY --chown=airflow:root analytics_db /opt/erp-analytics/analytics_db

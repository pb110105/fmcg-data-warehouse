FROM apache/airflow:3.1.7-python3.12

# Tách thư viện ETL khỏi thư viện của Airflow.
COPY --chown=airflow:root requirements.txt /tmp/etl-requirements.txt

RUN python -m venv /opt/airflow/etl-venv \
    && /opt/airflow/etl-venv/bin/pip install --no-cache-dir \
       -r /tmp/etl-requirements.txt

ENV ETL_PYTHON=/opt/airflow/etl-venv/bin/python
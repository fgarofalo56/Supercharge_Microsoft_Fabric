# Local Fabric notebook harness image: Spark 3.5 + Delta 3.2 + Python 3.11
# (Fabric Runtime 1.3 equivalent). Tagged demo-deploy-local:<sha256(this file)[:12]>.
FROM python:3.11.11-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
    PYSPARK_PYTHON=python \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/repo

RUN pip install --no-cache-dir \
    pyspark==3.5.3 "delta-spark==3.2.1" \
    numpy==1.26.4 pandas==2.1.4 pyarrow==14.0.2 scipy==1.11.4 scikit-learn==1.4.2

# Bake the Delta jars into the image (default ivy cache under /root/.ivy2) so
# runs work offline after the first build.
RUN python -c "\
from pyspark.sql import SparkSession; \
from delta import configure_spark_with_delta_pip; \
b = SparkSession.builder.master('local[1]') \
    .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension') \
    .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'); \
s = configure_spark_with_delta_pip(b).getOrCreate(); \
s.range(1).write.format('delta').save('/tmp/warm'); s.stop()" \
    && rm -rf /tmp/warm

WORKDIR /repo
ENTRYPOINT ["python", "-m", "scripts.demo_deploy.local.runner"]

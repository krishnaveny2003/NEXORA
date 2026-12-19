import os

from pyspark.sql import SparkSession

from extractor_loader.config import get_settings


def get_spark(app_name: str = "erp-analytics-etl") -> SparkSession:
    settings = get_settings()
    builder = (
        SparkSession.builder.appName(app_name)
        .master(settings.spark_master)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.driver.extraJavaOptions", "-Duser.timezone=GMT")
        .config("spark.executor.extraJavaOptions", "-Duser.timezone=GMT")
    )
    if os.environ.get("SPARK_PACKAGES"):
        builder = builder.config("spark.jars.packages", os.environ["SPARK_PACKAGES"])
    else:
        builder = builder.config(
            "spark.jars.packages",
            "org.postgresql:postgresql:42.7.4",
        )
    return builder.getOrCreate()

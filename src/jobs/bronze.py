from pyspark.sql import SparkSession

from dvf import bronze
from dvf.taches import parametres, table, volume

a = parametres()
spark = SparkSession.builder.getOrCreate()
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {a.catalogue}.{a.schema}")
df = bronze.lire(spark, f"{volume(a)}/*/*.csv.gz")
df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table(a, "bronze_dvf"))

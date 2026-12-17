from pyspark.sql import SparkSession

from dvf import bronze
from dvf.taches import parametres, table, volume

a = parametres()
spark = SparkSession.builder.getOrCreate()
df = bronze.lire(spark, f"{volume(a)}/*/*.csv.gz")
df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table(a, "bronze_dvf"))

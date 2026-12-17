from pyspark.sql import SparkSession

from dvf import silver
from dvf.taches import parametres, table

a = parametres()
spark = SparkSession.builder.getOrCreate()
df = silver.construire(spark.table(table(a, "bronze_dvf")))
df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table(a, "argent_ventes"))

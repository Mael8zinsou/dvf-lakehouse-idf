"""Bronze : les fichiers DVF tels quels, typés, avec leur provenance."""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

_TEXTE = [
    "id_mutation", "date_mutation", "numero_disposition", "nature_mutation", "valeur_fonciere",
    "adresse_numero", "adresse_suffixe", "adresse_nom_voie", "adresse_code_voie", "code_postal",
    "code_commune", "nom_commune", "code_departement", "ancien_code_commune", "ancien_nom_commune",
    "id_parcelle", "ancien_id_parcelle", "numero_volume",
    "lot1_numero", "lot1_surface_carrez", "lot2_numero", "lot2_surface_carrez",
    "lot3_numero", "lot3_surface_carrez", "lot4_numero", "lot4_surface_carrez",
    "lot5_numero", "lot5_surface_carrez", "nombre_lots", "code_type_local", "type_local",
    "surface_reelle_bati", "nombre_pieces_principales", "code_nature_culture", "nature_culture",
    "code_nature_culture_speciale", "nature_culture_speciale", "surface_terrain",
    "longitude", "latitude",
]

# Tout est lu en texte : le typage se fait ensuite, sans perdre de ligne si un champ est sale.
SCHEMA_BRUT = StructType([StructField(c, StringType()) for c in _TEXTE])

_DOUBLES = [
    "valeur_fonciere", "surface_reelle_bati", "surface_terrain", "longitude", "latitude",
    "lot1_surface_carrez", "lot2_surface_carrez", "lot3_surface_carrez",
    "lot4_surface_carrez", "lot5_surface_carrez",
]
_ENTIERS = ["nombre_lots", "nombre_pieces_principales"]


def typer(brut: DataFrame) -> DataFrame:
    """Convertit les colonnes numériques et la date, et horodate l'ingestion."""
    df = brut
    for c in _DOUBLES:
        df = df.withColumn(c, F.col(c).cast(DoubleType()))
    for c in _ENTIERS:
        df = df.withColumn(c, F.col(c).cast(IntegerType()))
    return (
        df.withColumn("date_mutation", F.to_date("date_mutation"))
        .withColumn("_ingere_le", F.current_timestamp())
    )


def lire(spark: SparkSession, chemin: str) -> DataFrame:
    """Lit un ou plusieurs CSV DVF (gzip accepté)."""
    brut = spark.read.csv(chemin, header=True, schema=SCHEMA_BRUT)
    # _metadata.file_path : la provenance, compatible Unity Catalog (input_file_name ne l'est pas).
    return typer(brut.withColumn("_fichier", F.col("_metadata.file_path")))

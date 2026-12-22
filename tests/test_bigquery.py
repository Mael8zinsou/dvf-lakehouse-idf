import json
from pathlib import Path

from dvf.bigquery import aplatir

SCHEMAS = Path(__file__).resolve().parents[1] / "bigquery" / "schemas"

EXPORT = {
    "periode": "2021-2025",
    "communes": [
        {
            "code": "75111", "nom": "Paris 11e Arrondissement", "dep": "75",
            "appartement": {
                "annees": {
                    "2021": {"m2": 10500.0, "q1": 9500.0, "q3": 11500.0, "n": 900, "neuf": 3, "fiab": "solide",
                             "m2_budget": 28.6},
                    "2025": {"m2": 9800.0, "q1": 8900.0, "q3": 10800.0, "n": 700, "neuf": 0, "fiab": "solide",
                             "m2_budget": 30.6},
                },
                "evolution_pct": -6.7,
            },
            "maison": {
                "annees": {"2025": {"m2": None, "q1": None, "q3": None, "n": 2, "neuf": 0, "fiab": "insuffisante",
                                    "m2_budget": None}},
            },
        }
    ],
}


def test_une_ligne_par_commune_type_et_annee():
    prix, _ = aplatir(EXPORT)
    assert [(p["type_local"], p["annee"]) for p in prix] == [("Appartement", 2021), ("Appartement", 2025),
                                                             ("Maison", 2025)]
    assert prix[1]["prix_m2_median"] == 9800.0 and prix[1]["code_departement"] == "75"


def test_evolution_seulement_si_calculee():
    _, evolution = aplatir(EXPORT)
    assert len(evolution) == 1
    e = evolution[0]
    assert (e["median_debut"], e["median_fin"], e["evolution_pct"]) == (10500.0, 9800.0, -6.7)
    assert e["n_ventes"] == 700  # ventes de la dernière année


def test_colonnes_conformes_aux_schemas_bigquery():
    prix, evolution = aplatir(EXPORT)
    for lignes, nom in [(prix, "prix_commune"), (evolution, "evolution")]:
        schema = json.loads((SCHEMAS / f"{nom}.json").read_text(encoding="utf-8"))
        colonnes = [c["name"] for c in schema]
        obligatoires = {c["name"] for c in schema if c["mode"] == "REQUIRED"}
        for ligne in lignes:
            assert list(ligne) == colonnes
            assert all(ligne[c] is not None for c in obligatoires)

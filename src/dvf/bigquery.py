"""Couche or vers BigQuery : l'export JSON de la carte remis à plat en tables.

L'export publié (prix_idf.json) contient déjà toute la couche or, sans aucune adresse.
On le remet en lignes au schéma des tables Databricks or_prix_commune et or_evolution,
au format NDJSON que `bq load` charge directement.

Usage : python -m dvf.bigquery <url ou chemin de prix_idf.json> <dossier de sortie>
"""

import json
import sys
import urllib.request
from pathlib import Path

TYPES = {"appartement": "Appartement", "maison": "Maison"}


def aplatir(donnees: dict) -> tuple[list[dict], list[dict]]:
    """Renvoie (lignes de prix_commune, lignes d'evolution)."""
    debut, fin = (int(a) for a in donnees["periode"].split("-"))
    prix, evolution = [], []
    for c in donnees["communes"]:
        base = {"code_departement": c["dep"], "code_commune": c["code"], "nom_commune": c["nom"]}
        for cle, type_local in TYPES.items():
            t = c.get(cle)
            if not t:
                continue
            for annee, a in sorted(t["annees"].items()):
                prix.append({
                    **base, "type_local": type_local, "annee": int(annee),
                    "prix_m2_median": a["m2"], "prix_m2_q1": a["q1"], "prix_m2_q3": a["q3"],
                    "n_ventes": a["n"], "n_ventes_neuf": a["neuf"], "fiabilite": a["fiab"],
                    "m2_pour_budget": a["m2_budget"],
                })
            if t.get("evolution_pct") is not None:
                a0, a1 = t["annees"][str(debut)], t["annees"][str(fin)]
                evolution.append({
                    **base, "type_local": type_local, "periode": donnees["periode"],
                    "median_debut": a0["m2"], "median_fin": a1["m2"], "evolution_pct": t["evolution_pct"],
                    "n_ventes": a1["n"], "fiabilite": a1["fiab"], "m2_pour_budget": a1["m2_budget"],
                })
    return prix, evolution


def lire(source: str) -> dict:
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=60) as r:
            return json.load(r)
    return json.loads(Path(source).read_text(encoding="utf-8"))


def ecrire_ndjson(lignes: list[dict], chemin: Path) -> None:
    with open(chemin, "w", encoding="utf-8") as f:
        for ligne in lignes:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def main(source: str, sortie: str) -> None:
    prix, evolution = aplatir(lire(source))
    dossier = Path(sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    ecrire_ndjson(prix, dossier / "prix_commune.ndjson")
    ecrire_ndjson(evolution, dossier / "evolution.ndjson")
    print(f"{len(prix)} lignes prix_commune, {len(evolution)} lignes evolution -> {dossier}")


if __name__ == "__main__":
    main(*sys.argv[1:3])

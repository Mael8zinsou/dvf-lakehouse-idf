from dvf import bronze, gold, silver
from dvf.bronze import SCHEMA_BRUT


def _ligne(**kw):
    base = {c.name: None for c in SCHEMA_BRUT}
    base.update(
        date_mutation="2025-03-10", nature_mutation="Vente", code_departement="75",
        code_commune="75111", nom_commune="Paris 11e Arrondissement", id_parcelle="P1",
    )
    base.update({k: (None if v is None else str(v)) for k, v in kw.items()})
    return base


def _bronze(spark, lignes):
    return bronze.typer(spark.createDataFrame(lignes, SCHEMA_BRUT))


def test_une_vente_sur_plusieurs_lignes_compte_une_fois(spark):
    # Appartement + cave : 2 lignes, même prix répété. Doit donner 1 vente à 500 000 / 50 m².
    lignes = [
        _ligne(id_mutation="A", valeur_fonciere=500000, type_local="Appartement", surface_reelle_bati=50,
               lot1_numero="12"),
        _ligne(id_mutation="A", valeur_fonciere=500000, type_local="Dépendance", lot1_numero="40"),
    ]
    v = silver.ventes_simples(silver.mutations(_bronze(spark, lignes))).collect()
    assert len(v) == 1
    assert v[0].prix_m2 == 10000


def test_vente_de_plusieurs_logements_ecartee(spark):
    lignes = [
        _ligne(id_mutation="B", valeur_fonciere=900000, type_local="Appartement", surface_reelle_bati=40,
               lot1_numero="1"),
        _ligne(id_mutation="B", valeur_fonciere=900000, type_local="Appartement", surface_reelle_bati=45,
               lot1_numero="2"),
    ]
    assert silver.ventes_simples(silver.mutations(_bronze(spark, lignes))).count() == 0


def test_local_commercial_hors_idf_et_echange_ecartes(spark):
    lignes = [
        _ligne(id_mutation="C", valeur_fonciere=400000, type_local="Appartement", surface_reelle_bati=40),
        _ligne(id_mutation="C", valeur_fonciere=400000, type_local="Local industriel. commercial ou assimilé",
               surface_reelle_bati=30),
        _ligne(id_mutation="D", valeur_fonciere=300000, type_local="Maison", surface_reelle_bati=90,
               code_departement="60", code_commune="60001"),
        _ligne(id_mutation="E", valeur_fonciere=300000, type_local="Maison", surface_reelle_bati=90,
               nature_mutation="Echange"),
    ]
    assert silver.ventes_simples(silver.mutations(_bronze(spark, lignes))).count() == 0


def test_prix_symbolique_et_aberrant_ecartes(spark):
    lignes = [
        _ligne(id_mutation=f"N{i}", valeur_fonciere=400000 + i * 1000, type_local="Appartement",
               surface_reelle_bati=40)
        for i in range(10)
    ]
    lignes += [
        # 1 € symbolique, puis 50 000 € pour 40 m² (1 250 €/m², 8 fois moins que la médiane).
        _ligne(id_mutation="S", valeur_fonciere=1, type_local="Appartement", surface_reelle_bati=40),
        _ligne(id_mutation="X", valeur_fonciere=50000, type_local="Appartement", surface_reelle_bati=40),
    ]
    ids = {r.id_mutation for r in silver.construire(_bronze(spark, lignes)).collect()}
    assert "S" not in ids and "X" not in ids
    assert len(ids) == 10


def test_or_mediane_fiabilite_budget_et_neuf_a_part(spark):
    lignes = [
        _ligne(id_mutation=f"V{i}", valeur_fonciere=v, type_local="Appartement", surface_reelle_bati=50)
        for i, v in enumerate([400000, 500000, 600000])
    ]
    lignes.append(
        _ligne(id_mutation="F1", valeur_fonciere=700000, type_local="Appartement", surface_reelle_bati=50,
               nature_mutation="Vente en l'état futur d'achèvement")
    )
    g = gold.prix_commune(silver.construire(_bronze(spark, lignes))).collect()
    assert len(g) == 1
    r = g[0]
    assert r.prix_m2_median == 10000
    assert r.n_ventes == 3 and r.n_ventes_neuf == 1
    assert r.fiabilite == "insuffisante"
    assert r.m2_pour_budget == 30.0


def test_evolution_sur_cinq_ans(spark):
    lignes = []
    for annee, prix in [(2021, 500000), (2025, 450000)]:
        lignes += [
            _ligne(id_mutation=f"{annee}-{i}", date_mutation=f"{annee}-06-01", valeur_fonciere=prix,
                   type_local="Appartement", surface_reelle_bati=50)
            for i in range(25)
        ]
    ev = gold.evolution(gold.prix_commune(silver.construire(_bronze(spark, lignes)))).collect()
    assert len(ev) == 1
    assert ev[0].evolution_pct == -10.0
    assert ev[0].fiabilite == "indicative"


def test_export_json_compact(spark):
    from dvf import export

    lignes = [
        _ligne(id_mutation=f"V{i}", valeur_fonciere=500000, type_local="Appartement", surface_reelle_bati=50)
        for i in range(3)
    ]
    prix = gold.prix_commune(silver.construire(_bronze(spark, lignes)))
    d = export.construire([r.asDict() for r in prix.collect()], [], "2021-2025")
    assert d["communes"][0]["code"] == "75111"
    assert d["communes"][0]["appartement"]["annees"]["2025"]["m2"] == 10000

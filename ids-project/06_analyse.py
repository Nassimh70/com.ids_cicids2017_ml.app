"""Étape 6 : analyse critique des résultats et proposition de déploiement."""

import time

import joblib
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from config import PROCESSED_DIR, FIGURES_DIR, TABLES_DIR, MODELS_DIR, DOCS_DIR


metriques = pd.read_csv(TABLES_DIR / "metriques_test.csv").iloc[0]
comparaison = pd.read_csv(TABLES_DIR / "comparaison_test_cv.csv")
par_classe = pd.read_csv(TABLES_DIR / "rapport_classification.csv")
erreurs = pd.read_csv(TABLES_DIR / "erreurs_test.csv")
rare = pd.read_csv(PROCESSED_DIR / "attaques_rares.csv")

with open(PROCESSED_DIR / "selected_features.txt", encoding="utf-8") as fichier:
    colonnes = [ligne.strip() for ligne in fichier if ligne.strip()]

# 1. synthèse par famille, sans les lignes de moyenne
familles = par_classe[~par_classe["famille"].isin(["macro avg", "weighted avg"])].copy()
familles = familles.sort_values("f1")
familles.to_csv(TABLES_DIR / "analyse_par_classe.csv", index=False)

# 2. résumé des confusions
resume_erreurs = (erreurs.groupby(["famille_reelle", "famille_predite"])
                  .size().rename("nombre").reset_index()
                  .sort_values("nombre", ascending=False))
resume_erreurs.to_csv(TABLES_DIR / "erreurs_resume.csv", index=False)

# 3. familles volontairement exclues du modèle supervisé
rare_counts = rare["Family"].value_counts().to_dict()
familles_rares = (rare["Family"].value_counts().rename("effectif")
                  .reset_index().rename(columns={"index": "famille", "Family": "famille"}))
familles_rares.to_csv(TABLES_DIR / "familles_rares.csv", index=False)

# 4. temps d'inférence mesuré sur un volume équivalent au test, mais sur le train
modele = joblib.load(MODELS_DIR / "final_model.joblib")
train = pd.read_csv(PROCESSED_DIR / "train.csv", usecols=colonnes)[colonnes].head(len(erreurs) + 27000)
debut = time.time()
modele.predict(train)
temps = time.time() - debut
ms_par_flow = round(temps / len(train) * 1000, 4)
pd.DataFrame({
    "nb_flows": [len(train)],
    "temps_s": [round(temps, 3)],
    "ms_par_flow": [ms_par_flow],
}).to_csv(TABLES_DIR / "temps_inference.csv", index=False)
print("Inférence :", ms_par_flow, "ms par flux sur", len(train), "flux du train")

# 5. graphiques simples pour le rapport
fig, ax = plt.subplots(figsize=(6, 4))
ax.scatter(familles["support"], familles["f1"], color="steelblue")
ax.set_xscale("log")
ax.set_xlabel("Nombre d'exemples en test (échelle log)")
ax.set_ylabel("F1")
ax.set_title("F1 selon le nombre d'exemples par famille")
for _, ligne in familles.iterrows():
    ax.annotate(ligne["famille"], (ligne["support"], ligne["f1"]),
                fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.grid(alpha=0.3)
fig.savefig(FIGURES_DIR / "analyse_f1_support.png", dpi=120, bbox_inches="tight")
plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4))
pairs = resume_erreurs["famille_reelle"] + " -> " + resume_erreurs["famille_predite"]
ax.barh(pairs.head(8), resume_erreurs["nombre"].head(8), color="indianred")
ax.set_xlabel("Nombre d'erreurs")
ax.set_title("Principales confusions sur le test")
fig.savefig(FIGURES_DIR / "analyse_erreurs.png", dpi=120, bbox_inches="tight")
plt.close(fig)





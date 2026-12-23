# IDS multi-classes sur CIC-IDS2017

Projet universitaire module AASR (Apprentissage automatique sécurité des réseaux) : détecter et classer des attaques réseau à partir de flux CIC-IDS2017, puis dire honnêtement ce que le modèle vaut et comment le
déployer. Le détail pédagogique est dans `docs/Rapport de projet AASRort.pdf`

## Démo en ligne

Interface de test du modèle déployée gratuitement sur Render :

<https://ids-cicids2017-demo.onrender.com>

L'interface accepte la saisie manuelle d'un flux, l'import d'un fichier CSV
ou d'une feuille Google Sheets publique.

Des jeux de test prêts à l'emploi (CSV + feuille de calcul Excel) sont fournis
dans `test/` : voir [`test/README.md`](test/README.md).



## Données

Les 8 CSV officiels sont attendus dans `data/raw/MachineLearningCVE/`. Ils viennent de la page du CIC, Université du Nouveau-Brunswick : <https://www.unb.ca/cic/datasets/ids-2017.html>
(archive `MachineLearningCSV.zip`)

Les données sont déjà présentes ici. L'échantillon utilisé par toutes les
étapes est `data/processed/sample_stratified_5pct.csv`.

## Structure

```
ids-project/
├── config.py                 # constantes et graine = 42
├── 01_exploration.py         # étape 1
├── 02_pretraitement.py ...   # une étape par script
├── data/raw/                 # CSV officiels (non versionnés)
├── data/processed/           # échantillon et jeux train/test
├── docs/
├── notebooks/                # notebooks Jupyter des étapes 1 à 6
├── reports/figures/, reports/tables/
├── models/
├── app_gui/                  # interface de test du modèle
├── test/                     # jeux de test CSV et feuille de calcul
└── requirements.txt
```


## Résumé de l'étape 1

- 2 830 743 lignes brutes, échantillon de 141 581 lignes (5 % stratifié) ;
- 80,28 % de trafic `BENIGN` ;
- 3,92 % de doublons, 162 valeurs infinies, 8 colonnes constantes ;
- 48 paires de variables corrélées à plus de 0,95 ;
- 10 figures et 6 tableaux écrits dans `reports/`.


## Résumé de l'étape 2 

- 141 581 lignes au départ ; 5 549 doublons supprimés ;
- 47 lignes rares mises de côté ; train 108 788 / test 27 197 ;
- F1 macro en CV 5 folds : `class_weight` 0,5616 ; sous-échantillonnage 0,6395 ;
  SMOTE 0,6544 ;
- l'accuracy de 0,84 du premier cas cache un F1 macro de 0,56 à cause de la
  majorité `BENIGN` ;

## Résumé de l'étape 3

- 48 paires de variables corrélées à plus de 0,95 sur le train ;
- à 15 variables, ANOVA 0,6334 contre Random Forest 0,8153 de F1 macro ;
- à 70 variables, le F1 monte à 0,8689, mais on garde 15 variables pour la
  simplicité et la vitesse ;
- avec `Destination Port` : 0,8153 ; sans : 0,8398. Le port est donc exclu ;
- la liste finale des 15 variables est dans
  `data/processed/selected_features.txt`.


## Résumé de l'étape 4 


- XGBoost 0,8737 de F1 macro, Random Forest 0,8693, arbre 0,8454, kNN 0,8204,
  régression logistique 0,4066 ;
- les écarts-types de XGBoost et Random Forest se chevauchent : pas de
  différence nette ;
- après réglage : XGBoost 0,8714, Random Forest 0,8693 ;
- XGBoost réglé est sauvegardé dans `models/final_model.joblib` avec
  `models/label_encoder.joblib` ;
- SMOTE est absent du pipeline d'inférence ;


## Résumé de l'étape 5 

- 27 197 flux de test, 15 variables, 7 familles ;
- F1 macro **0,8926**, PR-AUC macro 0,8897, accuracy 0,9966, accuracy équilibrée 0,9907 ;
- précision macro 0,8481, rappel macro 0,9907 ;
- 93 erreurs sauvegardées dans `erreurs_test.csv` ;
- `WebAttack` a une précision de 0,3729 et `Bot` de 0,5806, malgré un rappel
  parfait ;
- le test est légèrement au-dessus de la CV (0,8714) car le modèle final a vu
  tout le train.

## Résumé de l'étape 6 
- F1 macro final 0,8926, PR-AUC macro 0,8897, rappel macro 0,9907 ;
- 93 erreurs sur 27 197 flux (0,34 %) ;
- première confusion `BENIGN → WebAttack` (37), puis `BENIGN → DoS` (14),
  `DoS → BENIGN` (13) et `BENIGN → Bot` (13) ;
- précision `WebAttack` 0,3729 et `Bot` 0,5806 ;
- familles non couvertes : Infiltration (36) et Heartbleed (11) ;
- inférence mesurée à 0,0962 ms par flux sur 27 093 flux du train ;


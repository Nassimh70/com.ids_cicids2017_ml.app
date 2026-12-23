# Jeux de test pour l'interface IDS

Les fichiers de ce dossier sont construits à partir de flux réels de
`data/processed/test.csv` (jeu de test de l'étape 5, jamais utilisé pour
l'entraînement) et des 15 variables du modèle
(`data/processed/selected_features.txt`).

Ils servent à tester l'interface `app_gui` dans l'onglet
**« Fichier CSV / Google Sheets »**.

> La colonne `Family` présente dans certains fichiers est la **vérité**
> (famille réelle du flux). Elle est ignorée par le modèle : l'interface lit
> uniquement les 15 variables attendues.

## Fichiers CSV

| Fichier | Contenu | Ce qu'il faut vérifier |
|---|---|---|
| `01_mixte_50_flux_avec_verite.csv` | 50 flux stratifiés sur les 7 familles + colonne `Family` | Analyse réussie. Référence avec le modèle actuel : 39 attaques / 11 trafic normal, 49/50 familles exactes (1 `Bot` prédit `BENIGN`, ligne 44) |
| `02_trafic_normal_20_flux.csv` | 20 flux `BENIGN` (15 variables) | 0 attaque, 20 trafic normal |
| `03_attaques_20_flux.csv` | 20 attaques (DoS 4, PortScan 4, DDoS 4, BruteForce 4, WebAttack 2, Bot 2) | 20 attaques détectées, familles affichées dans le détail |
| `04_format_point_virgule_12_flux.csv` | 12 flux mixtes, séparateur `;` | Le séparateur point-virgule est détecté automatiquement |
| `05_valeurs_manquantes_10_flux.csv` | 10 flux avec cellules vides ou non numériques (`N/A`, `abc`, `inconnu`) | Avertissement : 6 valeurs imputées ; l'analyse aboutit quand même |
| `06_colonnes_manquantes_exemple.csv` | 5 flux auxquels il manque 3 colonnes (`Packet Length Std`, `Fwd IAT Max`, `Flow Bytes/s`) | Erreur claire « Colonnes manquantes dans le fichier : … » |
| `07_modele_a_remplir.csv` | En-têtes des 15 variables + 2 lignes d'exemple (1 normale, 1 attaque) | Sert de modèle à dupliquer/remplir pour vos propres flux |
| `08_gros_lot_2005_lignes.csv` | 2005 flux (1500 `BENIGN` + 505 attaques) | Seules les 2000 premières lignes sont analysées ; avertissement « 5 ligne(s) ignorée(s) ». Référence : 510 attaques / 1490 trafic normal |
| `09_fichier_vide.csv` | Fichier de 0 octet | Erreur « Le fichier CSV est vide. » |
| `10_entete_seule.csv` | En-têtes seuls, aucune donnée | Erreur « Le fichier ne contient aucune ligne de données exploitable. » |
| `11_colonnes_majuscules_espaces.csv` | 3 flux, noms de colonnes en majuscules/minuscules avec espaces autour | Les noms sont reconnus malgré la casse et les espaces |
| `12_format_tabulation_8_flux.csv` | 8 flux mixtes, séparateur tabulation | Le séparateur tabulation est détecté automatiquement |

### Résultats de référence

Avec le modèle actuel (`models/final_model.joblib`), les prédictions
reproductibles sont :

- `01_mixte_50_flux_avec_verite.csv` : `BENIGN` 11, `DoS` 8, `DDoS` 8,
  `PortScan` 8, `BruteForce` 6, `WebAttack` 5, `Bot` 4.
- `02_trafic_normal_20_flux.csv` : `BENIGN` 20.
- `03_attaques_20_flux.csv` : `DoS` 4, `BruteForce` 4, `DDoS` 4,
  `PortScan` 4, `WebAttack` 2, `Bot` 2.
- `04_format_point_virgule_12_flux.csv` : `BENIGN` 4, `DDoS` 2, `DoS` 2,
  `WebAttack` 1, `BruteForce` 1, `Bot` 1, `PortScan` 1.
- `05_valeurs_manquantes_10_flux.csv` : `BENIGN` 4, `DoS` 2, `DDoS` 2,
  `PortScan` 1, `BruteForce` 1, 6 valeurs imputées.
- `08_gros_lot_2005_lignes.csv` : 2000 lignes analysées, 5 ignorées,
  `BENIGN` 1490, `PortScan` 151, `DDoS` 150, `DoS` 148, `BruteForce` 30,
  `WebAttack` 20, `Bot` 11.

Les légères erreurs sur `Bot` / `WebAttack` sont cohérentes avec les limites
du modèle décrites dans le rapport de l'étape 5.

## Feuille de calcul Excel

`feuille_calcul_test_ids.xlsx` contient plusieurs feuilles prêtes à l'emploi :

- `Notice` : mode d'emploi pour l'import dans Google Sheets
- `Mixte_50` : les 50 flux mixtes avec `Family`
- `Benign_20` : 20 flux normaux
- `Attaques_20` : 20 attaques
- `Valeurs_manquantes` : 10 flux avec cellules vides / non numériques
- `Modele` : en-têtes + 2 lignes d'exemple
- `Colonnes_attendues` : les 15 variables, leur groupe, signification et
  médiane apprise

### Tester avec Google Sheets

L'interface n'accepte pas un `.xlsx` envoyé directement : il faut le passer
par Google Sheets.

1. Aller sur Google Drive → **Nouveau** → **Importer un fichier** et choisir
   `feuille_calcul_test_ids.xlsx` (ou ouvrir Google Sheets → **Fichier** →
   **Importer**).
2. Ouvrir le fichier importé avec Google Sheets, puis
   **Partager** → **Tout le monde disposant du lien** → **Lecteur**.
3. Copier le lien de la feuille.
4. Dans l'interface IDS, onglet **« Fichier CSV / Google Sheets »**, coller le
   lien dans **Lien Google Sheets** et cliquer sur **Analyser la feuille**.

> Si la feuille contient plusieurs onglets, l'export CSV utilisé par
> l'interface lit le premier onglet par défaut. Pour tester une autre feuille,
> utiliser son lien avec `#gid=...` ou l'exporter en CSV.

## Lancer l'interface localement

Depuis `ids-project` :

```bash
python app_gui/server.py
```

Puis ouvrir <http://127.0.0.1:8000>, onglet **Fichier CSV / Google Sheets**.

# Interface graphique de test du modèle

Démo en ligne : <https://ids-cicids2017-demo.onrender.com>

Dossier indépendant : il ne modifie aucun script des étapes 1 à 6.

## Lancement

Depuis le dossier du projet :

```bash
cd app_gui
python server.py
```

Puis ouvrir <http://127.0.0.1:8000> dans un navigateur.

## Ce que l'interface charge

- `models/final_model.joblib` (modèle XGBoost de l'étape 4)
- `models/label_encoder.joblib` (noms des familles)
- `data/processed/selected_features.txt` (ordre exact des 15 variables)

Aucun réentraînement n'est fait. Les valeurs par défaut affichées dans le
formulaire viennent des médianes apprises par l'imputer du pipeline.

## Fonctionnalités

- **Saisie manuelle** : un flux à la fois via le formulaire des 15 variables.
- **Import CSV** : un fichier (séparateur virgule, point-virgule ou
  tabulation) où chaque ligne est un flux et chaque colonne une des 15
  variables. Un bouton permet de télécharger un modèle CSV prêt à remplir.
- **Import Google Sheets** : coller le lien d'une feuille publique
  (« Tout le monde disposant du lien » en lecteur, ou publiée sur le Web).
- **Résultats par lot** : compteurs attaques / trafic normal, répartition par
  famille, tableau des prédictions avec détail des probabilités au clic.
- Les valeurs manquantes ou non numériques d'un CSV sont remplacées par les
  médianes apprises par l'imputer du pipeline. Limites de la démo :
  2000 lignes et 5 Mo par analyse.

## Fonctionnement

1. `GET /api/features` renvoie les 15 variables, leur groupe et leur signification.
2. Le navigateur construit le formulaire avec `static/app.js`.
3. `POST /api/predict` envoie les 15 valeurs ; le serveur construit un
   DataFrame dans le bon ordre, appelle `predict_proba` et renvoie la famille,
   la confiance et toutes les probabilités.
4. `POST /api/predict-batch` accepte soit `{ "csv": "...", "source": "nom.csv" }`,
   soit `{ "google_sheet_url": "https://docs.google.com/spreadsheets/d/..." }`.
   Le serveur valide les colonnes, télécharge la feuille si besoin, lance
   `predict_proba` sur tout le lot et renvoie le résumé et les prédictions.

## Fichiers

```text
app_gui/
├── server.py          # serveur local, standard Python uniquement
├── index.html         # structure de la page
├── static/
│   ├── logo.jpeg      # logo de l'interface (en-tête et favicon)
│   ├── style.css      # thème, layout, formulaires, résultats, responsive
│   └── app.js         # formulaire dynamique et appels API
└── README.md
```

Le style est organisé en dix sections commentées dans `static/style.css`.

## Hébergement gratuit (Render)

Le dépôt contient `render.yaml` à la racine : il suffit de créer un
**Blueprint** sur [Render](https://render.com) en connectant ce dépôt GitHub.

Sinon, créer manuellement un **Web Service** gratuit avec :

- **Root Directory** : vide (la racine du dépôt)
- **Build Command** : `pip install -r ids-project/app_gui/requirements.txt`
- **Start Command** : `python ids-project/app_gui/server.py`
- **Instance Type** : Free
- **Variable d'environnement** : `PYTHON_VERSION=3.14.3`

Le serveur écoute sur `0.0.0.0` et utilise la variable `PORT` fournie par la
plateforme. Les trois fichiers nécessaires à l'inférence sont versionnés :
`models/final_model.joblib`, `models/label_encoder.joblib` et
`data/processed/selected_features.txt`.

Note : sur le plan gratuit, le service se met en veille après ~15 min sans
trafic ; la première requête suivante peut prendre 30 à 60 secondes.

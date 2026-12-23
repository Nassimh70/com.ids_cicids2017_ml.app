"""Serveur local minimal pour tester le modèle IDS dans une interface web."""

import csv
import io
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import joblib
import pandas as pd

DOSSIER_GUI = Path(__file__).resolve().parent
RACINE = DOSSIER_GUI.parent

# seul le résultat de l'étape 4 est chargé : aucun réentraînement ici
modele = joblib.load(RACINE / "models" / "final_model.joblib")
encodeur = joblib.load(RACINE / "models" / "label_encoder.joblib")
with open(RACINE / "data" / "processed" / "selected_features.txt", encoding="utf-8") as fichier:
    FEATURES = [ligne.strip() for ligne in fichier if ligne.strip()]

valeurs_imputation = modele.named_steps["imputation"].statistics_

GROUPES = ["Volumétrie du flux", "Taille des paquets", "Rythme et TCP"]

INFOS = {
    "Init_Win_bytes_backward": ("Rythme et TCP", "fenêtre TCP initiale dans le sens réponse"),
    "Subflow Fwd Bytes": ("Volumétrie du flux", "octets dans un sous-flux"),
    "Bwd Packet Length Mean": ("Taille des paquets", "taille moyenne des paquets reçus"),
    "Average Packet Size": ("Taille des paquets", "taille moyenne globale des paquets"),
    "Bwd Packet Length Min": ("Taille des paquets", "plus petit paquet reçu"),
    "Packet Length Variance": ("Taille des paquets", "variance des tailles de paquets"),
    "Packet Length Mean": ("Taille des paquets", "taille moyenne de tous les paquets"),
    "Packet Length Std": ("Taille des paquets", "variation des tailles de paquets"),
    "min_seg_size_forward": ("Taille des paquets", "plus petit segment TCP envoyé"),
    "Init_Win_bytes_forward": ("Rythme et TCP", "fenêtre TCP initiale dans le sens initial"),
    "Fwd Packet Length Mean": ("Taille des paquets", "taille moyenne des paquets envoyés"),
    "Total Length of Fwd Packets": ("Volumétrie du flux", "octets envoyés dans le sens initial"),
    "Fwd IAT Max": ("Rythme et TCP", "plus long intervalle entre deux paquets envoyés"),
    "Subflow Bwd Bytes": ("Volumétrie du flux", "octets dans le sous-flux inverse"),
    "Flow Bytes/s": ("Volumétrie du flux", "débit du flux en octets par seconde"),
}

# limites de l'analyse par lot (démonstration gratuite)
MAX_LIGNES_LOT = 2000
TAILLE_MAX_CSV = 5 * 1024 * 1024
TAILLE_MAX_CORPS = 12 * 1024 * 1024


def description_features():
    """Données nécessaires pour construire le formulaire côté navigateur."""
    return {
        "modele": "XGBoost réglé (15 variables)",
        "nb_variables": len(FEATURES),
        "classes": [str(classe) for classe in encodeur.classes_],
        "groupes": GROUPES,
        "features": [
            {
                "nom": nom,
                "groupe": INFOS[nom][0],
                "signification": INFOS[nom][1],
                "defaut": round(float(valeurs_imputation[i]), 4),
            }
            for i, nom in enumerate(FEATURES)
        ],
    }


def _lire_csv(texte):
    """Lit un texte CSV avec détection automatique du séparateur."""
    texte = texte.lstrip("\ufeff").strip()
    if not texte:
        raise ValueError("Le fichier CSV est vide.")

    premiere_ligne = next((ligne for ligne in texte.splitlines() if ligne.strip()), "")
    separateur = ","
    try:
        separateur = csv.Sniffer().sniff(premiere_ligne, delimiters=",;\t|").delimiter
    except csv.Error:
        comptes = {candidat: premiere_ligne.count(candidat) for candidat in ",;\t|"}
        if any(comptes.values()):
            separateur = max(comptes, key=comptes.get)

    try:
        df = pd.read_csv(io.StringIO(texte), sep=separateur, dtype=str, keep_default_na=False)
    except Exception as erreur:
        raise ValueError("Impossible de lire le fichier CSV : " + str(erreur)) from erreur

    df.columns = [str(colonne).strip() for colonne in df.columns]
    return df


def _mapper_colonnes(colonnes):
    """Associe les 15 variables attendues aux colonnes du fichier (insensible à la casse)."""
    exactes = {str(colonne).strip(): colonne for colonne in colonnes}
    minuscules = {str(colonne).strip().lower(): colonne for colonne in colonnes}
    correspondances = {}
    manquantes = []
    for nom in FEATURES:
        if nom in exactes:
            correspondances[nom] = exactes[nom]
        elif nom.lower() in minuscules:
            correspondances[nom] = minuscules[nom.lower()]
        else:
            manquantes.append(nom)
    return correspondances, manquantes


def _predire_csv(texte, source):
    """Valide un CSV et renvoie les prédictions pour chaque ligne."""
    if len(texte.encode("utf-8")) > TAILLE_MAX_CSV:
        raise ValueError("Fichier trop volumineux : limite de 5 Mo.")

    df = _lire_csv(texte)
    correspondances, manquantes = _mapper_colonnes(df.columns)
    if manquantes:
        raise ValueError(
            "Colonnes manquantes dans le fichier : " + ", ".join(manquantes)
            + ". Le fichier doit contenir les 15 variables du modèle (une ligne = un flux)."
        )

    X = pd.DataFrame(
        {nom: pd.to_numeric(df[correspondances[nom]], errors="coerce") for nom in FEATURES}
    )
    X = X.dropna(how="all")
    if X.empty:
        raise ValueError("Le fichier ne contient aucune ligne de données exploitable.")

    total_disponible = len(X)
    tronque = total_disponible > MAX_LIGNES_LOT
    lignes_ignorees = max(0, total_disponible - MAX_LIGNES_LOT)
    if tronque:
        X = X.iloc[:MAX_LIGNES_LOT]

    # les cellules vides ou non numériques deviennent NaN et sont imputées par le pipeline
    nb_imputees = int(X.isna().sum().sum())

    probabilites = modele.predict_proba(X)
    classes = [str(classe) for classe in encodeur.classes_]
    indices = probabilites.argmax(axis=1)

    resultats = []
    compteurs = {}
    nb_attaques = 0
    for position in range(len(X)):
        ligne_probas = probabilites[position]
        index = int(indices[position])
        prediction = classes[index]
        est_attaque = prediction != "BENIGN"
        if est_attaque:
            nb_attaques += 1
        compteurs[prediction] = compteurs.get(prediction, 0) + 1
        resultats.append({
            "ligne": position + 1,
            "prediction": prediction,
            "confiance": round(float(ligne_probas[index]), 4),
            "est_attaque": est_attaque,
            "probabilites": {
                classe: round(float(ligne_probas[j]), 4)
                for j, classe in enumerate(classes)
            },
        })

    distribution = [
        {"famille": famille, "nombre": nombre}
        for famille, nombre in sorted(compteurs.items(), key=lambda item: -item[1])
    ]
    total = len(resultats)
    return {
        "source": source,
        "total": total,
        "nb_attaques": nb_attaques,
        "nb_benign": total - nb_attaques,
        "nb_imputees": nb_imputees,
        "tronque": tronque,
        "lignes_ignorees": lignes_ignorees,
        "distribution": distribution,
        "resultats": resultats,
    }


def _url_google_sheets_en_csv(url):
    """Transforme un lien Google Sheets classique ou publié en lien d'export CSV."""
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Lien Google Sheets invalide : il doit commencer par https://docs.google.com/...")
    hote = (parsed.hostname or "").lower()
    if hote not in ("docs.google.com", "spreadsheets.google.com"):
        raise ValueError("Le lien doit pointer vers une feuille Google Sheets (docs.google.com).")

    chemin = parsed.path.rstrip("/")

    # Feuille publiée sur le Web : /spreadsheets/d/e/.../pubhtml
    if "/spreadsheets/d/e/" in chemin:
        if chemin.endswith("/pubhtml"):
            chemin = chemin[: -len("pubhtml")] + "pub"
        params = dict(urllib.parse.parse_qsl(parsed.query))
        params["output"] = "csv"
        return urllib.parse.urlunparse(
            ("https", parsed.netloc, chemin, "", urllib.parse.urlencode(params), "")
        )

    correspondance = re.search(r"/spreadsheets/d/([^/]+)", chemin)
    if not correspondance:
        raise ValueError("Le lien ne correspond pas à une feuille Google Sheets.")

    feuille_id = correspondance.group(1)
    params = dict(urllib.parse.parse_qsl(parsed.query))

    if "/gviz/tq" in chemin:
        params["tqx"] = "out:csv"
        return urllib.parse.urlunparse(
            ("https", parsed.netloc, chemin, "", urllib.parse.urlencode(params), "")
        )

    gid = params.get("gid")
    if not gid and parsed.fragment:
        fragment_params = urllib.parse.parse_qs(parsed.fragment)
        if fragment_params.get("gid"):
            gid = fragment_params["gid"][0]

    requete = {"format": "csv"}
    if gid:
        requete["gid"] = gid
    return (
        f"https://docs.google.com/spreadsheets/d/{feuille_id}/export?"
        + urllib.parse.urlencode(requete)
    )


def _telecharger_google_sheet(url):
    """Télécharge une feuille Google Sheets publique au format CSV."""
    cible = _url_google_sheets_en_csv(url)
    requete = urllib.request.Request(
        cible,
        headers={"User-Agent": "Mozilla/5.0 (compatible; IDS-demo/1.0)"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=20) as reponse:
            brut = reponse.read(TAILLE_MAX_CSV + 1)
            charset = reponse.headers.get_content_charset() or "utf-8"
    except urllib.error.HTTPError as erreur:
        if erreur.code in (401, 403, 404):
            raise ValueError(
                "Feuille Google Sheets introuvable ou non publique. Dans Google Sheets : "
                "Partager → Tout le monde disposant du lien (Lecteur), ou "
                "Fichier → Partager → Publier sur le Web."
            ) from erreur
        raise ValueError(f"Google Sheets a répondu avec l'erreur HTTP {erreur.code}.") from erreur
    except urllib.error.URLError as erreur:
        raise ValueError("Impossible de contacter Google Sheets : " + str(erreur.reason)) from erreur
    except TimeoutError as erreur:
        raise ValueError("Google Sheets n'a pas répondu à temps.") from erreur

    if len(brut) > TAILLE_MAX_CSV:
        raise ValueError("La feuille Google Sheets dépasse la limite de 5 Mo.")

    try:
        texte = brut.decode(charset)
    except (LookupError, UnicodeDecodeError):
        texte = brut.decode("utf-8", errors="replace")

    debut = texte.lstrip()[:300].lower()
    if debut.startswith("<!doctype html") or debut.startswith("<html") or "<html" in debut:
        raise ValueError(
            "La feuille Google Sheets n'est pas accessible publiquement. Dans Google Sheets : "
            "Partager → Tout le monde disposant du lien (Lecteur), ou "
            "Fichier → Partager → Publier sur le Web."
        )
    return texte


class Handler(BaseHTTPRequestHandler):
    """Renvoie les fichiers de l'interface et répond aux prédictions."""

    def _fichier(self, chemin, type_mime):
        contenu = (DOSSIER_GUI / chemin).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", type_mime)
        self.send_header("Content-Length", str(len(contenu)))
        self.end_headers()
        self.wfile.write(contenu)

    def _json(self, objet, code=200):
        contenu = json.dumps(objet, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(contenu)))
        self.end_headers()
        self.wfile.write(contenu)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._fichier("index.html", "text/html; charset=utf-8")
        elif self.path in ("/style.css", "/static/style.css"):
            self._fichier("static/style.css", "text/css; charset=utf-8")
        elif self.path in ("/app.js", "/static/app.js"):
            self._fichier("static/app.js", "application/javascript; charset=utf-8")
        elif self.path in ("/logo.jpeg", "/static/logo.jpeg"):
            self._fichier("static/logo.jpeg", "image/jpeg")
        elif self.path == "/api/features":
            self._json(description_features())
        elif self.path == "/health":
            self._json({"ok": True})
        elif self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def _lire_json(self):
        taille = int(self.headers.get("Content-Length", 0))
        if taille <= 0 or taille > TAILLE_MAX_CORPS:
            raise ValueError("Requête vide ou trop volumineuse.")
        try:
            return json.loads(self.rfile.read(taille).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as erreur:
            raise ValueError("Requête JSON invalide.") from erreur

    def _predire_lot(self):
        try:
            donnees = self._lire_json()
        except ValueError as erreur:
            self._json({"erreur": str(erreur)}, 400)
            return

        try:
            if donnees.get("google_sheet_url"):
                source = "Feuille Google Sheets"
                texte = _telecharger_google_sheet(str(donnees["google_sheet_url"]))
            elif donnees.get("csv"):
                source = str(donnees.get("source") or "Fichier CSV")[:120]
                texte = str(donnees["csv"])
            else:
                raise ValueError("Aucune donnée fournie : envoie un CSV ou un lien Google Sheets.")
            self._json(_predire_csv(texte, source))
        except ValueError as erreur:
            self._json({"erreur": str(erreur)}, 400)
        except Exception as erreur:  # garde-fou pour ne jamais laisser la requête sans réponse
            self._json({"erreur": "Erreur lors de l'analyse par lot : " + str(erreur)}, 500)

    def do_POST(self):
        if self.path == "/api/predict-batch":
            self._predire_lot()
            return

        if self.path != "/api/predict":
            self.send_error(404)
            return

        taille = int(self.headers.get("Content-Length", 0))
        donnees = json.loads(self.rfile.read(taille).decode("utf-8"))
        try:
            valeurs = [float(donnees["values"][nom]) for nom in FEATURES]
        except (KeyError, TypeError, ValueError) as erreur:
            self._json({"erreur": "Valeurs invalides : " + str(erreur)}, 400)
            return

        # l'ordre des colonnes doit être exactement celui de l'entraînement
        X = pd.DataFrame([valeurs], columns=FEATURES)
        probabilites = modele.predict_proba(X)[0]
        index = int(probabilites.argmax())
        prediction = str(encodeur.inverse_transform([index])[0])

        self._json({
            "prediction": prediction,
            "confiance": round(float(probabilites[index]), 4),
            "est_attaque": prediction != "BENIGN",
            "probabilites": {
                str(classe): round(float(proba), 4)
                for classe, proba in zip(encodeur.classes_, probabilites)
            },
        })


if __name__ == "__main__":
    # En local : http://127.0.0.1:8000
    # En ligne (Render, Hugging Face Spaces...) : le port est fourni par la plateforme.
    port = int(os.environ.get("PORT", "8000"))
    serveur = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Interface IDS : http://127.0.0.1:{port}")
    print("Modèle chargé :", len(FEATURES), "variables et",
          len(encodeur.classes_), "familles")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt de l'interface.")
        serveur.server_close()

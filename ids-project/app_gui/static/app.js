/* Interface de test du modèle IDS : formulaire manuel et analyse CSV / Google Sheets. */

const formulaire = document.getElementById("formulaire");
const champs = document.getElementById("champs");
const resultat = document.getElementById("resultat");
const meta = document.getElementById("meta");
const version = document.getElementById("version");
const boutonDefaut = document.getElementById("defaut");

const onglets = document.querySelectorAll(".mode");
const modesConteneur = document.querySelector(".modes");
const indicateurMode = document.getElementById("indicateur-mode");
const panneauManuel = document.getElementById("panneau-manuel");
const panneauImport = document.getElementById("panneau-import");

const inputFichier = document.getElementById("fichier-csv");
const depotCsv = document.getElementById("depot-csv");
const nomFichier = document.getElementById("nom-fichier");
const boutonAnalyserCsv = document.getElementById("analyser-csv");
const boutonTelechargerModele = document.getElementById("telecharger-modele");
const lienSheets = document.getElementById("lien-sheets");
const boutonAnalyserSheets = document.getElementById("analyser-sheets");
const messageImport = document.getElementById("import-message");
const listeColonnes = document.getElementById("liste-colonnes");

const carteLot = document.getElementById("carte-lot");
const lotSource = document.getElementById("lot-source");
const lotChargement = document.getElementById("lot-chargement");
const lotChargementTitre = document.getElementById("lot-chargement-titre");
const lotChargementDetail = document.getElementById("lot-chargement-detail");
const lotContenu = document.getElementById("lot-contenu");
const lotStats = document.getElementById("lot-stats");
const lotDistribution = document.getElementById("lot-distribution");
const lotAvertissements = document.getElementById("lot-avertissements");
const lotCorps = document.getElementById("lot-corps");
const boutonFermerLot = document.getElementById("fermer-lot");

let donnees = null;
let fichierCsv = null;

/* ---------------------------------------------------------
   Utilitaires
   --------------------------------------------------------- */
function echapperHtml(valeur) {
  return String(valeur).replace(/[&<>"']/g, (caractere) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[caractere]);
}

function echapperCsv(valeur) {
  const texte = String(valeur);
  return /[",;\r\n]/.test(texte) ? `"${texte.replace(/"/g, '""')}"` : texte;
}

/* ---------------------------------------------------------
   Chargement des variables et formulaire manuel
   --------------------------------------------------------- */
async function chargerFeatures() {
  const reponse = await fetch("api/features");
  donnees = await reponse.json();

  meta.textContent = `${donnees.nb_variables} variables · ${donnees.classes.length} familles`;
  version.textContent = donnees.modele;

  const parGroupe = new Map(donnees.groupes.map((groupe) => [groupe, []]));
  donnees.features.forEach((feature) => {
    parGroupe.get(feature.groupe).push(feature);
  });

  champs.innerHTML = "";
  donnees.groupes.forEach((groupe) => {
    const bloc = document.createElement("fieldset");
    bloc.className = "groupe";

    const titre = document.createElement("legend");
    titre.className = "groupe__titre";
    titre.textContent = groupe;
    bloc.appendChild(titre);

    const grille = document.createElement("div");
    grille.className = "groupe__grille";

    parGroupe.get(groupe).forEach((feature) => {
      const label = document.createElement("label");
      label.className = "champ";
      label.innerHTML =
        `<span>${feature.nom}<small>${feature.signification}</small></span>`;

      const input = document.createElement("input");
      input.type = "number";
      input.step = "any";
      input.name = feature.nom;
      input.value = feature.defaut;
      input.required = true;
      label.appendChild(input);
      grille.appendChild(label);
    });

    bloc.appendChild(grille);
    champs.appendChild(bloc);
  });

  listeColonnes.innerHTML = donnees.features
    .map((feature) => `<span class="colonne">${echapperHtml(feature.nom)}</span>`)
    .join("");
}

function valuesDuFormulaire() {
  const values = {};
  donnees.features.forEach((feature) => {
    values[feature.nom] = parseFloat(formulaire.elements.namedItem(feature.nom).value);
  });
  return values;
}

function afficherResultat(data) {
  const lignes = Object.entries(data.probabilites)
    .sort((a, b) => b[1] - a[1])
    .map(([nom, valeur]) => `
      <li class="probabilites__ligne">
        <span class="probabilites__nom">${echapperHtml(nom)}</span>
        <div class="probabilites__barre"><span style="width:${valeur * 100}%"></span></div>
        <span class="probabilites__valeur">${(valeur * 100).toFixed(1)}%</span>
      </li>`)
    .join("");

  const classe = data.est_attaque ? "badge--attack" : "badge--safe";
  const titre = data.est_attaque ? "Attaque détectée" : "Trafic normal";

  resultat.innerHTML = `
    <div class="badge ${classe}">
      <span class="badge__label">${titre}</span>
      <strong>${echapperHtml(data.prediction)}</strong>
    </div>
    <div class="confiance">
      <span>Confiance du modèle</span>
      <strong>${(data.confiance * 100).toFixed(1)}%</strong>
    </div>
    <div class="jauge"><span style="width:${data.confiance * 100}%"></span></div>
    <h3 class="sous-titre">Probabilités par famille</h3>
    <ul class="probabilites">${lignes}</ul>
  `;
}

function afficherErreur(message) {
  resultat.innerHTML = `<div class="erreur">${echapperHtml(message)}</div>`;
}

formulaire.addEventListener("submit", async (evenement) => {
  evenement.preventDefault();
  try {
    const reponse = await fetch("api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ values: valuesDuFormulaire() }),
    });
    const data = await reponse.json();
    if (!reponse.ok) {
      afficherErreur(data.erreur || "Erreur lors de la prédiction.");
      return;
    }
    afficherResultat(data);
  } catch (erreur) {
    afficherErreur("Serveur inaccessible : " + erreur.message);
  }
});

boutonDefaut.addEventListener("click", () => {
  donnees.features.forEach((feature) => {
    formulaire.elements.namedItem(feature.nom).value = feature.defaut;
  });
});

document.getElementById("effacer").addEventListener("click", () => {
  donnees.features.forEach((feature) => {
    formulaire.elements.namedItem(feature.nom).value = "";
  });
  resultat.innerHTML = `
    <div class="vide">
      <div class="vide__icone" aria-hidden="true"></div>
      <p>En attente d'un flux…</p>
      <span>Lancez une analyse pour voir la prédiction.</span>
    </div>`;
});

/* ---------------------------------------------------------
   Onglets saisie manuelle / import
   --------------------------------------------------------- */
function positionnerIndicateurMode() {
  const actif = document.querySelector(".mode--actif");
  if (!actif || !indicateurMode) return;
  indicateurMode.style.width = `${actif.offsetWidth}px`;
  indicateurMode.style.height = `${actif.offsetHeight}px`;
  indicateurMode.style.transform =
    `translate(${actif.offsetLeft}px, ${actif.offsetTop}px)`;
}

function basculerMode(mode) {
  onglets.forEach((onglet) => {
    const actif = onglet.dataset.mode === mode;
    onglet.classList.toggle("mode--actif", actif);
    onglet.setAttribute("aria-selected", String(actif));
  });
  panneauManuel.hidden = mode !== "manuel";
  panneauImport.hidden = mode !== "import";
  boutonDefaut.hidden = mode !== "manuel";
  positionnerIndicateurMode();
}

onglets.forEach((onglet) => {
  onglet.addEventListener("click", () => basculerMode(onglet.dataset.mode));
});

positionnerIndicateurMode();
requestAnimationFrame(() => modesConteneur.classList.add("modes--pret"));
window.addEventListener("resize", positionnerIndicateurMode);

/* ---------------------------------------------------------
   Import CSV / Google Sheets
   --------------------------------------------------------- */
function afficherMessageImport(message, type = "erreur") {
  messageImport.hidden = false;
  messageImport.className = "import-message import-message--" + type;
  messageImport.textContent = message;
}

function masquerMessageImport() {
  messageImport.hidden = true;
  messageImport.textContent = "";
}

function selectionnerFichier(fichier) {
  if (!fichier) return;
  fichierCsv = fichier;
  const taille = (fichier.size / 1024).toFixed(1);
  nomFichier.textContent = `${fichier.name} · ${taille} Ko`;
  depotCsv.classList.add("depot--actif");
  masquerMessageImport();
}

inputFichier.addEventListener("change", () => {
  selectionnerFichier(inputFichier.files[0]);
});

["dragenter", "dragover"].forEach((type) => {
  depotCsv.addEventListener(type, (evenement) => {
    evenement.preventDefault();
    evenement.stopPropagation();
    depotCsv.classList.add("depot--survol");
  });
});

["dragleave", "drop"].forEach((type) => {
  depotCsv.addEventListener(type, (evenement) => {
    evenement.preventDefault();
    evenement.stopPropagation();
    depotCsv.classList.remove("depot--survol");
  });
});

depotCsv.addEventListener("drop", (evenement) => {
  const fichiers = evenement.dataTransfer && evenement.dataTransfer.files;
  if (fichiers && fichiers.length) selectionnerFichier(fichiers[0]);
});

boutonTelechargerModele.addEventListener("click", () => {
  if (!donnees) {
    afficherMessageImport("Les variables ne sont pas encore chargées.", "info");
    return;
  }
  const entetes = donnees.features.map((feature) => feature.nom);
  const valeurs = donnees.features.map((feature) => feature.defaut);
  const contenu = [entetes, valeurs]
    .map((ligne) => ligne.map(echapperCsv).join(","))
    .join("\r\n") + "\r\n";
  const blob = new Blob(["\ufeff" + contenu], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const lien = document.createElement("a");
  lien.href = url;
  lien.download = "modele_flux_ids.csv";
  document.body.appendChild(lien);
  lien.click();
  lien.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

function afficherChargementLot(source, detail) {
  carteLot.hidden = false;
  lotChargement.hidden = false;
  lotContenu.hidden = true;
  boutonFermerLot.hidden = true;
  lotSource.textContent = source;
  lotChargementTitre.textContent = "Analyse en cours…";
  lotChargementDetail.textContent = detail || "Patientez quelques instants.";
  carteLot.scrollIntoView({ behavior: "smooth", block: "start" });
}

function afficherResultatsLot(data) {
  carteLot.hidden = false;
  lotChargement.hidden = true;
  lotContenu.hidden = false;
  boutonFermerLot.hidden = false;
  lotSource.textContent = `${data.source} · ${data.total} flux analysé(s)`;

  const tauxAttaques = data.total
    ? ((data.nb_attaques / data.total) * 100).toFixed(1)
    : "0.0";

  lotStats.innerHTML = `
    <div class="stat">
      <span class="stat__label">Flux analysés</span>
      <span class="stat__valeur">${data.total}</span>
    </div>
    <div class="stat stat--attaque">
      <span class="stat__label">Attaques détectées</span>
      <span class="stat__valeur">${data.nb_attaques}</span>
    </div>
    <div class="stat stat--sain">
      <span class="stat__label">Trafic normal</span>
      <span class="stat__valeur">${data.nb_benign}</span>
    </div>
    <div class="stat">
      <span class="stat__label">Taux d'attaque</span>
      <span class="stat__valeur">${tauxAttaques} %</span>
    </div>`;

  const maxDistribution = Math.max(
    1,
    ...data.distribution.map((item) => item.nombre)
  );
  lotDistribution.innerHTML = `
    <h3 class="sous-titre">Répartition des familles prédites</h3>
    <ul class="probabilites">
      ${data.distribution.map((item) => `
        <li class="probabilites__ligne">
          <span class="probabilites__nom">${echapperHtml(item.famille)}</span>
          <div class="probabilites__barre">
            <span style="width:${((item.nombre / maxDistribution) * 100).toFixed(1)}%"></span>
          </div>
          <span class="probabilites__valeur">${item.nombre}</span>
        </li>`).join("")}
    </ul>`;

  const avertissements = [];
  if (data.tronque) {
    avertissements.push(
      `Seules les ${data.total} premières lignes ont été analysées (${data.lignes_ignorees} ligne(s) ignorée(s)).`
    );
  }
  if (data.nb_imputees > 0) {
    avertissements.push(
      `${data.nb_imputees} valeur(s) manquante(s) ou non numérique(s) ont été remplacées par les médianes apprises.`
    );
  }
  lotAvertissements.hidden = avertissements.length === 0;
  lotAvertissements.innerHTML = avertissements
    .map((texte) => `<div class="lot-avertissement">${echapperHtml(texte)}</div>`)
    .join("");

  lotCorps.innerHTML = data.resultats.map((ligne, index) => {
    const statutClasse = ligne.est_attaque ? "lot-statut--attaque" : "lot-statut--sain";
    const statutTexte = ligne.est_attaque ? "Attaque" : "Normal";
    const detailId = `lot-detail-${index}`;
    const probabilites = Object.entries(ligne.probabilites)
      .sort((a, b) => b[1] - a[1])
      .map(([nom, valeur]) => `
        <li class="probabilites__ligne">
          <span class="probabilites__nom">${echapperHtml(nom)}</span>
          <div class="probabilites__barre">
            <span style="width:${(valeur * 100).toFixed(1)}%"></span>
          </div>
          <span class="probabilites__valeur">${(valeur * 100).toFixed(1)}%</span>
        </li>`)
      .join("");

    return `
      <tr class="lot-ligne" data-cible="${detailId}" tabindex="0"
          title="Cliquer pour voir les probabilités par famille">
        <td>${ligne.ligne}</td>
        <td class="lot-prediction">
          ${echapperHtml(ligne.prediction)}<span class="lot-chevron">▸</span>
        </td>
        <td><span class="lot-statut ${statutClasse}">${statutTexte}</span></td>
        <td>${(ligne.confiance * 100).toFixed(1)} %</td>
      </tr>
      <tr class="lot-detail" id="${detailId}" hidden>
        <td colspan="4"><ul class="probabilites">${probabilites}</ul></td>
      </tr>`;
  }).join("");

  carteLot.scrollIntoView({ behavior: "smooth", block: "start" });
}

lotCorps.addEventListener("click", (evenement) => {
  const ligne = evenement.target.closest("tr.lot-ligne");
  if (!ligne) return;
  const detail = document.getElementById(ligne.dataset.cible);
  if (!detail) return;
  detail.hidden = !detail.hidden;
  ligne.classList.toggle("lot-ligne--ouverte", !detail.hidden);
});

lotCorps.addEventListener("keydown", (evenement) => {
  if (evenement.key !== "Enter" && evenement.key !== " ") return;
  const ligne = evenement.target.closest("tr.lot-ligne");
  if (!ligne) return;
  evenement.preventDefault();
  ligne.click();
});

boutonFermerLot.addEventListener("click", () => {
  carteLot.hidden = true;
});

async function lancerAnalyseLot(payload, bouton, source, detail) {
  masquerMessageImport();
  boutonAnalyserCsv.disabled = true;
  boutonAnalyserSheets.disabled = true;
  afficherChargementLot(source, detail);

  try {
    const reponse = await fetch("api/predict-batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const texteReponse = await reponse.text();
    let data;
    try {
      data = JSON.parse(texteReponse);
    } catch {
      throw new Error("Réponse invalide du serveur (HTTP " + reponse.status + ").");
    }
    if (!reponse.ok) {
      carteLot.hidden = true;
      lotChargement.hidden = true;
      afficherMessageImport(data.erreur || "Erreur lors de l'analyse par lot.");
      return;
    }
    afficherResultatsLot(data);
  } catch (erreur) {
    carteLot.hidden = true;
    lotChargement.hidden = true;
    afficherMessageImport("Serveur inaccessible : " + erreur.message);
  } finally {
    boutonAnalyserCsv.disabled = false;
    boutonAnalyserSheets.disabled = false;
  }
}

boutonAnalyserCsv.addEventListener("click", async () => {
  if (!fichierCsv) {
    afficherMessageImport("Choisissez d'abord un fichier CSV (ou glissez-déposez-le).");
    return;
  }
  if (fichierCsv.size === 0) {
    afficherMessageImport("Le fichier sélectionné est vide.");
    return;
  }
  if (fichierCsv.size > 5 * 1024 * 1024) {
    afficherMessageImport("Fichier trop volumineux : limite de 5 Mo.");
    return;
  }
  let texte;
  try {
    texte = await fichierCsv.text();
  } catch (erreur) {
    afficherMessageImport("Impossible de lire le fichier : " + erreur.message);
    return;
  }
  lancerAnalyseLot(
    { csv: texte, source: fichierCsv.name },
    boutonAnalyserCsv,
    `Fichier ${fichierCsv.name}`,
    "Lecture et analyse du fichier CSV en cours…"
  );
});

boutonAnalyserSheets.addEventListener("click", () => {
  const url = lienSheets.value.trim();
  if (!url) {
    afficherMessageImport("Collez le lien d'une feuille Google Sheets.");
    return;
  }
  lancerAnalyseLot(
    { google_sheet_url: url },
    boutonAnalyserSheets,
    "Feuille Google Sheets",
    "Récupération et analyse de la feuille en cours…"
  );
});

lienSheets.addEventListener("keydown", (evenement) => {
  if (evenement.key === "Enter") {
    evenement.preventDefault();
    boutonAnalyserSheets.click();
  }
});

chargerFeatures();

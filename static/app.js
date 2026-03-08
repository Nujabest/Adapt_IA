
const map = L.map("map").setView([49.55, 3.45], 15);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);

const codeInseeInput = document.getElementById("code_insee");
const comAbsInput = document.getElementById("com_abs");
const sectionInput = document.getElementById("section");
const numeroInput = document.getElementById("numero");
const btnRecherche = document.getElementById("btn-recherche");
const filtreSirenInput = document.getElementById("filtre_siren");

let parcellesLayer = null;
let parcelleSelectionneeLayer = null;

function supprimerParcelles() {
  if (parcellesLayer) {
    map.removeLayer(parcellesLayer);
    parcellesLayer = null;
  }
}

function supprimerParcelleSelectionnee() {
  if (parcelleSelectionneeLayer) {
    map.removeLayer(parcelleSelectionneeLayer);
    parcelleSelectionneeLayer = null;
  }
}

function ouvrirPopup(latlng, content) {
  L.popup()
    .setLatLng(latlng)
    .setContent(content)
    .openOn(map);
}

function getParcellesStyle(avecSiren) {
  if (avecSiren) {
    return {
      color: "#0066cc",
      weight: 2.5,
      opacity: 1,
      fillOpacity: 0
    };
  }

  return {
    color: "#555",
    weight: 1,
    opacity: 0.9,
    fillOpacity: 0
  };
}

function getParcelleSelectionneeStyle() {
  return {
    color: "#ff0000",
    weight: 3,
    opacity: 1,
    fillColor: "#ff9900",
    fillOpacity: 0.35
  };
}

async function chargerParcellesVisibles() {
  const zoom = map.getZoom();

  if (zoom < 15) {
    supprimerParcelles();
    return;
  }

  const bounds = map.getBounds();
  const xmin = bounds.getWest();
  const ymin = bounds.getSouth();
  const xmax = bounds.getEast();
  const ymax = bounds.getNorth();
  const filtreSiren = filtreSirenInput.checked;

  try {
    const response = await fetch(
      `/parcelles?xmin=${xmin}&ymin=${ymin}&xmax=${xmax}&ymax=${ymax}&avec_siren=${filtreSiren}`
    );

    if (!response.ok) {
      throw new Error(`Erreur HTTP ${response.status}`);
    }

    const data = await response.json();

    supprimerParcelles();

    parcellesLayer = L.geoJSON(data, {
      style: function () {
        return getParcellesStyle(filtreSiren);
      }
    }).addTo(map);

  } catch (error) {
    console.error("Erreur chargement parcelles :", error);
  }
}

function construireBlocEntreprise(data) {
  if (!data.sirene_infos) {
    return "";
  }

  return `
    <br><b>Entreprise</b><br>
    Propriétaire : ${data.sirene_infos.denomination ?? ""}<br>
    Catégorie juridique : ${data.sirene_infos.categorie_juridique ?? ""}<br>
    Activité : ${data.sirene_infos.activite ?? ""}<br>
    Date de création : ${data.sirene_infos.date_creation ?? ""}<br>
    Catégorie entreprise : ${data.sirene_infos.categorie_entreprise ?? ""}<br>
  `;
}

function afficherParcelleSelectionnee(data) {
  supprimerParcelleSelectionnee();

  parcelleSelectionneeLayer = L.geoJSON(data.geometry, {
    style: getParcelleSelectionneeStyle
  }).addTo(map);

  map.fitBounds(parcelleSelectionneeLayer.getBounds());

  const center = parcelleSelectionneeLayer.getBounds().getCenter();
  const entrepriseBloc = construireBlocEntreprise(data);

  ouvrirPopup(center, `
    <b>Parcelle</b><br>
    Commune : ${data.commune}<br>
    Code INSEE : ${data.code_insee}<br>
    COM_ABS : ${data.com_abs ?? ""}<br>
    Section : ${data.section}<br>
    Numéro : ${data.numero}<br>
    Contenance : ${data.contenance}<br>
    SIREN : ${data.siren ?? "Aucun"}
    ${entrepriseBloc}
  `);
}

async function chargerParcelleAuClic(e) {
  const lat = e.latlng.lat;
  const lon = e.latlng.lng;

  try {
    const response = await fetch(`/parcelle?lon=${lon}&lat=${lat}`);

    if (!response.ok) {
      throw new Error(`Erreur HTTP ${response.status}`);
    }

    const data = await response.json();

    if (!data.found) {
      supprimerParcelleSelectionnee();
      ouvrirPopup([lat, lon], "Aucune parcelle trouvée");
      return;
    }

    afficherParcelleSelectionnee(data);

  } catch (error) {
    console.error("Erreur clic parcelle :", error);
    ouvrirPopup([lat, lon], "Erreur lors de l'appel API");
  }
}

async function rechercherParcelle() {
  const codeInsee = codeInseeInput.value.trim();
  const comAbs = comAbsInput.value.trim();
  const section = sectionInput.value.trim();
  const numero = numeroInput.value.trim();

  if (!codeInsee || !section || !numero) {
    alert("Renseigne code INSEE, section et numéro.");
    return;
  }

  let url =
    `/recherche-parcelle?code_insee=${encodeURIComponent(codeInsee)}` +
    `&section=${encodeURIComponent(section)}` +
    `&numero=${encodeURIComponent(numero)}`;

  if (comAbs) {
    url += `&com_abs=${encodeURIComponent(comAbs)}`;
  }

  try {
    const response = await fetch(url);

    if (!response.ok) {
      throw new Error(`Erreur HTTP ${response.status}`);
    }

    const data = await response.json();

    if (!data.found) {
      alert("Parcelle introuvable.");
      return;
    }

    afficherParcelleSelectionnee(data);

  } catch (error) {
    console.error("Erreur recherche parcelle :", error);
    alert("Erreur lors de la recherche.");
  }
}

btnRecherche.addEventListener("click", rechercherParcelle);

numeroInput.addEventListener("keydown", function (e) {
  if (e.key === "Enter") {
    rechercherParcelle();
  }
});

filtreSirenInput.addEventListener("change", chargerParcellesVisibles);

map.on("click", chargerParcelleAuClic);
map.on("moveend", chargerParcellesVisibles);
map.on("zoomend", chargerParcellesVisibles);

chargerParcellesVisibles();
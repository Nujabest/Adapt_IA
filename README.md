# EXO Adapt_IA

## Présentation

Cette application permet d'afficher les **parcelles cadastrales du département de l’Aisne** sur un fond de carte **OpenStreetMap (OSM)**.

L'utilisateur peut sélectionner une parcelle :

- en cliquant directement sur la carte ;
- via une recherche par :
  - **code INSEE de la commune** ;
  - **section cadastrale** ;
  - **numéro de parcelle** ;
  - **code INSEE de la commune absorbée** (optionnel).

Une fois la parcelle sélectionnée, l’application permet de consulter certaines **informations associées au propriétaire** lorsque celui-ci est une **personne morale**, via son **numéro SIREN**.



## Données utilisées

- **Parcelles cadastrales (département de l’Aisne)**  
  Données issues du **PCI Express** de l’IGN :  
  https://geoservices.ign.fr/parcellaire-express-pci

- **Correspondance parcelles → SIREN (personnes morales uniquement)**  
  Données provenant du jeu de données :  
  https://www.data.gouv.fr/datasets/fichiers-des-locaux-et-des-parcelles-des-personnes-morales

- **Informations sur les entreprises (SIREN)**  
  Les informations associées aux entreprises sont récupérées via l’**API Sirene de l’INSEE** :  
  https://portail-api.insee.fr/catalog/api/2ba0e549-5587-3ef1-9082-99cd865de66f?aq=ALL



## Prérequis

Avant d’installer le projet, assurez-vous de disposer des éléments suivants :

- **Python 3.10 ou une version plus récente**
- **PostgreSQL** avec l’extension **PostGIS**
- Une **clé API Sirene (INSEE)**

Pour obtenir une clé API Sirene, consultez la documentation officielle :  
https://portail-api.insee.fr/catalog/api/2ba0e549-5587-3ef1-9082-99cd865de66f/doc?page=85c5657d-b1a1-4466-8565-7db1a194667b#usage-de-la-cl%C3%A9-dapi-pour-requ%C3%AAter-lapi-sirene



## Installation et lancement du projet

### 1. Télécharger la base de données

Télécharger la base de données à l’adresse suivante :  
https://drive.google.com/file/d/1FmOV0_xx3P-55fLUdKnq999j-USP5sfm/view?usp=sharing



### 2. Créer la base de données

Dans **pgAdmin** :

1. Créer une nouvelle base de données (ex : `nom_base`)
2. Restaurer la base téléchargée dans cette base.



### 3. Cloner le dépôt

Cloner le repository puis ouvrir le projet dans **VS Code** :

```bash
git clone <url-du-repo>
cd <nom-du-repo>
```



### 4. Créer le fichier `.env`

Créer un fichier `.env` à la **racine du projet** :

```bash
DB_NAME="nom_base"
DB_USER=postgres
DB_PASSWORD=mot_de_passe_postgres
DB_HOST=localhost
DB_PORT=5432
INSEE_API_KEY=cle_api_sirene
```


### 5. Créer un environnement virtuel

macOS / Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows :

```bash
python -m venv .venv
.venv\Scripts\activate
```


### 6. Installer les dépendances
```bash
pip install -r requirements.txt
```


### 7. Lancer l'application
```bash
uvicorn main:app --reload
```

Puis ouvrir dans votre navigateur :

http://127.0.0.1:8000

## Utilisation

### Consultation d’une parcelle

Il est possible de **cliquer sur une parcelle** pour afficher les informations associées.

Si le propriétaire est une **personne morale**, l’application affiche aussi des informations obtenues via l’**API Sirene de l’INSEE**.

### Recherche d’une parcelle

Il est possible de rechercher une parcelle en fournissant :

- le **code INSEE de la commune**
- la **section cadastrale**
- le **numéro de parcelle**

Les **trois paramètres sont obligatoires**. Si l’un d’eux est manquant, la recherche ne fonctionne pas.

Dans certains cas, plusieurs parcelles peuvent partager les mêmes valeurs (**code INSEE, section, numéro**).  
Cela peut se produire lorsqu’une **commune a été absorbée par une autre**.

Dans ce cas, il est possible de préciser le **code INSEE de la commune absorbée** :

- si le champ est **laissé vide**, la valeur **000** est utilisée par défaut
- cela correspond à la **commune actuelle (non absorbée)**

### Filtrage des parcelles

Il est possible de filtrer l'affichage afin de ne montrer que les **parcelles associées à un numéro SIREN**.

Pour cela, il suffit d’activer l’option **"Parcelles avec SIREN"**.



## Améliorations possibles

- affichage progressif des niveaux géographiques selon le zoom  
  (département → commune → section → parcelle)
- mise en surbrillance des parcelles au survol de la souris
- possibilité de rechercher une parcelle via un numéro SIREN
- affichage de toutes les parcelles appartenant à un même propriétaire
- enrichissement des informations récupérées via l’API Sirene


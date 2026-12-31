<!-- =============================================================================
HYDRA-UMC-COGNITIVE-NODE - Cognitive AI node (Hailo-10)
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-COGNITIVE-NODE banner" width="100%">
</p>

# 🧠 HYDRA-UMC-COGNITIVE-NODE

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | 🇫🇷 <b>Français</b> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🤖 Nœud d'IA Edge pour Raisonnement Sémantique & GenAI (Hailo-10 + Raspberry Pi CM5)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Hardware-CM5%20%2B%20Hailo--10-orange.svg" alt="Hardware">
  <img src="https://img.shields.io/badge/GenAI-Local%20LLM%20%2F%20VLA-blueviolet.svg" alt="GenAI">
  <img src="https://img.shields.io/badge/Tests-565%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.2.6-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Vérification d'honnêteté - ce qui fonctionne réellement aujourd'hui :** la vérification de disponibilité de la famille et son schéma JSON versionné (`family.py`, `manifest.py`, `models.py`) ainsi que la surface HTTP simple de la stdlib (`api.py`) sont réels et couverts par 565 tests qui passent (`pytest tests/` - `test_manifest.py`, `test_models.py`, `test_family.py`, `test_api.py`, `test_cli.py`). Ce nœud n'exécute lui-même aucun modèle : « Exécution locale de LLM », « Intégration VLA » et « Traitement des commandes vocales » dans les fonctionnalités clés ci-dessous sont explicitement marquées `(planifié)` - il n'y a aucun code de runtime Hailo-10 dans ce dépôt. `docker-compose.yml` référence désormais un vrai Dockerfile pour les 4 enfants, mais il n'a jamais réellement été exécuté comme une seule pile dans cet environnement de développement (aucun runtime Docker disponible ici) - le mappage commande/port de chaque Dockerfile a été vérifié à la main par rapport à ce que l'unité systemd propre de chaque enfant exécute déjà sur la vraie CM5, non vérifié en direct. Voir `CHANGELOG.md` pour ce qui a été exactement livré jusqu'à présent.

> **État de la sûreté et de la cybersécurité :** cet écosystème n'est pas un système de sécurité certifié. Il n'existe pas encore de chaîne d'E-STOP matérielle, ni de limites ou de verrouillages imposés par le firmware; des commandes de mouvement n'ont déplacé de vraies machines que sur une imprimante 3D et une machine de placement (pick and place), pas sur une CNC ni un laser, et aucun arrêt ici n'est une fonction de sécurité ; les images de firmware sont contrôlées par CRC-32 et une signature Ed25519, et une compilation de version refuse les clés de développement publiées (les chargeurs d'URTC derrière le relais n'utilisent plus de clé partagée : la carte principale vérifie un enregistrement Ed25519 contre une table de clés publiques, et une carte d'extension n'installe une image que si la carte principale lui a confirmé cette image exacte) ; TLS et TLS mutuel sont optionnels et désactivés par défaut ; aucune carte propre n'a encore été assemblée ni testée. Lisez la [base de sécurité](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) et le [modèle de menaces](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) avant de vous fier à une affirmation d'ici pour la sécurité d'une personne.

---

## 📋 En un coup d'œil

| | |
|---|---|
| Version | `0.2.6` |
| Maturité | Fonctionnel |
| Tests | 565 (`python -m pytest -q tests`) |
| Technologie | Python / CM5 / Hailo-10 |
| Cible | Le Raspberry Pi CM5 d'une cellule HYDRA-UMC |
| Sur matériel réel | Simulé seulement : testé avec des émulateurs, des doubles de test ou des simulateurs ; aucune exécution sur du matériel réel n'est consignée pour cette version |

**Aller à :** [Présentation](#-présentation) · [Architecture](#-architecture) · [Fonctionnalités](#-fonctionnalités) · [Sécurité et protection](#-sécurité-et-protection) · [Interfaces](#-interfaces) · [Configuration](#-configuration) · [Démarrage rapide](#-démarrage-rapide) · [Tests](#-tests) · [Dépannage](#-dépannage) · [Structure du dépôt](#-structure-du-dépôt) · [Projets liés](#-projets-liés)

## 🚦 État du projet

Chaque ligne est une partie de ce dépôt et le feu dit où elle en est aujourd'hui. Elle est écrite d'après ce que le dépôt peut montrer (tests, compilations, exécutions), pas d'après ce qui est prévu.

🟢 Fait et vérifié · 🟡 Fonctionne, avec des limites connues · 🟠 À moitié fait ou pas encore vérifié · 🔴 Pas fait ou ne fonctionne pas

| Domaine | État | Ce que cela veut dire ici |
|---|---|---|
| Logiciel | 🟡 | Fonctionne pour son usage principal ; la vérification d'honnêteté de ce README liste ce qui manque encore |
| Tests | 🟢 | 565 tests automatiques, exécutés à chaque modification |
| Matériel réel | 🟠 | Simulé seulement : testé avec des émulateurs, des doubles de test ou des simulateurs ; aucune exécution sur du matériel réel n'est consignée pour cette version |
| Interface et protocoles | 🟡 | Les routes ou les messages proposés sont documentés et testés avec un client ; tous les clients ne les ont pas encore utilisés |
| Intégration | 🟠 | Ses messages et ses routes sont vérifiés par rapport aux contrats partagés du SDK ; il n'a pas fonctionné avec l'équipement réel |
| Sécurité | 🟡 | Le contrôle d'accès, les limites d'entrée ou les signatures sont implémentés et testés sur un ordinateur ; personne hors du projet ne les a relus |
| Déploiement | 🟡 | Installé comme service sur le banc d'essai CM5 avec son installeur et son unité ; redémarré à chaque mise à jour |
| Exploitation | 🟡 | Expose /metrics au format texte de Prometheus avec un résumé de santé ; pas encore relié à un tableau de supervision |
| Mises à jour | 🟡 | Mis à jour par HYDRA-UMC-UPDATER (trains signés, sauvegardes et retour arrière testés sur un ordinateur) |
| Documentation | 🟢 | README en huit langues, vérifié par rapport au manifeste à chaque modification |

## 🎯 Présentation

**HYDRA-UMC-COGNITIVE-NODE** sert de « lobe frontal » de l'écosystème HYDRA-UMC. Propulsé par le NPU Hailo-10 (40 TOPS), il permet un raisonnement sémantique complexe, une compréhension du langage naturel et une planification de tâches vision-language-action (VLA) directement à la périphérie (edge).

Il transforme les instructions humaines de haut niveau en séquences robotiques logiques, gérant la récupération d'erreurs et l'optimisation des missions sans dépendance au cloud.

## 🧩 Rôle dans HYDRA-UMC

**HYDRA-UMC-COGNITIVE-NODE** est le point d'intégration de la famille cognitive Hailo-10. Aujourd'hui son vrai travail est un contrôle de préparation : il lit le manifeste des quatre enfants (VLA-ENGINE, VOICE-UI, SEMANTIC-PLANNER, DOCS-QA), regarde le dossier partagé des poids de modèles et, sur demande, interroge chaque enfant en HTTP. Ce n'est pas un moteur de raisonnement.

> **Plateforme :** là où ce README dit CM5, il s'agit du banc pilote qui fonctionne aujourd'hui ; la plateforme visée par HYDRA-UMC est un NVIDIA Jetson Orin NX 16 Go, une conception ni construite ni testée.

## 🏛️ Architecture

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-COGNITIVE-NODE architecture" width="100%">
</p>

<details>
<summary>Version texte du diagramme (Mermaid)</summary>

```mermaid
flowchart TB
    INPUT["Entrée vocale / textuelle"] --> VOICE["VOICE-UI (STT)"]
    VOICE --> PLANNER["SEMANTIC-PLANNER (LLM)"]
    VIS["Données du nœud Vision"] --> VLA["VLA-ENGINE"]
    VLA --> PLANNER
    PLANNER --> ORCH["HYDRA-ORCHESTRATOR"]
    DOCS["Manuels techniques"] --> RAG["DOCS-QA (RAG)"]
    RAG --> PLANNER
```

</details>

**Pourquoi il est construit ainsi**

Ce dépôt est le **point parent/d'intégration** de la famille Cognitive AI
Node. Il n'exécute aucun modèle lui-même - il détient les ressources
partagées et le câblage qui permettent à ses quatre enfants d'agir comme
une seule unité cognitive sur la même carte physique :

* **Pourquoi ce nœud n'a pas de matériel/firmware propre.** Contrairement
  au firmware au niveau de la carte mère HYDRA-UMC, ce nœud fonctionne
  entièrement sur un module Raspberry Pi CM5 + Hailo-10 M.2 déjà
  existant - il n'y a aucun PCB ou microcontrôleur propre à concevoir
  ici, donc les dossiers `hardware/`/`firmware/` ont été supprimés
  plutôt que laissés vides.
* **Pourquoi `os/` et `models/` ne vivent que dans le parent.** L'image
  HydraOS et les poids LLM/VLA quantifiés sont des ressources partagées
  au niveau de la carte - garder une seule copie dans le parent et la
  monter en lecture seule dans chaque conteneur enfant (voir
  `docker-compose.yml`) évite quatre copies divergentes de poids de
  plusieurs gigaoctets.
* **Pourquoi une structure `src/`.** Sépare le paquet installable
  (`hydra_umc_cognitive_node`) de l'outillage à la racine du dépôt
  (`bump_version.py`, `docker-compose.yml`), conformément au reste des
  projets Python de l'écosystème.
* **Pourquoi le point d'entrée se contente d'afficher
  identité/version/rôle aujourd'hui.** C'est l'étape d'échafaudage :
  prouver que le paquet s'installe, se compile et s'importe correctement
  - sur la version Python cible réelle - est un prérequis avant d'ajouter
  une vraie logique d'orchestration LLM/VLA/vocale, et isole ce travail
  ultérieur des préoccupations d'empaquetage.
* **Pourquoi `docker-compose.yml` documente le contrat d'intégration, pas
  seulement le câblage des images.** Décider quel service dépend de quel
  autre et quels montages de périphérique/volume chacun nécessite a été
  écrit avant qu'aucun enfant n'ait de Dockerfile - évitant que cette
  forme soit inventée plus tard de manière improvisée. Les 4 enfants
  (VLA-Engine, Voice-UI, Semantic-Planner, Docs-QA) ont maintenant chacun
  leur propre vrai Dockerfile, comblant un vrai manque -
  `docker compose up` construit et exécute la vraie chose.
* **Comment cela s'intègre dans le reste de l'écosystème.** Ce nœud se
  situe une couche au-dessus de la perception (HYDRA-UMC-VISION-NODE,
  Hailo-8) et une couche en dessous de l'orchestration de mission
  (HYDRA-UMC-ORCHESTRATOR) : il transforme les instructions vocales/
  textuelles et les détections en décisions sémantiques, que
  l'orchestrateur transforme ensuite en commandes physiques pour les
  robots.
* **Pourquoi `family-status` lit le manifeste propre de chaque enfant
  plutôt qu'une liste tenue à la main.** `hydra-umc.project.json` est déjà
  la source unique de vérité en laquelle le tableau de bord et l'updater
  de tout l'écosystème ont confiance -
  une seconde liste ici dériverait dès qu'un enfant changerait réellement
  de maturité sans que personne ne pense à la mettre à jour.
* **Pourquoi un enfant sans checkout local est un « non trouvé » réel et
  honnête, pas une erreur.** Un hub d'intégration ne sait réellement pas
  si un développeur a cloné localement les quatre enfants -
  `manifest.py` renvoie `None` pour chaque échec réel (dépôt absent,
  manifeste absent, JSON malformé) afin que `family-status` le signale
  clairement plutôt que de planter.
* **Pourquoi les lectures de manifeste d'un frère sont plafonnées à
  64 Kio.** Chaque manifeste réel de cet écosystème pèse de quelques
  centaines d'octets à quelques Kio - un checkout corrompu ou malveillant
  dont le manifeste aurait été remplacé par un fichier surdimensionné ne
  doit jamais faire charger en mémoire une quantité illimitée de données
  par un simple contrôle de disponibilité de routine. Il se dégrade en
  `None`, comme tout autre manifeste malformé.
* **Pourquoi `family-status` signale `models/` alors que ce nœud
  n'exécute lui-même aucun modèle.** « Les dépôts frères sont clonés »
  et « les poids partagés dont ils auraient besoin sont réellement
  présents » sont deux faits réels distincts - `check_shared_models()`
  de `models.py` vérifie honnêtement le second (vide mais présent compte
  comme manquant) plutôt que de laisser un opérateur présumer de la
  disponibilité à partir de la seule présence des enfants.

## 🖼️ Captures d'écran

Capturées sur un banc d'essai avec des données d'exemple fictives et sans installation réelle derrière.

<p align="center">
  <img src="images/screenshots/family.png" alt="État de la famille" width="100%">
</p>

<p align="center"><em>`family-status` lit les quatre services du nœud et indique leur version et leur maturité.</em></p>

## ✨ Fonctionnalités

* 🧠 **Exécution de LLM locale :** Inférence accélérée matériellement pour les modèles quantifiés (Llama/Mistral). *(prévu - nécessite le vrai runtime de modèles Hailo-10)*
* 👁️ **Intégration VLA :** Modèles Vision-Language-Action pour une exécution intuitive des tâches. *(prévu)*
* 🎙️ **Traitement des commandes vocales :** STT/TTS en temps réel pour l'interaction homme-robot. *(prévu)*
* 🛡️ **Priorité à la confidentialité :** Traitement 100 % hors ligne de toutes les tâches cognitives. *(vrai par conception une fois ce qui précède en place - rien ici n'appelle un réseau aujourd'hui)*
* 🧩 **Hub d'intégration (v0) :** Détient l'image HydraOS partagée et les poids
* 🔑 **Jeton bearer optionnel et limite de requêtes simultanées :** `serve --token-file` exige le jeton pour toute route sauf le chemin de santé `GET /stats` (désactivé par défaut ; lier une adresse non loopback sans jeton est signalé), et `--max-threads` borne les requêtes traitées en même temps, une de plus recevant aussitôt `503`. Le code est le `http_common.py` canonique du SDK, partagé avec les autres services Python.
  de modèles quantifiés consommés par ses 4 enfants, et les relie entre
  eux comme des services frères dans un seul `docker-compose.yml`. Le
  vrai contrôle `family-status` lit le manifeste réel de chaque enfant
  pour signaler présence/version/maturité. *(implémenté comme un vrai
  contrôle de disponibilité - voir BUILD ET EXÉCUTION ci-dessous)*
* 🔒 **Schéma de statut versionné + lectures de manifeste à ressources limitées :** `family-status --json` affiche un résultat réel, versionné et lisible par machine ; tout manifeste d'un frère dépassant 64 Kio (un checkout corrompu ou malveillant) se dégrade en « non trouvé » plutôt que d'être lu sans limite. *(implémenté)*
* 🩺 **Santé des enfants en marche, étiquettes d'image et poids dans le conteneur du moteur :** `family-status --probe` (ou `GET /family-status?probe=1`) demande aussi à chaque enfant en marche sa santé, sur la route que déclare son propre manifeste (`/stats` sinon), et rapporte s'il a répondu, avec quel statut et à quelle vitesse, et ce que l'enfant dit de lui-même ; il sort avec un code non nul quand l'un d'eux ne va pas bien. L'emplacement des enfants est fixé au démarrage du nœud : leurs ports de bouclage par défaut, ou `HYDRA_UMC_COGNITIVE_NODE_CHILD_URLS` (comme le fichier compose le fixe dans la pile). Les images du fichier compose portent l'étiquette `HYDRA_UMC_<NOM>_VERSION` (du `.env` ; `family-versions` imprime ces lignes depuis les manifestes) ou `latest`, jamais un numéro inventé, le conteneur vla-engine a maintenant `models/` monté là où le moteur le cherche, et un second workflow vérifie que `docker compose config` se résout toujours. *(essayé avec des services de remplacement, pas avec les vrais enfants ni un Hailo-10)*
* 🪫 **Contrôle de dégradation des poids de modèle partagés :** `family-status` signale honnêtement si le répertoire `models/` propre à ce nœud contient réellement de vrais poids, et pas seulement si les dépôts frères sont clonés. *(implémenté)*
* 📦 **Versionnage compteur kilométrique :** La version de `pyproject.toml` n'est augmentée que par la commande `bump` explicite (`python tools/hydra_project_tool.py bump`, qui exécute `bump_version.py`) - compiler ne la change jamais.
* 🧭 **Politique d'autonomie, désactivée par défaut :** `serve --autonomy-config FICHIER` permet aux services d'IA de demander à ce nœud jusqu'où peut aller une sortie : informer, proposer ou exécuter avec la confirmation d'une personne. Une source absente du fichier ne peut qu'informer, chaque décision est écrite dans un journal d'audit chaîné par SHA-256, et si l'audit ne peut pas être écrit, aucune décision n'est donnée. Avec une adresse hors boucle locale, le jeton bearer est exigé. *(essayé avec des requêtes de services simulés)*
* ⏱️ **Budget de l'accélérateur, désactivé par défaut :** `serve --npu-config FICHIER` répartit le Hailo-10 entre le moteur VLA, la reconnaissance vocale et le modèle de langage avec des baux qui expirent, une file ordonnée par priorité et une attente maximale par consommateur, via `POST /npu/acquire` et `POST /npu/release`. *(essayé avec des threads qui tiennent lieu de services ; aucun Hailo-10 n'était disponible, donc aucun périphérique n'est ouvert)*
* 📡 **La famille sur un sujet MQTT retenu, désactivé par défaut :** `serve --mqtt-config FICHIER` publie l'état de préparation des enfants sur `hydra/cognitive/family` quand il change (et de temps en temps), et `{"online": false}` à l'arrêt du nœud, si bien que le Studio et les téléphones n'ont pas à interroger. La charge ne nomme aucun chemin. Un broker hors de cette machine exige TLS ou un choix délibéré de texte clair. *(essayé contre un broker simulé)*
* 🩺 **Un `GET /health` uniforme, fermé par défaut :** `serve --health-open` (ou `HYDRA_UMC_COGNITIVE_NODE_HEALTH_OPEN=1`) fait répondre le service à `GET /health` par `{"status": "ok", "service": ..., "version": ...}`, le même corps dans chaque service de la famille ; sans l'interrupteur la route répond `404` comme une route inexistante. Un appelant hors loopback doit présenter le jeton bearer du service, et le corps ne contient ni chemin, ni configuration, ni secret.
* 🪪 **L'identité de HYDRA-UMC-SERVER, désactivée par défaut :** `serve --identity-key-file FICHIER` (ou `HYDRA_UMC_COGNITIVE_NODE_IDENTITY_KEY_FILE=FICHIER`) fait accepter au service le jeton signé que le serveur émet à la connexion, en plus de son propre jeton : un lecteur peut consulter mais pas modifier, et une requête sans justificatif est refusée même en loopback. Sans l'interrupteur, rien ne change.
* 🧮 **Versions minimales des enfants, désactivées par défaut :** `HYDRA_UMC_FAMILY_MINIMUMS=FICHIER` désigne un fichier JSON de paires `"HYDRA-UMC-VOICE-UI": "0.2.0"` ; `family-status` ajoute alors `minimum_version` et `compatible` à chaque enfant et `all_children_compatible` à la réponse, et un enfant plus ancien que son minimum est signalé comme non compatible. Sans fichier, rien n'est jugé. *(implémenté)*

## 🔒 Sécurité et protection

| Menace | Défense | Où |
|---|---|---|
| Un manifeste énorme ou hostile, un dossier de modèles énorme | Le manifeste d'un dépôt frère est lu jusqu'à 64 KiB ; le dossier de modèles est inspecté sur 20 000 fichiers au plus et seuls les suffixes de poids `.bin .gguf .har .hef .onnx .safetensors .tflite` comptent | `manifest.py`, `models.py` |
| Un enfant qui répond n'importe quoi ou se bloque | La sonde attend 2 secondes au plus et lit 64 KiB au plus ; le chemin de santé d'un manifeste n'est accepté que s'il commence par `/`, fait moins de 128 caractères et n'a pas d'espaces, sinon on utilise `/stats` | `probe.py` |
| Exposition au réseau | L'interface HTTP est en lecture seule et écoute sur `127.0.0.1:8096` par défaut ; elle parcourt l'espace de travail fixé au démarrage et répond `400` à une requête qui tente d'en choisir un autre. Elle n'a pas de jeton : savoir si elle en a besoin reste ouvert | `api.py`, `main.py` |

**Ce qu'il ne fait jamais :** ce n'est pas un moteur de raisonnement : aucun modèle ne tourne dans ce dépôt, et il n'écrit rien chez les enfants.

## 🔌 Interfaces

`family-status [--workspace DIR] [--models-dir DIR] [--probe] [--json]` et `serve [--addr 127.0.0.1] [--port 8096] [--workspace DIR] [--models-dir DIR]`. Les ports par défaut des enfants sont VLA-ENGINE 8098, VOICE-UI 8091, SEMANTIC-PLANNER 8109 et DOCS-QA 8110.

`serve` exécute cette même vérification `family-status` sous la forme
d'un petit `http.server` de la bibliothèque standard, au lieu d'un appel
CLI ponctuel - c'est la commande que l'unit systemd
`hydra-umc-cognitive-node.service` du CM5 est configurée pour exécuter :

```bash
./run.sh serve --addr 127.0.0.1 --port 8096
# GET /family-status  -> le même JSON que celui affiché par `family-status --json` ci-dessus
# GET /stats          -> { "status": "ok" }
```

`GET /family-status` parcourt le workspace fixé au démarrage du service (`--workspace`, `--models-dir` ou `HYDRA_UMC_COGNITIVE_NODE_WORKSPACE` / `HYDRA_UMC_COGNITIVE_NODE_MODELS_DIR`) et répond `400` si une requête tente d'en choisir un autre ; tout autre chemin renvoie `404`. Voir la
[Référence CLI](docs/CLI_REFERENCE.md) pour la référence complète des
commandes : chaque option, la sortie réelle capturée de `-h`/`curl`, et
le tableau des codes de sortie.

## ⚙️ Configuration

| Variable | Par défaut | Ce qu'elle définit |
|---|---|---|
| `HYDRA_UMC_COGNITIVE_NODE_WORKSPACE` | le dossier parent de ce dépôt | où se trouvent les dépôts frères |
| `HYDRA_UMC_COGNITIVE_NODE_MODELS_DIR` | `models/` | les poids de modèles partagés |
| `HYDRA_UMC_COGNITIVE_NODE_CHILD_URLS` | les ports par défaut ci-dessus | les URL des enfants pour `--probe` |

## 🚀 Démarrage rapide

Nécessite Python >= 3.10.

```bash
# Linux / macOS / Git Bash
./build.sh   # crée .venv, installe le paquet (éditable), vérifie l'import
./run.sh     # exécute le point d'entrée

# Windows (cmd)
build.bat
run.bat
```

`build.sh`/`build.bat` ne changent jamais la version (seule `python tools/hydra_project_tool.py bump` la fait monter), et
exécutent la vraie suite de tests (`pytest tests/`). Sortie attendue
d'un `run.sh` sans argument :

```text
HYDRA-UMC-COGNITIVE-NODE v0.2.6
Semantic reasoning & GenAI edge node (Hailo-10) - integrates VLA-Engine, Voice-UI, Semantic-Planner and Docs-QA into one cognitive node.
```

Voir `docker-compose.yml` pour savoir comment les quatre services enfants
(VLA-Engine, Voice-UI, Semantic-Planner, Docs-QA) se rattachent à ce
nœud - chacun a maintenant son propre vrai Dockerfile.

La vraie sous-commande `family-status` vérifie les vrais enfants dans un
vrai checkout local :

```bash
./run.sh family-status
./run.sh family-status --workspace /chemin/vers/un/autre/checkout
./run.sh family-status --json

# Windows
run.bat family-status
```

`family-status` signale toujours aussi les poids de modèle partagés
propres à ce nœud - un `models/` réel et vide sur une machine de
développement est honnêtement `MISSING`, jamais ignoré en silence :

```text
Cognitive AI Node family status (workspace: /path/to/workspace):
  HYDRA-UMC-VLA-ENGINE: v0.1.8, maturity=functional, role=service
  ...

Shared model weights: MISSING (.../HYDRA-UMC-COGNITIVE-NODE/models) - this node's own os/models weights have not been provisioned on this machine; children that need them will run in their own honest degraded/no-hardware mode.

All 4 children present.
```

`--json` affiche à la place les mêmes données réelles sous forme d'un
objet versionné et lisible par machine :

```bash
$ ./run.sh family-status --json
{
  "schema_version": "1.0",
  "shared_models": { "present": false, "path": ".../models" },
  "children": [
    { "name": "HYDRA-UMC-VLA-ENGINE", "present": true, "version": "0.1.8", "maturity": "functional", "role": "service" },
    ...
  ],
  "all_children_present": true
}
```

Par défaut, utilise le propre répertoire parent de ce dépôt - la même
disposition que tout checkout réel de cet écosystème utilise déjà (tous
les dépôts en frères sous un même dossier de workspace). Se termine avec
`1` si un vrai enfant manque.

## 🧪 Tests

565 tests automatiques s'exécutent avec `python -m pytest -q tests`. Ils vérifient les manifestes, le dossier de modèles, la sonde, la ligne de commande et l'interface HTTP avec des bancs locaux ; ni matériel ni réseau extérieur.

La CI exécute `HYDRA_UMC_CI=1 python tools/ci_validate.py`, qui vérifie le manifeste, les documents, les huit README et les images.

## 🏗️ Compilation et publication

Il n'y a rien à compiler pour une publication : `build.sh` / `build.bat` créent l'environnement virtuel, installent le paquet en mode éditable et lancent les tests, et `build-test` ne fait que vérifier. Construire ne change jamais la version ; seul `python tools/hydra_project_tool.py bump` la monte, et il fait avancer aussi le journal des modifications. La version du paquet, du manifeste et du journal doit concorder, sinon `ci_validate.py` échoue.

## 🩺 Dépannage

* **`python : commande introuvable` / le build échoue à l'étape 1.**
  Nécessite Python >= 3.10 dans le `PATH`. Sous Windows, installez-le
  depuis [python.org](https://python.org) et cochez "Add to PATH" lors de
  l'installation ; sous Linux/macOS, c'est généralement `python3`.
* **`build.sh` n'arrive pas à activer le venv.** `python3 -m venv .venv`
  place le script d'activation à un emplacement différent selon la
  plateforme : `.venv/bin/activate` sous Linux/macOS,
  `.venv/Scripts/activate` sous Windows (également pour un venv Python
  Windows utilisé depuis Git Bash). `build.sh` vérifie déjà les deux
  chemins - si cela échoue toujours, supprimez `.venv/` et relancez
  `./build.sh` pour le reconstruire entièrement.
* **`pip install -e .` échoue.** Généralement dû à un `.venv/` obsolète.
  Supprimez le dossier `.venv/` et relancez `./build.sh`/`build.bat` pour
  le recréer.
* **`import OK` ne s'affiche jamais.** Signifie que `python -c "import
  hydra_umc_cognitive_node"` a lui-même échoué - relancez avec le venv
  actif pour voir la vraie trace d'erreur (une modification manuelle
  cassée de `pyproject.toml` est la cause habituelle après une fusion
  manuelle).
* **`docker compose up` échoue à démarrer `voice-ui`.** Son conteneur
  refuse d'écouter au-delà de loopback sans un vrai
  `HYDRA_UMC_VOICE_UI_TOKEN` (volontairement - voir le commentaire de
  `docker-compose.yml`) ; définissez-le dans un vrai fichier `.env` ou
  votre gestionnaire de secrets, ne le commitez jamais. Lancer chaque
  service directement avec son propre `run.sh`/`run.bat` pendant le
  développement n'a pas besoin de ce jeton, puisque `--host` y reste sur
  loopback.

## 📂 Structure du dépôt

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-COGNITIVE-NODE" width="100%">
</p>

<details>
<summary>Version texte de l'arborescence</summary>

```text
HYDRA-UMC-COGNITIVE-NODE/
├── src/hydra_umc_cognitive_node/
│   ├── family.py                                état de préparation des quatre services enfants
│   ├── manifest.py                              lit le manifeste d'un dépôt frère
│   ├── models.py                                contrôle le dossier partagé des poids
│   ├── probe.py                                 chaque enfant répond-il en HTTP
│   ├── autonomy.py                              politique d'autonomie et sa chaîne d'audit
│   ├── npu.py                                   budget de l'accélérateur
│   ├── family_mqtt.py                           la famille sur un sujet MQTT retenu
│   └── api.py main.py                           interface HTTP et ligne de commande
├── tests/                                       565 tests
├── docs/                                        la référence de la ligne de commande
├── models/                                      poids de modèles partagés
├── os/                                          notes de la couche OS
├── tools/                                       exécuteur de build et de tests, montée de version, validateur CI, générateurs et vérifications des README et des images
├── images/                                      Bannière et captures du README
├── .github/                                     workflow CI et modèles de tickets
├── pyproject.toml                               métadonnées du paquet et dépendances
├── hydra-umc.project.json                       manifeste : version, maturité, famille
├── CHANGELOG.md                                 ce qui a changé à chaque version
├── build.sh build.bat                           scripts de build (ils ne changent jamais la version)
├── build-test.sh build-test.bat                 scripts de build (ils ne changent jamais la version)
├── test.sh test.bat                             lancent les tests
├── systemd/                                     unité de service pour la CM5
├── docker-compose.yml / Dockerfile              le nœud avec ses quatre enfants
├── bump_version.py / bump_manifest_version.py   montée de version explicite
├── run.sh run.bat                               démarrer le nœud
└── SECURITY.md SUPPORT.md CONTRIBUTING.md CODE_OF_CONDUCT.md LICENSE LICENSE.md
```

</details>

## 🗺️ Feuille de route et limites connues

**Limites connues aujourd'hui**

* **Phase 1 :** Déploiement du moteur VLA et traitement des entrées multimodales sur Hailo-10.
* **Phase 2 :** Intégration du planificateur sémantique avec des modèles de comportement en essaim et une mémoire à long terme.
* **Phase 3 :** Exécution locale à faible latence de l'interface vocale et suppression du bruit industriel.
* **Phase 4 :** Audits de prise de décision autonomes et intégration complète avec Dashboard AI pour le retour « Voir et demander ».

## 🌍 Langues

Ce README et les documents du dépôt existent en huit langues : anglais, espagnol, allemand, français, italien, japonais, chinois et portugais (Portugal). Ils sont écrits ensemble et la CI vérifie que les huit fichiers ont les mêmes sections et les mêmes liens. Ce dépôt n'a ni écran ni catalogue de messages propre, il n'y a donc aucune chaîne d'interface à traduire.

## 🔗 Projets liés

Ce projet fait partie de l'écosystème robotique HYDRA-UMC du même auteur (JuanenRac / Electro Hobby 3D). Bon à savoir, car une demande pourrait en réalité concerner l'un de ceux-ci plutôt que ce dépôt.

**Projets Enfants** — quatre sont des étapes du propre flux cognitif de ce nœud (entrée vocale, décision, action, ancrage) ; le cinquième est une application de maintenance distincte construite sur le même pipeline Hailo-10
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — vrai front-end vocal (VAD + analyseur d'intention) avec un relais Watch borné et soumis à confirmation.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — vraie décomposition de tâches basée sur des règles et récupération sémantique d'erreurs sur les codes d'erreur MCU.
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — vrai encodage/décodage de jetons d'action et génération de trajectoire pour un modèle Vision-Language-Action.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — vraie recherche documentaire TF-IDF (bibliothèque standard uniquement) sur les propres documents Markdown de cet écosystème.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — technicien de maintenance IA local et à portes de politique pour l'écosystème lui-même - observe, diagnostique et propose des corrections ; les deux niveaux de risque les plus élevés ne sont délibérément pas encore implémentés.

**Directement Liés**
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — hub d'intégration avec un vrai contrat de rapport de santé gRPC/Protobuf et une machine à états de mission ; c'est lui qui donne à ce nœud ses propres ordres de mission.
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — hub d'intégration pour le pipeline de vision Hailo-8, avec une vraie vérification de disponibilité matérielle par étape ; la propre couche sémantique de ce nœud consomme ses détections.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — tableau de bord de contrôle web avec visualisation 3D multi-robot en temps réel ; l'une des propres surfaces de contrôle vocal de ce nœud.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interface tactile native pour l'écran tactile DSI 7" embarqué, intégrée directement sur le CM5 ; l'autre propre surface de contrôle vocal de ce nœud.

**Fait Également Partie de l'Écosystème**

*Matériel & Plateforme de Base*
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — la conception de la carte mère du bras robotique : hôte NVIDIA Jetson Orin NX + STM32H757 double cœur (la CM5 reste le banc pilote), destinée à coordonner jusqu'à 8 bras-outils via CAN-OTA/SPI-OTA (firmware à un stade précoce ; aucune carte assemblée pour l'instant).
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — couche produit reproductible sur Raspberry Pi OS pour le CM5 : agent en lecture seule, config/profils validés, provisionnement WiFi de premier contact.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — le contrat JSON-Schema partagé et la barrière logicielle de contrôle des jobs contre laquelle chaque bridge valide ses commandes (pas une fonction de sécurité certifiée).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registre déclaratif et validateur de manifestes d'adaptateur pour les connecteurs de machines externes ; étend la propre idée de contrat du SDK aux machines externes sans remplacer les projets de passerelle industrielle.

*Backend Central & Clients*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — le vrai backend headless (REST/WebSocket) auquel parle réellement chaque client de contrôle.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centre de commande d'essaim de bureau (PySide6) pour plusieurs serveurs à la fois, empaqueté en exécutable autonome.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — application de contrôle Android native avec connexion biométrique et un compagnon Wear OS jumelé.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — application de contrôle iOS/iPadOS (SwiftUI) avec synchronisation WebSocket en temps réel.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — créateur/éditeur graphique de bureau pour URDF qui envoie les modèles terminés vers le propre catalogue de STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — éditeur de bureau de modèles STL, transformant/remplaçant/retirant/ajoutant de vraies pièces dans le même catalogue de modèles qu'édite aussi HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — frontière de coordination pour les flottes AGV/AMR via un éditeur MQTT VDA 5050 (testé uniquement contre une flotte émulée).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinateur haut niveau pour cellules CNC avec accès au statut/octets de contrôle GRBL (testé uniquement contre un émulateur).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — frontière de coordination pour droïdes à pattes/humanoïdes, avec un émetteur de commandes Boston Dynamics Spot (testé uniquement contre un émulateur).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinateur de cellules laser lisant 3 signaux GPIO de clé/enceinte/verrouillage (testé uniquement contre une puce simulée ; il ne peut ni armer ni tirer un laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinateur haut niveau sûr pour le flux de cartes du pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — frontière de coordination sûre pour imprimantes 3D Moonraker/Klipper, avec de vraies commandes de tâche contrôlées.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinateur avec un transport ROS 2 rclpy à importation paresseuse (pas encore exécuté contre une installation ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — frontière de coordination pour UAV équipés de caméra, avec un émetteur de commandes MAVLink (testé uniquement contre un émulateur).

*Plateforme d'Outils URTC*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware pour la carte physique Universal Robot Tool Controller, plus de 25 profils d'outil sur bus CAN.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — outil de bureau à interface graphique pour flasher les cartes URTC, CAN-OTA plus SWD/JTAG puce complète.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — outil de bureau de diagnostic CAN-bus en direct pour cartes URTC, un panneau par profil d'outil.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — alternative basée navigateur à URTC-TESTER via la Web Serial API, sans installation locale.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — passerelle devant le bus CAN d'URTC : liste d'identifiants autorisés, limite de débit et clé de session ; logiciel testé sur ordinateur, pas encore sur un bus réel.

*Nœud IA de Vision (Hailo-8)*
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registre réel de modèles compilés avec vérification de chargement sécurisé par architecture Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — générateur réel de pipeline GStreamer + config MediaMTX, avec une vraie frontière d'intégration HailoRT.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — loi de correction Position-Based Visual Servoing avec autorisation conditionnée à l'état de zone ; pas encore d'estimation de pose par caméra.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — logique v0 de violation de zone, de fraîcheur de calibration et de demande d'E-STOP qui lit les positions d'objets dans un fichier ; aucun détecteur ne l'alimente et aucun E-STOP physique n'y est encore relié.

*Orchestration & Essaim*
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — vraie file de tâches basée sur la priorité avec déduplication, via une vraie API HTTP.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — vrai chien de garde de santé de flotte basé sur gRPC, avec retry/backoff et détection d'incohérence d'identité.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — vrai planificateur de trajectoire 3D basé sur RRT, avec vraie validation des collisions obstacle/espace de travail.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — vraie synchronisation d'état CRDT LWW-Element-Map, testée par propriétés pour la convergence multi-cellule.

*Jumeau Numérique & Simulation*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — hub d'intégration pour le moteur de jumeau numérique, avec un vrai contrat de synchronisation par compatibilité de version.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — routeur hardware-in-the-loop avec un verrouillage logiciel de collision entre simulation et matériel réel (testé sans matériel réel).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — vraie cinématique directe et validation des limites articulaires sur un vrai sous-ensemble URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — vrai générateur procédural de scènes 2D avec export d'annotations YOLO/COCO.

*Données & Analytique*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — vrai magasin de séries temporelles basé sur sqlite3, avec une vraie API HTTP d'ingestion/requête.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — vrai détecteur d'anomalies FFT + ligne de base statistique, avec surveillance de dérive.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — vrai calcul OEE/disponibilité sur l'historique de DATALAKE, avec export CSV reproductible.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — vrai pipeline d'ingestion CAN/WebSocket vers DATALAKE, avec déduplication par séquence.

*Passerelle Industrielle*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — hub d'intégration relayant vers les protocoles industriels, avec une vraie couche de liste blanche de commandes/contre-pression.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — vrai espace d'adressage OPC-UA, vérifié avec une vraie session client du protocole binaire.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — vrai broker MQTT avec authentification par client optionnelle et ACL de sujets.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — vrais points de terminaison XML MTConnect `/probe` et `/current`, avec sortie en mode dégradé.

*Outils Complémentaires & Opérations de l'Écosystème*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — panneaux Smart Summaries et Anomaly Highlighting sur DATALAKE/ANOMALY-DETECTOR, avec un repli statistique honnête.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI de flotte avec un vrai contrat de codes de sortie stable, un vrai client en direct de la propre API de HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — application compagnon WearOS avec des motifs d'alerte haptique et un relais vocal vers le téléphone jumelé (pas encore exécutée sur une montre physique).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware pour un rack de montage de cartes avec décodage réel d'ID d'outil et logique de préchauffage Smart Idle.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware plus un vrai compagnon de vision Python pour une tête d'outil d'inspection thermique/RGB.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — outil administratif de bureau qui découvre, clone et met à jour chaque dépôt de cet écosystème.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — outil de bureau Windows/Linux qui construit une image de la CM5 prête à graver, préchargée avec les versions les plus actuelles de l'écosystème, avec une configuration de premier démarrage Wi-Fi/utilisateur/SSH façon Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinateur d'incidents de maintenance : un rôle edge à faible privilège collecte un instantané d'inventaire/santé assaini, un rôle control-plane le rend en lecture seule et demande à un fournisseur d'IA de suggérer un diagnostic - n'applique jamais de correctif ni ne déploie rien.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — hôte de développement reproductible (Raspberry Pi 5 / CM5) qui héberge le code source de l'écosystème et exécute des tâches de compilation/test délimitées via une file d'attente durable ; un rôle de développement dédié, explicitement distinct d'un CM5 opérationnel.

## 📚 Documentation

Où lire la suite :

* [docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md) - chaque commande et option, sorties réelles capturées et codes de sortie
* [Base de sécurité de l'écosystème](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modèle de menaces de l'écosystème](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Journal des modifications de ce dépôt](CHANGELOG.md)
* [Licence de ce dépôt](LICENSE.md)

## 🤝 Contribuer et communauté

* Avant une pull request, exécutez `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (ou `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`) : il doit afficher `CI_VALIDATION=PASS`. N'exécutez pas `build.sh` ni `build.bat` pour cette vérification ; compiler n'est pas vérifier.
* Les huit README sont écrits à partir d'une source unique dans HYDRA-UMC-DOCS ; ne les modifiez pas à la main. Changez la source et réécrivez-les avec `tools/make_readmes.py`.
* N'affirmez pas dans un README ce qui n'a pas tourné : écrivez « simulé » ou « non essayé sur matériel » quand c'est la vérité.
* Voir [CONTRIBUTING.md](CONTRIBUTING.md), le [code de conduite](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) et [SUPPORT.md](SUPPORT.md).

## 👤 AUTEUR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENCE

GPL-3.0-or-later - [LICENSE](LICENSE).

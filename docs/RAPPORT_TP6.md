# Rapport du TP6 : conteneuriser l'API et la déployer avec Docker Compose

Réalisé par : ROUROU Rim (travail individuel)

Réalisé avec l'aide d'un assistant IA (Claude Code).

Dépôt et étiquette : `tp6`

Mesures du 26 décembre 2026, avec Docker 29.4.1 sur un portable de 12 Go de RAM.

**À savoir sur les durées.** La mémoire et le disque de la machine étaient presque saturés. Les comparaisons entre versions restent valables, mais les durées absolues sont longues.

## 1. Mesures

| Mesure | v1 (`etapes/Dockerfile.v1`) | v2 (`etapes/Dockerfile.v2`) | v3 (`Dockerfile`) |
|---|---|---|---|
| Taille de l'image | 770 Mo | 595 Mo | 612 Mo |
| Première construction | 386 s | 256 s | 261 s |
| Reconstruction après une ligne ajoutée à `api/main.py` | 259 s | 57 s, puis 19,5 s | 40 s, puis 18,8 s |
| Dépendances réinstallées à la reconstruction | Oui | Non (`CACHED`) | Non (`CACHED`) |

L'image de l'interface, `sentiment-ui:tp6`, pèse 835 Mo.

L'objectif de moins de 5 s n'est **pas atteint** sur cette machine, alors que le cache fonctionne : seule la couche `COPY api/` est refaite. Le reste du temps passe dans l'écriture de l'image sur le disque.

## 2. Test de réception

Le kit du TP6 n'était pas dans le dépôt. `scripts/smoke_test.py` a été réécrit à partir des objectifs de l'énoncé : ce n'est pas le script de l'enseignant.

```
  [OK   ] API : /health répond 200
  [OK   ] API : avis positif reconnu
  [OK   ] API : 401 sans clé
  [OK   ] API : 422 sur un texte vide
  [OK   ] UI : répond 200
  [OK   ] api et ui sont healthy
  [OK   ] ui démarre après api
  [OK   ] utilisateur non root
  [OK   ] image sans .env, .venv, .git ni modèle

Résultat : 9/9
```

La pile a été lancée avec `API_PORT=8010` et `UI_PORT=8511`, sans modifier ni reconstruire l'image (objectif O4). MLflow, avec le profil `tracking`, répond 200 sur `/health` ; il a été essayé avec une image MLflow 2.18.0 déjà présente (`MLFLOW_IMAGE`), et non avec l'image par défaut.

## 3. Questions

**Q1. Cache.** Docker réutilise une couche tant que l'instruction et les fichiers copiés n'ont pas changé ; dès qu'une couche change, toutes les suivantes sont refaites. En v1, `COPY . .` précède `pip install` : modifier un commentaire change la couche copiée, donc l'installation est refaite (259 s). En v2, `requirements-api.txt` est copié et installé avant le code : seule la couche `api/` change. Si l'on modifie le fichier des dépendances en v2, sa couche change et tout ce qui suit est refait, installation comprise.

**Q2. Réseau.** (a) Dans un conteneur, `127.0.0.1` désigne le conteneur lui-même : une API qui n'écoute que là ne reçoit rien de l'extérieur. `0.0.0.0` écoute sur toutes ses interfaces, donc sur celle que Docker relie au port du poste. (b) Pour la même raison, `localhost` dans le conteneur `ui` désigne `ui`. Compose donne à chaque service un nom sur le réseau commun : `http://api:8000`.

**Q3. Multi-étapes.** Non : la v3 (612 Mo) est un peu plus grosse que la v2 (595 Mo). Elle ajoute un environnement virtuel, avec sa propre copie de `pip`, et il n'y avait presque rien à laisser dans la première étape : les bibliothèques arrivent déjà compilées et `--no-cache-dir` évite le cache de `pip`. L'essentiel de l'image vient de Python et de NumPy, SciPy et scikit-learn, nécessaires à l'exécution. Le gain devient fort quand la construction demande des outils inutiles ensuite, comme un compilateur C ou Node.js.

**Q4. Modèle.** Avantages du volume : changer de modèle sans reconstruire l'image, et une image plus légère qui ne contient pas l'artefact. Inconvénients : l'image ne suffit pas à elle seule, et rien ne garantit que le modèle monté correspond au code (la version de scikit-learn, par exemple). On l'embarquerait pour un déploiement sur plusieurs serveurs où chaque version doit être figée, testée et réversible d'un bloc.

**Q5. Hygiène et secrets.** Sans `.dockerignore`, `COPY . .` copie `.env` : quiconque obtient l'image lit les clés. Il copie aussi `.venv` et `.git`, ce qui alourdit le contexte et l'image, avec des bibliothèques Windows inutilisables sous Linux. Pour une clé secrète, on la fournit au lancement : variable d'environnement lue dans un `.env` non versionné, comme ici, ou gestionnaire de secrets en production.

## 4. Difficultés rencontrées

| Étape | Message exact | Cause | Correction |
|---|---|---|---|
| T5 | `THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE` | Probablement un téléchargement tronqué : la construction avait été interrompue | Construction relancée |
| T5 | Aucun : disque `C:` presque plein | Fichier d'échange de Windows et images d'autres projets | Deux images inutilisées supprimées |
| T11 | `MLflow : 000` pendant une minute | MLflow n'avait pas fini de démarrer | Attendre avant de conclure |

L'extension facultative (image autonome) n'a pas été faite.

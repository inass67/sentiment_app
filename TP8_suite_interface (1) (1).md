# TP 8, suite : exécuter le pipeline dans l'interface Kubeflow

Module « Développement et déploiement d'applications intelligentes ». Version du 23 décembre 2026.

**Partie facultative**, après le T5. Durée indicative : 1 h 15, une fois Kubeflow Pipelines installé.

Aux T1 à T5, le pipeline tournait dans un conteneur, sans interface. Ici, le **même pipeline** tourne sur un cluster Kubernetes : chaque étape devient un pod, et l'interface montre le graphe, les messages, les artefacts et le cache.

| Contrôle | Ce que l'on fait | Durée |
| --- | --- | --- |
| Préparation | Activer Kubernetes, installer Kubeflow Pipelines | Avant la séance |
| T6 | Ouvrir l'interface | 5 min |
| T7 | Adapter le pipeline au cluster | 20 min |
| T8 | L'importer et le lancer au seuil 0,80 | 20 min |
| T9 | Observer un refus et le cache | 15 min |
| T10 | Conclure et rendre | 15 min |

**Statut**

| Élément | Statut |
| --- | --- |
| Activation de Kubernetes sous Windows (Docker Desktop, v1.36.1) | Vérifié : nœud `Ready` |
| Construction de l'image du T7, adaptation du pipeline et compilation | Vérifié sous Linux |
| F1 et messages aux seuils 0,80 et 0,85 | Vérifié en local, sans cluster |
| Exécution sur le cluster et noms exacts des boutons | **Non vérifié** : les noms varient selon la version |

**Prérequis**

- T5 terminé : `pipeline.py` contient `signaler_refus`.
- Image `tp8-kfp` construite au T0.
- 16 Go de RAM conseillés (estimation) et une bonne connexion.

Les commandes se tapent dans PowerShell, depuis le dossier `tp8`.

---

## Préparation : installer Kubeflow Pipelines (une seule fois)

**1. Activer Kubernetes.** Dans Docker Desktop : **Settings > Kubernetes > Enable Kubernetes**, type **kubeadm** si le choix est proposé, puis **Apply**. Quand Kubernetes est démarré :

```powershell
kubectl config use-context docker-desktop
kubectl get nodes
```

Attendu : une ligne `docker-desktop` à l'état `Ready`. **Ne continuez pas avant.**

**2. Installer.** Lancez les commandes une par une :

```powershell
$v = "2.18.3"
kubectl apply -k "github.com/kubeflow/pipelines/manifests/kustomize/cluster-scoped-resources?ref=$v"
kubectl wait --for condition=established --timeout=60s crd/applications.app.k8s.io
kubectl apply -k "github.com/kubeflow/pipelines/manifests/kustomize/env/dev?ref=$v"
```

| Commande | Rôle |
| --- | --- |
| Premier `kubectl apply` | Crée les types de ressources dont KFP a besoin |
| `kubectl wait` | Attend que le cluster les reconnaisse |
| Second `kubectl apply` | Installe KFP dans l'espace de noms `kubeflow` |

Comptez plusieurs minutes de téléchargement. Des pods en erreur au début sont normaux : ils redémarrent seuls.

---

## T6 : ouvrir l'interface

```powershell
kubectl get pods -n kubeflow
kubectl port-forward -n kubeflow svc/ml-pipeline-ui 8081:80
```

| Commande | Rôle |
| --- | --- |
| `kubectl get pods` | `ml-pipeline`, `ml-pipeline-ui`, `mysql` et `workflow-controller` doivent être `Running` |
| `kubectl port-forward` | Relie le port 8081 du poste à l'interface, dans le cluster |

Laissez ce terminal ouvert et allez sur http://localhost:8081. Le port 8081 évite un conflit avec un serveur déjà présent sur 8080 (Apache, par exemple).

| Rubrique | Contenu |
| --- | --- |
| Pipelines | Les pipelines importés et leurs versions |
| Experiments | Des dossiers qui regroupent les exécutions |
| Runs | Les exécutions, leur état et leur durée |
| Artifacts, Executions | Les fichiers produits et le détail de chaque étape |

- [ ] **Contrôle T6** : l'interface s'affiche

## T7 : adapter le pipeline au cluster

Tel quel, `pipeline.yaml` échouerait sur le cluster (question 4 du TP) : les pods ne voient ni le dossier `tp8`, ni pandas. On prépare donc une image qui contient **les bibliothèques et les données**.

Ouvrez un **second terminal** dans `tp8`.

**1. Construire l'image du cluster**

```powershell
[IO.File]::WriteAllText("$PWD\Dockerfile.cluster", "FROM tp8-kfp`nCOPY demo_reviews.csv /donnees/demo_reviews.csv`n")
Get-Content Dockerfile.cluster
docker build -f Dockerfile.cluster -t tp8-kfp:cluster data
```

| Élément | Rôle |
| --- | --- |
| `FROM tp8-kfp` | Part de l'image du T0, qui contient déjà pandas, scikit-learn et KFP |
| `COPY` | Place les 290 avis dans l'image |
| `data` | Le contexte : le dossier où se trouve le CSV |
| `:cluster` | Étiquette obligatoire. Avec `latest`, Kubernetes chercherait l'image sur Internet et échouerait |

**2. Créer `pipeline_cluster.py`**

```powershell
$c = [IO.File]::ReadAllText("$PWD\pipeline.py")
$c = $c.Replace('"python:3.12-slim"', '"tp8-kfp:cluster"').Replace('/app/data/demo_reviews.csv', '/donnees/demo_reviews.csv').Replace('"pipeline.yaml"', '"pipeline_cluster.yaml"')
[IO.File]::WriteAllText("$PWD\pipeline_cluster.py", $c)
Select-String -Path pipeline_cluster.py -Pattern "tp8-kfp:cluster", "/donnees/", "pipeline_cluster.yaml"
```

Attendu : trois lignes. Seuls l'image, le chemin des données et le nom du fichier de sortie changent. Les composants et leur enchaînement restent identiques.

**3. Compiler**

```powershell
docker run --rm -v "${PWD}:/app" tp8-kfp python pipeline_cluster.py
Select-String -Path pipeline_cluster.yaml -Pattern "image:"
```

Attendu : cinq lignes `image: tp8-kfp:cluster`. Le message affiché parle encore de `pipeline.yaml` : le fichier écrit est bien `pipeline_cluster.yaml`.

- [ ] **Contrôle T7** : cinq images `tp8-kfp:cluster` dans `pipeline_cluster.yaml`

## T8 : lancer le pipeline au seuil 0,80

Dans l'interface :

1. **Pipelines > Upload pipeline** : choisissez `pipeline_cluster.yaml` et nommez-le `sentiment-app`.
2. Regardez le graphe : c'est le DAG que vous avez dessiné au T2, avec la branche de refus en plus.
3. **Create run** : gardez `source`, mettez `seuil` à `0.8`, puis **Start**.
4. Ouvrez l'exécution et suivez les étapes.

Dans le second terminal, regardez les pods apparaître (Ctrl+C pour arrêter) :

```powershell
kubectl get pods -n kubeflow -w
```

**À observer**

| Élément | Où regarder | Attendu |
| --- | --- | --- |
| Découpage | `preparer`, onglet Logs | `train : 217 avis, test : 73 avis` |
| Les trois essais | Ouvrir le nœud `for-loop` | Trois `entrainer`, F1 de 0,8445, 0,8368 et 0,7693 |
| Le choix | `choisir`, Logs | `Meilleur F1 : 0.8445` |
| La promotion | Ouvrir le nœud de condition | `Modèle promu (F1 = 0.8445)` |
| Le modèle | `promouvoir`, sorties | L'artefact `champion` |

Si votre liste est `[1, 2, 3, 4]` (fin du T4), un quatrième `entrainer` apparaît, avec un F1 de 0,7564.

Chaque étape démarre un pod : l'exécution est donc plus lente qu'au T1, même si le calcul est le même.

- [ ] **Contrôle T8** : exécution réussie, F1 identiques au T1, durée totale notée, capture du graphe

## T9 : observer un refus et le cache

1. Depuis l'exécution précédente, choisissez **Clone run**, mettez `seuil` à `0.85`, puis **Start**.
2. Comparez le graphe au précédent.

| Étape | Attendu | Pourquoi |
| --- | --- | --- |
| `preparer`, `entrainer`, `choisir` | Reprises du cache | Leurs entrées n'ont pas changé |
| Branche de `promouvoir` | Non exécutée | 0,8445 est sous 0,85 |
| `signaler_refus` | Exécutée | `Refus : F1 = 0.8445, sous le seuil 0.85` |

3. Relancez une troisième fois au seuil `0.8` : presque tout doit venir du cache.
4. Dans **Runs**, cochez deux exécutions, puis **Compare runs** : retrouvez la différence de `seuil`.

- [ ] **Contrôle T9** : refus visible dans le graphe, étapes reprises du cache repérées, durées notées

## T10 : conclure et rendre

Ajoutez une section « Interface Kubeflow » à `docs\RAPPORT_TP8.md`, avec deux captures (promotion et refus), vos durées et ces réponses :

1. Quelle est la durée au T1 et au T8 ? D'où vient la différence ?
2. Les trois essais ont-ils tourné en même temps ? Comment le voyez-vous ?
3. Pourquoi a-t-il fallu mettre les données dans l'image ? Quelle solution choisiriez-vous avec 10 Go de données ?
4. Que montre cette interface que MLflow ne montre pas, et inversement ?

Puis, depuis `tp8` :

```powershell
Add-Content .gitignore "pipeline_cluster.yaml"
cd ..
git add tp8/.gitignore tp8/Dockerfile.cluster tp8/pipeline_cluster.py docs/RAPPORT_TP8.md
git status
git commit -m "TP8 : execution sur Kubeflow avec interface"
git push origin main
```

**Arrêter.** Ctrl+C dans le terminal du `port-forward`, puis décochez Kubernetes dans Docker Desktop pour libérer la mémoire.

- [ ] **Contrôle T10** : rapport complété, commit visible sur GitHub

---

## Dépannage

| Symptôme | Cause probable | Action |
| --- | --- | --- |
| `failed to download openapi` ou `the server could not find the requested resource` | Aucun cluster configuré : `kubectl` appelle `localhost:8080`, où un autre serveur répond | Activer Kubernetes, puis `kubectl config use-context docker-desktop`. Ne pas utiliser `--validate=false` |
| `no context exists with the name: "docker-desktop"` | Kubernetes n'a pas fini de s'installer | Attendre, puis réessayer |
| `proxy-agent` reste en erreur | Il sert à Google Cloud | Sans conséquence pour l'interface |
| La page d'Apache s'affiche | Mauvais port | Ouvrir http://localhost:8081, pas 8080 |
| Page inaccessible sur 8081 | Le `port-forward` est arrêté | Le relancer et laisser le terminal ouvert |
| `ErrImagePull` ou `ImagePullBackOff` sur `tp8-kfp:cluster` | Image non construite, ou cluster de type kind qui ne voit pas les images du poste | `docker image ls tp8-kfp`, puis vérifier le type kubeadm dans Docker Desktop |
| `FileNotFoundError: /donnees/demo_reviews.csv` | Image construite sans le CSV, ou `source` modifié dans l'interface | Refaire le T7, remettre `/donnees/demo_reviews.csv` |
| `FileNotFoundError: /app/data/...` | `pipeline.yaml` importé à la place de `pipeline_cluster.yaml` | Importer le bon fichier |
| Une modification est ignorée | L'ancienne version du pipeline est lancée | Recompiler, puis **Upload version** |
| Étape longtemps en `Pending` | Mémoire insuffisante | Fermer des applications, puis `kubectl describe pod NOM -n kubeflow` |
| Aucun message dans Logs | L'étape vient du cache | Lire les messages de la première exécution |

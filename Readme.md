# PROJET DONNÉES MASSIVES ET CLOUD - BENCHMARK TINYINSTA

Ce projet vise à évaluer les performances de **TinyInsta**, 
un réseau social minimaliste déployé sur Google Cloud Platform, 
en utilisant Datastore (Firestore en mode Datastore).

---

## 1. Objectif du projet


L'objectif principal est de mesurer l'évolution du temps d'exécution (latence) de la requête critique `timeline` en fonction de deux facteurs :
1.  L'augmentation du **nombre d'utilisateurs simultanés (charge)**.
2.  L'augmentation de la **taille des données** (nombre de posts et complexité du fanout).

## 2. Structure et Exécution du benchmark

### 2.1. Prérequis

* Projet GCP avec App Engine et Datastore configuré.
* `gcloud` CLI et `apache-bench` (`ab`) installés.
* Dépendances Python installées (`pip install -r requirements.txt`).

### 2.2. Fichiers clés

| Fichier                  | Description |
|:-------------------------| :--- |
| `massive-gcp/main.py`    | Code source de l'application Flask et de l'API `/api/timeline`. |
| `massive-gcp/seed.py`    | Script Python pour peupler la base de données Datastore. |
| `clear.py`               | Script Python utilisé pour nettoyer et vider complètement la base de données avant chaque test critique. |
| `benchmark_tinyinsta.py` | **Script d'automatisation principal** : il exécute les tests `ab`, parse les résultats et génère les fichiers `out/*.csv` et `out/*.png`. |

### 2.3. Workflow d'exécution

Pour garantir la validité des mesures (isolation des variables), nous procédons par **nettoyage complet** et **peuplement ciblé** avant chaque exécution de test.

* Commande pour seeder des données vers la base de données :
```bash
python3 seed.py --users 1000 --posts 50000 --follows-min 20 --follows-max 20 --prefix conc
```

* Commande d'exécution pour effectuer les tests (passage à l’échelle sur la charge,
  sur taille des données, ...) :
```bash
python3 benchmark_tinyinsta.py
```
* Commande pour vider la base de données en cas d'erreur :
```bash
python3 clear.py
```

## 4. Liens Gitlab & Webapp déployée

L'application TinyInsta utilisée pour ce benchmark est déployée à l'URL suivante :

**URL de la Webapp :** https://test-xdsp.ew.r.appspot.com

**URL gitlab :** https://gitlab.univ-nantes.fr/E25D698W/massive_data_project

## 5. Résultats des Benchmarks

Les trois graphiques ci-dessous représentent les résultats de l'expérience, 
montrant l'évolution du **Temps Moyen par Requête** (en ms) pour les 3 runs effectués, avec les barres d'erreur indiquant la variance (écart-type).

### 5.1. Performance vs. Concurrence (`conc.png`)

**Contexte :** Taille des données fixée (1000 utilisateurs, 50 posts/user, 20 followees/user). Mesure de la latence de la requête `timeline` en fonction du nombre d'utilisateurs simultanés (1 à 1000).

![Graphique de la Performance de la Timeline selon la Concurrence](out/conc.png)

### 5.2. Performance vs. Volume de posts (`post.png`)

**Contexte :** Concurrence fixée à 50. Mesure de la latence en fonction du nombre total de posts (variation de 10 à 1000 posts/utilisateur).

![Graphique de la Performance de la Timeline selon les Posts par Utilisateur](out/post.png)

### 5.3. Performance vs. Fanout (`fanout.png`)

**Contexte :** Concurrence fixée à 50, Posts fixés à 100/utilisateur. Mesure de la latence en fonction du nombre de followees par utilisateur (10, 50, 100), simulant la complexité de l'opérateur `IN` dans la requête GQL.

![Graphique de la Performance de la Timeline selon les Followees (Fanout)](out/fanout.png)

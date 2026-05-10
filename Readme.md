# PROJET DONNÉES MASSIVES ET CLOUD - BENCHMARK TINYINSTA

Ce projet vise à évaluer les performances de **TinyInsta**, 
un réseau social minimaliste déployé sur Google Cloud Platform, 
en utilisant Datastore (Firestore en mode Datastore).

---

## 1. Objectif du projet


L'objectif principal est de mesurer l'évolution du temps d'exécution (latence) de la requête critique `timeline` en fonction de deux facteurs :
1.  L'augmentation du **nombre d'utilisateurs simultanés (charge)**
2.  L'augmentation de la **taille des données** (nombre de posts et complexité du fanout)

## 2. Structure et Exécution du benchmark

### 2.1. Prérequis

* Projet GCP avec App Engine et Datastore configuré
* `gcloud` CLI installés
* Dépendances Python installées (`pip install -r requirements.txt`)

### 2.2. Fichiers clés

| Fichier                  | Description |
|:-------------------------| :--- |
| `massive-gcp/main.py`    | Code source de l'application Flask et de l'API `/api/timeline`. |
| `massive-gcp/seed.py`    | Script Python pour peupler la base de données Datastore. |
| `clear.py`               | Script Python utilisé pour nettoyer et vider complètement la base de données avant chaque test critique. |
| `benchmark_tinyinsta.py` | **Script d'automatisation principal** : il exécute les tests `ab`, parse les résultats et génère les fichiers `out/*.csv` et `out/*.png`. |

### 2.3. Workflow d'exécution

Pour garantir la validité des mesures (isolation des variables), nous procédons par **nettoyage complet** et **peuplement ciblé** avant chaque exécution de test.

* Commande pour seeder des données vers la base de données (ex : concurrence) :
```bash
python3 seed.py --users 1000 --posts 50000 --follows-min 20 --follows-max 20 --prefix bench
```

* Commande d'exécution pour effectuer les tests (passage à l’échelle sur la charge,
  sur taille des données, ...) :
```bash
python3 benchmark_tinyinsta.py
```
* Commande pour vider la base de données en cas d'erreur (sur GCP) :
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

### 5.1. Performance vs. Concurrence (`conc`)

**Contexte :** Taille des données fixée (1000 utilisateurs, 50 posts/user, 20 followees/user). Mesure de la latence de la requête `timeline` en fonction du nombre d'utilisateurs simultanés (1 à 1000).

![Graphique de la Performance de la Timeline selon la Concurrence](out/conc.png)

Données brutes (conc.csv) :**

| PARAM | AVG_TIME  | RUN | FAILED |
|-------|-----------|-----|--------|
| 1     | 1103.70ms | 1   | 0      |
| 1     | 890.89ms  | 2   | 0      |
| 1     | 936.08ms  | 3   | 0      |
| 10    | 4200.82ms | 1   | 0      |
| 10    | 2232.27ms | 2   | 0      |
| 10    | 1726.97ms | 3   | 0      |
| 20    | 2389.43ms | 1   | 0      |
| 20    | 2146.22ms | 2   | 0      |
| 20    | 1961.66ms | 3   | 0      |
| 50    | 4750.42ms | 1   | 0      |
| 50    | 4467.14ms | 2   | 0      |
| 50    | 3849.06ms | 3   | 0      |
| 100   | 4774.29ms | 1   | 0      |
| 100   | 3530.87ms | 2   | 6      |
| 100   | 3646.18ms | 3   | 5      |
| 1000  | 7846.07ms | 1   | 636    |
| 1000  | 6624.67ms | 2   | 605    |
| 1000  | 6588.85ms | 3   | 635    |

**Observations :**
- Performance stable jusqu'à 50 utilisateurs simultanés
- Dégradation à partir de 100 users
- Saturation à 1000 users (63% d'échecs en moyenne)

**Conclusion :** L'application supporte efficacement jusqu'à 50-100 utilisateurs simultanés. Au-delà, les limites de Google App Engine (nombre d'instances, rate limiting Datastore) provoquent des timeouts et une dégradation importante des performances.

### 5.2. Performance vs. Volume de posts (`post`)

**Contexte :** Concurrence fixée à 50. Mesure de la latence en fonction du nombre total de posts (variation de 10 à 1000 posts/utilisateur).

![Graphique de la Performance de la Timeline selon les Posts par Utilisateur](out/post.png)

**Données brutes (post.csv) :**

| PARAM | AVG_TIME  | RUN | FAILED |
|-------|-----------|-----|--------|
| 10    | 616.21 ms | 1   | 0      |
| 10    | 437.06 ms | 2   | 0      |
| 10    | 416.05 ms | 3   | 0      |
| 100   | 368.74 ms | 1   | 0      |
| 100   | 317.56 ms | 2   | 0      |
| 100   | 420.69 ms | 3   | 0      |
| 1000  | 445.01 ms | 1   | 0      |
| 1000  | 357.60 ms | 2   | 0      |
| 1000  | 325.72 ms | 3   | 0      |

### 5.3. Performance vs. Fanout (`fanout`)

**Contexte :** Concurrence fixée à 50, Posts fixés à 100/utilisateur. Mesure de la latence en fonction du nombre de followees par utilisateur (10, 50, 100), simulant la complexité de l'opérateur `IN` dans la requête GQL.

![Graphique de la Performance de la Timeline selon les Followees (Fanout)](out/fanout.png)

**Données brutes (fanout.csv) :**

| PARAM | AVG_TIME    | RUN | FAILED |
|-------|-------------|-----|--------|
| 10    | 3441.54 ms  | 1   | 0      |
| 10    | 1417.68 ms  | 2   | 0      |
| 10    | 1036.07 ms  | 3   | 0      |
| 50    | 3686.08 ms  | 1   | 0      |
| 50    | 4018.9 ms   | 2   | 0      |
| 50    | 4949.86 ms  | 3   | 0      |
| 100   | 18480.08 ms | 1   | 13     |
| 100   | 16266.20 ms | 2   | 14     |
| 100   | 8669.29 ms  | 3   | 7      |

---

## 6. Analyse Générale

### Points clés observés :

1. **Scalabilité horizontale limitée** : L'application montre des limites claires de scalabilité au-delà de 100 utilisateurs simultanés, avec une augmentation significative des échecs (timeouts) et de la latence moyenne.

### Limitations rencontrées :

- **Timeouts** sur Google App Engine pour des charges > 100 utilisateurs simultanés
- **Rate limiting** de Datastore sous forte charge concurrente
---

# Auteur

**Auteur :** Adébiyi TOKOTCHI   
**Université de Nantes - Master Données Massives et Cloud**
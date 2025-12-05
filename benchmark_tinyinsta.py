"""
TinyInsta Benchmark System - Version corrigée
Système complet pour benchmarker les performances de TinyInsta
Compatible avec le projet du prof (main.py)
"""

import asyncio
import aiohttp
import time
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict
import os
import requests

# Configuration
BASE_URL = "https://test-xdsp.ew.r.appspot.com"
SEED_TOKEN = "change-me-seed-token"
OUTPUT_DIR = "out"

# Créer le dossier de sortie (avec gestion d'erreur)
try:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"✓ Dossier de sortie: {os.path.abspath(OUTPUT_DIR)}")
except Exception as e:
    print(f"⚠️ Impossible de créer le dossier {OUTPUT_DIR}: {e}")
    OUTPUT_DIR = "."  # Utiliser le dossier courant en fallback

# Nombre d'utilisateurs dans tous les datasets
TOTAL_USERS_IN_DATASET = 1000


class BenchmarkRunner:
    """Classe principale pour gérer les benchmarks"""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')

    async def fetch_timeline(self, session: aiohttp.ClientSession, user_int: int, prefix: str) -> Dict:
        """
        Récupère la timeline d'un utilisateur et mesure le temps

        Args:
            user_int: ID numérique de l'utilisateur (1 à 1000)
            prefix: Préfixe du dataset (ex: 'bench', 'posts10')

        Returns:
            dict: {'user': str, 'time_ms': float, 'failed': int}
        """
        user_full = f"{prefix}{user_int}"
        # CORRECTION: /api/timeline selon main.py du prof
        url = f"{self.base_url}/api/timeline?user={user_full}"
        start_time = time.time()

        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                await response.read()
                elapsed_ms = (time.time() - start_time) * 1000

                if response.status == 200:
                    return {
                        'user': user_full,
                        'time_ms': elapsed_ms,
                        'failed': 0
                    }
                else:
                    return {
                        'user': user_full,
                        'time_ms': elapsed_ms,
                        'failed': 1
                    }
        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            return {
                'user': user_full,
                'time_ms': elapsed_ms,
                'failed': 1
            }

    async def benchmark_concurrent_users(self, num_users: int, prefix: str) -> Dict:
        """
        Lance num_users requêtes parallèles sur des timelines distinctes

        Args:
            num_users: Nombre d'utilisateurs simultanés
            prefix: Préfixe du dataset à utiliser

        Returns:
            dict: {'avg_time_ms': float, 'failed_count': int}
        """
        connector = aiohttp.TCPConnector(limit=max(100, num_users * 2))
        async with aiohttp.ClientSession(connector=connector) as session:
            # Créer des tâches pour différents users (utiliser modulo pour réutiliser les 1000 users)
            tasks = [
                self.fetch_timeline(session, ((i - 1) % TOTAL_USERS_IN_DATASET) + 1, prefix)
                for i in range(1, num_users + 1)
            ]

            results = await asyncio.gather(*tasks)

            # Filtrer les résultats réussis pour calculer le temps moyen
            successful_results = [r for r in results if r['failed'] == 0]

            times = [r['time_ms'] for r in successful_results]
            failed = sum(r['failed'] for r in results)

            return {
                'avg_time_ms': sum(times) / len(times) if times else 0,
                'failed_count': failed
            }

    def run_concurrency_experiment(self):
        """
        Expérience 1: Passage à l'échelle sur la charge
        Dataset: 'bench' (1000 users, 50k posts TOTAL, 20 followees/user)
        Variable: 1, 10, 20, 50, 100, 200, 500, 1000 utilisateurs simultanés
        """
        prefix = 'bench'

        print("\n" + "=" * 80)
        print("=== EXPÉRIENCE 1: CONCURRENCE ===")
        print("=" * 80)
        print(f"Dataset: '{prefix}' ({TOTAL_USERS_IN_DATASET} users, 50000 posts, 20 followees/user)")

        params = [1, 10, 20, 50, 100, 1000]
        results = []

        for param in params:
            print(f"\n--- Test avec {param} utilisateurs simultanés ---")

            for run in range(1, 4):  # 3 runs
                print(f"  Run {run}/3...", end=" ", flush=True)

                result = asyncio.run(self.benchmark_concurrent_users(param, prefix))

                results.append({
                    'PARAM': param,
                    'AVG_TIME': f"{result['avg_time_ms']:.2f}ms",
                    'RUN': run,
                    'FAILED': result['failed_count']
                })

                print(f"Temps: {result['avg_time_ms']:.2f}ms, Échecs: {result['failed_count']}")
                time.sleep(2)

        # Sauvegarder les résultats (avec création du dossier si besoin)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        df = pd.DataFrame(results)
        csv_path = os.path.join(OUTPUT_DIR, 'conc.csv')
        df.to_csv(csv_path, index=False)
        print(f"\n✓ Résultats sauvegardés: {csv_path}")

        # Générer le graphique
        self.plot_barplot(df, 'conc.png',
                          'Expérience 1: Impact de la concurrence',
                          'Utilisateurs simultanés')

        return df

    def run_posts_experiment(self, base_url: str, admin_token: str):
        """
        Expérience 2: Passage à l'échelle sur le nombre de posts
        Fixe: 50 utilisateurs simultanés, 20 followees/user
        Variable: 10k, 100k, 1M posts TOTAL
        """
        print("\n" + "=" * 80)
        print("=== EXPÉRIENCE 2: NOMBRE DE POSTS ===")
        print("=" * 80)
        print(f"Configuration: 50 utilisateurs simultanés, 20 followees/user")

        # (total_posts, prefix, followees)
        experiment_sets = [
            (10000, 'posts10', 20),
            (100000, 'posts100', 20),
            (1000000, 'posts1k', 20),
        ]
        results = []
        concurrent_users = 50

        for total_posts, prefix, followees in experiment_sets:
            posts_per_user = total_posts // TOTAL_USERS_IN_DATASET
            print(f"\n--- Dataset '{prefix}' ({total_posts} posts, ~{posts_per_user} posts/user) ---")

            # Génération automatique du dataset
            print(f"🔄 Génération du dataset '{prefix}'...")
            seed_data(base_url, TOTAL_USERS_IN_DATASET, total_posts, followees, prefix, admin_token)

            # Attendre l'indexation Datastore
            print("⏳ Attente 30s pour l'indexation Datastore...")
            time.sleep(30)

            # 3 runs avec 50 utilisateurs simultanés
            for run in range(1, 4):
                print(f"  Run {run}/3...", end=" ", flush=True)

                result = asyncio.run(self.benchmark_concurrent_users(concurrent_users, prefix))

                results.append({
                    'PARAM': total_posts,
                    'AVG_TIME': f"{result['avg_time_ms']:.2f}ms",
                    'RUN': run,
                    'FAILED': result['failed_count']
                })

                print(f"Temps: {result['avg_time_ms']:.2f}ms, Échecs: {result['failed_count']}")
                time.sleep(2)

        # Sauvegarder les résultats
        df = pd.DataFrame(results)
        csv_path = os.path.join(OUTPUT_DIR, 'post.csv')
        df.to_csv(csv_path, index=False)
        print(f"\n✓ Résultats sauvegardés: {csv_path}")

        # Générer le graphique
        self.plot_barplot(df, 'post.png',
                          'Expérience 2: Impact du nombre de posts',
                          'Nombre total de posts')

        return df

    def run_fanout_experiment(self, base_url: str, admin_token: str):
        """
        Expérience 3: Passage à l'échelle sur le fanout
        Fixe: 50 utilisateurs simultanés, 100k posts TOTAL
        Variable: 10, 50, 100 followees/user
        """
        print("\n" + "=" * 80)
        print("=== EXPÉRIENCE 3: FANOUT (FOLLOWEES) ===")
        print("=" * 80)
        print(f"Configuration: 50 utilisateurs simultanés, 100k posts TOTAL")

        # (followees, prefix)
        experiment_sets = [
            (10, 'bench'),
            (50, 'bench'),
            (100, 'fanout100'),
        ]
        results = []
        concurrent_users = 50
        total_posts = 100000

        for followees, prefix in experiment_sets:
            print(f"\n--- Dataset '{prefix}' ({followees} followees/user) ---")

            # Génération automatique du dataset
            print(f"🔄 Génération du dataset '{prefix}'...")
            seed_data(base_url, TOTAL_USERS_IN_DATASET, total_posts, followees, prefix, admin_token)

            # Attendre l'indexation Datastore
            print("⏳ Attente 30s pour l'indexation Datastore...")
            time.sleep(30)

            # 3 runs avec 50 utilisateurs simultanés
            for run in range(1, 4):
                print(f"  Run {run}/3...", end=" ", flush=True)

                result = asyncio.run(self.benchmark_concurrent_users(concurrent_users, prefix))

                results.append({
                    'PARAM': followees,
                    'AVG_TIME': f"{result['avg_time_ms']:.2f}ms",
                    'RUN': run,
                    'FAILED': result['failed_count']
                })

                print(f"Temps: {result['avg_time_ms']:.2f}ms, Échecs: {result['failed_count']}")
                time.sleep(2)

        # Sauvegarder les résultats
        df = pd.DataFrame(results)
        csv_path = os.path.join(OUTPUT_DIR, 'fanout.csv')
        df.to_csv(csv_path, index=False)
        print(f"\n✓ Résultats sauvegardés: {csv_path}")

        # Générer le graphique
        self.plot_barplot(df, 'fanout.png',
                          'Expérience 3: Impact du fanout',
                          'Followees par utilisateur')

        return df

    def plot_barplot(self, df: pd.DataFrame, filename: str, title: str, xlabel: str):
        """Génère un barplot avec variance des 3 runs"""
        # Extraire les valeurs numériques du temps
        df['TIME_VALUE'] = df['AVG_TIME'].str.replace('ms', '').astype(float)

        # Calculer moyenne et écart-type par PARAM
        stats = df.groupby('PARAM')['TIME_VALUE'].agg(['mean', 'std']).reset_index()

        # Créer le graphique
        plt.figure(figsize=(10, 6))

        x_labels = stats['PARAM'].astype(str)

        plt.bar(x_labels, stats['mean'],
                yerr=stats['std'], capsize=5, alpha=0.8,
                color='steelblue', edgecolor='black', linewidth=0.5)

        plt.xlabel(xlabel, fontsize=12)
        plt.ylabel('Temps de réponse moyen (ms)', fontsize=12)
        plt.title(f'{title}\n(Moyenne et écart-type sur 3 runs)', fontsize=14, weight='bold')

        plt.xticks(rotation=0, ha='center')
        plt.grid(axis='y', alpha=0.3, linestyle='--')

        # Ajouter les valeurs sur les barres
        for i, row in stats.iterrows():
            y_pos = row['mean'] + (row['std'] if not pd.isna(row['std']) else 0)
            plt.text(i, y_pos, f"{row['mean']:.1f}ms",
                     ha='center', va='bottom', fontsize=10, weight='semibold')

        plt.tight_layout()

        # Sauvegarder
        plot_path = os.path.join(OUTPUT_DIR, filename)
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        print(f"✓ Graphique sauvegardé: {plot_path}")

        plt.close()


def seed_data(base_url: str, num_users: int, total_posts: int,
              followees_per_user: int, prefix: str, admin_token: str = ""):
    """
    Appelle l'endpoint /admin/seed pour générer les données

    Args:
        base_url: URL de la webapp
        num_users: Nombre d'utilisateurs à créer
        total_posts: Nombre TOTAL de posts
        followees_per_user: Nombre de followees par user
        prefix: Préfixe des usernames
        admin_token: Token d'authentification
    """
    posts_per_user = total_posts // num_users if num_users > 0 else 0

    print(f"\n🌱 Génération des données...")
    print(f"  Users: {num_users} (Préfixe: {prefix})")
    print(f"  Total Posts: {total_posts} (~{posts_per_user} posts/user)")
    print(f"  Followees/user: {followees_per_user}")

    # Endpoint selon main.py du prof
    url = f"{base_url.rstrip('/')}/admin/seed"

    # CORRECTION: Paramètres selon main.py du prof
    params = {
        'users': num_users,
        'posts': total_posts,
        'follows_min': followees_per_user,
        'follows_max': followees_per_user,
        'prefix': prefix
    }

    # CORRECTION: Header selon main.py du prof
    headers = {}
    if admin_token:
        headers['X-Seed-Token'] = admin_token

    try:
        start = time.time()
        response = requests.post(url, params=params, headers=headers, timeout=600)
        elapsed = time.time() - start

        if response.status_code == 200:
            print(f"✓ Données générées en {elapsed:.1f}s")
            try:
                data = response.json()
                print(f"  Users créés: {data.get('users_created', '?')}")
                print(f"  Posts créés: {data.get('posts_created', '?')}")
            except:
                pass
        elif response.status_code == 403:
            print(f"⛔ ACCÈS REFUSÉ (403)")
            print(f"   Vérifiez le token SEED_TOKEN dans app.yaml")
            print(f"   Token utilisé: {admin_token[:10]}...")
        else:
            print(f"⚠ Erreur {response.status_code}")
            print(f"   Réponse: {response.text[:300]}")
    except requests.Timeout:
        print(f"⏱️  Timeout après 600s")
        print("   La génération continue probablement côté serveur...")
    except Exception as e:
        print(f"❌ Erreur: {type(e).__name__} - {e}")


def main():
    """Point d'entrée principal"""
    print("=" * 80)
    print("  TINYINSTA BENCHMARK SYSTEM")
    print("  Version corrigée pour le projet du prof")
    print("=" * 80)
    print(f"\n📍 Configuration:")
    print(f"   URL: {BASE_URL}")
    print(f"   Token: {SEED_TOKEN}")

    runner = BenchmarkRunner(BASE_URL)

    # Menu
    while True:
        print("\n" + "=" * 80)
        print("MENU:")
        print("  1. Test rapide (5 users)")
        print("  2. Générer dataset manuel")
        print("  3. Expérience 1: Concurrence")
        print("  4. Expérience 2: Posts")
        print("  5. Expérience 3: Fanout")
        print("  6. Tout exécuter (⚠️ LONG: 3-4h)")
        print("  0. Quitter")
        print("=" * 80)

        choice = input("\nVotre choix: ").strip()

        if choice == '1':
            print("\n🧪 Test rapide...")
            print("Génération de 5 users pour test...")
            seed_data(BASE_URL, 5, 20, 2, 'test', SEED_TOKEN)
            time.sleep(5)
            print("\nTest de 3 timelines simultanées...")
            result = asyncio.run(runner.benchmark_concurrent_users(3, 'test'))
            print(f"\n✓ Temps moyen: {result['avg_time_ms']:.2f}ms")
            print(f"  Échecs: {result['failed_count']}")

        elif choice == '2':
            print("\n--- Génération de données ---")
            try:
                num_users = int(input("Nombre d'utilisateurs (ex: 1000): "))
                total_posts = int(input("Total posts (ex: 50000): "))
                followees = int(input("Followees par user (ex: 20): "))
                prefix = input("Préfixe (ex: bench, posts10): ").strip()

                seed_data(BASE_URL, num_users, total_posts, followees, prefix, SEED_TOKEN)
            except ValueError:
                print("❌ Valeurs invalides")

        elif choice == '3':
            print("\n⚠️  Prérequis: Dataset 'bench' doit exister")
            print("   (1000 users, 50000 posts, 20 followees)")

            if input("\nGénérer le dataset 'bench' maintenant? (y/n): ").lower() == 'y':
                seed_data(BASE_URL, 1000, 50000, 20, 'bench', SEED_TOKEN)
                print("\n⏳ Attente 30s pour l'indexation...")
                time.sleep(30)

            if input("\nLancer l'expérience 1? (y/n): ").lower() == 'y':
                runner.run_concurrency_experiment()

        elif choice == '4':
            print("\n⚠️  Cette expérience génère 3 datasets:")
            print("   - posts10:  10k posts (~5 min)")
            print("   - posts100: 100k posts (~15 min)")
            print("   - posts1k:  1M posts (~1-2h)")

            if input("\nContinuer? (y/n): ").lower() == 'y':
                runner.run_posts_experiment(BASE_URL, SEED_TOKEN)

        elif choice == '5':
            print("\n⚠️  Cette expérience génère 3 datasets:")
            print("   - fanout10:  100k posts")
            print("   - fanout50:  100k posts")
            print("   - fanout100: 100k posts")
            print("   Durée estimée: ~45 min")

            if input("\nContinuer? (y/n): ").lower() == 'y':
                runner.run_fanout_experiment(BASE_URL, SEED_TOKEN)

        elif choice == '6':
            print("\n🚀 EXÉCUTION COMPLÈTE")
            print("\n⚠️  ATTENTION:")
            print("   - Durée totale: 3-4 heures")
            print("   - Coût estimé: 5-7$")
            print("   - Données générées: ~1.5M posts")

            if input("\nConfirmer l'exécution complète? (yes/no): ").lower() == 'yes':
                # Expérience 1
                print("\n" + "="*80)
                print("ÉTAPE 1/3: Expérience Concurrence")
                print("="*80)
                seed_data(BASE_URL, 1000, 50000, 20, 'bench', SEED_TOKEN)
                time.sleep(30)
                runner.run_concurrency_experiment()

                # Expérience 2
                print("\n" + "="*80)
                print("ÉTAPE 2/3: Expérience Posts")
                print("="*80)
                runner.run_posts_experiment(BASE_URL, SEED_TOKEN)

                # Expérience 3
                print("\n" + "="*80)
                print("ÉTAPE 3/3: Expérience Fanout")
                print("="*80)
                runner.run_fanout_experiment(BASE_URL, SEED_TOKEN)

                print("\n" + "="*80)
                print("✅ TOUS LES BENCHMARKS TERMINÉS!")
                print(f"📁 Résultats dans: {OUTPUT_DIR}/")
                print("   - conc.csv / conc.png")
                print("   - post.csv / post.png")
                print("   - fanout.csv / fanout.png")
                print("="*80)

        elif choice == '0':
            print("\nAu revoir! 👋")
            break

        else:
            print("❌ Choix invalide")


if __name__ == "__main__":
    try:
        sns.set_theme(style="whitegrid")
    except:
        pass

    main()
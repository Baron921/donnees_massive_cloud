"""
TinyInsta Benchmark System
Système complet pour benchmarker les performances de TinyInsta
"""

import asyncio
import aiohttp
import time
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from typing import List, Dict
import os
from datetime import datetime
import requests
import math

# Configuration
BASE_URL = "https://your-app.appspot.com"  # À remplacer par votre URL GCP
OUTPUT_DIR = "out"

# Créer le dossier de sortie
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Nombre d'utilisateurs dans tous les datasets pour les expériences (fixé par la méthodologie)
TOTAL_USERS_IN_DATASET = 1000

class BenchmarkRunner:
    """Classe principale pour gérer les benchmarks"""

    def __init__(self, base_url: str):
        self.base_url = base_url

    async def fetch_timeline(self, session: aiohttp.ClientSession, user_id_int: int, prefix: str) -> Dict:
        """
        Récupère la timeline d'un utilisateur (avec préfixe) et mesure le temps

        Args:
            user_id_int: L'ID numérique (1 à 1000)
            prefix: Le préfixe (ex: 'bench')

        Returns:
            dict: {'user_id': str, 'time_ms': float, 'failed': int}
        """
        # C'EST ICI QUE LE PRÉFIXE EST AJOUTÉ
        user_id_full = f"{prefix}{user_id_int}"
        url = f"{self.base_url}/timeline?user_id={user_id_full}"
        start_time = time.time()

        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                await response.read()
                elapsed_ms = (time.time() - start_time) * 1000

                if response.status == 200:
                    return {
                        'user_id': user_id_full,
                        'time_ms': elapsed_ms,
                        'failed': 0
                    }
                else:
                    # En cas d'erreur, on voit quel user_id a échoué
                    # print(f"Status Error for user {user_id_full}: {response.status}")
                    return {
                        'user_id': user_id_full,
                        'time_ms': elapsed_ms,
                        'failed': 1
                    }
        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            return {
                'user_id': user_id_full,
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
            # Créer des tâches pour différents user_ids (1 à 1000), en utilisant le modulo
            tasks = [
                self.fetch_timeline(session, (user_id % TOTAL_USERS_IN_DATASET) + 1, prefix)
                for user_id in range(1, num_users + 1)
            ]

            results = await asyncio.gather(*tasks)

            successful_results = [r for r in results if r['failed'] == 0]

            times = [r['time_ms'] for r in successful_results]
            failed = sum(r['failed'] for r in results)

            return {
                'avg_time_ms': sum(times) / len(times) if times else 0,
                'failed_count': failed
            }

    def run_concurrency_experiment(self, prefix: str = 'bench'):
        """
        Expérience 1: Passage à l'échelle sur la charge
        Fixe: Dataset 'bench' (1000u, 50k posts TOTAL, 20 followees/user)
        Variable: 1, 10, 20, 50, 100, 200, 500, 1000 utilisateurs simultanés
        """
        total_posts = 50000
        followees = 20
        posts_per_user = total_posts / TOTAL_USERS_IN_DATASET

        print("\n=== EXPÉRIENCE 1: CONCURRENCE ===")
        print(f"Prérequis: Dataset '{prefix}' ({TOTAL_USERS_IN_DATASET} users, {total_posts} posts TOTAL, {followees} followees/user)")

        params = [1, 10, 20, 50, 100, 200, 500, 1000]
        results = []

        for param in params:
            print(f"\nTest avec {param} utilisateurs simultanés (Préfixe: '{prefix}')...")

            def run_test():
                # On passe bien le préfixe ici
                return asyncio.run(self.benchmark_concurrent_users(param, prefix))

            for run in range(1, 4):  # 3 runs
                print(f"  Run {run}/3...", end=" ")

                result = run_test()

                results.append({
                    'PARAM': param,
                    'AVG_TIME': f"{result['avg_time_ms']:.2f}ms",
                    'RUN': run,
                    'FAILED': result['failed_count'],
                    'TOTAL_USERS': param
                })

                print(f"Temps moyen: {result['avg_time_ms']:.2f}ms (Échecs: {result['failed_count']})")
                time.sleep(2)

        df = pd.DataFrame(results)
        csv_path = os.path.join(OUTPUT_DIR, 'exp1_conc.csv')
        df.to_csv(csv_path, index=False)
        print(f"\n✓ Résultats sauvegardés: {csv_path}")

        self.plot_barplot(df, 'exp1_conc.png', 'Évolution du temps de réponse avec la concurrence', 'Utilisateurs simultanés (Charge)', 'TOTAL_USERS')

        return df

    def run_posts_experiment(self, base_url: str, admin_token: str):
        """
        Expérience 2: Passage à l'échelle sur le nombre de posts
        Fixe: 50 utilisateurs simultanés, 20 followees
        Variable: 10k, 100k, 1M posts TOTALS
        """
        print("\n=== EXPÉRIENCE 2: NOMBRE DE POSTS ===")
        print(f"Configuration: 50 utilisateurs simultanés, 20 followees/user, {TOTAL_USERS_IN_DATASET} users")

        # total_posts, prefix, followees
        experiment_sets = [
            (10000, 'posts10', 20),
            (100000, 'posts100', 20),
            (1000000, 'posts1k', 20),
        ]
        results = []
        concurrent_users = 50

        for total_posts, prefix, followees in experiment_sets:
            posts_per_user = total_posts / TOTAL_USERS_IN_DATASET
            print(f"\n--- Dataset '{prefix}' ({total_posts} posts, ~{posts_per_user:.0f} posts/user) ---")

            # Auto-seed si tout exécuter, sinon demande manuelle
            print(f"🔄 Tentative de génération automatique du dataset '{prefix}'...")
            seed_data(base_url, TOTAL_USERS_IN_DATASET, total_posts, followees, prefix, admin_token)

            # Petit délai pour laisser la base se stabiliser
            time.sleep(2)

            def run_test():
                return asyncio.run(self.benchmark_concurrent_users(concurrent_users, prefix))

            for run in range(1, 4):
                print(f"  Run {run}/3 (50 concurrents)...", end=" ")

                result = run_test()

                results.append({
                    'PARAM': total_posts,
                    'AVG_TIME': f"{result['avg_time_ms']:.2f}ms",
                    'RUN': run,
                    'FAILED': result['failed_count']
                })

                print(f"Temps moyen: {result['avg_time_ms']:.2f}ms (Échecs: {result['failed_count']})")
                time.sleep(2)

        df = pd.DataFrame(results)
        csv_path = os.path.join(OUTPUT_DIR, 'exp2_post.csv')
        df.to_csv(csv_path, index=False)
        print(f"\n✓ Résultats sauvegardés: {csv_path}")

        # La colonne PARAM est maintenant le total_posts
        self.plot_barplot(df, 'exp2_post.png', 'Impact du nombre de posts sur le temps de réponse', 'Nombre de posts TOTAL (logarithmique)', 'PARAM')

        return df

    def run_fanout_experiment(self, base_url: str, admin_token: str):
        """
        Expérience 3: Passage à l'échelle sur le fanout
        Fixe: 50 utilisateurs simultanés, 100k posts TOTAL
        Variable: 10, 50, 100 followees
        """
        print("\n=== EXPÉRIENCE 3: FANOUT (FOLLOWEES) ===")
        print(f"Configuration: 50 utilisateurs simultanés, 100,000 posts TOTAL ({TOTAL_USERS_IN_DATASET} users)")

        # followees, prefix
        experiment_sets = [
            (10, 'fanout10'),
            (50, 'fanout50'),
            (100, 'fanout100'),
        ]
        results = []
        concurrent_users = 50
        total_posts = 100000 # Fixé à 100 posts/user * 1000 users

        for followees, prefix in experiment_sets:
            print(f"\n--- Dataset '{prefix}' ({followees} followees/user) ---")

            print(f"🔄 Tentative de génération automatique du dataset '{prefix}'...")
            seed_data(base_url, TOTAL_USERS_IN_DATASET, total_posts, followees, prefix, admin_token)
            time.sleep(2)

            def run_test():
                return asyncio.run(self.benchmark_concurrent_users(concurrent_users, prefix))

            for run in range(1, 4):
                print(f"  Run {run}/3 (50 concurrents)...", end=" ")

                result = run_test()

                results.append({
                    'PARAM': followees,
                    'AVG_TIME': f"{result['avg_time_ms']:.2f}ms",
                    'RUN': run,
                    'FAILED': result['failed_count']
                })

                print(f"Temps moyen: {result['avg_time_ms']:.2f}ms (Échecs: {result['failed_count']})")
                time.sleep(2)

        df = pd.DataFrame(results)
        csv_path = os.path.join(OUTPUT_DIR, 'exp3_fanout.csv')
        df.to_csv(csv_path, index=False)
        print(f"\n✓ Résultats sauvegardés: {csv_path}")

        self.plot_barplot(df, 'exp3_fanout.png', 'Impact du Fanout sur le temps de réponse', 'Nombre de followees par utilisateur', 'PARAM')

        return df

    def plot_barplot(self, df: pd.DataFrame, filename: str, title: str, xlabel: str, param_col: str):
        """
        Génère un barplot avec variance des 3 runs
        """
        # Extraire les valeurs numériques du temps (enlever 'ms')
        df['TIME_VALUE'] = df['AVG_TIME'].str.replace('ms', '').astype(float)

        # Calculer moyenne et écart-type par PARAM
        stats = df.groupby(param_col)['TIME_VALUE'].agg(['mean', 'std']).reset_index()
        stats = stats.rename(columns={param_col: 'PARAM_LABEL'})

        # Créer le graphique
        plt.figure(figsize=(10, 6))

        x_labels = stats['PARAM_LABEL'].astype(str)

        plt.bar(x_labels, stats['mean'],
                yerr=stats['std'], capsize=5, alpha=0.8, color='#007bff', edgecolor='black', linewidth=0.5)

        plt.xlabel(xlabel, fontsize=12, labelpad=15)
        plt.ylabel('Temps de réponse moyen (ms)', fontsize=12, labelpad=15)
        plt.title(f'{title}\n(Moyenne et écart-type sur 3 runs)', fontsize=16, weight='bold')

        plt.xticks(rotation=0, ha='center', fontsize=10)
        plt.yticks(fontsize=10)
        plt.grid(axis='y', alpha=0.4, linestyle='--')

        for i, row in stats.iterrows():
            plt.text(i, row['mean'] + (row['std'] if row['std'] else 0) + stats['mean'].max() * 0.02,
                     f"{row['mean']:.1f}ms",
                     ha='center', va='bottom', fontsize=10, weight='semibold', color='black')

        plt.tight_layout()

        # Sauvegarder
        plot_path = os.path.join(OUTPUT_DIR, filename)
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        print(f"✓ Graphique sauvegardé: {plot_path}")

        plt.close()


def seed_data(base_url: str, num_users: int, total_posts: int, followees_per_user: int, prefix: str, admin_token: str = ""):
    """
    Appelle l'endpoint seed_data de votre webapp pour générer les données par paquets (batchs)
    pour éviter les timeouts serveur.
    """
    posts_per_user = int(total_posts / num_users) if num_users > 0 else 0

    print(f"\n🌱 Génération des données vers {base_url}...")
    print(f"  Objectif : {num_users} Users, {total_posts} Total Posts")
    print(f"  Stratégie : Envoi par paquets (batches) pour éviter le timeout")

    # URL Endpoint
    url = f"{base_url.rstrip('/')}/admin/seed"

    # Headers Auth
    headers = {}
    if admin_token:
        headers['X-Admin-Token'] = admin_token

    # Configuration des batchs
    BATCH_SIZE = 50  # Nombre d'utilisateurs par requête (ajusté pour App Engine F1)

    # Calcul du nombre de batchs nécessaire
    total_batches = math.ceil(num_users / BATCH_SIZE)

    for i in range(0, num_users, BATCH_SIZE):
        current_batch_index = (i // BATCH_SIZE) + 1
        current_batch_size = min(BATCH_SIZE, num_users - i)

        # Calculer le nombre de posts proportionnel pour ce batch
        # (Pour garder la densité correcte)
        batch_total_posts = int(posts_per_user * current_batch_size)

        print(f"  📦 Batch {current_batch_index}/{total_batches} : Users {i+1} à {i+current_batch_size} (offset={i})...", end=" ", flush=True)

        params = {
            'num_users': current_batch_size,
            'total_posts': batch_total_posts,
            'posts_per_user': posts_per_user,
            'followees_per_user': followees_per_user,
            'prefix': prefix,
            'offset': i, # IMPORTANT : Indique au serveur de commencer à cet index (ex: bench51)
            'start_index': i # Alias au cas où le serveur utilise ce nom
        }

        if admin_token:
            params['token'] = admin_token

        try:
            # Essai POST
            response = requests.post(url, params=params, headers=headers, timeout=120) # 2 min timeout client

            # Fallback GET
            if response.status_code == 405:
                response = requests.get(url, params=params, headers=headers, timeout=120)

            if response.status_code == 200:
                print("✅ OK")
            elif response.status_code == 403:
                print(f"\n⛔ ACCÈS REFUSÉ (403). Vérifiez votre token.")
                return # Arrêter si auth échoue
            else:
                print(f"\n⚠ Erreur {response.status_code} : {response.text}")
                # On continue quand même les autres batchs au cas où

        except Exception as e:
            print(f"\n❌ Erreur réseau : {e}")

        # Petite pause pour laisser respirer le serveur
        time.sleep(1)

    print("✓ Fin de la séquence de génération.")


def main():
    """Point d'entrée principal"""
    print("=" * 60)
    print("  TINYINSTA BENCHMARK SYSTEM")
    print("=" * 60)

    # Configuration
    base_url = input("\nEntrez l'URL de votre webapp GCP (ex: https://your-app.appspot.com): ").strip()

    if not base_url:
        base_url = BASE_URL
        print(f"Utilisation de l'URL par défaut: {base_url}")

    if not base_url.startswith('http'):
        base_url = f'https://{base_url}'

    # Demander le token admin
    admin_token = input("Token Admin (Appuyez sur Entrée si aucun): ").strip()

    runner = BenchmarkRunner(base_url)

    # Menu
    while True:
        print("\n" + "=" * 60)
        print("MENU:")
        print("  1. Générer les données (seed manuel)")
        print("  2. Expérience 1: Concurrence (Prérequis: dataset 'bench')")
        print("  3. Expérience 2: Posts (Automatisé)")
        print("  4. Expérience 3: Fanout (Automatisé)")
        print("  5. Tout exécuter (Automatisé)")
        print("  0. Quitter")
        print("=" * 60)

        choice = input("\nVotre choix: ").strip()

        if choice == '1':
            print("\n--- Génération de données ---")
            try:
                num_users = int(input("Nombre d'utilisateurs (ex: 1000): "))
                total_posts = int(input("Total Posts pour tous les utilisateurs (ex: 50000): "))
                followees_per_user = int(input("Followees par utilisateur (ex: 20): "))
                prefix = input("Préfixe utilisateur (ex: bench, posts1k): ").strip()

                seed_data(base_url, num_users, total_posts, followees_per_user, prefix, admin_token)
            except ValueError:
                print("❌ Entrée invalide. Veuillez entrer des nombres.")

        elif choice == '2':
            print("\n⚠ Assurez-vous d'avoir généré le dataset de base.")
            # On demande le préfixe ici pour être sûr
            prefix_input = input("Quel est le préfixe de votre dataset? (défaut: 'bench'): ").strip()
            if not prefix_input:
                prefix_input = 'bench'

            if input(f"Lancer Expérience 1 avec préfixe '{prefix_input}'? (y/n): ").lower() == 'y':
                runner.run_concurrency_experiment(prefix=prefix_input)

        elif choice == '3':
            runner.run_posts_experiment(base_url, admin_token)

        elif choice == '4':
            runner.run_fanout_experiment(base_url, admin_token)

        elif choice == '5':
            print("\n🚀 EXÉCUTION COMPLÈTE DES BENCHMARKS")

            if input("\nContinuer? (y/n): ").lower() == 'y':

                # Exécution E1
                print("\n--- Démarrage Expérience 1: Concurrence ---")
                prefix_e1 = input("Préfixe pour Expérience 1? (défaut: bench): ").strip() or 'bench'

                print(f"⚠ Rappel: Pour E1, nous supposons que le dataset '{prefix_e1}' est déjà chargé (ou vous le chargez maintenant).")
                if input(f"Voulez-vous générer le dataset '{prefix_e1}' maintenant? (y/n): ").lower() == 'y':
                    seed_data(base_url, 1000, 50000, 20, prefix_e1, admin_token)

                runner.run_concurrency_experiment(prefix=prefix_e1)

                # Exécution E2
                print("\n--- Démarrage Expérience 2: Posts ---")
                runner.run_posts_experiment(base_url, admin_token)

                # Exécution E3
                print("\n--- Démarrage Expérience 3: Fanout ---")
                runner.run_fanout_experiment(base_url, admin_token)

                print("\n" + "=" * 60)
                print("✅ TOUS LES BENCHMARKS TERMINÉS!")
                print(f"📁 Résultats et graphiques disponibles dans: {OUTPUT_DIR}/")
                print("=" * 60)

        elif choice == '0':
            print("\nAu revoir! 👋")
            break

        else:
            print("❌ Choix invalide")


if __name__ == "__main__":
    try:
        sns.set_theme(style="whitegrid")
    except Exception:
        pass

    main()
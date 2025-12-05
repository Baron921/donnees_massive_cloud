# benchmark_tinyinsta_1.py (Python Pur - ThreadPoolExecutor)

import requests
import time
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import random
from concurrent.futures import ThreadPoolExecutor
import sys

# Configuration
APP_URL = "https://test-xdsp.ew.r.appspot.com"
TIMELINE_ENDPOINT = f"{APP_URL}/api/timeline"
OUTPUT_DIR = Path("out")

# Plage d'utilisateurs (assumant 1000 utilisateurs nommés user1 à user1000)
USER_NAMES = [f"user{i}" for i in range(1, 1001)]
OUTPUT_DIR.mkdir(exist_ok=True)


# --- Fonctions de test de charge (Python Pur) ---




def fetch_timeline(user, url, limit=20):
    """Effectue une seule requête de timeline et retourne la latence."""
    # ... (code inchangé pour le corps de la fonction) ...
    try:
        start = time.perf_counter()
        response = requests.get(
            f"{url}?user={user}&limit={limit}",
            timeout=600,
            verify=True
        )
        end = time.perf_counter()
        latency_ms = (end - start) * 1000

        if response.status_code < 200 or response.status_code >= 300:
            return None, 1, user # Retourne aussi l'utilisateur en cas d'échec

        return latency_ms, 0, user # Retourne la latence, 0 échec, et le nom d'utilisateur

    except requests.exceptions.Timeout:
        return None, 1, user
    except requests.exceptions.RequestException:
        return None, 1, user


def run_concurrent_test(num_requests, concurrency):
    """
    Simule la charge en utilisant ThreadPoolExecutor, avec rotation des utilisateurs.
    Retourne (avg_time, failed_count, users_list).
    """
    all_latencies = []
    failed_count = 0
    users_list = [] # NOUVEAU : Liste pour stocker les utilisateurs ciblés

    # La fonction à exécuter par chaque thread
    def thread_worker():
        user = random.choice(USER_NAMES)
        # La fonction fetch_timeline doit maintenant retourner 3 valeurs
        latency, failed, user_name = fetch_timeline(user, TIMELINE_ENDPOINT)
        return latency, failed, user_name

    # Utilisation d'un pool de threads pour simuler la concurrence (-c)
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(thread_worker) for _ in range(num_requests)]

        # Collecter les résultats
        for future in futures:
            try:
                latency, failed, user_name = future.result() # DÉSÉRIALISATION DES 3 VALEURS

                users_list.append(user_name) # NOUVEAU : On stocke le nom d'utilisateur

                if latency is not None:
                    all_latencies.append(latency)
                else:
                    failed_count += 1
            except Exception:
                failed_count += 1

    if not all_latencies:
        return None, num_requests, users_list

    avg_time = np.mean(all_latencies)
    return avg_time, failed_count, users_list


# --- Fonctions de Benchmark (Adaptées) ---

def benchmark_concurrency():
    """TEST 1 : Benchmark Concurrence. Utilise la rotation des utilisateurs."""
    print("\n" + "="*60)
    print("TEST 1: BENCHMARK CONCURRENCE (Python Pur - Utilisateurs Distincts)")
    print("==================================================================")

    concurrency_levels = [1, 10, 20, 50, 100, 1000]
    results = []
    num_requests = 50

    for conc in concurrency_levels:
        print(f"\nTest avec {conc} utilisateur(s) distincts simultanés... (n={num_requests})")

        for run in range(1, 4):  # 3 runs
            print(f"  Run {run}/3...", end=" ", flush=True)

            # CORRECTION : Récupération des trois valeurs retournées
            avg_time, failed, users_list = run_concurrent_test(num_requests=num_requests, concurrency=conc)

            # Affichage des utilisateurs ciblés (les 10 premiers)
            sample_size = min(10, len(users_list))
            print(f" (Users ciblés: {', '.join(users_list[:sample_size])}... [{len(users_list)} total])", end=" ")

            if avg_time is not None:
                print(f"{avg_time:.2f}ms (Failed: {failed})")
                results.append({
                    'PARAM': conc,
                    'AVG_TIME': f"{avg_time:.2f}ms",
                    'RUN': run,
                    'FAILED': failed
                })
            else:
                print(f"Failed (Total failures: {failed})")
                results.append({
                    'PARAM': conc,
                    'AVG_TIME': 'N/A',
                    'RUN': run,
                    'FAILED': 1
                })

            time.sleep(5)

            # Écriture du fichier CSV
    csv_path = OUTPUT_DIR / "conc.csv"
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['PARAM', 'AVG_TIME', 'RUN', 'FAILED'])
        writer.writeheader()
        writer.writerows(results)

    print(f"\nRésultats enregistrés dans {csv_path}")
    return results


def benchmark_posts():
    """TEST 2 : Échelle avec nombre de publications (c=50, f=20)."""
    print("\n" + "="*60)
    print("TEST 2: POSTS BENCHMARK (Python Pur)")
    print("="*60)

    post_counts = [10, 100, 1000]
    results = []
    concurrency = 50
    num_requests = 50

    for posts in post_counts:
        # NOTE : LE PEUPLEMENT MANUEL DOIT ÊTRE FAIT ICI
        print(f"\nTest avec {posts} posts/user... (Charge c={concurrency})")

        for run in range(1, 4):
            print(f"  Run {run}/3...", end=" ", flush=True)
            avg_time, failed = run_concurrent_test(num_requests=num_requests, concurrency=concurrency)
            # ... (Logique d'enregistrement dans results) ...

            if avg_time is not None:
                print(f" {avg_time:.2f}ms (Failed: {failed})")
                results.append({
                    'PARAM': posts,
                    'AVG_TIME': f"{avg_time:.2f}ms",
                    'RUN': run,
                    'FAILED': failed
                })
            else:
                print(f" Failed")
                results.append({
                    'PARAM': posts,
                    'AVG_TIME': 'N/A',
                    'RUN': run,
                    'FAILED': 1
                })
            time.sleep(5)

    # Écriture du fichier CSV
    csv_path = OUTPUT_DIR / "post.csv"
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['PARAM', 'AVG_TIME', 'RUN', 'FAILED'])
        writer.writeheader()
        writer.writerows(results)

    print(f"\n Resultats sauvegardés dans {csv_path}")
    return results


def benchmark_fanout():
    """TEST 3 : Échelle avec nombre d'abonnés (c=50, p/u=100)."""
    print("\n" + "="*60)
    print("TEST 3: FANOUT (FOLLOWERS) BENCHMARK (Python Pur)")
    print("="*60)

    follower_counts = [10, 50, 100]
    results = []
    concurrency = 50
    num_requests = 50

    for followers in follower_counts:
        # NOTE : LE PEUPLEMENT MANUEL DOIT ÊTRE FAIT ICI
        print(f"\n Test avec {followers} followers/user... (Charge c={concurrency})")

        for run in range(1, 4):
            print(f"  Run {run}/3...", end=" ", flush=True)

            avg_time, failed = run_concurrent_test(num_requests=num_requests, concurrency=concurrency)

            if avg_time is not None:
                print(f" {avg_time:.2f}ms (Failed: {failed})")
                results.append({
                    'PARAM': followers,
                    'AVG_TIME': f"{avg_time:.2f}ms",
                    'RUN': run,
                    'FAILED': failed
                })
            else:
                print(f" Failed")
                results.append({
                    'PARAM': followers,
                    'AVG_TIME': 'N/A',
                    'RUN': run,
                    'FAILED': 1
                })

            time.sleep(5)

    # Écriture du fichier CSV
    csv_path = OUTPUT_DIR / "fanout.csv"
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['PARAM', 'AVG_TIME', 'RUN', 'FAILED'])
        writer.writeheader()
        writer.writerows(results)

    print(f"\n Resultats enrégistrés dans {csv_path}")
    return results


def parse_time(time_str):
    """Parse time string like '1065.99ms' to float"""
    if time_str == 'N/A':
        return None
    return float(time_str.replace('ms', ''))


def create_barplot(csv_file, output_file, title, xlabel):
    """Création de l'histogramme avec variance à partir de données CSV"""
    # Lecture du fichier CSV
    data = {}
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            param = int(row['PARAM'])
            time_val = parse_time(row['AVG_TIME'])

            if time_val is not None:
                if param not in data:
                    data[param] = []
                data[param].append(time_val)

    # Calcul de la moyenne et l'écart type
    params = sorted(data.keys())
    means = [np.mean(data[p]) for p in params]
    stds = [np.std(data[p]) for p in params]

    # Création du graphique
    fig, ax = plt.subplots(figsize=(10, 6))
    x_pos = np.arange(len(params))

    bars = ax.bar(x_pos, means, yerr=stds, capsize=5, alpha=0.7,
                  color='steelblue', edgecolor='black', linewidth=1.2)

    ax.set_xlabel(xlabel, fontsize=12, fontweight='bold')
    ax.set_ylabel('Average Response Time (ms)', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(params)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    # Add value labels on bars
    for i, (m, s) in enumerate(zip(means, stds)):
        ax.text(i, m + s + max(means)*0.02, f'{m:.0f}±{s:.0f}ms',
                ha='center', va='bottom', fontsize=9)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f" Plot enrégistré dans {output_file}")
    plt.close()


def generate_plots():
    """Génère les trois graphiques"""
    print("\n" + "="*60)
    print(" GÉNÉRATION DES GRAPHIQUES ")
    print("="*60 + "\n")

    create_barplot(
        OUTPUT_DIR / "conc.csv",
        OUTPUT_DIR / "conc.png",
        "Timeline Performance vs Concurrent Users",
        "Number of Concurrent Users"
    )

    create_barplot(
        OUTPUT_DIR / "post.csv",
        OUTPUT_DIR / "post.png",
        "Timeline Performance vs Posts per User",
        "Number of Posts per User"
    )

    create_barplot(
        OUTPUT_DIR / "fanout.csv",
        OUTPUT_DIR / "fanout.png",
        "Timeline Performance vs Followers per User",
        "Number of Followers per User"
    )

# --- Fonction Main (À inclure avec les fonctions de visualisation) ---
def main():
    print("\n" + "🚀"*30)
    print(" "*20 + "TINYINSTA BENCHMARK (PYTHON PUR)")
    print("🚀"*30 + "\n")

    start_time = time.time()

    # Exécution des benchmarks
    benchmark_concurrency()
    #benchmark_posts()
    #benchmark_fanout()

    generate_plots()

    elapsed = time.time() - start_time

    print("\n" + "="*60)
    print(f" TOUTES LES ÉTAPES DE RÉFÉRENCE ACHEVÉES en {elapsed:.1f}s")
    print("="*60)
    print(f"\n Fichiers de sortie classés dans '{OUTPUT_DIR}/':")
    print("   - conc.csv, post.csv, fanout.csv")
    print("   - conc.png, post.png, fanout.png")

    print("\n" + "="*60)
    print(f"✅ Benchmark terminé en {elapsed:.1f}s")
    print("="*60)

if __name__ == "__main__":
    main()
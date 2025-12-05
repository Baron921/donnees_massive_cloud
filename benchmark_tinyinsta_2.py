# benchmark_tinyinsta_2.py (Locust Orchestrator)

import subprocess
import csv
import time
from pathlib import Path
import numpy as np
import sys

# Configuration
APP_URL = "https://test-xdsp.ew.r.appspot.com"
OUTPUT_DIR = Path("out")
OUTPUT_DIR.mkdir(exist_ok=True)


# --- Fonction de test de charge (Locust) ---

def run_locust_test(num_users, duration_seconds, run_tag):
    """
    Exécute Locust en mode headless (sans interface) pour simuler une charge.
    """

    report_base = f"locust_run_{run_tag}_{int(time.time())}"

    cmd = [
        "locust", "-f", "locustfile.py",
        "--host", APP_URL,
        "--headless",
        "--users", str(num_users),          # Paramètre C
        "--spawn-rate", str(max(1, num_users // 10)), # Vitesse de spawn
        "--run-time", f"{duration_seconds}s",
        "--csv", str(OUTPUT_DIR / report_base) # Génère un CSV dans out/
    ]

    try:
        # Timeout plus long que la durée d'exécution
        subprocess.run(cmd, check=True, timeout=duration_seconds + 60)
    except Exception:
        print("  Locust n'a pas pu se terminer correctement. Tentative d'analyse.")

    # Lecture du fichier CSV généré par Locust
    stats_file = OUTPUT_DIR / f"{report_base}_stats.csv"

    if stats_file.exists():
        with open(stats_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # La ligne agrégée 'Aggregated' donne les moyennes globales
                if row['Name'] == 'Aggregated':
                    avg_time_ms = float(row['Average Response Time'])
                    failed_count = int(row['Failure Count'])
                    return avg_time_ms, failed_count

    return None, 1 # Échec


# --- Fonctions de Benchmark (Utilisation de Locust) ---

def benchmark_concurrency_locust():
    """
    TEST 1 : Passage à l'échelle sur la charge (Locust).
    """
    print("\n" + "="*60)
    print("TEST 1: BENCHMARK CONCURRENCE (Locust - Utilisateurs Distincts)")
    print("===============================================================")

    concurrency_levels = [1, 10, 20, 50, 100, 1000]
    results = []
    duration_seconds = 30 # Durée de chaque test (à ajuster si l'échantillon est insuffisant)

    for conc in concurrency_levels:
        print(f"\nTest avec {conc} utilisateur(s) distincts (Durée: {duration_seconds}s)")

        for run in range(1, 4):  # 3 runs
            print(f"  Run {run}/3...", end=" ", flush=True)

            avg_time, failed = run_locust_test(num_users=conc, duration_seconds=duration_seconds, run_tag=f"conc_{conc}_r{run}")

            if avg_time is not None:
                print(f"{avg_time:.2f}ms (Failed: {failed})")
                results.append({
                    'PARAM': conc,
                    'AVG_TIME': f"{avg_time:.2f}ms",
                    'RUN': run,
                    'FAILED': failed
                })
            else:
                print(f"Failed")
                results.append({
                    'PARAM': conc,
                    'AVG_TIME': 'N/A',
                    'RUN': run,
                    'FAILED': 1
                })

            time.sleep(5)

            # Écriture du fichier CSV final
    csv_path = OUTPUT_DIR / "conc.csv"
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['PARAM', 'AVG_TIME', 'RUN', 'FAILED'])
        writer.writeheader()
        writer.writerows(results)

    print(f"\nRésultats enregistrés dans {csv_path}")
    return results


# NOTE : benchmark_posts_locust et benchmark_fanout_locust seraient structurées
# de la même manière, en utilisant run_locust_test avec num_users=50.

# --- Fonction Main (À inclure avec les fonctions de visualisation) ---
def main():
    print("\n" + "🐍"*30)
    print(" "*20 + "TINYINSTA BENCHMARK (LOCUST ORCHESTRATOR)")
    print("🐍"*30 + "\n")
    print(f"Target: {APP_URL}")
    print(">>> ASSUREZ-VOUS D'AVOIR LE FICHIER 'locustfile.py' AU MÊME NIVEAU.")

    start_time = time.time()

    # Exécution des benchmarks
    benchmark_concurrency_locust()
    # benchmark_posts_locust()
    # benchmark_fanout_locust()

    # Génération des graphiques (Assurez-vous d'avoir les fonctions de visualisation)
    # generate_plots()

    elapsed = time.time() - start_time

    print("\n" + "="*60)
    print(f"✅ Benchmark de Concurrence terminé en {elapsed:.1f}s")
    print("="*60)

if __name__ == "__main__":
    main()
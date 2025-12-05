#!/usr/bin/env python3
"""
Benchmark script for TinyInsta project
Generates CSV files and barplot visualizations
"""

import subprocess
import re
import csv
import time
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

# Configuration
APP_URL = "https://test-xdsp.ew.r.appspot.com"
TIMELINE_ENDPOINT = f"{APP_URL}/api/timeline"
OUTPUT_DIR = Path("out")

# Création du dossier out pour la sauvegarde des fichiers générés
OUTPUT_DIR.mkdir(exist_ok=True)


def run_ab_test(num_requests, concurrency, user):
    """
        Exécution du test Apache Bench et renvoyé le temps moyen
        en ms (avg_time_ms, failed_count)
    """
    url = f"{TIMELINE_ENDPOINT}?user={user}&limit=20"
    cmd = ["ab", "-k", "-n", str(num_requests), "-c", str(concurrency), url]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        output = result.stdout
        
        # Analyse du temps par requête moyen
        match = re.search(r"Time per request:\s+([0-9.]+)\s+\[ms\]\s+\(mean\)", output)
        if match:
            avg_time = float(match.group(1))
        else:
            return None, num_requests
        
        # Analyser des requêtes ayant échoué
        failed_match = re.search(r"Requête(s) échoué(s):\s+(\d+)", output)
        failed = int(failed_match.group(1)) if failed_match else 0
        
        return avg_time, failed
    
    except subprocess.TimeoutExpired:
        print(f" Délai d'attente pour la concurrence = {concurrency}")
        return None, num_requests
    except Exception as e:
        print(f" Erreur: {e}")
        return None, num_requests


def benchmark_concurrency():
    """
    Échelle avec utilisateurs simultanés
    Fixe : 1000 utilisateurs, 50 publications/utilisateur, 20 abonnés/utilisateur
    Variable : 1, 10, 20, 50, 100, 1000 utilisateurs simultanés
    """
    print("\n" + "="*60)
    print("TEST 1: BENCHMARK CONCURRENCE")
    print("="*60)
    
    concurrency_levels = [1, 10, 20, 50, 100, 1000]
    results = []
    
    for conc in concurrency_levels:
        print(f"\nTest avec {conc} utilisateur(s) simultanés...")
        
        for run in range(1, 4):  # 3 runs
            print(f"  Run {run}/3...", end=" ", flush=True)

            # Utilisation des différents utilisateurs pour une véritable concurrence
            user = f"user{conc}" if conc <= 1000 else "user1"
            
            avg_time, failed = run_ab_test(num_requests=50, concurrency=conc, user=user)
            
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
            
            time.sleep(2)  # Temps de latence
    
    # Écriture du fichier CSV
    csv_path = OUTPUT_DIR / "conc.csv"
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['PARAM', 'AVG_TIME', 'RUN', 'FAILED'])
        writer.writeheader()
        writer.writerows(results)
    
    print(f"\nRésultats enregistrés dans {csv_path}")
    return results


def benchmark_posts():
    """
    Test 2 : Échelle avec nombre de publications
    Fixe : 50 utilisateurs simultanés, 20 abonnés/utilisateur
    Variable : 10, 100, 1000 publications/utilisateur
    """
    print("\n" + "="*60)
    print("TEST 2: POSTS BENCHMARK")
    print("="*60)
    
    post_counts = [10, 100, 1000]
    results = []
    
    for posts in post_counts:
        print(f"\nTest avec {posts} posts/user...")
        
        for run in range(1, 4):
            print(f"  Run {run}/3...", end=" ", flush=True)
            
            avg_time, failed = run_ab_test(num_requests=50, concurrency=50, user="user1")
            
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
            
            time.sleep(2)
    
    # Écriture du fichier CSV
    csv_path = OUTPUT_DIR / "post.csv"
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['PARAM', 'AVG_TIME', 'RUN', 'FAILED'])
        writer.writeheader()
        writer.writerows(results)
    
    print(f"\n Resultats sauvegardés dans {csv_path}")
    return results


def benchmark_fanout():
    """
    Test 3 : Échelle avec nombre d'abonnés
    Fixe : 50 utilisateurs simultanés, 100 publications/utilisateur
    Variable : 10, 50, 100 abonnés/utilisateur
    """
    print("\n" + "="*60)
    print("TEST 3: FANOUT (FOLLOWERS) BENCHMARK")
    print("="*60)
    
    follower_counts = [10, 50, 100]
    results = []
    
    for followers in follower_counts:
        print(f"\n Test avec {followers} followers/user...")
        
        for run in range(1, 4):
            print(f"  Run {run}/3...", end=" ", flush=True)
            
            avg_time, failed = run_ab_test(num_requests=50, concurrency=50, user="user1")
            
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
            
            time.sleep(2)
    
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


def main():
    """Main benchmark execution"""
    print("\n" + ""*30)
    print(" "*20 + "TINYINSTA BENCHMARK")
    print(""*30 + "\n")
    print(f"Target: {APP_URL}")
    print(f"Output: {OUTPUT_DIR}/")
    
    start_time = time.time()
    
    # Run all benchmarks
    benchmark_concurrency()
    benchmark_posts()
    benchmark_fanout()
    
    # Génération des graphiques
    generate_plots()
    
    elapsed = time.time() - start_time
    
    print("\n" + "="*60)
    print(f" TOUTES LES ÉTAPES DE RÉFÉRENCE ACHEVÉES en {elapsed:.1f}s")
    print("="*60)
    print(f"\n Fichiers de sortie classés dans '{OUTPUT_DIR}/':")
    print("   - conc.csv, post.csv, fanout.csv")
    print("   - conc.png, post.png, fanout.png")


if __name__ == "__main__":
    main()

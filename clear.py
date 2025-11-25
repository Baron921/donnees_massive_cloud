#!/usr/bin/env python3
"""
Script Python pour vider itérativement les kinds
Post et User de Google Cloud Datastore.
"""
import sys
from google.cloud import datastore

# Les kinds (types d'entités) à supprimer
KINDS_TO_DELETE = ['Post', 'User']
BATCH_SIZE = 500

def delete_kind_in_batches(client: datastore.Client, kind_name: str):
    """
    Supprime toutes les entités d'un kind donné par lots.
    """
    total_deleted = 0

    print(f"\n--- Démarrage de la suppression du kind : {kind_name} ---")

    while True:
        # Créer une requête pour récupérer seulement les clés
        query = client.query(kind=kind_name)
        query.keys_only()

        # Récupérer un lot de clés
        results = list(query.fetch(limit=BATCH_SIZE))

        # S'il n'y a plus de résultats, on a terminé
        if not results:
            break

        keys_to_delete = [entity.key for entity in results]
        count = len(keys_to_delete)

        # Supprimer le lot
        client.delete_multi(keys_to_delete)
        total_deleted += count

        # Afficher la progression
        sys.stdout.write(f"  -> Supprimé : {total_deleted} entités de type {kind_name}...\r")
        sys.stdout.flush()

    print(f"\n--- Suppression de {kind_name} terminée. Total supprimé : {total_deleted}. ---")
    return total_deleted

def main():
    try:
        # S'assure de la validité de l'authentification et que le projet est sélectionné (via gcloud init)
        client = datastore.Client()
    except Exception as e:
        print(f"Echec de connexion au datastore : {e}")
        print("Il se pourrait que vous ne soyez pas authentifié via 'gcloud auth application-default login'.")
        sys.exit(1)

    all_deleted = 0

    # Supprime les posts en premier (le plus grand volume)
    all_deleted += delete_kind_in_batches(client, 'Post')

    # Supprime les users ensuite
    all_deleted += delete_kind_in_batches(client, 'User')

    print(f"\n--- Nettoyage total terminé. {all_deleted} entités supprimées. ---")


if __name__ == '__main__':
    main()
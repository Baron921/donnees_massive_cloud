# locustfile.py

from locust import HttpUser, task, between
import random

# La liste des 1000 utilisateurs
USER_NAMES = [f"user{i}" for i in range(1, 1001)]

class TimelineUser(HttpUser):
    host = "https://test-xdsp.ew.r.appspot.com" # L'hôte peut être écrasé par --host en ligne de commande
    wait_time = between(1, 3)

    @task
    def get_timeline(self):
        """
        Simule une requête de timeline pour un utilisateur distinct choisi aléatoirement.
        """
        username = random.choice(USER_NAMES)

        self.client.get(
            f"/api/timeline?user={username}&limit=20",
            name="timeline"
        )
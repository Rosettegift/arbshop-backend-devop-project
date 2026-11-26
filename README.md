# ArbShop Backend & CI/CD (Jenkins + Kubernetes + Prometheus + Grafana)

Ce dossier contient la structure complète du backend **ArbShop** (Python / FastAPI) prête pour :
1. L'exécution et les tests locaux immédiats (même sans Jenkins, Minikube, Prometheus ou Grafana installés).
2. La conteneurisation Docker (`backend/Dockerfile`).
3. La chaîne CI/CD automatisée via `Jenkinsfile`.
4. Le déploiement sur Kubernetes (`k8s/deployment.yaml` et `k8s/service.yaml`).
5. L'observabilité avec Prometheus (`monitoring/prometheus.yml`) et Grafana.

## Démarrage rapide en local (sans outils DevOps installés)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoints disponibles :
- `GET /health` : état du service
- `GET /api/products` : catalogue ArbShop
- `POST /api/orders` : création de commande + génération du lien WhatsApp
- `GET /api/orders` : liste des commandes
- `POST /api/admin/login` : connexion admin
- `GET /metrics` : métriques exposées pour Prometheus
- `GET /docs` : documentation interactive Swagger

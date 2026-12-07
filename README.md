# Supervision et déploiement d’une application sur Kubernetes (Minikube)

Ce projet présente le déploiement complet d'une application conteneurisée (**API REST Flask + PostgreSQL**) sur un cluster **Kubernetes (Minikube)**, 
incluant la gestion des configurations et secrets, la persistance des données, la haute disponibilité avec mises à jour sans interruption (*Rolling Update*), 
le contrôle de santé (*Liveness* & *Readiness Probes*), ainsi que l'observabilité temps réel via **Prometheus** et **Grafana**.

---

## Architecture du projet

```text
                    ┌──────────────── Minikube ────────────────┐
                    │  Namespace: demo                          │
 Utilisateur ──────►│  Service api (ClusterIP :80)              │
 (port-forward)     │     ├── Pod api #1  ┐                     │
                    │     ├── Pod api #2  ├ Deployment (3 rép.) │
                    │     └── Pod api #3  ┘  /metrics, probes   │
                    │            │ (DB_HOST via ConfigMap)      │
                    │            ▼                              │
                    │  Service postgres (ClusterIP :5432)       │
                    │     └── Pod postgres ── PVC (1Gi)         │
                    │                                           │
                    │  Namespace: monitoring                    │
                    │  Prometheus ──scrape /metrics──► pods api │
                    │      ▲  (via ServiceMonitor)              │
                    │  Grafana (dashboard 3 métriques)          │
                    └───────────────────────────────────────────┘

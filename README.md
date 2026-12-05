# Excusator — Application

Générateur d'excuses pour la vie étudiante, avec **certificat officiel** téléchargeable.

- Dépôt de l'infrastructure : <https://github.com/EloiCuvelier/excusator-infra>
- Application en ligne : <https://app-excusator-prod-mmxjk.azurewebsites.net>
## Fonctionnement

1. L'utilisateur choisit une **situation** (retard, rendu oublié…) et un **niveau de crédibilité** (plausible, douteux, absurde).
2. L'application web génère l'excuse et l'enregistre dans **Azure Table Storage**.
3. Les visiteurs votent 👍 / 👎 ; les meilleures excuses apparaissent dans le **Hall of Fame**.
4. Sur demande, un message est déposé dans **Azure Queue Storage**. Le **worker Azure Functions** génère alors l'image du certificat, la stocke dans **Azure Blob Storage** et met l'excuse au statut « prêt ».

```
Navigateur ──HTTPS──▶ Web App (Flask) ──▶ Table « excuses »
                           │  ▲
                           │  └──── Blob « certificates » ◀──┐
                           ▼                                  │
                    Queue « certificate-requests » ──▶ Function (worker)
```

## Structure

```
web/    application Flask (container excusator-web)
  app.py           routes
  generator.py     génération des excuses
  repository.py    accès Table/Queue/Blob (Azure) ou mémoire (local, tests)
  tests/           tests pytest
func/   worker Azure Functions (container excusator-func)
  function_app.py  déclencheur sur la file
  certificate.py   dessin du certificat (Pillow)
  tests/           tests pytest
.github/workflows/ci.yml   tests, build Docker, détection de secrets
```

## Routes principales

| Route | Rôle |
|---|---|
| `GET /` | Formulaire : choix de la situation et du niveau de crédibilité |
| `POST /generate` | Génère et enregistre une excuse |
| `GET /excuse/<id>` | Affiche l'excuse, le vote et le certificat |
| `GET /health` | Sonde de santé (`{"status": "ok"}`) |

## Configuration (variables d'environnement)

Aucune valeur n'est codée en dur (12-Factor). En production, elles sont fournies par Terraform et les secrets viennent du Key Vault.

| Variable | Rôle |
|---|---|
| `STORAGE_ACCOUNT_NAME` | Compte de stockage. Absent ⇒ stockage en mémoire (mode local) |
| `TABLE_NAME`, `QUEUE_NAME`, `BLOB_CONTAINER_NAME` | Noms des ressources de stockage |
| `AZURE_CLIENT_ID` | Identité managée utilisée pour s'authentifier (aucune clé) |
| `SECRET_KEY` | Clé Flask (référence Key Vault) |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Télémétrie (référence Key Vault) |

## Lancer en local

```bash
cd web
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python app.py            # http://localhost:8000 (stockage en mémoire)
pytest -v
```

Tests du worker :

```bash
cd func
pip install -r requirements-dev.txt
pytest -v
```

## Déployer sur Azure

L'infrastructure doit déjà être créée (voir le dépôt infra). Depuis Azure Cloud Shell :

```bash
ACR=<nom de l'ACR>   # terraform output -raw acr_name
az acr build -r $ACR -t excusator-web:latest  ./web
az acr build -r $ACR -t excusator-func:latest ./func

az webapp restart      -g <resource_group> -n <web_app_name>
az functionapp restart -g <resource_group> -n <function_app_name>
```

## Intégration continue (GitHub Actions)

Le workflow `.github/workflows/ci.yml` s'exécute à chaque Pull Request et à chaque push sur `main` :

| Job | Rôle |
|---|---|
| `tests web` | `pytest` sur l'application Flask (26 tests) |
| `tests worker` | `pytest` sur la Function de génération des certificats (2 tests) |
| `docker build` | construit les images web et worker (après les deux jobs de tests) |
| `Recherche de secrets` | Gitleaks sur tout l'historique Git |

Le déploiement continu (CD) n'est pas mis en place : les images sont construites à la main avec `az acr build` (voir ci-dessus).

## Contribuer

- `main` est protégée par un ruleset : Pull Request obligatoire, les 4 jobs de la CI doivent être verts, pas de force push ni de suppression.
- Une branche par tâche (`feat/…`, `fix/…`), commits au format Conventional Commits.

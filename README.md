# Expérimentation : Agent AIOps Simulé (style K8sGPT)

## Diagnostic automatisé d'incidents Kubernetes via LLM

**Master 2 Informatique – Projet DevOps – URCA 2025-2026**

---

## Objectif

Évaluer la capacité de différents LLMs à diagnostiquer automatiquement des incidents Kubernetes, en comparant :
- **2 modèles** : GPT-4o-mini (OpenAI) vs Mistral Small (Mistral AI)
- **3 stratégies de prompting** : Zero-shot, Few-shot, Chain-of-Thought
- **6 scénarios de fautes** : OOMKilled, CrashLoopBackOff, ImagePullBackOff, PVC Pending, Ingress 502, CPU Throttling

## Structure du projet

```
experimentation/
├── main.py           # Script principal — lance l'expérimentation
├── scenarios.py      # 6 scénarios K8s avec outputs kubectl réalistes
├── prompts.py        # 3 stratégies de prompting (zero-shot, few-shot, CoT)
├── evaluator.py      # Évaluateur automatique (scoring par keywords)
├── visualize.py      # Génération des graphiques (matplotlib)
├── .env.example      # Template pour les clés API
├── README.md         # Ce fichier
└── results/          # Résultats générés (CSV + JSON + graphiques)
```

## Installation

```bash
# 1. Cloner ou copier le dossier experimentation/
cd experimentation

# 2. Installer les dépendances
pip install openai mistralai pandas tabulate matplotlib python-dotenv

# 3. Configurer les clés API
cp .env.example .env
# Éditer .env avec vos clés API
```

## Configuration des clés API

Créez un fichier `.env` :

```
OPENAI_API_KEY=sk-proj-...
MISTRAL_API_KEY=...
```

**Où obtenir les clés :**
- OpenAI : https://platform.openai.com/api-keys
- Mistral : https://console.mistral.ai/api-keys/

> **Coût estimé** : ~0.50€ pour l'expérimentation complète (36 appels API)

## Utilisation

### Lancer l'expérimentation complète

```bash
python main.py
```

Cela va :
1. Exécuter 36 tests (6 scénarios × 2 modèles × 3 stratégies)
2. Afficher les résultats en temps réel dans le terminal
3. Sauvegarder en CSV + JSON dans `results/`

### Mode démo (sans clés API)

```bash
# Sans .env configuré, le script affiche les scénarios et prompts
python main.py
```

### Générer les graphiques

```bash
python visualize.py results/results_XXXXXXXX.csv
```

Graphiques générés :
- `diagnostic_scores.png` — Score diagnostic par modèle × stratégie
- `remediation_scores.png` — Score remédiation par modèle × stratégie
- `response_times.png` — Temps de réponse moyen
- `command_accuracy.png` — Taux de commandes kubectl correctes
- `heatmap_diagnostic.png` — Heatmap détaillée par scénario

### Tester l'évaluateur seul

```bash
python evaluator.py
```

## Métriques d'évaluation

| Métrique | Échelle | Description |
|----------|---------|-------------|
| **diagnostic_score** | 0-3 | Qualité du diagnostic (cause racine identifiée ?) |
| **remediation_score** | 0-3 | Qualité de la remédiation proposée |
| **command_correct** | bool | La commande kubectl est-elle pertinente ? |
| **time_seconds** | float | Temps de réponse de l'API |

### Grille de scoring

| Score | Signification |
|-------|--------------|
| **3** | Excellent — cause racine précise + détails techniques |
| **2** | Correct — cause identifiée |
| **1** | Partiel — quelques éléments corrects |
| **0** | Incorrect — diagnostic hors sujet |

## Les 6 scénarios

| # | Scénario | Cause racine | Difficulté |
|---|----------|-------------|------------|
| 1 | **OOMKilled** | Limite mémoire 512Mi dépassée par le cache | Facile |
| 2 | **CrashLoopBackOff** | Mauvais port Redis (6380 vs 6379) | Moyen |
| 3 | **ImagePullBackOff** | Tag d'image inexistant dans le registry | Facile |
| 4 | **PVC Pending** | StorageClass inexistante | Moyen |
| 5 | **Ingress 502** | Mismatch port Ingress (8080) vs app (3000) | Difficile |
| 6 | **CPU Throttling** | Limite CPU 500m saturée à 99.6% | Moyen |

## Personnalisation

### Ajouter un modèle

Dans `main.py`, ajoutez au dict `MODELS` :

```python
MODELS = {
    ...
    "llama-3": {
        "provider": "openai",  # Compatible OpenAI API
        "model_id": "llama-3-70b",
    },
}
```

### Ajouter un scénario

Dans `scenarios.py`, ajoutez à `SCENARIOS` et `GROUND_TRUTH`.

### Modifier les stratégies de prompting

Éditez `prompts.py` pour ajuster les system prompts, les exemples few-shot, ou ajouter de nouvelles stratégies.

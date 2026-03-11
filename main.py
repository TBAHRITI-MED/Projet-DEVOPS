"""
=============================================================================
  EXPÉRIMENTATION : Agent AIOps Simulé (style K8sGPT)
  Diagnostic automatisé d'incidents Kubernetes via LLM
=============================================================================
  Auteurs : Yanis Yahia Ouahmed, Mohammed Tbahriti, [Prénom NOM]
  Master 2 Informatique - Projet DevOps - URCA 2025-2026
=============================================================================

  PRÉREQUIS :
    pip install openai mistralai pandas tabulate python-dotenv

  USAGE :
    1. Créer un fichier .env avec vos clés API :
       OPENAI_API_KEY=sk-...
       MISTRAL_API_KEY=...

    2. Lancer l'expérimentation :
       python main.py

    3. Les résultats seront sauvegardés dans le dossier results/
"""

import os
import json
import time
import csv
from datetime import datetime
from dotenv import load_dotenv

from scenarios import SCENARIOS, GROUND_TRUTH
from prompts import build_prompt
from evaluator import evaluate_response

# ============================================================================
# CONFIGURATION
# ============================================================================

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")

# Modèles à tester
MODELS = {
    "gpt-4o-mini": {
        "provider": "openai",
        "model_id": "gpt-4o-mini",
    },
    "mistral-small": {
        "provider": "mistral",
        "model_id": "mistral-small-latest",
    },
}

# Stratégies de prompting à comparer
STRATEGIES = ["zero_shot", "few_shot", "chain_of_thought"]

# Dossier de résultats
RESULTS_DIR = "results"
os.makedirs(RESULTS_DIR, exist_ok=True)


# ============================================================================
# FONCTIONS D'APPEL AUX LLMs
# ============================================================================

def call_openai(model_id: str, system_prompt: str, user_prompt: str) -> dict:
    """Appel à l'API OpenAI."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)

    start = time.time()
    response = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,  # Basse pour reproductibilité
        max_tokens=1500,
    )
    elapsed = time.time() - start

    return {
        "content": response.choices[0].message.content,
        "tokens_in": response.usage.prompt_tokens,
        "tokens_out": response.usage.completion_tokens,
        "time_seconds": round(elapsed, 2),
    }


def call_mistral(model_id: str, system_prompt: str, user_prompt: str) -> dict:
    """Appel à l'API Mistral."""
    from mistralai.client import Mistral

    client = Mistral(api_key=MISTRAL_API_KEY)

    start = time.time()
    response = client.chat.complete(
        model=model_id,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        max_tokens=1500,
    )
    elapsed = time.time() - start

    return {
        "content": response.choices[0].message.content,
        "tokens_in": response.usage.prompt_tokens,
        "tokens_out": response.usage.completion_tokens,
        "time_seconds": round(elapsed, 2),
    }


def call_llm(model_name: str, system_prompt: str, user_prompt: str) -> dict:
    """Dispatch vers le bon provider."""
    config = MODELS[model_name]
    provider = config["provider"]
    model_id = config["model_id"]

    if provider == "openai":
        return call_openai(model_id, system_prompt, user_prompt)
    elif provider == "mistral":
        return call_mistral(model_id, system_prompt, user_prompt)
    else:
        raise ValueError(f"Provider inconnu : {provider}")


# ============================================================================
# BOUCLE D'EXPÉRIMENTATION PRINCIPALE
# ============================================================================

def run_experiment():
    """Lance toutes les combinaisons (scénario × modèle × stratégie)."""

    results = []
    total = len(SCENARIOS) * len(MODELS) * len(STRATEGIES)
    current = 0

    print("=" * 70)
    print("  EXPÉRIMENTATION : Agent AIOps Simulé")
    print(f"  {len(SCENARIOS)} scénarios × {len(MODELS)} modèles × {len(STRATEGIES)} stratégies = {total} tests")
    print("=" * 70)

    for scenario in SCENARIOS:
        scenario_name = scenario["name"]
        kubectl_output = scenario["kubectl_output"]
        logs = scenario.get("logs", "")
        events = scenario.get("events", "")

        for model_name in MODELS:
            for strategy in STRATEGIES:
                current += 1
                print(f"\n[{current}/{total}] {scenario_name} | {model_name} | {strategy}")
                print("-" * 50)

                # 1. Construire le prompt
                system_prompt, user_prompt = build_prompt(
                    strategy=strategy,
                    kubectl_output=kubectl_output,
                    logs=logs,
                    events=events,
                )

                # 2. Appeler le LLM
                try:
                    response = call_llm(model_name, system_prompt, user_prompt)
                    llm_output = response["content"]
                    time_s = response["time_seconds"]
                    tokens_in = response["tokens_in"]
                    tokens_out = response["tokens_out"]

                    print(f"  ⏱  {time_s}s | Tokens: {tokens_in}→{tokens_out}")

                except Exception as e:
                    print(f"  ❌ Erreur API : {e}")
                    llm_output = f"ERREUR: {str(e)}"
                    time_s = 0
                    tokens_in = 0
                    tokens_out = 0

                # 3. Évaluer la réponse
                truth = GROUND_TRUTH[scenario_name]
                scores = evaluate_response(llm_output, truth)

                print(f"  📊 Diagnostic: {scores['diagnostic_score']}/3 | "
                      f"Remédiation: {scores['remediation_score']}/3 | "
                      f"Commande: {'✓' if scores['command_correct'] else '✗'}")

                # 4. Stocker le résultat
                results.append({
                    "scenario": scenario_name,
                    "model": model_name,
                    "strategy": strategy,
                    "diagnostic_score": scores["diagnostic_score"],
                    "remediation_score": scores["remediation_score"],
                    "command_correct": scores["command_correct"],
                    "time_seconds": time_s,
                    "tokens_in": tokens_in,
                    "tokens_out": tokens_out,
                    "llm_output": llm_output,
                })

                # Pause pour éviter le rate limiting
                time.sleep(1.5)

    return results


# ============================================================================
# SAUVEGARDE & AFFICHAGE DES RÉSULTATS
# ============================================================================

def save_results(results: list):
    """Sauvegarde les résultats en CSV et JSON."""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # CSV (sans le contenu LLM complet, trop long)
    csv_path = os.path.join(RESULTS_DIR, f"results_{timestamp}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "scenario", "model", "strategy",
            "diagnostic_score", "remediation_score", "command_correct",
            "time_seconds", "tokens_in", "tokens_out"
        ])
        writer.writeheader()
        for r in results:
            row = {k: v for k, v in r.items() if k != "llm_output"}
            writer.writerow(row)

    # JSON complet (avec les réponses LLM)
    json_path = os.path.join(RESULTS_DIR, f"results_{timestamp}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n📁 Résultats sauvegardés :")
    print(f"   CSV : {csv_path}")
    print(f"   JSON: {json_path}")

    return csv_path


def print_summary(results: list):
    """Affiche un tableau récapitulatif."""
    try:
        import pandas as pd
        from tabulate import tabulate

        df = pd.DataFrame(results)

        # Tableau pivot : score diagnostic moyen par modèle × stratégie
        print("\n" + "=" * 70)
        print("  RÉSUMÉ : Score Diagnostic Moyen (/3)")
        print("=" * 70)
        pivot_diag = df.pivot_table(
            values="diagnostic_score",
            index="model",
            columns="strategy",
            aggfunc="mean"
        ).round(2)
        print(tabulate(pivot_diag, headers="keys", tablefmt="grid"))

        # Tableau pivot : score remédiation moyen par modèle × stratégie
        print("\n" + "=" * 70)
        print("  RÉSUMÉ : Score Remédiation Moyen (/3)")
        print("=" * 70)
        pivot_remed = df.pivot_table(
            values="remediation_score",
            index="model",
            columns="strategy",
            aggfunc="mean"
        ).round(2)
        print(tabulate(pivot_remed, headers="keys", tablefmt="grid"))

        # Tableau pivot : commande correcte (%) par modèle × stratégie
        print("\n" + "=" * 70)
        print("  RÉSUMÉ : Commande kubectl Correcte (%)")
        print("=" * 70)
        pivot_cmd = df.pivot_table(
            values="command_correct",
            index="model",
            columns="strategy",
            aggfunc="mean"
        ).round(2) * 100
        print(tabulate(pivot_cmd, headers="keys", tablefmt="grid"))

        # Temps de réponse moyen
        print("\n" + "=" * 70)
        print("  RÉSUMÉ : Temps de Réponse Moyen (secondes)")
        print("=" * 70)
        pivot_time = df.pivot_table(
            values="time_seconds",
            index="model",
            columns="strategy",
            aggfunc="mean"
        ).round(2)
        print(tabulate(pivot_time, headers="keys", tablefmt="grid"))

        # Détail par scénario
        print("\n" + "=" * 70)
        print("  DÉTAIL PAR SCÉNARIO")
        print("=" * 70)
        detail = df[["scenario", "model", "strategy",
                      "diagnostic_score", "remediation_score",
                      "command_correct", "time_seconds"]]
        print(tabulate(detail, headers="keys", tablefmt="grid", showindex=False))

    except ImportError:
        print("\n⚠️  Installez pandas et tabulate pour un affichage plus joli :")
        print("   pip install pandas tabulate")
        # Affichage basique sans pandas
        print("\nRésultats bruts :")
        for r in results:
            print(f"  {r['scenario']:20s} | {r['model']:15s} | {r['strategy']:16s} | "
                  f"Diag:{r['diagnostic_score']}/3 | Remed:{r['remediation_score']}/3 | "
                  f"Cmd:{'✓' if r['command_correct'] else '✗'} | {r['time_seconds']}s")


# ============================================================================
# POINT D'ENTRÉE
# ============================================================================

if __name__ == "__main__":
    print("\n🚀 Lancement de l'expérimentation AIOps...\n")

    # Vérification des clés API
    missing = []
    if not OPENAI_API_KEY:
        missing.append("OPENAI_API_KEY")
    if not MISTRAL_API_KEY:
        missing.append("MISTRAL_API_KEY")

    if missing:
        print(f"⚠️  Clés API manquantes : {', '.join(missing)}")
        print("   Créez un fichier .env avec :")
        print("   OPENAI_API_KEY=sk-...")
        print("   MISTRAL_API_KEY=...")
        print("\n   Ou exportez-les en variables d'environnement.")

        # Mode démo sans API
        print("\n" + "=" * 70)
        print("  MODE DÉMO (sans appel API)")
        print("=" * 70)
        print("  Pour voir la structure des scénarios et prompts :\n")

        from scenarios import SCENARIOS
        from prompts import build_prompt

        for scenario in SCENARIOS[:2]:  # Les 2 premiers en démo
            print(f"\n{'─'*60}")
            print(f"  Scénario : {scenario['name']}")
            print(f"{'─'*60}")
            for strategy in STRATEGIES:
                sys_p, usr_p = build_prompt(
                    strategy=strategy,
                    kubectl_output=scenario["kubectl_output"],
                    logs=scenario.get("logs", ""),
                    events=scenario.get("events", ""),
                )
                print(f"\n  [{strategy}] System prompt ({len(sys_p)} chars)")
                print(f"  [{strategy}] User prompt ({len(usr_p)} chars)")
                print(f"  Aperçu user prompt :\n  {usr_p[:200]}...")

        print(f"\n\n💡 Ajoutez vos clés API pour lancer l'expérimentation complète.")
        exit(0)

    # Lancement complet
    results = run_experiment()
    save_results(results)
    print_summary(results)

    print("\n✅ Expérimentation terminée !")

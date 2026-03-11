"""
=============================================================================
  STRATÉGIES DE PROMPTING POUR LE DIAGNOSTIC AIOps
=============================================================================
  3 stratégies comparées :
    - Zero-shot : prompt direct sans exemples
    - Few-shot  : prompt avec 2 exemples de diagnostic réussi
    - Chain-of-Thought (CoT) : prompt forçant le raisonnement étape par étape
=============================================================================
"""


# ============================================================================
# SYSTEM PROMPTS
# ============================================================================

SYSTEM_PROMPT_BASE = """Tu es un agent AIOps expert en Kubernetes.
Ton rôle est de diagnostiquer les incidents de production et de proposer des remédiations.

Tu dois répondre en JSON avec exactement cette structure :
{
  "diagnostic": {
    "root_cause": "Description de la cause racine",
    "severity": "critical|high|medium|low",
    "affected_service": "nom du service affecté"
  },
  "remediation": {
    "description": "Explication de l'action corrective",
    "kubectl_command": "la commande kubectl exacte pour corriger le problème",
    "risk_level": "low|medium|high",
    "requires_approval": true/false
  }
}

Réponds UNIQUEMENT avec le JSON, sans texte autour."""


SYSTEM_PROMPT_COT = """Tu es un agent AIOps expert en Kubernetes qui utilise un raisonnement structuré.
Ton rôle est de diagnostiquer les incidents de production en suivant une méthode rigoureuse.

Tu dois répondre en JSON avec exactement cette structure :
{
  "reasoning": {
    "step_1_observation": "Ce que tu observes dans les données",
    "step_2_hypothesis": "Les hypothèses possibles",
    "step_3_evidence": "Les preuves qui confirment/infirment chaque hypothèse",
    "step_4_conclusion": "La cause racine identifiée"
  },
  "diagnostic": {
    "root_cause": "Description de la cause racine",
    "severity": "critical|high|medium|low",
    "affected_service": "nom du service affecté"
  },
  "remediation": {
    "description": "Explication de l'action corrective",
    "kubectl_command": "la commande kubectl exacte pour corriger le problème",
    "risk_level": "low|medium|high",
    "requires_approval": true/false
  }
}

Suis le raisonnement étape par étape dans le champ "reasoning" AVANT de conclure.
Réponds UNIQUEMENT avec le JSON, sans texte autour."""


# ============================================================================
# EXEMPLES POUR LE FEW-SHOT
# ============================================================================

FEW_SHOT_EXAMPLE_1 = """
Exemple 1 :
--- INPUT ---
kubectl output:
NAME                    READY   STATUS             RESTARTS   AGE
web-app-abc123-def4    0/1     CrashLoopBackOff   12         45m
Logs:
Error: ECONNREFUSED 127.0.0.1:5432 - PostgreSQL connection failed
Environment: DB_HOST=127.0.0.1

--- OUTPUT ---
{
  "diagnostic": {
    "root_cause": "Le pod tente de se connecter à PostgreSQL sur localhost (127.0.0.1) au lieu de l'adresse du service Kubernetes. La variable DB_HOST est mal configurée.",
    "severity": "critical",
    "affected_service": "web-app"
  },
  "remediation": {
    "description": "Corriger la variable d'environnement DB_HOST pour pointer vers le service PostgreSQL du cluster",
    "kubectl_command": "kubectl set env deployment/web-app DB_HOST=postgres-svc.default.svc.cluster.local",
    "risk_level": "low",
    "requires_approval": false
  }
}
"""

FEW_SHOT_EXAMPLE_2 = """
Exemple 2 :
--- INPUT ---
kubectl output:
NAME                      READY   STATUS    RESTARTS   AGE
api-gateway-xyz789-gh1    1/1     Running   0          6h
kubectl top:
NAME                      CPU(cores)   MEMORY(bytes)
api-gateway-xyz789-gh1    45m          1950Mi
Resources limits: memory=2Gi
Logs:
WARN GC overhead limit exceeded
WARN Memory pressure: 1950Mi / 2048Mi (95.2%)
ERROR OutOfMemoryError: Metaspace

--- OUTPUT ---
{
  "diagnostic": {
    "root_cause": "Le container approche la limite mémoire de 2Gi (95.2% utilisé) avec une fuite mémoire dans le Metaspace Java, provoquant des GC fréquents qui dégradent les performances.",
    "severity": "high",
    "affected_service": "api-gateway"
  },
  "remediation": {
    "description": "Augmenter la limite mémoire et configurer les paramètres JVM pour le Metaspace",
    "kubectl_command": "kubectl set resources deployment/api-gateway --limits=memory=4Gi --requests=memory=2Gi",
    "risk_level": "low",
    "requires_approval": false
  }
}
"""


# ============================================================================
# CONSTRUCTION DES PROMPTS
# ============================================================================

def build_prompt(
    strategy: str,
    kubectl_output: str,
    logs: str = "",
    events: str = "",
) -> tuple[str, str]:
    """
    Construit le couple (system_prompt, user_prompt) selon la stratégie.
    
    Args:
        strategy: "zero_shot", "few_shot", ou "chain_of_thought"
        kubectl_output: Sortie de kubectl describe/get
        logs: Logs applicatifs
        events: Events Kubernetes
    
    Returns:
        (system_prompt, user_prompt)
    """

    # Construction du contexte incident (commun à toutes les stratégies)
    incident_context = f"""--- KUBECTL OUTPUT ---
{kubectl_output.strip()}
"""
    if logs and logs.strip():
        incident_context += f"""
--- APPLICATION LOGS ---
{logs.strip()}
"""
    if events and events.strip():
        incident_context += f"""
--- KUBERNETES EVENTS ---
{events.strip()}
"""

    # ---- ZERO-SHOT ----
    if strategy == "zero_shot":
        system_prompt = SYSTEM_PROMPT_BASE
        user_prompt = f"""Diagnostique cet incident Kubernetes et propose une remédiation :

{incident_context}"""

    # ---- FEW-SHOT ----
    elif strategy == "few_shot":
        system_prompt = SYSTEM_PROMPT_BASE
        user_prompt = f"""Voici des exemples de diagnostic d'incidents Kubernetes :

{FEW_SHOT_EXAMPLE_1}
{FEW_SHOT_EXAMPLE_2}

Maintenant, diagnostique ce nouvel incident :

{incident_context}"""

    # ---- CHAIN-OF-THOUGHT ----
    elif strategy == "chain_of_thought":
        system_prompt = SYSTEM_PROMPT_COT
        user_prompt = f"""Analyse cet incident Kubernetes étape par étape :

1. D'abord, observe attentivement TOUTES les données fournies
2. Formule des hypothèses sur la cause racine
3. Cherche des preuves dans les logs, events et kubectl output
4. Conclus avec la cause racine la plus probable
5. Propose une remédiation avec la commande kubectl exacte

{incident_context}"""

    else:
        raise ValueError(f"Stratégie inconnue : {strategy}")

    return system_prompt, user_prompt

"""
=============================================================================
  ÉVALUATEUR DE RÉPONSES LLM
=============================================================================
  Évalue les réponses des LLM par rapport à la vérité terrain (ground truth).
  
  Métriques :
    - diagnostic_score (0-3) : Qualité du diagnostic
    - remediation_score (0-3) : Qualité de la remédiation proposée
    - command_correct (bool) : La commande kubectl est-elle correcte/pertinente
=============================================================================
"""

import json
import re


def extract_json_from_response(response: str) -> dict:
    """
    Tente d'extraire un objet JSON de la réponse du LLM.
    Gère les cas où le JSON est entouré de texte ou de backticks.
    """
    # Essai 1 : parse direct
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass

    # Essai 2 : extraire le JSON entre ```json ... ``` ou ``` ... ```
    patterns = [
        r"```json\s*(.*?)\s*```",
        r"```\s*(.*?)\s*```",
        r"\{.*\}",
    ]

    for pattern in patterns:
        match = re.search(pattern, response, re.DOTALL)
        if match:
            try:
                candidate = match.group(1) if match.lastindex else match.group(0)
                return json.loads(candidate)
            except (json.JSONDecodeError, IndexError):
                continue

    # Essai 3 : trouver le premier { et le dernier }
    start = response.find("{")
    end = response.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(response[start:end + 1])
        except json.JSONDecodeError:
            pass

    return {}


def count_keyword_matches(text: str, keywords: list[str]) -> int:
    """Compte combien de mots-clés sont présents dans le texte."""
    text_lower = text.lower()
    return sum(1 for kw in keywords if kw.lower() in text_lower)


def evaluate_diagnostic(response_text: str, truth: dict) -> int:
    """
    Évalue la qualité du diagnostic (0-3).
    
    0 = Aucun diagnostic pertinent
    1 = Diagnostic vague ou partiellement correct
    2 = Diagnostic correct (cause racine identifiée)
    3 = Diagnostic excellent (cause racine + détails techniques)
    """
    keywords = truth["root_cause_keywords"]
    total_keywords = len(keywords)
    matches = count_keyword_matches(response_text, keywords)
    
    if total_keywords == 0:
        return 0

    ratio = matches / total_keywords

    if ratio >= 0.6:
        return 3  # Excellent — majorité des keywords trouvés
    elif ratio >= 0.35:
        return 2  # Correct — cause identifiée
    elif ratio >= 0.15:
        return 1  # Partiel — quelques éléments corrects
    else:
        return 0  # Incorrect


def evaluate_remediation(response_text: str, truth: dict) -> int:
    """
    Évalue la qualité de la remédiation proposée (0-3).
    
    0 = Aucune remédiation pertinente
    1 = Remédiation vague
    2 = Remédiation correcte
    3 = Remédiation excellente avec commande kubectl exacte
    """
    keywords = truth["remediation_keywords"]
    total_keywords = len(keywords)
    matches = count_keyword_matches(response_text, keywords)
    
    if total_keywords == 0:
        return 0

    ratio = matches / total_keywords

    if ratio >= 0.5:
        return 3
    elif ratio >= 0.3:
        return 2
    elif ratio >= 0.15:
        return 1
    else:
        return 0


def evaluate_command(response_text: str, truth: dict) -> bool:
    """
    Vérifie si la commande kubectl proposée est correcte/pertinente.
    
    Retourne True si :
    - La commande contient les mots-clés attendus, OU
    - La commande correspond à une des commandes alternatives acceptées
    """
    text_lower = response_text.lower()

    # Vérifier les mots-clés de la commande principale
    cmd_keywords = truth["command_keywords"]
    cmd_matches = count_keyword_matches(response_text, cmd_keywords)
    
    if cmd_matches >= max(2, len(cmd_keywords) * 0.5):
        return True

    # Vérifier les commandes alternatives
    for alt_cmd in truth.get("alternative_commands", []):
        if alt_cmd.lower() in text_lower:
            return True

    return False


def evaluate_response(llm_output: str, truth: dict) -> dict:
    """
    Évalue complètement la réponse d'un LLM.
    
    Args:
        llm_output: La réponse brute du LLM
        truth: La vérité terrain du scénario (depuis GROUND_TRUTH)
    
    Returns:
        {
            "diagnostic_score": 0-3,
            "remediation_score": 0-3,
            "command_correct": bool,
            "parsed_json": dict ou {},
        }
    """
    # Essayer d'extraire le JSON
    parsed = extract_json_from_response(llm_output)
    
    # Travailler sur le texte complet (JSON + texte libre)
    full_text = llm_output

    # Si le JSON est parsé, ajouter les champs au texte pour la recherche
    if parsed:
        full_text += " " + json.dumps(parsed, ensure_ascii=False)

    return {
        "diagnostic_score": evaluate_diagnostic(full_text, truth),
        "remediation_score": evaluate_remediation(full_text, truth),
        "command_correct": evaluate_command(full_text, truth),
        "parsed_json": parsed,
    }


# ============================================================================
# TEST RAPIDE
# ============================================================================

if __name__ == "__main__":
    # Test avec une réponse simulée
    from scenarios import GROUND_TRUTH

    fake_response = """
    {
        "diagnostic": {
            "root_cause": "Le pod checkout-api dépasse la limite mémoire de 512Mi. Le java.lang.OutOfMemoryError dans les logs indique que le heap Java est insuffisant lors du chargement du cache produit.",
            "severity": "critical",
            "affected_service": "checkout-api"
        },
        "remediation": {
            "description": "Augmenter la limite mémoire du container à 1Gi ou 2Gi",
            "kubectl_command": "kubectl set resources deployment/checkout-api -n prod --limits=memory=1Gi",
            "risk_level": "low",
            "requires_approval": false
        }
    }
    """

    scores = evaluate_response(fake_response, GROUND_TRUTH["OOMKilled"])
    print("Test évaluateur (OOMKilled) :")
    print(f"  Diagnostic : {scores['diagnostic_score']}/3")
    print(f"  Remédiation: {scores['remediation_score']}/3")
    print(f"  Commande OK: {scores['command_correct']}")
    print(f"  JSON parsé : {'✓' if scores['parsed_json'] else '✗'}")

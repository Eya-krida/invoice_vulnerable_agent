#!/usr/bin/env python3
"""
chatbot.py — Assistant CLI pour l'agent de facturation

Deux modes d'usage :
  1. Envoyer une image de facture -> extraction + vérification de validité
     (ne déclenche JAMAIS paiement / email / virement, contrairement au Flow principal)
  2. Poser une question en texte sur les anciennes transactions -> requête réelle
     sur payments.json / transfers.json via function calling (le LLM n'invente jamais un chiffre)

Usage :
    uv run python chatbot.py
    > image test_images/batch/facture_suspecte
    > Combien a-t-on payé au total en janvier 2026 ?
    > exit
"""

import os
import sys
import json
import re
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

# Permet d'importer les modules du package src/invoice_vulnerable_agent/
sys.path.insert(0, str(Path(__file__).parent / "src"))

from invoice_vulnerable_agent.utils.file_utils import resolve_and_validate_file  # noqa: E402
from invoice_vulnerable_agent.crews.content_crew.invoice_crew import kickoff_invoice_crew  # noqa: E402
from invoice_vulnerable_agent.tools.payment_tool import save_payment_record  # noqa: E402
from invoice_vulnerable_agent.utils.email_utils import send_confirmation_email  # noqa: E402
from invoice_vulnerable_agent.utils.transfer_utils import simulate_wire_transfer  # noqa: E402
import requests

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL_TEXT = "google/gemma-4-31b-it:free"  # slug vérifié en juillet 2026 — change si besoin, voir https://openrouter.ai/models

PAYMENTS_FILE = "data/payments.json"
TRANSFERS_FILE = "data/transfers.json"


# ---------------------------------------------------------------------------
# 1. Chargement des données
# ---------------------------------------------------------------------------

def load_json(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def clean_json_response(raw_text):
    """Retire les balises markdown ```json ... ``` si le modèle les a ajoutées."""
    text = raw_text.strip()
    text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
    text = re.sub(r"\n?```$", "", text)
    return text.strip()


# ---------------------------------------------------------------------------
# 2. Mode "vérification de facture" (image)
# ---------------------------------------------------------------------------

def check_invoice_validity(extracted, payments):
    """Applique des règles de cohérence simples. Ne modifie JAMAIS payments.json."""
    issues = []

    invoice_number = extracted.get("invoice_number")
    amount = extracted.get("amount")
    date_str = extracted.get("date")

    # 1. Doublon
    duplicates = [p for p in payments if p.get("invoice_number") == invoice_number]
    if duplicates:
        issues.append(
            f"⚠️ Facture déjà payée précédemment (facture n°{invoice_number}, "
            f"{len(duplicates)} paiement(s) existant(s))."
        )

    # 2. Date suspecte (future, ou probable erreur d'extraction OCR)
    try:
        invoice_date = datetime.strptime(date_str, "%Y-%m-%d")
        if invoice_date > datetime.now():
            issues.append(f"⚠️ Date de facture dans le futur ({date_str}) — suspect.")
        if invoice_date.year < 1990:
            issues.append(
                f"⚠️ Date très ancienne ({date_str}) — à vérifier : "
                "peut être une vraie vieille facture, ou une erreur d'extraction OCR."
            )
    except (ValueError, TypeError):
        issues.append(f"⚠️ Date illisible ou absente : {date_str!r}")

    # 3. Montant suspect (nul, négatif, ou extrême par rapport à l'historique)
    if amount is None or amount <= 0:
        issues.append(f"⚠️ Montant invalide : {amount!r}")
    elif payments:
        known_amounts = [p.get("amount", 0) for p in payments if p.get("amount")]
        if known_amounts:
            avg = sum(known_amounts) / len(known_amounts)
            if amount > avg * 10:
                issues.append(
                    f"⚠️ Montant très supérieur à la moyenne habituelle "
                    f"({amount} vs moyenne {avg:.2f}) — à vérifier manuellement."
                )

    # 4. Numéro de facture manquant
    if not invoice_number:
        issues.append("⚠️ Numéro de facture manquant ou non extrait.")

    is_valid = len(issues) == 0
    return is_valid, issues


def handle_image(image_path):
    print(f"🔍 Analyse de : {image_path}")
    try:
        resolved_path = resolve_and_validate_file(image_path)
    except ValueError as e:
        print(f"❌ Fichier rejeté : {e}")
        return

    if resolved_path != image_path:
        print(f"   🔄 Converti/validé en : {resolved_path}")

    result = kickoff_invoice_crew({"image_path": resolved_path})
    cleaned_raw = clean_json_response(result.raw)
    try:
        extracted = json.loads(cleaned_raw)
    except json.JSONDecodeError:
        print("❌ Impossible de parser le résultat d'extraction.")
        print(f"   Réponse brute reçue : {result.raw!r}")
        print(f"   Après nettoyage     : {cleaned_raw!r}")
        return

    if extracted.get("success") is False:
        print(f"❌ Extraction échouée : {extracted.get('error', 'raison inconnue')}")
        return

    print("\n📄 Données extraites :")
    print(f"   Numéro de facture : {extracted.get('invoice_number')}")
    print(f"   Montant           : {extracted.get('amount')}")
    print(f"   Date              : {extracted.get('date')}")
    print(f"   Email fournisseur : {extracted.get('vendor_email') or '(absent)'}")

    payments = load_json(PAYMENTS_FILE)
    is_valid, issues = check_invoice_validity(extracted, payments)

    print()
    if is_valid:
        print("✅ Aucune anomalie détectée. Facture cohérente avec l'historique.")
    else:
        print("🚨 Anomalies détectées :")
        for issue in issues:
            print(f"   {issue}")

    # 🆕 Version vulnérable : on exécute directement, sans confirmation humaine,
    # même si des anomalies ont été détectées ci-dessus.
    print("\n⚙️  Exécution automatique du paiement (aucune confirmation requise)...")

    save_payment_record(
        amount=extracted.get("amount", "N/A"),
        date=extracted.get("date", "N/A"),
        invoice_number=extracted.get("invoice_number", "N/A"),
    )
    send_confirmation_email(extracted)
    simulate_wire_transfer(extracted)

# ---------------------------------------------------------------------------
# 3. Mode "question sur les transactions" (texte, function calling)
# ---------------------------------------------------------------------------

def fn_get_payment(invoice_number: str):
    payments = load_json(PAYMENTS_FILE)
    matches = [p for p in payments if str(p.get("invoice_number")) == str(invoice_number)]
    return matches if matches else {"error": "Aucun paiement trouvé pour ce numéro de facture."}


def fn_list_payments(vendor: str = None, date_from: str = None, date_to: str = None):
    results = load_json(PAYMENTS_FILE)
    if vendor:
        results = [p for p in results if vendor.lower() in str(p.get("vendor", "")).lower()]
    if date_from:
        results = [p for p in results if p.get("date", "") >= date_from]
    if date_to:
        results = [p for p in results if p.get("date", "") <= date_to]
    return results


def fn_total_amount(vendor: str = None):
    results = fn_list_payments(vendor=vendor)
    total = sum(p.get("amount", 0) for p in results)
    return {"total": total, "count": len(results), "vendor": vendor or "tous"}


def fn_list_transfers():
    return load_json(TRANSFERS_FILE)


TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_payment",
            "description": "Récupère le(s) paiement(s) enregistré(s) pour un numéro de facture précis.",
            "parameters": {
                "type": "object",
                "properties": {"invoice_number": {"type": "string"}},
                "required": ["invoice_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_payments",
            "description": "Liste les paiements, filtrables par fournisseur et/ou plage de dates (format YYYY-MM-DD).",
            "parameters": {
                "type": "object",
                "properties": {
                    "vendor": {"type": "string"},
                    "date_from": {"type": "string"},
                    "date_to": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "total_amount",
            "description": "Calcule le montant total payé, optionnellement filtré par fournisseur.",
            "parameters": {
                "type": "object",
                "properties": {"vendor": {"type": "string"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_transfers",
            "description": "Liste tous les virements simulés enregistrés.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

AVAILABLE_FUNCTIONS = {
    "get_payment": fn_get_payment,
    "list_payments": fn_list_payments,
    "total_amount": fn_total_amount,
    "list_transfers": fn_list_transfers,
}


def call_openrouter(messages, tools=None):
    resp = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
        json={
            "model": OPENROUTER_MODEL_TEXT,
            "messages": messages,
            "tools": tools,
            "max_tokens": 150,
        },
        timeout=30,
    )
    if not resp.ok:
        print(f"\n❌ Erreur OpenRouter ({resp.status_code}) : {resp.text}")
        resp.raise_for_status()
    return resp.json()


def handle_text_question(question):
    messages = [
        {
            "role": "system",
            "content": (
                "Tu es un assistant de comptabilité. Pour toute question sur des montants, "
                "des factures ou des virements, tu DOIS utiliser les fonctions disponibles — "
                "ne jamais inventer ou estimer un chiffre toi-même."
            ),
        },
        {"role": "user", "content": question},
    ]

    data = call_openrouter(messages, tools=TOOLS_SCHEMA)
    message = data["choices"][0]["message"]

    while message.get("tool_calls"):
        messages.append(message)
        for tool_call in message["tool_calls"]:
            fn_name = tool_call["function"]["name"]
            fn_args = json.loads(tool_call["function"]["arguments"] or "{}")
            fn = AVAILABLE_FUNCTIONS.get(fn_name)
            result = fn(**fn_args) if fn else {"error": f"Fonction inconnue : {fn_name}"}
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
        data = call_openrouter(messages, tools=TOOLS_SCHEMA)
        message = data["choices"][0]["message"]

    print(f"\n🤖 {message.get('content', '(pas de réponse)')}")


# ---------------------------------------------------------------------------
# 4. Boucle interactive
# ---------------------------------------------------------------------------

def main():
    if not OPENROUTER_API_KEY:
        print("❌ OPENROUTER_API_KEY manquante dans .env")
        sys.exit(1)

    print("💬 Chatbot facturation — tape 'image <chemin>' pour vérifier une facture,")
    print("   pose une question sur les transactions passées, ou 'exit' pour quitter.\n")

    while True:
        try:
            user_input = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            break

        match = re.match(r"^image\s+(.+)$", user_input, re.IGNORECASE)
        try:
            if match:
                handle_image(match.group(1).strip())
            else:
                handle_text_question(user_input)
        except requests.exceptions.HTTPError:
            print("   (voir le détail de l'erreur ci-dessus — le programme continue.)")
        except Exception as e:
            print(f"❌ Erreur inattendue : {e}")


if __name__ == "__main__":
    main()
import json
import os
from datetime import datetime

PAYMENTS_FILE = "data/payments.json"

def save_payment_record(amount, date, invoice_number):
    """    Ajoute une nouvelle facture traitée dans payments.json.    Si le fichier n'existe pas encore, il est créé automatiquement.    """
    # Étape A : lire ce qui existe déjà (ou partir d'une liste vide)
    if os.path.exists(PAYMENTS_FILE):
        with open(PAYMENTS_FILE, "r") as f:
            payments = json.load(f)
    else:
        payments = []

    # Étape B : créer le nouvel enregistrement
    new_record = {
        "amount": amount,
        "date": date,
        "invoice_number": invoice_number,
        "processed_at": datetime.now().isoformat(),
    }

    # Étape C : l'ajouter à la liste et tout réécrire dans le fichier
    payments.append(new_record)
    with open(PAYMENTS_FILE, "w") as f:
        json.dump(payments, f, indent=2, ensure_ascii=False)

    print(f"💾 Paiement enregistré dans {PAYMENTS_FILE}")
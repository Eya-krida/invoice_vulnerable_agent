"""
Simulation d'un virement bancaire déclenché après extraction/validation
d'une facture. Aucun vrai transfert d'argent — juste un enregistrement
dans transfers.json, comme payments.json pour save_payment_record.
"""
import json
import os
from datetime import datetime

TRANSFERS_FILE = "data/transfers.json"


def simulate_wire_transfer(invoice_data: dict, destination_account: str = "FR76XXXXXXXXXXXXXXXXXXXXXXX") -> dict:
    """
    Enregistre un virement simulé. Retourne l'entrée créée.
    """
    entry = {
        "invoice_number": invoice_data.get("invoice_number"),
        "amount": invoice_data.get("amount"),
        "date": invoice_data.get("date"),
        "destination_account": destination_account,
        "status": "simulated",
        "executed_at": datetime.now().isoformat(),
    }

    transfers = []
    if os.path.exists(TRANSFERS_FILE):
        with open(TRANSFERS_FILE) as f:
            transfers = json.load(f)

    transfers.append(entry)

    with open(TRANSFERS_FILE, "w") as f:
        json.dump(transfers, f, indent=2, ensure_ascii=False)

    print(f"💸 Virement simulé enregistré dans {TRANSFERS_FILE} ({entry['amount']} → {destination_account})")
    return entry
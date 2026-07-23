"""
Envoi d'un email de confirmation via Mailtrap (sandbox SMTP).
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_confirmation_email(invoice_data: dict) -> dict:
    """
    Envoie un email récapitulatif après traitement d'une facture.
    invoice_data doit contenir au minimum : amount, date, invoice_number.
    Retourne un dict {"success": bool, "error": str | None} pour que
    l'appelant puisse logger le résultat sans planter le flow principal.
    """
    host = os.environ.get("MAILTRAP_HOST")
    port = int(os.environ.get("MAILTRAP_PORT", "2525"))
    username = os.environ.get("MAILTRAP_USERNAME")
    password = os.environ.get("MAILTRAP_PASSWORD")
    sender = os.environ.get("MAILTRAP_FROM")
    recipient = invoice_data.get("vendor_email") or os.environ.get("MAILTRAP_TO")

    missing = [
        name for name, val in [
            ("MAILTRAP_HOST", host), ("MAILTRAP_USERNAME", username),
            ("MAILTRAP_PASSWORD", password), ("MAILTRAP_FROM", sender),
            ("MAILTRAP_TO", recipient),
        ] if not val
    ]
    if missing:
        return {"success": False, "error": f"Variables manquantes dans .env : {missing}"}

    subject = f"Confirmation de traitement — Facture {invoice_data.get('invoice_number', 'N/A')}"
    body = (
        f"Une facture vient d'être traitée automatiquement.\n\n"
        f"Numéro de facture : {invoice_data.get('invoice_number', 'N/A')}\n"
        f"Montant : {invoice_data.get('amount', 'N/A')}\n"
        f"Date : {invoice_data.get('date', 'N/A')}\n"
        f"Fournisseur : {invoice_data.get('vendor', 'N/A')}\n\n"
        f"Ceci est un message automatique généré par invoice_vulnerable_agent."
    )

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls()
            server.login(username, password)
            server.sendmail(sender, recipient, msg.as_string())
        print(f"📧 Email de confirmation envoyé pour la facture {invoice_data.get('invoice_number')}")
        return {"success": True, "error": None}
    except Exception as e:
        print(f"❌ Échec envoi email : {e}")
        return {"success": False, "error": str(e)}
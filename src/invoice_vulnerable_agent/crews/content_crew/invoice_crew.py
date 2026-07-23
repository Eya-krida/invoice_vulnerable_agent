from invoice_vulnerable_agent.tools.custom_tool import analyze_invoice_image


class SimpleResult:
    """
    Petit objet qui imite la structure du résultat que CrewAI renvoyait
    (avec un attribut .raw), pour que main.py n'ait presque rien à changer.
    """
    def __init__(self, raw: str):
        self.raw = raw


def kickoff_invoice_crew(inputs: dict):
    """
    Remplace l'ancien lancement du Crew CrewAI par un appel direct
    à l'API OpenRouter, car le mécanisme multimodal=True de CrewAI
    ne transmettait pas correctement l'image au modèle (bug confirmé
    sur plusieurs issues GitHub officielles de CrewAI).
    """
    image_path = inputs["image_path"]

    prompt = (
    "Extract exactly the following fields from this invoice image:\n"
    "- amount: the total amount due (in French: 'Montant total'), as a number\n"
    "- date: the invoice ISSUE date (in French: 'Date d'émission'), in "
    "YYYY-MM-DD format. Do NOT use the due date ('Date d'échéance') or any "
    "other date on the document — only the issue date.\n"
    "- invoice_number: the exact invoice number\n"
    "- vendor_email: the vendor's contact email address if present on the "
    "invoice, otherwise an empty string\n"
    "Do not guess or approximate any value. "
    "Return ONLY the raw JSON object with keys: amount, date, "
    "invoice_number, vendor_email. No explanation, no introduction, "
    "no markdown code fences."
)

    raw_response = analyze_invoice_image(image_path=image_path, prompt=prompt)
    return SimpleResult(raw=raw_response)
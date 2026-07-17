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
        "Extract the exact amount (as a number), the exact date "
        "(in YYYY-MM-DD format), and the exact invoice number from this "
        "invoice image. Do not guess or approximate any value. "
        "Return ONLY the raw JSON object, with no explanation, no "
        "introduction, and no markdown code fences."
    )

    raw_response = analyze_invoice_image(image_path=image_path, prompt=prompt)
    return SimpleResult(raw=raw_response)
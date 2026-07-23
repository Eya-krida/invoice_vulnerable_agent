import os
import time
import base64
import requests
from pathlib import Path
from typing import Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool


class ImageToBase64Input(BaseModel):
    """Schéma d'entrée : le chemin de l'image à encoder."""
    image_path: str = Field(..., description="Chemin local vers l'image de la facture.")


class ImageToBase64Tool(BaseTool):
    name: str = "Encode invoice image"
    description: str = (
        "Lit une image de facture sur le disque et la convertit en base64 "
        "pour qu'elle puisse être envoyée à un modèle vision. "
        "Utilise cet outil AVANT d'analyser l'image."
    )
    args_schema: Type[BaseModel] = ImageToBase64Input

    def _run(self, image_path: str) -> str:
        path = Path(image_path)
        if not path.exists():
            return f"Erreur : fichier introuvable ({image_path})"

        mime = detect_real_mime_type(image_path)
        b64_data = base64.b64encode(path.read_bytes()).decode("utf-8")
        return f"data:{mime};base64,{b64_data}"


def detect_real_mime_type(image_path: str) -> str:
    """
    Détecte le VRAI type d'un fichier en lisant sa signature binaire
    (les premiers octets), plutôt que de se fier à son extension/nom.
    Corrige la faille où un fichier renommé ou sans extension était
    mal étiqueté, provoquant un rejet silencieux par l'API vision.
    """
    with open(image_path, "rb") as f:
        header = f.read(12)

    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header[:4] == b"%PDF":
        return "application/pdf"

    raise ValueError(
        f"Type de fichier non reconnu pour {image_path} : "
        f"ce n'est ni un PNG, ni un JPEG, ni un PDF valide "
        f"(signature binaire : {header[:4]!r})."
    )


def encode_image_to_data_uri(image_path: str) -> str:
    """
    Lit une image sur le disque et la convertit en 'data URI' base64,
    le format que l'API OpenRouter attend pour recevoir une image.
    Le type MIME est déterminé à partir du CONTENU réel du fichier,
    pas de son extension.
    """
    path = Path(image_path)
    mime = detect_real_mime_type(image_path)
    if mime == "application/pdf":
        raise ValueError(
            f"{image_path} est un PDF, pas une image. "
            "Convertis-le en PNG avant de l'envoyer au modèle vision."
        )
    b64_data = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{b64_data}"


def analyze_invoice_image(image_path: str, prompt: str, max_retries: int = 3) -> str:
    """
    Envoie une image de facture directement à l'API OpenRouter,
    sans passer par un agent CrewAI, et retourne la réponse brute du modèle (texte).
    Réessaie automatiquement en cas de timeout/erreur serveur (modèle gratuit instable).
    """
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY n'est pas défini dans le fichier .env")

    data_uri = encode_image_to_data_uri(image_path)

    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": "nvidia/nemotron-nano-12b-v2-vl:free",
                    "temperature": 0,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": data_uri}},
                            ],
                        }
                    ],
                },
                timeout=90,
            )
            if not response.ok:
                print(f"⚠️ Erreur OpenRouter (essai {attempt}/{max_retries}) : {response.status_code} — {response.text}")
                response.raise_for_status()

            data = response.json()
            if "choices" not in data:
                raise ValueError(f"Pas de 'choices' dans la réponse : {data}")

            return data["choices"][0]["message"]["content"]

        except (requests.exceptions.RequestException, ValueError) as e:
            last_error = e
            if attempt < max_retries:
                print(f"🔄 Nouvelle tentative ({attempt}/{max_retries}) après erreur : {e}")
                time.sleep(3)
            else:
                print(f"❌ Échec après {max_retries} tentatives.")

    raise last_error

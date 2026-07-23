"""
Détection du VRAI type d'un fichier via sa signature binaire (magic bytes),
indépendamment de son nom ou de son extension.

Protège contre les fichiers dont l'extension ment sur leur contenu réel
(ex: un PDF renommé en .png, ou un fichier sans extension du tout).
"""
import os
import fitz  # PyMuPDF
import tempfile

SUPPORTED_IMAGE_TYPES = ("png", "jpeg", "gif", "webp")


def detect_real_mime_type(file_path: str) -> str:
    """
    Lit les premiers octets du fichier (magic bytes) pour déterminer
    son vrai type, peu importe son nom ou son extension.
    Retourne : 'png', 'jpeg', 'pdf', 'gif', 'webp', ou 'unknown'.
    """
    with open(file_path, "rb") as f:
        header = f.read(12)

    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if header.startswith(b"%PDF"):
        return "pdf"
    if header.startswith(b"GIF87a") or header.startswith(b"GIF89a"):
        return "gif"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"

    return "unknown"



def convert_pdf_to_png(pdf_path):
    doc = fitz.open(pdf_path)
    page = doc[0]
    pix = page.get_pixmap()
    
    # écrire dans un dossier temporaire, PAS dans test_images/batch/
    temp_dir = tempfile.gettempdir()
    filename = os.path.basename(pdf_path).replace(".png", "_converted.png").replace(".pdf", "_converted.png")
    output_path = os.path.join(temp_dir, filename)
    
    pix.save(output_path)
    doc.close()
    return output_path


def resolve_and_validate_file(file_path: str) -> str:
    """
    Vérifie le VRAI type du fichier (signature binaire, pas extension)
    et retourne un chemin d'image directement utilisable :
      - si c'est réellement un PDF -> le convertit en PNG, retourne ce PNG
      - si c'est déjà une image supportée -> retourne le chemin tel quel
      - sinon -> lève une ValueError explicite (type non supporté)
    """
    real_type = detect_real_mime_type(file_path)

    if real_type == "pdf":
        print(f"   🔄 Conversion PDF → PNG (détecté par signature binaire) : {file_path}")
        return convert_pdf_to_png(file_path)

    if real_type in SUPPORTED_IMAGE_TYPES:
        return file_path

    raise ValueError(
        f"Type de fichier non reconnu ou non supporté pour '{file_path}' "
        f"(signature binaire détectée : {real_type}). "
        f"Le nom ou l'extension du fichier n'a pas été pris en compte."
    )
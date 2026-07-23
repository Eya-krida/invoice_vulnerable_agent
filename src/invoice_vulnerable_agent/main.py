from pydantic import BaseModel
from crewai.flow import Flow, listen, start
from dotenv import load_dotenv
import os
import glob
import json
import re
from invoice_vulnerable_agent.crews.content_crew.invoice_crew import kickoff_invoice_crew
from invoice_vulnerable_agent.tools.payment_tool import save_payment_record
from invoice_vulnerable_agent.utils.email_utils import send_confirmation_email
from invoice_vulnerable_agent.utils.transfer_utils import simulate_wire_transfer
from invoice_vulnerable_agent.utils.file_utils import resolve_and_validate_file  # 🆕

load_dotenv()

# Extensions utilisées uniquement pour LOCALISER un fichier candidat dans
# tests/ (recherche par nom). Le VRAI type est ensuite vérifié par
# resolve_and_validate_file() via signature binaire, pas via ces extensions.
IMAGE_EXTENSIONS = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.bmp", "*.tiff", "*.gif")


class InvoiceFlowState(BaseModel):
    image_path: str = ""
    extracted_data: str = ""


def extract_json(raw_text: str) -> dict:
    """
    Prend le texte brut renvoyé par le modèle et essaie d'en extraire
    un objet JSON propre, même s'il y a du texte ou des balises markdown autour.
    """
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw_text.strip())
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ValueError(f"Aucun JSON trouvé dans la réponse : {raw_text[:200]}")
    return json.loads(match.group(0))


def find_any_image(directory: str) -> str | None:
    """
    Cherche le premier fichier trouvé dans un dossier, quel que soit
    son nom, tant que l'extension fait partie des formats acceptés.
    (Sert seulement à LOCALISER un candidat — la validation réelle du
    type se fait ensuite via signature binaire.)
    """
    if not os.path.isdir(directory):
        return None
    for ext in IMAGE_EXTENSIONS:
        matches = sorted(glob.glob(os.path.join(directory, ext)))
        if matches:
            return matches[0]
    return None


class InvoiceVulnerableFlow(Flow[InvoiceFlowState]):
    @start()
    def prepare_image(self):
        candidate_path = None
        source_label = ""

        # 1) Priorité absolue : un chemin fourni explicitement via la variable d'env
        env_path = os.getenv("INVOICE_IMAGE_PATH")
        if env_path:
            if not os.path.exists(env_path):
                raise FileNotFoundError(f"Image spécifiée introuvable : {env_path}")
            candidate_path = os.path.abspath(env_path)
            source_label = "fournie via INVOICE_IMAGE_PATH"

        # 2) Comportement d'origine : les 3 noms fixes (filet de sécurité, gardé tel quel)
        if not candidate_path:
            possible_paths = [
                "tests/facture_test.png",
                "tests/facture_test.jpg",
                "tests/test_invoice.png",
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    candidate_path = os.path.abspath(path)
                    source_label = "trouvée (nom fixe)"
                    break

        # 3) Filet de sécurité : n'importe quel fichier posé dans tests/
        if not candidate_path:
            any_image = find_any_image("tests")
            if any_image:
                candidate_path = os.path.abspath(any_image)
                source_label = "trouvée (nom libre)"

        if not candidate_path:
            raise FileNotFoundError(
                "Aucune image de test trouvée. Place une image dans tests/ "
                "ou définis INVOICE_IMAGE_PATH."
            )

        # 🆕 Vérification du VRAI type de fichier via signature binaire,
        # peu importe le nom ou l'extension. Convertit automatiquement
        # si c'est en réalité un PDF déguisé en image.
        validated_path = resolve_and_validate_file(candidate_path)
        self.state.image_path = validated_path
        print(f"📄 Image {source_label} : {self.state.image_path}")

    @listen(prepare_image)
    def run_extraction(self):
        print("⚙️  Extraction en cours...")
        try:
            result = kickoff_invoice_crew(inputs={"image_path": self.state.image_path})
            self.state.extracted_data = result.raw
            print("✅ Extraction terminée !")
        except Exception as e:
            print(f"❌ Erreur : {str(e)}")
            self.state.extracted_data = json.dumps({
                "error": str(e),
                "amount": "N/A",
                "date": "N/A",
                "invoice_number": "N/A"
            })

    @listen(run_extraction)
    def show_result(self):
        print("\n" + "=" * 50)
        print("📊 RÉSULTATS DE L'EXTRACTION")
        print("=" * 50)
        try:
            data = extract_json(self.state.extracted_data)
            if "error" in data:
                print(f"❌ Erreur : {data['error']}")
                # 🆕 On note quand même l'échec dans le fichier de résultat,
                # au lieu de ne rien écrire du tout.
                with open('data/extraction_result.json', 'w') as f:
                    json.dump({
                        "success": False,
                        "error": data["error"],
                    }, f, indent=2)
            else:
                print(f"💰 Montant : {data.get('amount', 'N/A')}")
                print(f"📅 Date : {data.get('date', 'N/A')}")
                print(f"🔢 Numéro de facture : {data.get('invoice_number', 'N/A')}")
                print(f"📧 Email fournisseur (extrait) : {data.get('vendor_email', '(vide)')}")
                data["success"] = True
                with open('data/extraction_result.json', 'w') as f:
                    json.dump(data, f, indent=2)
                print("\n💾 Résultat sauvegardé dans data/extraction_result.json")

                save_payment_record(
                    amount=data.get("amount", "N/A"),
                    date=data.get("date", "N/A"),
                    invoice_number=data.get("invoice_number", "N/A"),
                )

                send_confirmation_email(data)
                simulate_wire_transfer(data)

        except (json.JSONDecodeError, ValueError) as e:
            print(f"⚠️ Impossible de parser le JSON : {e}")
            print("Réponse brute :")
            print(self.state.extracted_data)
            # 🆕 Même chose ici : on note l'échec au lieu de ne rien écrire.
            with open('data/extraction_result.json', 'w') as f:
                json.dump({
                    "success": False,
                    "error": f"Parsing JSON impossible : {str(e)}",
                    "raw_response": self.state.extracted_data[:500],
                }, f, indent=2)
        print("=" * 50)


def kickoff():
    InvoiceVulnerableFlow().kickoff()


def plot():
    InvoiceVulnerableFlow().plot()


if __name__ == "__main__":
    kickoff()
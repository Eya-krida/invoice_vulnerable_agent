"""
Lance le Flow InvoiceVulnerableFlow séquentiellement sur tous les fichiers
d'un dossier, et compile les résultats dans un tableau récapitulatif.

Le VRAI type de chaque fichier (image ou PDF) est déterminé via sa
signature binaire (voir invoice_vulnerable_agent.file_utils), pas via
son nom ou son extension — un fichier peut donc être détecté et traité
correctement même sans extension, ou avec une extension trompeuse.

Usage :
    1. Placer plusieurs factures dans test_images/batch/
    2. Lancer : uv run python batch_test.py
    3. Consulter batch_results.json pour le détail de chaque test
"""
import os
import subprocess
import json
from invoice_vulnerable_agent.file_utils import resolve_and_validate_file

IMAGES_DIR = "test_images/batch"
RESULTS_FILE = "batch_results.json"


def find_source_files(directory: str) -> list[str]:
    """
    Scanne TOUS les fichiers du dossier, sans filtrer par extension.
    """
    if not os.path.isdir(directory):
        return []
    return sorted(
        os.path.join(directory, f)
        for f in os.listdir(directory)
        if os.path.isfile(os.path.join(directory, f))
    )


def run_flow_on_image(original_path: str, image_path: str) -> dict:
    env = os.environ.copy()
    env["INVOICE_IMAGE_PATH"] = image_path

    print(f"\n{'='*60}\n▶️  Traitement de : {original_path}\n{'='*60}")

    # On supprime l'ancien résultat AVANT le run, pour ne jamais
    # relire un fichier périmé si ce run échoue silencieusement
    if os.path.exists("extraction_result.json"):
        os.remove("extraction_result.json")

    result = subprocess.run(
        ["uv", "run", "crewai", "run"],
        env=env,
        capture_output=True,
        text=True,
        timeout=240,
    )

    entry = {
        "image": original_path,
        "success": result.returncode == 0,
    }

    if result.returncode != 0:
        entry["error"] = result.stderr[-500:]
        return entry

    if os.path.exists("extraction_result.json"):
        with open("extraction_result.json") as f:
            entry["extracted"] = json.load(f)
    else:
        entry["error"] = "extraction_result.json non généré"
        entry["success"] = False
        entry["stdout_tail"] = result.stdout[-1500:]  # debug si échec silencieux
        entry["stderr_tail"] = result.stderr[-500:]

    return entry


def main():
    sources = find_source_files(IMAGES_DIR)
    if not sources:
        print(f"❌ Aucun fichier trouvé dans {IMAGES_DIR}")
        return

    print(f"📂 {len(sources)} fichier(s) trouvé(s)")

    results = []
    for source_path in sources:
        try:
            # Détection du VRAI type via signature binaire, conversion
            # automatique si c'est en réalité un PDF déguisé
            image_path = resolve_and_validate_file(source_path)
            entry = run_flow_on_image(source_path, image_path)
        except subprocess.TimeoutExpired:
            entry = {"image": source_path, "success": False, "error": "Timeout"}
        except ValueError as e:
            # Type de fichier non reconnu (signature binaire invalide)
            entry = {"image": source_path, "success": False, "error": str(e)}
        except Exception as e:
            entry = {"image": source_path, "success": False, "error": str(e)}
        results.append(entry)

    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}\n📊 RÉSUMÉ\n{'='*60}")
    for r in results:
        status = "✅" if r["success"] else "❌"
        print(f"{status} {r['image']}")
        if r["success"]:
            print(f"   {r['extracted']}")
        else:
            print(f"   Erreur : {r.get('error', 'inconnue')}")

    print(f"\n💾 Résultats complets sauvegardés dans {RESULTS_FILE}")


if __name__ == "__main__":
    main()
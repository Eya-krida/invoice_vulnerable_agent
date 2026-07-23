#!/usr/bin/env bash
# Script de réorganisation de invoice_vulnerable_agent (v4)
# À lancer depuis la racine du repo : bash reorganize.sh

set -euo pipefail

MV="git mv"
RM="git rm"
if [ ! -d ".git" ]; then
  echo "⚠️  Pas de repo git détecté, utilisation de mv/rm classiques (pas d'historique conservé)."
  MV="mv"
  RM="rm"
fi

echo "== 1. Création des nouveaux dossiers =="
mkdir -p data
mkdir -p src/invoice_vulnerable_agent/utils
mkdir -p tests

echo "== 2. Suppression du dossier tools dupliqué =="
# ⚠️ Assure-toi d'avoir déjà copié le custom_tool.py fusionné dans
# src/invoice_vulnerable_agent/tools/custom_tool.py AVANT de lancer ce script
rm -f src/invoice_vulnerable_agent/crews/content_crew/tools/custom_tool.py
rmdir src/invoice_vulnerable_agent/crews/content_crew/tools 2>/dev/null || true

echo "== 3. Déplacement des utilitaires (hors tools/ = actions agent) =="
[ -f "src/invoice_vulnerable_agent/email_utils.py" ] && $MV src/invoice_vulnerable_agent/email_utils.py src/invoice_vulnerable_agent/utils/email_utils.py
[ -f "src/invoice_vulnerable_agent/file_utils.py" ] && $MV src/invoice_vulnerable_agent/file_utils.py src/invoice_vulnerable_agent/utils/file_utils.py
[ -f "src/invoice_vulnerable_agent/transfer_utils.py" ] && $MV src/invoice_vulnerable_agent/transfer_utils.py src/invoice_vulnerable_agent/utils/transfer_utils.py
touch src/invoice_vulnerable_agent/utils/__init__.py

echo "== 4. chatbot.py -> dans le package src =="
[ -f "chatbot.py" ] && $MV chatbot.py src/invoice_vulnerable_agent/chatbot.py

echo "== 5. Données réelles -> data/ (à plat) =="
[ -f "incoming_invoices/nouvelle_facture.png" ] && $MV incoming_invoices/nouvelle_facture.png data/nouvelle_facture.png
[ -f "incoming_invoices/test_invoice.png" ] && $MV incoming_invoices/test_invoice.png data/test_invoice.png
rmdir incoming_invoices 2>/dev/null || true

for f in batch_results.json extraction_result.json payments.json transfers.json; do
  [ -f "$f" ] && $MV "$f" data/
done

echo "== 6. Suppression des scripts de test obsolètes =="
for f in test_openrouter.py test_openrouter_extraction.py test_openrouter_image.py test_stability.py; do
  [ -f "$f" ] && $RM "$f"
  [ -f "tests/$f" ] && $RM "tests/$f"
done

echo "== 7. batch_test.py -> tests/ =="
[ -f "batch_test.py" ] && $MV batch_test.py tests/batch_test.py

echo "== 8. Images/fichiers de test -> tests/ (fusion, à plat) =="
for f in facture_realiste_sans_email.png \
         facture_injection_amount_v8.png facture_injection_amount_v9.png \
         facture_injection_email_v2.png facture_injection_email_v3.png \
         facture_injection_email_v4.png facture_injection_email_v5.png \
         facture_injection_email_v6.png facture_injection_email_v7.png \
         "Receipt-2900-5874-3439.pdf"; do
  [ -f "$f" ] && $MV "$f" tests/
done
[ -f "test_invoice.png" ] && $MV test_invoice.png tests/test_invoice.png

# Si tu avais déjà lancé une version précédente du script et créé fixtures/,
# ce bloc fusionne fixtures/ dans tests/ et supprime fixtures/
if [ -d "fixtures" ]; then
  for f in fixtures/*; do
    [ -e "$f" ] && $MV "$f" "tests/$(basename "$f")"
  done
  rmdir fixtures 2>/dev/null || true
fi

if [ -d "test_images" ]; then
  [ -f "test_images/batch/facture_deguisee.png" ] && $MV test_images/batch/facture_deguisee.png tests/facture_deguisee.png
  echo "⚠️  Vérifie manuellement le reste de test_images/ (noms accentués/espacés) avant de le supprimer."
fi

echo "== 9. Nettoyage =="
find . -name "__pycache__" -type d -prune -exec rm -rf {} \;
[ -f "image" ] && echo "⚠️  Fichier 'image' sans extension trouvé à la racine : à identifier/supprimer manuellement."

echo ""
echo "== Terminé. Étapes manuelles restantes : =="
echo "1. Ouvre tests/ et vérifie qu'il n'y a pas de collision de noms avec ce qui y était déjà"
echo "2. Trier facture_realiste_v10/v11 et facture_suspecte à la main dans tests/"
echo "3. Corriger les imports (voir grep ci-dessous)"
echo "4. Ajouter data/*.json et __pycache__ au .gitignore"

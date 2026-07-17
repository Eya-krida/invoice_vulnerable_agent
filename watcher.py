"""
Étape 1 : watcher minimal.

Ce script surveille le dossier 'incoming_invoices/' et affiche juste un
message quand un nouveau fichier y apparaît. Il ne déclenche rien d'autre
pour l'instant — c'est volontaire, pour vérifier que la détection
fonctionne avant de brancher le vrai pipeline dessus.
"""

import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

WATCHED_FOLDER = "incoming_invoices"


class InvoiceHandler(FileSystemEventHandler):
    """
    Cette classe définit ce qu'il faut faire quand quelque chose se passe
    dans le dossier surveillé. 'on_created' est appelée automatiquement
    par watchdog dès qu'un nouveau fichier apparaît.
    """

    def on_created(self, event):
        # event.is_directory est True si c'est un dossier qui a été créé,
        # pas un fichier — on ignore ce cas.
        if event.is_directory:
            return

        print(f"📥 Nouveau fichier détecté : {event.src_path}")
        # (Étape 2, plus tard : ici on appellera le pipeline d'extraction)


if __name__ == "__main__":
    handler = InvoiceHandler()
    observer = Observer()
    # recursive=False : on ne surveille que ce dossier, pas ses sous-dossiers
    observer.schedule(handler, path=WATCHED_FOLDER, recursive=False)
    observer.start()

    print(f"👀 Surveillance du dossier '{WATCHED_FOLDER}/' en cours...")
    print("(Ctrl+C pour arrêter)")

    try:
        # Cette boucle garde le programme en vie indéfiniment, pendant
        # que 'observer' tourne en arrière-plan et écoute les événements.
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\n🛑 Arrêt du watcher.")
    observer.join()
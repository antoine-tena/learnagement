import glob
import logging
import os
import shutil

logging.basicConfig(
    format="Learnagement   |  %(asctime)s,%(msecs)03d - %(levelname)s - %(message)s",
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)


def main() -> None:
    # Dossier source contenant les fichiers .sql
    source_folder = os.path.join(os.getcwd(), "data")
    # Dossier cible lu par l'entrypoint de la base au premier lancement
    target_folder = os.path.join(os.getcwd(), "docker-entrypoint-initdb.d")

    # Crée le dossier cible s'il n'existe pas
    os.makedirs(target_folder, exist_ok=True)

    logging.info("link data from %s to %s", source_folder, target_folder)
    # Parcourt les fichiers correspondant au motif V[0-9]*.sql
    for filepath in glob.glob(os.path.join(source_folder, "V[0-9]*.sql")):
        logging.info("link %s", filepath)
        basename = os.path.basename(filepath)
        target_path = os.path.join(target_folder, basename)
        shutil.copy(os.path.join(source_folder, basename), target_path)


if __name__ == "__main__":
    main()

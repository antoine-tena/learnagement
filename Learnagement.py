"""Point d'entrée du lanceur : `python Learnagement.py <commande>`, codé dans `launcher/`."""

import sys

from launcher import doctor

if __name__ == "__main__":
    # Avant le reste du lanceur, qui a des dépendances : le diagnostic marche sans elles
    if sys.argv[1:] == ["doctor"]:
        sys.exit(doctor.main())
    from launcher.cli import main

    main()

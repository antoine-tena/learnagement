"""Les tableaux de bord refusent de démarrer sans clé de signature : les tests en posent une."""

import os

os.environ.setdefault("JWT_SIGNING_KEY", "cle-de-test-uniquement-pour-les-tableaux-de-bord")

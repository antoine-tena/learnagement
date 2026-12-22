"""Ce qui arrête un changement de secrets ; le message ne porte jamais de valeur."""


class RotationError(RuntimeError):
    pass


class IncompleteRevertError(RotationError):
    """Le retour à l'état d'avant n'a pas tout défait : le fichier de reprise reste."""

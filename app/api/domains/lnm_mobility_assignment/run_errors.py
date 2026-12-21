"""Exceptions du suivi des lancements d'affectation."""


class RunAlreadyActiveError(Exception):
    """Un lancement est déjà en cours."""


class RunAbandonedError(Exception):
    """Le lancement a été déclaré mort : il ne doit plus rien enregistrer."""

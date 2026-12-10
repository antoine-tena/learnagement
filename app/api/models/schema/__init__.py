"""Métadonnées SQLAlchemy du schéma complet (référence Alembic)."""

from sqlalchemy import MetaData

from . import apc, class_etu_ext, lnm_core, lnm_pedago, lnm_people, maquette, mob

metadata = MetaData()

for _module in (apc, class_etu_ext, lnm_core, lnm_pedago, lnm_people, maquette, mob):
    _module.register(metadata)

__all__ = ["metadata"]

"""Second processus de l'API pour les tests : il tient un lancement jusqu'à ce qu'on le tue."""

import sys
import time

import pytest

from domains.lnm_mobility_assignment import run_heartbeat, run_store
from domains.lnm_mobility_assignment.schemas import AssignmentRunPayload
from tests import mobility_helpers

HOLDER_READY_LINE = "holder-ready"
HOLDER_HEARTBEAT_SECONDS = 0.2
HOLDER_LIFETIME_SECONDS = 60


def hold_a_run(database_url: str) -> None:
    patch = pytest.MonkeyPatch()
    mobility_helpers.use_sqlite(patch, database_url)
    patch.setattr(run_heartbeat, "ASSIGNMENT_RUN_HEARTBEAT_SECONDS", HOLDER_HEARTBEAT_SECONDS)
    user = mobility_helpers.RI_USER
    run_id = run_store.create_run(user, AssignmentRunPayload(annee_scolaire="2026-2027"))
    run_store.record_progress(user, run_id, 30, "Étape 2 : Tri des étudiants...")
    with run_heartbeat.keep_run_alive(user, run_id):
        sys.stdout.write(f"{HOLDER_READY_LINE}\n")
        sys.stdout.flush()
        time.sleep(HOLDER_LIFETIME_SECONDS)


if __name__ == "__main__":
    hold_a_run(sys.argv[1])

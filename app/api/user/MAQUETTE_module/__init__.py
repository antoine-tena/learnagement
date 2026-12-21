from fastapi import APIRouter

from user.MAQUETTE_module import (
    overview,
    program_curriculum,
    intervenants,
    sequencing_read,
    dependencies_gantt,
    updates,
    mutations,
)
from user.MAQUETTE_module.overview import (
    get_m2c3,
    get_modules_responsables,
    get_modules_responsable,
    get_modules_etudiant,
    get_disciplines,
)
from user.MAQUETTE_module.program_curriculum import (
    get_maquette_filiere,
)
from user.MAQUETTE_module.intervenants import (
    get_modules_intervenants,
    get_modules_intervenant,
)
from user.MAQUETTE_module.sequencing_read import (
    get_sequencages_responsable,
    get_sequences_responsable,
    get_sessions_responsable,
)
from user.MAQUETTE_module.dependencies_gantt import (
    get_module_dependencies,
    get_module_sequence_dependencies,
    get_data_gantt_endpoint,
    get_data_gantt_endpoint_etudiant,
)
from user.MAQUETTE_module.updates import (
    update_module,
    update_sequencage,
    update_sequence,
    update_session,
)
from user.MAQUETTE_module.mutations import (
    add_sequencage,
    create_module,
    add_dependencies,
    delete_sequencage,
    delete_dependencies,
)

router = APIRouter()
router.include_router(overview.router)
router.include_router(program_curriculum.router)
router.include_router(intervenants.router)
router.include_router(sequencing_read.router)
router.include_router(dependencies_gantt.router)
router.include_router(updates.router)
router.include_router(mutations.router)

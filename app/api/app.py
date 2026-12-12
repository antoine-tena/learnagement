from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import os
import uvicorn

from core.logging import logger, access_logger

import init

from system import check, access_auth
from auth import authenticate
from user import LNM_enseignant, LNM_etudiant, LNM_evaluation, LNM_filiere,  LNM_university, LNM_mobility_assignment, MAQUETTE_module, LNM_calendar, APC_data, apc_KPI_competence, apc_competence, LNM_graph, LNM_admin, LNM_internship

class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'



#app = FastAPI(dependencies=[Depends(get_query_token)])
# origins = [
#     "*"
# ]
app = FastAPI()

# Ajouter le middleware à l'application
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=origins,           # Autorise ton port 40080
#     allow_credentials=True,
#     allow_methods=["*"],              # Autorise GET, POST, OPTIONS, etc.
#     allow_headers=["*"],              # Autorise Authorization, Content-Type, etc.
# )

app.include_router(authenticate.router)
app.include_router(check.router)
app.include_router(access_auth.router)
app.include_router(LNM_enseignant.router)
app.include_router(LNM_etudiant.router)
app.include_router(LNM_university.router)
app.include_router(LNM_filiere.router)
app.include_router(MAQUETTE_module.router)
app.include_router(LNM_evaluation.router)
app.include_router(APC_data.router)
app.include_router(apc_KPI_competence.router)
app.include_router(apc_competence.router)
app.include_router(LNM_calendar.router)
app.include_router(LNM_mobility_assignment.router)
app.include_router(LNM_graph.router)
app.include_router(LNM_admin.router)
app.include_router(LNM_internship.router)


# Classical health
@app.get("/health")
def health():
    return {"status": "ok"}

# make health silent (without log)
@app.middleware("http")
async def silence_health_logs(request: Request, call_next):
    if request.url.path == "/health":
        previous_state = access_logger.disabled
        access_logger.disabled = True
        try:
            response = await call_next(request)
        finally:
            access_logger.disabled = previous_state
        return response
    return await call_next(request)
@app.get("/")
async def root():
    return {"message": "Hello, I'm Learnagement BackEnd!"}

if __name__ == "__main__":
    logger.info(bcolors.OKGREEN + "Init BD framework..." + bcolors.ENDC)
    init.init()
    logger.info(bcolors.OKGREEN + "Start backend Python..." + bcolors.ENDC)

    is_prod = os.getenv("ENV", "dev") == "prod"
    ssl_dir = os.getenv("DOCKER_SSL_INTERNAL_DIR")

    uvicorn_kwargs = {
        "host": "0.0.0.0",
        "port": 4000,
        "proxy_headers": True,
        "forwarded_allow_ips": "172.18.0.0/16" # FixMe sous-réseau du réseau Docker partagé, Seuls l'IP Traefik devrait être indiquée
    }

    if is_prod:
        uvicorn_kwargs.update({
            "ssl_certfile": os.path.join(ssl_dir, "cert.pem"),
            "ssl_keyfile": os.path.join(ssl_dir, "key.pem"),
        })

    uvicorn.run(app, **uvicorn_kwargs)

    # ToDo test FastGRPC https://github.com/barakplasma/FastGRPC
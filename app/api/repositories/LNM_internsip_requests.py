import copy

# Text descriptif définissant les règles
"""
Gestion des stages

Seul le responsable de stage d'un élève concerné peut lui affecté un stage, le modifié ou le supprimer 
(Ex: 
- le responsable des stage IDU, peut affecter (modifier ou supprimer) un stage à n'importe quel étudiant IDU;
- le responsable des stage IDU 4, peut affecter (modifier ou supprimer) un stage à n'importe quel étudiant IDU de 4e année;
- le responsable des stage SEA...
"""


def requests(key: str):
    return copy.deepcopy(__requests[key])

__requests = {
#ToDo Refactor: migrate requests here
}
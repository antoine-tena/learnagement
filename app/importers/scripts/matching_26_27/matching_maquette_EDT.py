import json

from get_lessons import get_lessons
from get_maquette import get_maquette_verDirect, get_maquette_verCompiled
from learnagement_scraping import _rust


def get_time_lessons(module_name):
    lessons = get_lessons(module_name)
    return json.loads(_rust.get_time_lessons_json(json.dumps(lessons)))

def matching_lessons(module_name):
    maquette = get_maquette_verDirect(module_name)
    print("maquette : \n"+str(maquette))
    time_onLessons = get_time_lessons(module_name)
    print("actual time : \n"+str(time_onLessons)+"\n####")

module_nameTEST = "INFO732_IDU"
matching_lessons(module_nameTEST)

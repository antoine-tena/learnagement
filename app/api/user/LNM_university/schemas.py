from typing import List, Optional
from pydantic import BaseModel, Field


class UniversityPlacePayload(BaseModel):
    id_filiere: int
    annee: int
    number_of_places: int = Field(ge=0)


class UniversityAdminPayload(BaseModel):
    name: str
    country: str
    code: Optional[str] = None
    address: Optional[str] = None
    latitude: float = 0.0
    longitude: float = 0.0
    website: Optional[str] = None
    languages: Optional[str] = None
    note_min: Optional[float] = None
    type: Optional[str] = "ERASMUS"
    S8_total_places: int = 0
    S9_total_places: int = 0
    places: List[UniversityPlacePayload] = []


class DoublantScore(BaseModel):
    id_etudiant: int
    z_score: float


class CampaignLaunchRequestPayload(BaseModel):
    doublants: List[DoublantScore] = []


class UpdateAssignmentStatusPayload(BaseModel):
    id_assignment: int
    new_status: str


class StudentDecisionPayload(BaseModel):
    decision: str

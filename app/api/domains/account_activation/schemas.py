from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_BYTES = 72  # bcrypt refuse au-delà ; une lettre accentuée en compte deux


class ActivationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=100)


class ActivationLink(BaseModel):
    token: str
    expires_at: str


class ActivationConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=1, max_length=100)
    # max_length compte des caractères : une borne du schéma publié, les octets sont vérifiés après.
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_BYTES)

    @field_validator("password")
    @classmethod
    def fits_in_bcrypt(cls, password: str) -> str:
        if len(password.encode("utf-8")) > PASSWORD_MAX_BYTES:
            raise PydanticCustomError(
                "password_too_many_bytes",
                "Mot de passe trop long : {max_bytes} octets au plus, "
                "une lettre accentuée en compte deux",
                {"max_bytes": PASSWORD_MAX_BYTES},
            )
        return password


class ActivationDone(BaseModel):
    is_activated: bool

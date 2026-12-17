from pydantic import BaseModel, ConfigDict, Field


class ManagerData(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=100, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class ManagerRead(ManagerData):
    model_config = ConfigDict(from_attributes=True)

    id: int

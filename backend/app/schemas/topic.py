from pydantic import BaseModel, ConfigDict


class TopicCreate(BaseModel):
    name: str
    category: str


class TopicResponse(BaseModel):
    id: int
    name: str
    category: str

    model_config = ConfigDict(from_attributes=True)

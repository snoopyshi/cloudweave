from pydantic import BaseModel, Field


class BriefPayload(BaseModel):
    promo_type: str = ""
    subject_name: str = ""
    core_message: str = ""
    audience: str = ""
    visual_brief: str = ""
    requested_count: int = 0


class RedoRequest(BaseModel):
    mode: str = Field(pattern="^(copy|images|all)$")


class HealthResponse(BaseModel):
    status: str
    name: str

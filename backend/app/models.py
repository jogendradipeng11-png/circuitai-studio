from typing import List, Optional
from pydantic import BaseModel, Field


class Pin(BaseModel):
    number: str
    name: str
    electrical_type: str = "passive"


class Component(BaseModel):
    ref: str
    name: str
    value: str
    footprint: str
    pins: List[Pin] = Field(default_factory=list)
    manufacturer_part: Optional[str] = None


class Connection(BaseModel):
    net: str
    pins: List[str]


class Board(BaseModel):
    layers: int = 2
    width_mm: float = 100
    height_mm: float = 70


class BOMItem(BaseModel):
    ref: str
    value: str
    footprint: str = ""
    lib_id: str = ""


class CheckResult(BaseModel):
    name: str
    status: str
    message: str


class Project(BaseModel):
    name: str
    description: str
    board: Board = Field(default_factory=Board)
    components: List[Component] = Field(default_factory=list)
    connections: List[Connection] = Field(default_factory=list)
    bom: List[BOMItem] = Field(default_factory=list)


class DesignRequest(BaseModel):
    prompt: str
    board_width_mm: float = 100
    board_height_mm: float = 70
    layers: int = 2


class DesignResponse(BaseModel):
    project: Project
    checks: List[CheckResult]
from typing import List, Optional
from pydantic import BaseModel, Field

# --- Stage 3: Workflow JSON Schema ---

class StepTransition(BaseModel):
    next_step: int
    condition: Optional[str] = Field(default=None)

class WorkflowStep(BaseModel):
    id: int
    action: str
    actor: Optional[str] = Field(default=None)
    input: Optional[str] = Field(default=None)
    output: Optional[str] = Field(default=None)
    condition: Optional[str] = Field(default=None)
    next_step: Optional[int] = Field(default=None)
    transitions: Optional[List[StepTransition]] = Field(default=None)


class Workflow(BaseModel):
    workflow_name: str
    steps: List[WorkflowStep]


# --- Stage 4: Graph JSON Schema ---

class GraphNode(BaseModel):
    id: str
    label: str

class GraphEdge(BaseModel):
    # 'from' is a Python reserved keyword, so we use an alias
    from_node: str = Field(..., alias="from")
    to: str
    label: Optional[str] = Field(default=None)

    model_config = {
        "populate_by_name": True,
        # Allow serializing either with alias or field name, but serialize using alias by default
        "by_alias": True
    }

class Graph(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


# --- Stage 4: Knowledge JSON Schema ---

class StepKnowledge(BaseModel):
    step_id: str
    title: str
    actor: Optional[str] = Field(default=None)
    summary: str
    description: str
    purpose: str
    activities: List[str] = Field(default_factory=list)
    possible_outcomes: List[str] = Field(default_factory=list)
    important_notes: List[str] = Field(default_factory=list)
    related_documents: List[str] = Field(default_factory=list)


class WorkflowKnowledge(BaseModel):
    workflow_name: str
    generated_at: str
    steps: List[StepKnowledge]


# --- Shared Layout Schema ---

class NodePosition(BaseModel):
    id: str
    x: float
    y: float
    width: float
    height: float


# models.py
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple


@dataclass
class NodeDef:
    id: str
    name: str
    type: str
    type_version: int = 1
    position: Tuple[int, int] = (0, 0)
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EdgeDef:
    from_node: str  # name of source node
    to_node: str    # name of target node
    output_index: int = 0
    input_index: int = 0


@dataclass
class WorkflowDef:
    name: str
    active: bool = False
    nodes: List[NodeDef] = field(default_factory=list)
    edges: List[EdgeDef] = field(default_factory=list)

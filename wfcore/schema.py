# wfcore/core/models.py
from __future__ import annotations
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, HttpUrl # pyright: ignore[reportMissingImports]

Status = Literal["pending", "running", "completed", "failed", "skipped"]

class Connection(BaseModel):
    targetJobId: str
    condition: str = "out"  # "out" | "default" | "true" | "false"

class Dependency(BaseModel):
    sourceJobId: str
    condition: str = "out"

class BackendJob(BaseModel):
    type: str
    attributes: Dict[str, Any]
    connections: List[Connection] = Field(default_factory=list)
    dependencies: List[Dependency] = Field(default_factory=list)
    isConditional: bool = False
    node_id: Optional[str] = None  # Add node_id as an optional field

    @property
    def job_node_id(self) -> str:
        """Get node_id from either the node_id field or attributes['nodeId']"""
        if self.node_id:
            return self.node_id
        return self.attributes.get("nodeId", f"job_{id(self)}")

class ExecutionFlow(BaseModel):
    startNode: str
    totalJobs: int
    hasConditionalFlow: bool = False

class BackendJobsConfig(BaseModel):
    jobs: List[BackendJob]
    executionFlow: ExecutionFlow

class JobExecutionResult(BaseModel):
    jobId: str
    type: str
    status: Status = "pending"
    startTime: Optional[float] = None
    endTime: Optional[float] = None
    result: Any = None
    error: Optional[str] = None
    logs: List[str] = Field(default_factory=list)
    label: Optional[str] = None
    jobType: Optional[str] = None

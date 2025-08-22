
from abc import ABC, abstractmethod
from .schema import BackendJob, JobExecutionResult
from .context import ExecutionContext

class BaseRunner(ABC):
    tool_name: str = "Base"

    def __init__(self, job: BackendJob, ctx: ExecutionContext):
        self.job = job
        self.ctx = ctx

    def log(self, jr: JobExecutionResult, message: str):
        jr.logs.append(message)
        print("  " + message)

    @abstractmethod
    def run(self, jr: JobExecutionResult) -> None: ...

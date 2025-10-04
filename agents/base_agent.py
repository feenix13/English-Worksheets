from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import logging

class BaseAgent(ABC):
    """Base class for all agents in the system"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"agent.{name}")
    
    @abstractmethod
    def execute(self, input_data: Any) -> Dict[str, Any]:
        """Execute the agent's main functionality"""
        pass
    
    def log_execution(self, input_data: Any, output_data: Any, success: bool = True):
        """Log agent execution for telemetry"""
        status = "SUCCESS" if success else "FAILURE"
        self.logger.info(f"{self.name} - {status}: Input type: {type(input_data)}, Output type: {type(output_data)}")
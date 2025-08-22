import re
import datetime
from pydantic import BaseModel
from typing import Any, List, Literal, Optional, Union
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

class OneCondition(BaseModel):
    field: str
    operator: Literal[
        "equals", "not_equals", "greater_than", "greater_than_or_equal", 
        "less_than", "less_than_or_equal", "contains", "not_contains",
        "starts_with", "ends_with", "is_empty", "is_not_empty", 
        "regex_match", "in_list", "not_in_list"
    ]
    value: Optional[Any] = None

class ConditionConfig(BaseModel):
    conditions: List[OneCondition]
    logic: Literal["AND","OR"] = "AND"

@register
class ConditionRunner(BaseRunner):
    """
    Enhanced condition runner with comprehensive operator support and detailed evaluation logging
    """
    tool_name = "Condition"
    
    def run(self, jr: JobExecutionResult) -> None:
        self.log(jr, f"Starting condition evaluation for job: {self.job.id}")
        
        try:
            cfg = ConditionConfig(**self.job.attributes)
            ctx = self.ctx.as_script_context()
            
            # Handle empty conditions
            if not cfg.conditions:
                self.log(jr, "No conditions to evaluate, defaulting to True")
                jr.result = {"conditionResult": True, "message": "No conditions to evaluate"}
                return
            
            self.log(jr, f"Evaluating {len(cfg.conditions)} conditions with {cfg.logic} logic")
            
            results = []
            condition_details = []
            
            for i, condition in enumerate(cfg.conditions):
                condition_result = self._evaluate_condition(condition, ctx, jr)
                results.append(condition_result["passed"])
                condition_details.append(condition_result)
                
                self.log(jr, f"Condition {i+1}: {condition_result['description']} -> {condition_result['passed']}")
            
            # Apply logic operation
            final_result = all(results) if cfg.logic == "AND" else any(results)
            
            # Calculate statistics
            passed_count = sum(results)
            total_count = len(results)
            
            jr.result = {
                "conditionResult": final_result,
                "logic": cfg.logic,
                "statistics": {
                    "total": total_count,
                    "passed": passed_count,
                    "failed": total_count - passed_count,
                    "passRate": (passed_count / total_count) * 100 if total_count > 0 else 100
                },
                "conditions": condition_details,
                "summary": f"{passed_count}/{total_count} conditions passed with {cfg.logic} logic"
            }
            
            self.log(jr, f"Final result: {final_result} ({passed_count}/{total_count} conditions passed)")
            
        except Exception as e:
            jr.success = False
            jr.result = {
                "error": f"Condition evaluation failed: {str(e)}",
                "conditionResult": False
            }
            self.log(jr, f"ERROR: {str(e)}")
    
    def _evaluate_condition(self, condition: OneCondition, ctx: dict, jr: JobExecutionResult) -> dict:
        """Evaluate a single condition with comprehensive operator support"""
        
        # Resolve field value from context
        actual_value = ctx.get(condition.field)
        
        # Perform comparison based on operator
        try:
            passed = self._apply_operator(actual_value, condition.operator, condition.value)
            
            return {
                "field": condition.field,
                "operator": condition.operator,
                "expectedValue": condition.value,
                "actualValue": actual_value,
                "passed": passed,
                "description": f"{condition.field} {condition.operator} {condition.value}",
                "details": f"Actual: {actual_value}, Expected: {condition.value}"
            }
            
        except Exception as e:
            self.log(jr, f"Error evaluating condition {condition.field} {condition.operator} {condition.value}: {str(e)}")
            return {
                "field": condition.field,
                "operator": condition.operator,
                "expectedValue": condition.value,
                "actualValue": actual_value,
                "passed": False,
                "error": str(e),
                "description": f"{condition.field} {condition.operator} {condition.value}",
                "details": f"Error: {str(e)}"
            }
    
    def _apply_operator(self, actual: Any, operator: str, expected: Any) -> bool:
        """Apply comparison operator with type-aware handling"""
        
        if operator == "equals":
            return str(actual) == str(expected)
        
        elif operator == "not_equals":
            return str(actual) != str(expected)
        
        elif operator == "greater_than":
            return self._numeric_compare(actual, expected, lambda a, e: a > e)
        
        elif operator == "greater_than_or_equal":
            return self._numeric_compare(actual, expected, lambda a, e: a >= e)
        
        elif operator == "less_than":
            return self._numeric_compare(actual, expected, lambda a, e: a < e)
        
        elif operator == "less_than_or_equal":
            return self._numeric_compare(actual, expected, lambda a, e: a <= e)
        
        elif operator == "contains":
            return str(expected).lower() in str(actual).lower()
        
        elif operator == "not_contains":
            return str(expected).lower() not in str(actual).lower()
        
        elif operator == "starts_with":
            return str(actual).lower().startswith(str(expected).lower())
        
        elif operator == "ends_with":
            return str(actual).lower().endswith(str(expected).lower())
        
        elif operator == "is_empty":
            return actual is None or str(actual).strip() == ""
        
        elif operator == "is_not_empty":
            return actual is not None and str(actual).strip() != ""
        
        elif operator == "regex_match":
            try:
                return bool(re.search(str(expected), str(actual)))
            except re.error:
                return False
        
        elif operator == "in_list":
            if isinstance(expected, (list, tuple)):
                return actual in expected
            # Handle comma-separated string
            expected_list = [item.strip() for item in str(expected).split(",")]
            return str(actual) in expected_list
        
        elif operator == "not_in_list":
            if isinstance(expected, (list, tuple)):
                return actual not in expected
            expected_list = [item.strip() for item in str(expected).split(",")]
            return str(actual) not in expected_list
        
        else:
            raise ValueError(f"Unsupported operator: {operator}")
    
    def _numeric_compare(self, actual: Any, expected: Any, comparator) -> bool:
        """Perform numeric comparison with proper type conversion"""
        try:
            if actual is None or expected is None:
                return False
            
            # Try to convert to float for comparison
            actual_num = float(actual)
            expected_num = float(expected)
            
            return comparator(actual_num, expected_num)
            
        except (ValueError, TypeError):
            # Fall back to string comparison if numeric conversion fails
            return comparator(str(actual), str(expected))

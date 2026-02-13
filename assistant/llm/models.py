from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class IntentCategory(str, Enum):
    OPEN_APP = "open_app"
    FILE_OPERATION = "file_operation"
    SHELL_COMMAND = "shell_command"
    WEB_SEARCH = "web_search"
    FETCH_URL = "fetch_url"
    WEATHER = "weather"
    SMART_HOME = "smart_home"
    SYSTEM_INFO = "system_info"
    GENERAL_QUESTION = "general_question"
    CONVERSATION = "conversation"
    UNKNOWN = "unknown"


class IntentResult(BaseModel):
    category: IntentCategory
    confidence: float = Field(ge=0.0, le=1.0)
    parameters: dict = Field(default_factory=dict)
    requires_complex_reasoning: bool = Field(
        default=False,
        description="True if the request needs multi-step reasoning, creativity, or long-form generation",
    )
    summary: str = Field(description="Brief restatement of what the user wants")


class RouteDecision(BaseModel):
    use_claude: bool
    reason: str

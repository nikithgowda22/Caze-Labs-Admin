"""
Caze Labs AI Agents Module
Provides intelligent conversation management and response generation for the website chatbot.
"""

from .agents import CazeLabsAgent, AgentManager, ConversationContext, AgentResponse
from .prompts import CazeLabsPrompts, ConversationType, PromptTemplate
from .config import AzureOpenAIConfig, AgentConfig, SystemConfig, get_azure_client, validate_config

__version__ = "1.0.0"
__author__ = "Caze Labs"

__all__ = [
    "CazeLabsAgent",
    "AgentManager", 
    "ConversationContext",
    "AgentResponse",
    "CazeLabsPrompts",
    "ConversationType",
    "PromptTemplate",
    "AzureOpenAIConfig",
    "AgentConfig",
    "SystemConfig",
    "get_azure_client",
    "validate_config"
]

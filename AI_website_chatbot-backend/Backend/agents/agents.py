"""
AI Agents System for Caze Labs Website Chatbot
Orchestrates conversation flow, context retrieval, and response generation.
"""

import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import asyncio
from pathlib import Path

# Azure OpenAI
from openai import AzureOpenAI

# Local imports
from .prompts import CazeLabsPrompts, ConversationType
from .config import AzureOpenAIConfig, AgentConfig, get_azure_client
from .markdown_templates import MarkdownTemplates
import re
from .conversation_memory import ConversationBufferMemory

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ConversationContext:
    """Context for ongoing conversation."""
    session_id: str
    user_id: Optional[str] = None
    conversation_history: List[Dict[str, str]] = None
    current_topic: Optional[str] = None
    user_preferences: Dict[str, Any] = None
    created_at: str = None
    
    def __post_init__(self):
        if self.conversation_history is None:
            self.conversation_history = []
        if self.user_preferences is None:
            self.user_preferences = {}
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

@dataclass
class AgentResponse:
    """Response from the AI agent."""
    response_text: str
    conversation_type: str
    confidence_score: float
    source_chunks: List[str]
    source_urls: List[str]
    suggested_actions: List[str]
    processing_time: float
    metadata: Dict[str, Any]

class CazeLabsAgent:
    """
    Main AI agent for Caze Labs website chatbot.
    Handles conversation flow, context retrieval, and response generation.
    """
    
    def __init__(self,
                 azure_client: AzureOpenAI = None,
                 chat_model: str = None,
                 vector_store_manager=None,
                 conversation_memory=None,
                 max_history_length: int = None):
        """
        Initialize the Caze Labs AI agent.
        
        Args:
            azure_client: Azure OpenAI client
            chat_model: Chat completion model name
            vector_store_manager: Vector store for context retrieval
            conversation_memory: Buffer memory for conversation context
            max_history_length: Maximum conversation history to maintain
        """
        # Use provided client or create new one with config
        self.azure_client = azure_client or get_azure_client()
        self.chat_model = chat_model or AzureOpenAIConfig.get_chat_deployment()
        self.vector_store_manager = vector_store_manager
        self.conversation_memory = conversation_memory
        self.max_history_length = max_history_length or AgentConfig.MAX_HISTORY_LENGTH
        
        # Initialize prompt system
        self.prompts = CazeLabsPrompts()
        
        # Active conversations (legacy - now using conversation_memory)
        self.active_conversations: Dict[str, ConversationContext] = {}
        
        # No longer needed - using expandable responses instead
        
        logger.info(f"CazeLabsAgent initialized with model: {self.chat_model}")
    
    def start_conversation(self, session_id: str, user_id: Optional[str] = None) -> ConversationContext:
        """
        Start a new conversation session.
        
        Args:
            session_id: Unique session identifier
            user_id: Optional user identifier
            
        Returns:
            ConversationContext for the new session
        """
        context = ConversationContext(
            session_id=session_id,
            user_id=user_id
        )
        
        self.active_conversations[session_id] = context
        
        logger.info(f"Started new conversation: {session_id}")
        return context
    
    def get_conversation_context(self, session_id: str) -> Optional[ConversationContext]:
        """Get existing conversation context."""
        return self.active_conversations.get(session_id)
    
    # Removed - no longer needed with expandable responses
    
    def _retrieve_context(self, query: str, conversation_type: ConversationType, top_k: int = 3) -> Tuple[List[str], List[str]]:
        """
        Retrieve relevant context for the query.
        
        Args:
            query: User query
            conversation_type: Type of conversation
            top_k: Number of chunks to retrieve
            
        Returns:
            Tuple of (content_chunks, source_urls)
        """
        if not self.vector_store_manager:
            logger.warning("No vector store manager available for context retrieval")
            return [], []
        
        try:
            # Perform semantic search
            search_results = self.vector_store_manager.semantic_search(
                query=query,
                top_k=top_k
            )
            
            content_chunks = []
            source_urls = []
            
            for result in search_results:
                chunk = result.chunk if hasattr(result, 'chunk') else result
                
                # Extract content and URL
                content = chunk.content if hasattr(chunk, 'content') else str(chunk)
                url = chunk.url if hasattr(chunk, 'url') else "Unknown source"
                
                content_chunks.append(content)
                source_urls.append(url)
            
            logger.info(f"Retrieved {len(content_chunks)} context chunks for query")
            return content_chunks, source_urls
            
        except Exception as e:
            logger.error(f"Context retrieval failed: {e}")
            return [], []
    
    def _generate_response(self, 
                          system_prompt: str, 
                          user_prompt: str, 
                          temperature: float = None,
                          max_tokens: int = None) -> str:
        """
        Generate response using Azure OpenAI.
        
        Args:
            system_prompt: System prompt for the model
            user_prompt: User prompt with context
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated response text
        """
        try:
            # Use config defaults if not provided
            temperature = temperature or AzureOpenAIConfig.DEFAULT_TEMPERATURE
            max_tokens = max_tokens or AzureOpenAIConfig.DEFAULT_MAX_TOKENS
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = self.azure_client.chat.completions.create(
                model=self.chat_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=AzureOpenAIConfig.DEFAULT_TOP_P,
                frequency_penalty=AzureOpenAIConfig.DEFAULT_FREQUENCY_PENALTY,
                presence_penalty=AzureOpenAIConfig.DEFAULT_PRESENCE_PENALTY
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return "I apologize, but I'm experiencing technical difficulties. Please try again or contact our support team."
    
    def _update_conversation_history(self, 
                                   context: ConversationContext, 
                                   user_query: str, 
                                   agent_response: str,
                                   conversation_type: str):
        """Update conversation history."""
        # Add new exchange
        context.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "user": user_query,
            "agent": agent_response,
            "type": conversation_type
        })
        
        # Trim history if too long
        if len(context.conversation_history) > self.max_history_length:
            context.conversation_history = context.conversation_history[-self.max_history_length:]
    
    def _extract_user_info(self, query: str, context) -> Dict[str, Any]:
        """
        Extract user-provided information from the query.
        
        Args:
            query: User query
            context: Conversation context
            
        Returns:
            Dictionary of extracted information
        """
        user_info = {}
        
        # Extract dates (format: DD Month YYYY, DD/MM/YYYY, etc.)
        date_patterns = [
            r'(\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})',
            r'(\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})',
            r'(\d{1,2}/\d{1,2}/\d{4})',
            r'(\d{1,2}-\d{1,2}-\d{4})'
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            if matches:
                user_info['date'] = matches[0]
                break
        
        # Extract times (format: HH:MM AM/PM, HH:MM, etc.)
        time_patterns = [
            r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))',
            r'(\d{1,2}(?:AM|PM|am|pm))',
            r'(\d{1,2}(?::\d{2})?\s*(?:hours|hr|h))',
            r'(\d{1,2}\s*(?:o\'clock))'
        ]
        
        for pattern in time_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            if matches:
                user_info['time'] = matches[0]
                break
        
        # Extract simple yes/no responses
        if query.lower().strip() in ['yes', 'no', 'yeah', 'nope', 'yep', 'sure', 'ok', 'okay']:
            user_info['confirmation'] = query.lower().strip()
        
        # Extract contact preferences
        contact_patterns = [
            r'(?:call|phone|contact)\s+(?:me|us)\s+(?:at|on)?\s+(\+?\d[\d\s-]{8,})',
            r'(?:email|e-mail)\s+(?:me|us)\s+(?:at|on)?\s+([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)'
        ]
        
        for pattern in contact_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            if matches:
                user_info['contact'] = matches[0]
                break
        
        return user_info
    
    def _calculate_confidence_score(self, 
                                  query: str, 
                                  context_chunks: List[str], 
                                  conversation_type: ConversationType) -> float:
        """
        Calculate confidence score for the response.
        
        Args:
            query: User query
            context_chunks: Retrieved context chunks
            conversation_type: Detected conversation type
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        base_score = 0.5
        
        # Boost confidence if we have relevant context
        if context_chunks:
            base_score += 0.3
            
            # Additional boost for multiple relevant chunks
            if len(context_chunks) >= 2:
                base_score += 0.1
        
        # Boost confidence for specific product queries
        query_lower = query.lower()
        product_names = ['redteamai', 'cost sense', 'bizconai', 'hire sense', 'cargocontainerai', 
                        'doc sense', 'web sense', 'codesecai', 'metproai']
        
        if any(product in query_lower for product in product_names):
            base_score += 0.1
        
        # Boost confidence for company-specific queries
        if 'caze labs' in query_lower or 'cazelabs' in query_lower:
            base_score += 0.1
        
        return min(base_score, 1.0)
    
    def _validate_response_length(self, response_text: str, conversation_type: ConversationType) -> str:
        """
        Validate and optimize response length for corner chatbot widget.
        
        Args:
            response_text: Generated response text
            conversation_type: Type of conversation
            
        Returns:
            Optimized response text suitable for corner chatbot
        """
        # Define max word limits for different conversation types (corner chatbot optimized)
        max_words_by_type = {
            ConversationType.GENERAL_CHAT: 80,
            ConversationType.COMPANY_INFO: 300,  # Increased for complete business details
            ConversationType.PRODUCT_INQUIRY: 120,
            ConversationType.INTEGRATION_HELP: 140
        }
        
        max_words = max_words_by_type.get(conversation_type, AzureOpenAIConfig.CORNER_CHATBOT_MAX_WORDS)
        
        # Count words in response
        words = response_text.split()
        word_count = len(words)
        
        # If response is within limit, return as-is
        if word_count <= max_words:
            return response_text
        
        # For company info, allow longer responses without truncation if reasonable
        if conversation_type == ConversationType.COMPANY_INFO and word_count <= 500:
            return response_text
        
        # For other types, allow slightly longer responses too
        if word_count <= 300:
            return response_text
        
        # If still too long, just return the full response anyway
        # (Removed truncation - user prefers complete responses)
        logger.info(f"Response is {word_count} words, returning full response")
        return response_text
        
    
    def _validate_response_length_with_markdown(self, response_text: str, conversation_type: ConversationType) -> str:
        """
        Validate response length with markdown-aware truncation.
        
        Args:
            response_text: Generated response text
            conversation_type: Type of conversation
            
        Returns:
            Markdown-formatted response optimized for corner chatbot
        """
        # Define max word limits for different conversation types
        max_words_by_type = {
            ConversationType.GENERAL_CHAT: 80,
            ConversationType.COMPANY_INFO: 300,  # Increased for complete business details
            ConversationType.PRODUCT_INQUIRY: 120,
            ConversationType.INTEGRATION_HELP: 140
        }
        
        max_words = max_words_by_type.get(conversation_type, AzureOpenAIConfig.CORNER_CHATBOT_MAX_WORDS)
        
        # Count words in response
        words = response_text.split()
        word_count = len(words)
        
        # If response is within limit, return as-is
        if word_count <= max_words:
            return response_text
        
        # Return full response (removed truncation per user preference)
        logger.info(f"Response is {word_count} words, returning full response")
        return response_text
    
    def _enhance_response_with_markdown(self, response_text: str, conversation_type: ConversationType, query: str) -> str:
        """
        Enhance response with appropriate markdown formatting based on conversation type.
        
        Args:
            response_text: Original response text
            conversation_type: Type of conversation
            query: Original user query
            
        Returns:
            Enhanced response with markdown formatting
        """
        # If response already has markdown formatting, return as-is
        if any(marker in response_text for marker in ['**', '*', '•', '#']):
            return response_text
        
        # Apply conversation-type specific formatting
        if conversation_type == ConversationType.COMPANY_INFO:
            return MarkdownTemplates.format_general_response(
                response_text, 
                "Want to learn more about our team?", 
                "🏢"
            )
        
        # Default general formatting
        return MarkdownTemplates.format_general_response(
            response_text, 
            "How else can I help you?", 
            "💡"
        )
    
    def _analyze_contextual_reference(self, query: str, conversation_context: str) -> Dict[str, Any]:
        """
        Analyze if the query contains contextual references that need previous conversation context.
        
        Args:
            query: Current user query
            conversation_context: Previous conversation turns
            
        Returns:
            Dictionary with contextual information
        """
        query_lower = query.lower().strip()
        
        # Contextual reference indicators
        contextual_indicators = [
            'this', 'that', 'it', 'these', 'those', 'them', 'they',
            'what are the products', 'products of this', 'products of that',
            'more details', 'tell me more', 'elaborate', 'explain more',
            'interested for a demo', 'interested in a demo', 'demo for this', 'demo for it'
        ]
        
        has_contextual_reference = any(indicator in query_lower for indicator in contextual_indicators)
        
        if not has_contextual_reference or not conversation_context:
            return {"has_reference": False, "referenced_topic": None, "enhanced_query": query}
        
        # Extract the most recent topic from conversation context
        context_lower = conversation_context.lower()
        
        # Look for specific product/service mentions in recent context
        recent_topics = []
        
        # Security products
        if any(term in context_lower for term in ['security sense', 'caze security sense', 'security tools', 'threat prevention']):
            recent_topics.append('Security Sense')
        
        # Data Sense
        if any(term in context_lower for term in ['data sense', 'caze data sense', 'data inference', 'workflow automation']):
            recent_topics.append('Data Sense')
        
        # Other products
        product_mappings = {
            'cost sense': 'Cost Sense',
            'hire sense': 'Hire Sense', 
            'bizconai': 'BizConAI',
            'metproai': 'MeTProAI',
            'metpro': 'MeTProAI',  # Add shorter form
            'doc sense': 'Doc Sense',
            'web sense': 'Web Sense',
            'codesecai': 'CodeSecAI',
            'redteamai': 'RedTeamAI',
            'cargocontainerai': 'CargoContainerAI'
        }
        
        for product_key, product_name in product_mappings.items():
            if product_key in context_lower:
                recent_topics.append(product_name)
        
        # If we found a recent topic, enhance the query
        if recent_topics:
            # Prioritize the most recent topic (last mentioned in context)
            primary_topic = recent_topics[-1]  # Most recent
            
            # Special handling for very short contextual queries like "demo?" or "for this demo?"
            if len(query.split()) <= 3 and any(word in query_lower for word in ['demo', 'this', 'it']):
                # For very short queries, be more aggressive about context detection
                context_lines = conversation_context.split('\n')
                for line in reversed(context_lines[-6:]):  # Check last 6 lines more carefully
                    line_lower = line.lower()
                    if 'metpro' in line_lower and ('metpro' not in [t.lower() for t in recent_topics]):
                        primary_topic = 'MeTProAI'
                        break
            
            # Create enhanced query that makes the reference explicit
            if 'products' in query_lower and any(ref in query_lower for ref in ['this', 'that', 'it']):
                # Handle product suites vs individual products
                if primary_topic in ['Data Sense', 'Security Sense']:
                    enhanced_query = f"What are the products under {primary_topic}?"
                else:
                    enhanced_query = f"What are the features and capabilities of {primary_topic}?"
            elif 'list all' in query_lower and 'products' in query_lower:
                if primary_topic in ['Data Sense', 'Security Sense']:
                    enhanced_query = f"List all products under {primary_topic}"
                else:
                    enhanced_query = f"What are all the features and capabilities of {primary_topic}?"
            elif 'demo' in query_lower and (any(ref in query_lower for ref in ['this', 'that', 'it']) or len(query.split()) <= 3):
                enhanced_query = f"Can I get a demo of {primary_topic}?"
            elif any(ref in query_lower for ref in ['more details', 'tell me more', 'elaborate']):
                enhanced_query = f"Tell me more details about {primary_topic}"
            else:
                enhanced_query = f"{query} (referring to {primary_topic})"
            
            return {
                "has_reference": True,
                "referenced_topic": primary_topic,
                "enhanced_query": enhanced_query,
                "original_query": query
            }
        
        return {"has_reference": False, "referenced_topic": None, "enhanced_query": query}

    def _is_greeting(self, query: str) -> bool:
        """Check if the query is ONLY a greeting (not a greeting + question)."""
        greeting_keywords = [
            'hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening',
            'greetings', 'howdy', 'what\'s up', 'whats up', 'sup'
        ]
        query_lower = query.lower().strip()
        
        # Remove common punctuation and extra spaces
        cleaned_query = query_lower.replace('!', '').replace('?', '').replace('.', '').replace(',', '').strip()
        
        # Check if it's ONLY a greeting (with optional name like "hi cazie" or "hello there")
        words = cleaned_query.split()
        if len(words) <= 3:  # Allow up to 3 words for greetings like "hi there" or "hello cazie"
            # Check if first word is a greeting
            if words[0] in greeting_keywords:
                # If there are additional words, they should be names or casual words, not questions
                if len(words) > 1:
                    additional_words = words[1:]
                    question_indicators = ['can', 'could', 'would', 'will', 'do', 'does', 'what', 'how', 'when', 'where', 'why', 'demo', 'show', 'tell', 'give', 'provide', 'help']
                    # If any question indicators are found, it's not just a greeting
                    if any(word in question_indicators for word in additional_words):
                        return False
                return True
        return False
        
    def _is_off_topic(self, query: str) -> bool:
        """
        Check if the query is off-topic (not related to Caze Labs).
        
        Args:
            query: User's query
            
        Returns:
            bool: True if the query is off-topic, False otherwise
        """
        # Convert to lowercase for case-insensitive matching
        query_lower = query.lower()
        
        # Caze Labs related keywords (comprehensive)
        caze_related_keywords = [
            # Company names and branding
            'caze', 'cazie', 'caze labs', 'cazelabs',
            
            # Product names
            'cost sense', 'data sense', 'security sense', 'hire sense',
            'bizconai', 'metproai', 'cargocontainerai', 'doc sense', 'web sense',
            'codesecai', 'redteamai',
            
            # Business terms
            'product', 'service', 'solution', 'platform', 'enterprise',
            'business', 'company', 'startup', 'team', 'tagline', 'motive',
            
            # AI/Tech terms
            'ai', 'artificial intelligence', 'machine learning', 'automation',
            'optimization', 'recruitment', 'hiring', 'security', 'cost',
            
            # Sales/Support terms  
            'pricing', 'subscription', 'demo', 'trial', 'contact', 'support',
            'documentation', 'api', 'implementation', 'feature', 'capability',
            'integration', 'deployment', 'architecture', 'compliance',
            
            # Company info terms
            'achievement', 'achievements', 'milestone', 'milestones', 'news',
            'announcement', 'announcements', 'update', 'updates', 'launch',
            'founded', 'history', 'about', 'mission', 'vision', 'values'
        ]
        
        # Off-topic indicators - comprehensive list
        off_topic_indicators = [
            # Code/programming requests
            r'write code', r'coding', r'program', r'script', r'function',
            r'algorithm', r'solve this', r'debug', r'fix this error',
            
            # General how-to requests unrelated to business/AI
            r'how do i make', r'how to create', r'how to build', r'how to cook',
            r'steps to make', r'recipe for', r'how to prepare',
            r'make a coffee', r'make coffee', r'brew coffee', r'coffee recipe',
            
            # General information requests
            r'what is the weather', r'what time is it', r'tell me about',
            r'who is', r'where is', r'when was', r'history of',
            
            # Entertainment/lifestyle
            r'movie', r'song', r'book', r'game', r'sports', r'music',
            r'politics', r'celebrity', r'entertainment',
            
            # Personal/health/legal advice
            r'medical advice', r'health problem', r'legal advice',
            r'relationship advice', r'personal problem',
            
            # Other companies/products (when not comparing to Caze Labs)
            r'help with google', r'microsoft office', r'amazon aws',
            r'facebook problem', r'instagram issue',
            
            # Academic/homework
            r'homework', r'assignment', r'essay', r'research paper',
            
            # Travel/shopping/lifestyle
            r'travel', r'vacation', r'shopping', r'restaurant',
            r'fashion', r'beauty', r'fitness'
        ]
        
        # Check if query contains Caze Labs related keywords
        for keyword in caze_related_keywords:
            if keyword in query_lower:
                return False
                
        # Check for meta-questions about bot capabilities/restrictions
        meta_questions = [
            r'what if i ask', r'what happens if', r'can i ask about',
            r'what kind of questions', r'what type of questions',
            r'apart from company', r'other than company', r'non-company',
            r'outside of company', r'beyond company topics',
            # User calling out inconsistencies
            r'but recently you', r'you did answer', r'you have answered',
            r'previously you answered', r'earlier you said', r'you just answered'
        ]
        
        for meta_pattern in meta_questions:
            if re.search(meta_pattern, query_lower):
                # These are questions about the bot's scope - let them through for direct response
                return False
        
        # Check if query contains off-topic indicators
        for indicator in off_topic_indicators:
            if re.search(indicator, query_lower):
                return True
                
        # If query is longer than 15 words and doesn't contain Caze Labs keywords,
        # it's likely off-topic
        if len(query.split()) > 15:
            return True
            
        # Default to allowing the query if we're not sure
        return False
        
    def _get_off_topic_response(self) -> str:
        """
        Generate a response for off-topic queries.
        
        Returns:
            str: A polite decline message
        """
        import random
        
        responses = [
            "I'm designed to help with Caze Labs products and services only. For this topic, I'd recommend checking out our products that might help solve your needs: https://www.cazelabs.com/products",
            
            "I'm sorry, but I can only assist with questions related to Caze Labs. If you're looking for a powerful AI solution for your business needs, please explore our products at https://www.cazelabs.com/products",
            
            "I'm focused exclusively on Caze Labs products and services. I can't help with this particular topic, but I'd be happy to tell you about how our AI solutions might address your business challenges.",
            
            "As Cazie, I'm specialized in Caze Labs offerings. While I can't answer this question, I can help you discover how our enterprise AI solutions could benefit your organization. Would you like to learn more about our products?",
            
            "I'm limited to discussing Caze Labs topics only. Instead, let me suggest exploring our enterprise AI solutions that might help with your needs: https://www.cazelabs.com/products"
        ]
        
        return random.choice(responses)
    
    def _get_greeting_response(self) -> str:
        """Generate Cazie's brief greeting response."""
        return ("Hello! 👋 I'm Cazie, your AI assistant for Caze Labs. I can help you learn about our AI solutions for cost optimization, recruitment automation, security, and more.")
        
        
    def _get_off_topic_response(self) -> str:
        """Generate a polite response for off-topic queries."""
        return ("I'm here to help with Caze Labs-related questions! While I can't assist with that particular topic, I can help you with:\n\n"
                "**I can help you with:**\n"
                "• Our AI solutions like Cost Sense, RedTeamAI, or BizConAI\n"
                "• Product demos and pricing information\n"
                "• Company information and team details\n"
                "• Implementation and integration guidance")

    def _is_demo_request(self, query: str) -> bool:
        """Check if the query is requesting a demo."""
        demo_keywords = [
            'demo', 'demonstration', 'show me', 'try it', 'test it', 
            'see it in action', 'preview', 'trial', 'live demo',
            'can we have a demo', 'demo for this', 'demo for it',
            'show this', 'show it', 'see this', 'try this',
            'other demos', 'all demos', 'available demos', 'list demos'
        ]
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in demo_keywords)
    
    def _get_demo_response(self, query: str, conversation_context: str = "") -> str:
        """Generate a response with appropriate demo links based on the query and conversation context."""
        from .markdown_templates import get_product_demo_info, format_demo_response
        
        query_lower = query.lower()
        context_lower = conversation_context.lower() if conversation_context else ""
        
        # Check if user is asking for all/other demos - skip contextual detection
        if any(phrase in query_lower for phrase in ['other demos', 'all demos', 'available demos', 'list demos', 'what demos', 'other products demo']):
            # Skip contextual detection and go to general demo list
            pass
        # Check for contextual references first - if user just asked "demo?" or "do we have a demo?" after discussing a product
        elif context_lower and not any(specific in query_lower for specific in ['cost sense', 'hire sense', 'bizcon', 'metpro', 'doc sense', 'web sense']):
            # Look for the most recent product mentioned in context - use dynamic detection
            detected_product = None
            
            # Check for products in context (find the most recent mention)
            product_keywords = {
                'hire sense': 'Hire Sense',
                'cost sense': 'Cost Sense', 
                'bizconai': 'BizConAI',
                'bizcon': 'BizConAI',
                'metproai': 'MeTProAI',
                'metpro': 'MeTProAI',
                'doc sense': 'Doc Sense',
                'web sense': 'Web Sense',
                'cargocontainerai': 'CargoContainerAI',
                'codesecai': 'CodeSecAI',
                'redteamai': 'RedTeamAI'
            }
            
            # Split context into lines and check from most recent backwards
            context_lines = context_lower.split('\n')
            for line in reversed(context_lines[-10:]):  # Check last 10 lines
                for keyword, product_name in product_keywords.items():
                    if keyword in line:
                        detected_product = product_name
                        break
                if detected_product:
                    break
            
            if detected_product:
                logger.info(f"Detected product for demo: {detected_product}")
                demo_info = get_product_demo_info(detected_product)
                logger.info(f"Demo info found: {demo_info is not None}")
                if demo_info:  # Only respond if we have demo info
                    return format_demo_response(detected_product, demo_info, query)
        
        # Check if user specifically wants live/interactive demos only
        if any(phrase in query_lower for phrase in ['live demo only', 'interactive demo', 'live demos only']):
            # Find interactive demos dynamically
            interactive_demos = []
            from .markdown_templates import PRODUCT_DEMOS
            for product_key, demo_info in PRODUCT_DEMOS.items():
                if demo_info.get('type') == 'interactive':
                    product_name = product_key.replace('sense', ' Sense').replace('ai', 'AI').title()
                    interactive_demos.append(f"• **{product_name}**: {demo_info['url']}")
            
            if interactive_demos:
                demos_text = "\n".join(interactive_demos)
                return (f"Perfect! We have interactive live demos available: 🎯\n\n"
                       f"{demos_text}\n\n"
                       f"Try our flagship recruitment platform and experience the AI-powered automation firsthand!")
            else:
                return ("We focus on video demonstrations for most products, but you can request personalized live demos at: https://www.cazelabs.com/contact-us/ 🚀")
        
        # Check for specific product mentions in the query (both contextual and direct)
        all_product_keywords = {
            'cost sense': 'Cost Sense',
            'costsense': 'Cost Sense', 
            'hire sense': 'Hire Sense',
            'hiresense': 'Hire Sense',
            'bizconai': 'BizConAI',
            'bizcon': 'BizConAI',
            'metproai': 'MeTProAI',
            'metpro': 'MeTProAI',
            'doc sense': 'Doc Sense',
            'web sense': 'Web Sense',
            'cargocontainerai': 'CargoContainerAI',
            'codesecai': 'CodeSecAI',
            'redteamai': 'RedTeamAI'
        }
        
        # Check for direct product mentions in query
        for keyword, product_name in all_product_keywords.items():
            if keyword in query_lower:
                demo_info = get_product_demo_info(product_name)
                return format_demo_response(product_name, demo_info, query)
        
        # Check for contextual references with product detection in context
        contextual_phrases = ['this', 'it', 'that', 'interested for a demo', 'interested in a demo']
        if any(phrase in query_lower for phrase in contextual_phrases) and context_lower:
            # Find products mentioned in context
            for keyword, product_name in all_product_keywords.items():
                if keyword in context_lower:
                    demo_info = get_product_demo_info(product_name)
                    return format_demo_response(product_name, demo_info, query)
        
        # Check for general product categories
        if any(word in query_lower for word in ['medical', 'healthcare', 'critical care', 'patient']):
            demo_info = get_product_demo_info('MeTProAI')
            return format_demo_response('MeTProAI', demo_info, query)
        
        else:
            # General demo request - generate dynamically from ALL available demos
            from .markdown_templates import PRODUCT_DEMOS
            
            interactive_demos = []
            video_demos = []
            
            # Get all available demos
            for product_key, demo_info in PRODUCT_DEMOS.items():
                # Format product name properly
                product_name = product_key.replace('sense', ' Sense').replace('ai', 'AI').title()
                product_name = product_name.replace('Ai', 'AI')  # Fix AI capitalization
                
                if demo_info['type'] == 'interactive':
                    interactive_demos.append(f"• **{product_name}**: {demo_info['url']}")
                else:
                    video_demos.append(f"• **{product_name}**: {demo_info['url']}")
            
            response_parts = ["Here are our available demos: 🎯\n"]
            
            if interactive_demos:
                response_parts.append("**INTERACTIVE LIVE DEMO:**")
                response_parts.extend(interactive_demos)
                response_parts.append("")
            
            if video_demos:
                response_parts.append("**VIDEO DEMOS:**")
                response_parts.extend(video_demos)
                response_parts.append("")
            
            response_parts.extend([
                "**For Personalized Demos:** https://www.cazelabs.com/contact-us/"
            ])
            
            return "\n".join(response_parts)

    def _is_product_listing_request(self, query: str) -> bool:
        """Check if user is asking for a list of products."""
        query_lower = query.lower()
        
        # Specific category questions should NOT be treated as general product listings
        specific_category_keywords = [
            'security services', 'security solutions', 'security products',
            'ai services', 'ai solutions', 'ai products',
            'cost services', 'hiring services', 'recruitment services'
        ]
        
        # If it's a specific category question, don't treat as general listing
        if any(keyword in query_lower for keyword in specific_category_keywords):
            return False
            
        listing_keywords = [
            'list all products', 'what products', 'all products', 'products do you have',
            'what does caze labs offer', 'your products', 'available products',
            'product portfolio', 'solutions you offer', 'all services you provide',
            'what services do you offer', 'what do you offer'
        ]
        return any(keyword in query_lower for keyword in listing_keywords)
    
    def _is_product_listing_query(self, response_text: str) -> bool:
        """Check if response contains a product listing."""
        product_indicators = ['cost sense', 'redteamai', 'bizconai', 'hire sense', 
                            'cargocontainerai', 'doc sense', 'web sense', 'codesecai', 'metproai']
        response_lower = response_text.lower()
        product_count = sum(1 for product in product_indicators if product in response_lower)
        return product_count >= 3  # If 3+ products mentioned, it's likely a listing
    
    def _truncate_product_listing(self, response_text: str, max_words: int) -> str:
        """Specially handle product listing truncation."""
        lines = response_text.split('\n')
        truncated_lines = []
        current_words = 0
        
        # Keep intro line if it exists
        if lines and not lines[0].strip().startswith('•'):
            intro_words = len(lines[0].split())
            if intro_words <= max_words // 3:  # Use max 1/3 for intro
                truncated_lines.append(lines[0])
                current_words += intro_words
        
        # Add product bullets until we hit limit
        product_count = 0
        for line in lines[1:] if truncated_lines else lines:
            line = line.strip()
            if line.startswith('•') or line.startswith('-'):
                line_words = len(line.split())
                if current_words + line_words <= max_words - 15:  # Leave space for ending
                    truncated_lines.append(line)
                    current_words += line_words
                    product_count += 1
                else:
                    break
        
        # Add helpful ending
        if product_count >= 3:
            truncated_lines.append("\nWould you like details about any specific product?")
        
        return '\n'.join(truncated_lines)
    
    def _generate_suggested_actions(self, 
                                  conversation_type: ConversationType, 
                                  query: str) -> List[str]:
        """Generate suggested follow-up actions."""
        
        action_templates = {
            ConversationType.PRODUCT_INQUIRY: [
                "Learn more about specific product features",
                "Request a product demonstration",
                "Compare with other Caze Labs solutions",
                "Get technical specifications"
            ],
            ConversationType.COMPANY_INFO: [
                "Explore career opportunities",
                "Learn about partnerships",
                "Read latest company news",
                "Contact the team"
            ],
            ConversationType.INTEGRATION_HELP: [
                "Access API documentation",
                "Schedule integration support",
                "View deployment guides",
                "Contact technical team"
            ],
            ConversationType.GENERAL_CHAT: [
                "Explore Caze Labs products",
                "Learn about the company",
                "Contact sales team",
                "Visit our website"
            ]
        }
        
        return action_templates.get(conversation_type, action_templates[ConversationType.GENERAL_CHAT])
    
    async def process_query(self, 
                          session_id: str, 
                          query: str, 
                          user_id: Optional[str] = None) -> AgentResponse:
        """
        Process user query and generate response.
        
        Args:
            session_id: Conversation session ID
            query: User's query
            user_id: Optional user ID
            
        Returns:
            AgentResponse with generated response and metadata
        """
        start_time = datetime.now()
        
        try:
            # Get or create conversation context
            context = self.get_conversation_context(session_id)
            if not context:
                context = self.start_conversation(session_id, user_id)
            
            # Extract user-provided information (dates, times, etc.)
            user_info = self._extract_user_info(query, context)
            logger.info(f"Extracted user info: {user_info}")
            
            # Classify the query
            conversation_type = self.prompts.classify_query(query)
            logger.info(f"Classified query as: {conversation_type.value}")
            
            # Get conversation history from buffer memory
            conversation_context = ""
            if self.conversation_memory:
                conversation_context = self.conversation_memory.get_conversation_context(session_id, max_turns=3)
                
            # Analyze if this is a contextual follow-up question
            contextual_reference = self._analyze_contextual_reference(query, conversation_context)
            if contextual_reference["has_reference"]:
                logger.info(f"Detected contextual reference to '{contextual_reference['referenced_topic']}', enhanced query: '{contextual_reference['enhanced_query']}')")
            
            # Use enhanced query for context retrieval if contextual reference detected
            search_query = contextual_reference.get("enhanced_query", query)
            
            # Retrieve relevant context
            context_chunks, source_urls = self._retrieve_context(search_query, conversation_type, top_k=3)
            
            # Check for greetings first
            if self._is_greeting(query):
                logger.info("Detected greeting, providing Cazie introduction")
                response_text = self._get_greeting_response()
                confidence_score = 0.98  # Very high confidence for greetings
            # Check if query is off-topic (not related to Caze Labs)
            elif self._is_off_topic(query):
                logger.info("Detected off-topic query, providing restricted response")
                response_text = self._get_off_topic_response()
                confidence_score = 0.98  # Very high confidence for off-topic responses
            # Check for demo requests
            elif self._is_demo_request(query):
                logger.info("Detected demo request, providing demo links")
                response_text = self._get_demo_response(query, conversation_context)
                confidence_score = 0.95  # Very high confidence for demo responses
            # Check for product listing queries
            elif self._is_product_listing_request(query):
                logger.info("Detected product listing request, using optimized response")
                response_text = self.prompts.get_optimized_product_listing()
                confidence_score = 0.9  # High confidence for pre-defined response
            # Handle case with no context
            elif not context_chunks:
                logger.warning("No relevant context found, using fallback response")
                response_text = self.prompts.get_fallback_response(query)
                # Add contact form suggestion for low-confidence responses
                if "contact us" not in response_text.lower():
                    response_text += "\n\nFor more detailed assistance, please visit our contact form: https://www.cazelabs.com/contact-us/"
                confidence_score = 0.3
            else:
                # Use enhanced query for prompt formatting if available
                prompt_query = contextual_reference.get("enhanced_query", query)
                
                # Format prompts with conversation context
                prompt_data = self.prompts.format_prompt(
                    conversation_type=conversation_type,
                    query=prompt_query,
                    context_chunks=context_chunks,
                    source_urls=source_urls,
                    conversation_history=conversation_context
                )
                
                # Generate response
                response_text = self._generate_response(
                    system_prompt=prompt_data['system_prompt'],
                    user_prompt=prompt_data['user_prompt'],
                    temperature=prompt_data['temperature'],
                    max_tokens=prompt_data['max_tokens']
                )
                
                # Enhance response with markdown formatting
                response_text = self._enhance_response_with_markdown(response_text, conversation_type, query)
                
                # Validate and optimize response length for corner chatbot with markdown support
                response_text = self._validate_response_length(response_text, conversation_type)
                
                # Calculate confidence
                confidence_score = self._calculate_confidence_score(query, context_chunks, conversation_type)
            
            # Update conversation history (legacy)
            self._update_conversation_history(context, query, response_text, conversation_type.value)
            
            # Generate suggested actions
            suggested_actions = self._generate_suggested_actions(conversation_type, query)
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Add to buffer memory
            if self.conversation_memory:
                self.conversation_memory.add_conversation_turn(
                    session_id=session_id,
                    user_message=query,
                    ai_response=response_text,
                    conversation_type=conversation_type.value,
                    confidence=confidence_score,
                    sources={'chunks': context_chunks, 'urls': source_urls},
                    suggested_actions=suggested_actions,
                    processing_time=processing_time,
                    metadata={
                        'user_id': user_id,
                        'query_length': len(query),
                        'context_chunks_count': len(context_chunks),
                        'timestamp': datetime.now().isoformat()
                    },
                    user_id=user_id
                )
            
            # Create response
            agent_response = AgentResponse(
                response_text=response_text,
                conversation_type=conversation_type.value,
                confidence_score=confidence_score,
                source_chunks=context_chunks,
                source_urls=source_urls,
                suggested_actions=suggested_actions,
                processing_time=processing_time,
                metadata={
                    'session_id': session_id,
                    'user_id': user_id,
                    'query_length': len(query),
                    'context_chunks_count': len(context_chunks),
                    'conversation_turn': len(context.conversation_history),
                    'timestamp': datetime.now().isoformat()
                }
            )
            
            logger.info(f"Generated response in {processing_time:.2f}s with confidence {confidence_score:.2f}")
            return agent_response
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            
            # Return error response
            processing_time = (datetime.now() - start_time).total_seconds()
            return AgentResponse(
                response_text="I apologize, but I encountered an error processing your request. Please try again or contact our support team for assistance.",
                conversation_type="error",
                confidence_score=0.0,
                source_chunks=[],
                source_urls=[],
                suggested_actions=["Try rephrasing your question", "Contact support team"],
                processing_time=processing_time,
                metadata={
                    'error': str(e),
                    'session_id': session_id,
                    'timestamp': datetime.now().isoformat()
                }
            )
    
    def get_conversation_summary(self, session_id: str) -> Dict[str, Any]:
        """Get summary of conversation session."""
        context = self.get_conversation_context(session_id)
        if not context:
            return {"error": "Session not found"}
        
        # Analyze conversation
        total_turns = len(context.conversation_history)
        conversation_types = [turn.get('type', 'unknown') for turn in context.conversation_history]
        type_counts = {t: conversation_types.count(t) for t in set(conversation_types)}
        
        return {
            'session_id': session_id,
            'user_id': context.user_id,
            'created_at': context.created_at,
            'total_turns': total_turns,
            'conversation_types': type_counts,
            'current_topic': context.current_topic,
            'last_activity': context.conversation_history[-1]['timestamp'] if context.conversation_history else None
        }
    
    def export_conversation(self, session_id: str, output_path: str) -> bool:
        """Export conversation to JSON file."""
        context = self.get_conversation_context(session_id)
        if not context:
            return False
        
        try:
            export_data = {
                'session_info': {
                    'session_id': session_id,
                    'user_id': context.user_id,
                    'created_at': context.created_at,
                    'exported_at': datetime.now().isoformat()
                },
                'conversation_history': context.conversation_history,
                'user_preferences': context.user_preferences,
                'summary': self.get_conversation_summary(session_id)
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Exported conversation {session_id} to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export conversation: {e}")
            return False


class AgentManager:
    """
    Manager for multiple agent instances and conversation routing.
    """
    
    def __init__(self, azure_client: AzureOpenAI = None, vector_store_manager=None):
        """Initialize agent manager."""
        self.azure_client = azure_client or get_azure_client()
        self.vector_store_manager = vector_store_manager
        
        # Initialize conversation buffer memory
        self.conversation_memory = ConversationBufferMemory(
            max_sessions=1000,
            max_turns_per_session=50,
            session_timeout_hours=24,
            persist_directory="C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\conversation_memory"
        )
        
        # Create main agent
        self.main_agent = CazeLabsAgent(
            azure_client=self.azure_client,
            vector_store_manager=vector_store_manager,
            conversation_memory=self.conversation_memory
        )
        
        logger.info("AgentManager initialized with buffer memory")
    
    async def handle_query(self, session_id: str, query: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Handle user query through the agent system.
        
        Args:
            session_id: Session identifier
            query: User query
            user_id: Optional user identifier
            
        Returns:
            Response dictionary
        """
        try:
            # Process query through main agent
            response = await self.main_agent.process_query(session_id, query, user_id)
            
            # Convert to dictionary for API response
            return {
                'success': True,
                'response': response.response_text,
                'conversation_type': response.conversation_type,
                'confidence': response.confidence_score,
                'sources': {
                    'chunks': response.source_chunks,
                    'urls': response.source_urls
                },
                'suggested_actions': response.suggested_actions,
                'metadata': response.metadata,
                'processing_time': response.processing_time
            }
            
        except Exception as e:
            logger.error(f"Query handling failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'response': "I apologize, but I'm experiencing technical difficulties. Please try again later.",
                'timestamp': datetime.now().isoformat()
            }
    
    def get_agent_stats(self) -> Dict[str, Any]:
        """Get statistics about agent performance."""
        memory_stats = {}
        if self.conversation_memory:
            memory_stats = self.conversation_memory.get_stats()
        
        return {
            'active_conversations': len(self.main_agent.active_conversations),
            'total_sessions': memory_stats.get('total_sessions', 0),
            'agent_model': self.main_agent.chat_model,
            'vector_store_available': self.vector_store_manager is not None,
            'conversation_memory_available': self.conversation_memory is not None,
            'memory_stats': memory_stats,
            'uptime': datetime.now().isoformat()
        }
    
    def get_conversation_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation summary for a session."""
        if self.conversation_memory:
            return self.conversation_memory.get_session_summary(session_id)
        return None
    
    def get_all_conversations(self) -> Dict[str, Dict[str, Any]]:
        """Get summaries of all active conversations."""
        if self.conversation_memory:
            return self.conversation_memory.get_all_sessions()
        return {}
    
    def clear_conversation(self, session_id: str) -> bool:
        """Clear a specific conversation session."""
        if self.conversation_memory:
            return self.conversation_memory.clear_session(session_id)
        return False


# Example usage and testing
async def main():
    """Example usage of the agent system."""
    print("🤖 Caze Labs AI Agent System Test\n")
    
    # Note: In real usage, you would initialize with actual Azure client and vector store
    # This is just for demonstration
    
    try:
        # Mock Azure client (replace with real client)
        class MockAzureClient:
            def __init__(self):
                self.chat = MockChat()
        
        class MockChat:
            def __init__(self):
                self.completions = MockCompletions()
        
        class MockCompletions:
            def create(self, **kwargs):
                class MockResponse:
                    def __init__(self):
                        self.choices = [MockChoice()]
                
                class MockChoice:
                    def __init__(self):
                        self.message = MockMessage()
                
                class MockMessage:
                    def __init__(self):
                        self.content = "This is a mock response for testing purposes. In production, this would be generated by Azure OpenAI based on the provided context and prompts."
                
                return MockResponse()
        
        # Initialize agent manager
        mock_client = MockAzureClient()
        agent_manager = AgentManager(mock_client)
        
        # Test queries
        test_queries = [
            "What is RedTeamAI?",
            "How much does Cost Sense cost?",
            "Tell me about Caze Labs team",
            "I need help integrating your API",
            "What are your security features?"
        ]
        
        session_id = "test_session_001"
        
        for i, query in enumerate(test_queries, 1):
            print(f"🔍 Query {i}: {query}")
            
            response = await agent_manager.handle_query(session_id, query)
            
            if response['success']:
                print(f"✅ Response: {response['response'][:100]}...")
                print(f"📊 Type: {response['conversation_type']}")
                print(f"🎯 Confidence: {response['confidence']:.2f}")
                print(f"⏱️  Time: {response['processing_time']:.2f}s")
            else:
                print(f"❌ Error: {response['error']}")
            
            print("-" * 60)
        
        # Get conversation summary
        summary = agent_manager.main_agent.get_conversation_summary(session_id)
        print(f"\n📋 Conversation Summary:")
        print(f"   Total turns: {summary['total_turns']}")
        print(f"   Types: {summary['conversation_types']}")
        
        print("\n🎉 Agent system test completed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())


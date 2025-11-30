"""
Markdown Template System for Caze Labs Chatbot Responses
Provides consistent, visually appealing formatting for corner chatbot widget.
"""

from typing import Dict, List, Optional
from enum import Enum


class MarkdownStyle(Enum):
    """Different markdown styles for various response types."""
    PRODUCT_LIST = "product_list"
    FEATURE_LIST = "feature_list"
    PRICING_INFO = "pricing_info"
    TECHNICAL_INFO = "technical_info"
    COMPANY_INFO = "company_info"
    GENERAL_RESPONSE = "general_response"


class MarkdownTemplates:
    """
    Centralized markdown template management for chatbot responses.
    Optimized for corner chatbot widget display.
    """
    
    @staticmethod
    def format_product_listing(products: List[Dict[str, str]], intro: str = None) -> str:
        """
        Format product listing with markdown.
        
        Args:
            products: List of products with 'name' and 'description' keys
            intro: Optional introduction text
            
        Returns:
            Markdown formatted product listing
        """
        lines = []
        
        if intro:
            lines.append(f"**{intro}**\n")
        
        for product in products:
            name = product.get('name', '')
            desc = product.get('description', '')
            lines.append(f"• **{name}** - {desc}")
        
        lines.append(f"\n*Which product interests you most?* 🤔")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_feature_list(title: str, features: List[str], conclusion: str = None) -> str:
        """
        Format feature list with markdown.
        
        Args:
            title: Main title for the feature list
            features: List of feature descriptions
            conclusion: Optional conclusion text
            
        Returns:
            Markdown formatted feature list
        """
        lines = [f"**{title}**\n"]
        
        for feature in features:
            lines.append(f"✅ {feature}")
        
        if conclusion:
            lines.append(f"\n*{conclusion}*")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_pricing_info(product: str, pricing_details: Dict[str, str], cta: str = None) -> str:
        """
        Format pricing information with markdown.
        
        Args:
            product: Product name
            pricing_details: Dictionary with pricing information
            cta: Call-to-action text
            
        Returns:
            Markdown formatted pricing info
        """
        lines = [f"**{product} Pricing** 💰\n"]
        
        for tier, price in pricing_details.items():
            lines.append(f"• **{tier}**: {price}")
        
        if cta:
            lines.append(f"\n*{cta}* 📞")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_technical_response(title: str, content: str, next_steps: List[str] = None) -> str:
        """
        Format technical response with markdown.
        
        Args:
            title: Response title
            content: Main content
            next_steps: Optional list of next steps
            
        Returns:
            Markdown formatted technical response
        """
        lines = [f"**{title}** 🔧\n", content]
        
        if next_steps:
            lines.append("\n**Next Steps:**")
            for step in next_steps:
                lines.append(f"1. {step}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_company_info(title: str, info: str, highlights: List[str] = None) -> str:
        """
        Format company information with markdown.
        
        Args:
            title: Information title
            info: Main information text
            highlights: Optional key highlights
            
        Returns:
            Markdown formatted company info
        """
        lines = [f"**{title}** 🏢\n", info]
        
        if highlights:
            lines.append("\n**Key Highlights:**")
            for highlight in highlights:
                lines.append(f"⭐ {highlight}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_general_response(content: str, cta: str = None, emoji: str = "💡") -> str:
        """
        Format general response with markdown.
        
        Args:
            content: Main response content
            cta: Call-to-action text
            emoji: Emoji to use in CTA
            
        Returns:
            Markdown formatted general response
        """
        lines = [content]
        
        if cta:
            lines.append(f"\n*{cta}* {emoji}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_with_actions(content: str, actions: List[str] = None) -> str:
        """
        Format content with quick actions appended.
        
        Args:
            content: Main content
            actions: List of quick actions
            
        Returns:
            Content with quick actions appended
        """
        if not actions:
            return content
        
        lines = [content, "\n**Quick Actions:**"]
        for i, action in enumerate(actions, 1):
            lines.append(f"{i}. {action}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def truncate_markdown(content: str, max_words: int) -> str:
        """
        Intelligently truncate markdown content while preserving formatting.
        
        Args:
            content: Markdown content to truncate
            max_words: Maximum word count
            
        Returns:
            Truncated markdown content
        """
        words = content.split()
        if len(words) <= max_words:
            return content
        
        # Try to truncate at markdown boundaries
        lines = content.split('\n')
        truncated_lines = []
        current_words = 0
        
        for line in lines:
            line_words = len(line.split())
            if current_words + line_words <= max_words - 10:  # Leave buffer
                truncated_lines.append(line)
                current_words += line_words
            else:
                break
        
        # Add simple truncation indicator if needed
        if truncated_lines:
            # Just end cleanly without fake continuation
            pass
        else:
            # Fallback to word-based truncation
            truncated_lines = [' '.join(words[:max_words-2]) + "..."]
        
        return '\n'.join(truncated_lines)
    
    @staticmethod
    def format_expandable_response(truncated_content: str, full_content: str) -> str:
        """
        Format response with expandable "Read more" functionality like WhatsApp.
        
        Args:
            truncated_content: Shortened version of the content
            full_content: Complete content
            
        Returns:
            Content with expandable formatting
        """
        if not truncated_content.endswith(('.', '!', '?')):
            truncated_content = truncated_content.rstrip() + "..."
        
        # Create expandable content with hidden full text
        return f'<div class="expandable-message"><div class="truncated-content">{truncated_content}</div><div class="full-content" style="display: none;">{full_content}</div><button class="read-more-btn" onclick="toggleReadMore(this)" style="background: none; border: none; color: #007bff; cursor: pointer; font-size: 0.9em; text-decoration: underline; padding: 0; margin-top: 5px;">Read more</button></div>'


# Flagship products
FLAGSHIP_PRODUCTS = [
    {"name": "Cost Sense", "description": "Deeper insights of infrastructure cost with 30%+ savings - supports Cloud, On-prem and Hybrid environments"},
    {"name": "Hire Sense", "description": "Automates short-listing and hiring process with better accuracy, saving effort, cost and reducing manual errors"}
]

# Product suites
PRODUCT_SUITES = [
    {"name": "Data Sense", "description": "AI-powered product suite for data inference and workflow automation"},
    {"name": "Security Sense", "description": "AI-augmented security tools for threat prevention, detection, and response"}
]

# All products combined for compatibility
CAZE_LABS_PRODUCTS = FLAGSHIP_PRODUCTS + PRODUCT_SUITES

# Data Sense sub-products
DATA_SENSE_PRODUCTS = [
    {"name": "Hire Sense", "description": "Automates short-listing and hiring process with better accuracy, saving effort, cost and reducing manual errors"},
    {"name": "MeTProAI", "description": "AI-powered doctor's companion that enhances medical decision-making by analyzing patient records and generating personalized treatment plans from trusted medical standards"},
    {"name": "BizConAI", "description": "GenAI-powered intelligent cold chat agent that personalizes conversations with leads and builds conversion dashboards with meeting scheduling"},
    {"name": "CargoContainerAI", "description": "Uses computer vision and GenAI to automatically detect defects and anomalies in cargo containers, reducing inspection costs and improving predictive maintenance"},
    {"name": "Doc Sense", "description": "GenAI document assistant that extracts insights, inferences, and answers from multiple documents across various sources and formats"},
    {"name": "Web Sense", "description": "Converts websites into interactive knowledge hubs, extracting and analyzing insights from multiple websites simultaneously"}
]

# Security Sense sub-products
SECURITY_SENSE_PRODUCTS = [
    {"name": "CodeSecAI", "description": "Application-aware AI agent for code security (SAST and DAST) that re-prioritizes vulnerabilities and provides automated remediation code"},
    {"name": "RedTeamAI", "description": "Advanced autonomous red teaming platform that continuously simulates real-world threat scenarios to uncover and validate vulnerabilities before adversaries exploit them"}
]

# Demo information for products (can be loaded from database/config in future)
PRODUCT_DEMOS = {
    'hire sense': {
        'type': 'interactive',
        'url': 'https://hiresense.cazelabs.com/',
        'description': 'Try our flagship recruitment automation platform firsthand - test candidate screening, AI matching, and automated short-listing!'
    },
    'cost sense': {
        'type': 'video',
        'url': 'https://www.cazelabs.com/wp-content/uploads/2025/05/CostSenseDemoWithVM.webm',
        'description': 'See how our flagship solution achieves minimum 30% cost savings on infrastructure'
    },
    'bizconai': {
        'type': 'video', 
        'url': 'https://www.cazelabs.com/wp-content/uploads/2025/07/Caze-Bizcon-AI.webm',
        'description': 'Watch how BizConAI uses GenAI to personalize conversations and boost lead conversion rates'
    },
    'metproai': {
        'type': 'video',
        'url': 'https://www.cazelabs.com/wp-content/uploads/2025/04/Metpro-AI-5.webm', 
        'description': 'See how MeTProAI processes complex medical data and metadata for critical care analysis'
    },
    'doc sense': {
        'type': 'video',
        'url': 'https://www.cazelabs.com/wp-content/uploads/2025/04/Caze-DocSense-2.webm',
        'description': 'Watch Doc Sense handle document processing and intelligent analysis'
    },
    'web sense': {
        'type': 'video', 
        'url': 'https://www.cazelabs.com/wp-content/uploads/2025/04/Caze-WebCopilot-2.webm',
        'description': 'See Web Sense web-based AI applications in action'
    }
}

def get_product_suite_products(suite_name: str) -> List[Dict[str, str]]:
    """Get products for a specific product suite."""
    if suite_name.lower() == 'data sense':
        return DATA_SENSE_PRODUCTS
    elif suite_name.lower() == 'security sense':
        return SECURITY_SENSE_PRODUCTS
    else:
        return []

def get_product_demo_info(product_name: str) -> Dict[str, str]:
    """Get demo information for a specific product."""
    # Normalize product name to match PRODUCT_DEMOS keys
    product_key = product_name.lower().strip()
    
    # Direct lookup first
    if product_key in PRODUCT_DEMOS:
        return PRODUCT_DEMOS[product_key]
    
    # Try without spaces
    product_key_no_space = product_key.replace(' ', '')
    if product_key_no_space in PRODUCT_DEMOS:
        return PRODUCT_DEMOS[product_key_no_space]
    
    # Try common variations
    variations = [
        product_key.replace(' ', ''),
        product_key.replace('ai', 'ai'),
        product_key.replace(' ai', 'ai'),
        product_key.replace('sense', ' sense'),
    ]
    
    for variation in variations:
        if variation in PRODUCT_DEMOS:
            return PRODUCT_DEMOS[variation]
    
    return None

def format_demo_response(product_name: str, demo_info: Dict[str, str], query_context: str = "") -> str:
    """Format a demo response dynamically based on product and demo info."""
    if not demo_info:
        return f"I'd be happy to help you learn more about **{product_name}**! For demo information, please contact us at: https://www.cazelabs.com/contact-us/ 🚀"
    
    # For very short queries like "demo?" be more direct
    if query_context and len(query_context.split()) <= 2:
        if demo_info['type'] == 'interactive':
            return (f"Yes! **{product_name}** has an interactive live demo: 🚀\n\n"
                   f"**Try it here:** {demo_info['url']}")
        else:
            return (f"Yes! **{product_name}** has a video demo: 🎥\n\n"
                   f"**Watch it here:** {demo_info['url']}")
    
    # For longer queries, provide more detail
    demo_type = "Interactive Live Demo" if demo_info['type'] == 'interactive' else "Video Demo"
    
    return (f"Absolutely! **{product_name}** has a {demo_type.lower()}: 🚀\n\n"
           f"**{demo_info['url']}**\n\n"
           f"{demo_info['description']}")

# Example usage and testing
if __name__ == "__main__":
    print("🎨 Caze Labs Markdown Templates\n")
    
    # Test product listing
    print("📦 Product Listing:")
    product_list = MarkdownTemplates.format_product_listing(
        CAZE_LABS_PRODUCTS[:5], 
        "Caze Labs AI Solutions"
    )
    print(product_list)
    print("\n" + "="*50 + "\n")
    
    # Test feature list
    print("✨ Feature List:")
    features = [
        "Real-time cost monitoring",
        "Automated optimization recommendations", 
        "Multi-cloud support",
        "Custom dashboards and alerts"
    ]
    feature_list = MarkdownTemplates.format_feature_list(
        "Cost Sense Features", 
        features, 
        "Ready to optimize your infrastructure costs?"
    )
    print(feature_list)
    print("\n" + "="*50 + "\n")
    
    # Test truncation
    print("✂️ Truncation Test:")
    long_content = product_list + "\n\n" + feature_list
    truncated = MarkdownTemplates.truncate_markdown(long_content, 50)
    print(f"Original: {len(long_content.split())} words")
    print(f"Truncated: {len(truncated.split())} words")
    print(truncated)

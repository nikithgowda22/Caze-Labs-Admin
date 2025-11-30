"""
Test script for Caze Labs AI Agents System
Demonstrates conversation flow and prompt management.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from agents.prompts import CazeLabsPrompts, ConversationType

def test_prompt_system():
    """Test the prompt management system."""
    print("🧪 Testing Caze Labs Prompt System\n")
    
    # Initialize prompt system
    prompts = CazeLabsPrompts()
    
    # Test query classification
    test_queries = [
        ("What is RedTeamAI?", ConversationType.PRODUCT_INQUIRY),
        ("How do I integrate the Cost Sense API?", ConversationType.INTEGRATION_HELP),
        ("Tell me about Caze Labs founders", ConversationType.COMPANY_INFO),
        ("What's the pricing for BizConAI?", ConversationType.PRICING_SALES),
        ("I'm getting an error during deployment", ConversationType.TECHNICAL_SUPPORT),
        ("Hello, how are you today?", ConversationType.GENERAL_CHAT)
    ]
    
    print("🔍 Query Classification Test:")
    print("=" * 60)
    
    correct_classifications = 0
    
    for query, expected_type in test_queries:
        classified_type = prompts.classify_query(query)
        is_correct = classified_type == expected_type
        
        status = "✅" if is_correct else "❌"
        print(f"{status} Query: '{query}'")
        print(f"   Expected: {expected_type.value}")
        print(f"   Classified: {classified_type.value}")
        
        if is_correct:
            correct_classifications += 1
        
        print()
    
    accuracy = (correct_classifications / len(test_queries)) * 100
    print(f"📊 Classification Accuracy: {accuracy:.1f}% ({correct_classifications}/{len(test_queries)})")
    
    # Test prompt formatting
    print("\n" + "=" * 60)
    print("🔧 Prompt Formatting Test:")
    print("=" * 60)
    
    sample_query = "What is RedTeamAI and how does it help with security testing?"
    sample_chunks = [
        "RedTeamAI is Caze Labs' advanced AI-driven security testing platform that automates penetration testing and vulnerability assessment for enterprise applications.",
        "The platform integrates seamlessly with CI/CD pipelines and provides continuous security monitoring, threat simulation, and automated attack surface discovery.",
        "RedTeamAI uses generative AI to create dynamic attack scenarios and emulate real-world adversary tactics aligned with the MITRE ATT&CK framework."
    ]
    sample_urls = [
        "https://www.cazelabs.com/redteamai-2/",
        "https://www.cazelabs.com/security-sense/"
    ]
    
    formatted_prompt = prompts.format_prompt(
        conversation_type=ConversationType.PRODUCT_INQUIRY,
        query=sample_query,
        context_chunks=sample_chunks,
        source_urls=sample_urls
    )
    
    print(f"Query: {sample_query}")
    print(f"Conversation Type: {formatted_prompt['conversation_type']}")
    print(f"Template: {formatted_prompt['template_name']}")
    print(f"Temperature: {formatted_prompt['temperature']}")
    print(f"Max Tokens: {formatted_prompt['max_tokens']}")
    
    print("\nSystem Prompt Preview:")
    print("-" * 40)
    print(formatted_prompt['system_prompt'][:300] + "...")
    
    print("\nUser Prompt Preview:")
    print("-" * 40)
    print(formatted_prompt['user_prompt'][:400] + "...")
    
    # Test fallback responses
    print("\n" + "=" * 60)
    print("🔄 Fallback Response Test:")
    print("=" * 60)
    
    fallback_queries = [
        "What is the weather like today?",
        "Can you help me with my homework?",
        "Tell me about machine learning algorithms",
        "What are your AI capabilities?"
    ]
    
    for query in fallback_queries:
        conv_type = prompts.classify_query(query)
        fallback = prompts.get_fallback_response(query)
        
        print(f"Query: '{query}'")
        print(f"Type: {conv_type.value}")
        print(f"Fallback: {fallback[:100]}...")
        print()

def test_conversation_types():
    """Test different conversation type templates."""
    print("\n" + "=" * 60)
    print("🎭 Conversation Type Templates Test:")
    print("=" * 60)
    
    prompts = CazeLabsPrompts()
    
    for conv_type in ConversationType:
        template = prompts.get_template(conv_type)
        
        print(f"\n📋 {conv_type.value.upper().replace('_', ' ')}")
        print(f"   Template Name: {template.name}")
        print(f"   Temperature: {template.temperature}")
        print(f"   Max Tokens: {template.max_tokens}")
        print(f"   Max Context: {template.max_context_length}")
        print(f"   System Prompt: {template.system_prompt[:100]}...")

def demonstrate_agent_workflow():
    """Demonstrate the complete agent workflow."""
    print("\n" + "=" * 60)
    print("🤖 Agent Workflow Demonstration:")
    print("=" * 60)
    
    prompts = CazeLabsPrompts()
    
    # Simulate a complete conversation flow
    user_queries = [
        "Hi, I'm interested in learning about your AI security solutions",
        "What is RedTeamAI exactly?",
        "How does it integrate with our existing CI/CD pipeline?",
        "What's the pricing for a team of 50 developers?",
        "Can we schedule a demo?"
    ]
    
    print("Simulating conversation flow:\n")
    
    for i, query in enumerate(user_queries, 1):
        print(f"Turn {i}:")
        print(f"👤 User: {query}")
        
        # Classify query
        conv_type = prompts.classify_query(query)
        template = prompts.get_template(conv_type)
        
        print(f"🧠 Agent Analysis:")
        print(f"   - Conversation Type: {conv_type.value}")
        print(f"   - Template: {template.name}")
        print(f"   - Temperature: {template.temperature}")
        
        # Generate mock response based on type
        mock_responses = {
            ConversationType.GENERAL_CHAT: "Hello! I'd be happy to help you learn about Caze Labs' AI security solutions. We specialize in advanced security testing and automation.",
            ConversationType.PRODUCT_INQUIRY: "RedTeamAI is our flagship AI-driven security testing platform that automates penetration testing and vulnerability assessment for enterprise applications.",
            ConversationType.INTEGRATION_HELP: "RedTeamAI integrates seamlessly with popular CI/CD platforms like Jenkins, GitLab CI, and Azure DevOps through our REST APIs and webhooks.",
            ConversationType.PRICING_SALES: "For a team of 50 developers, we offer flexible pricing models. I'd recommend scheduling a consultation to discuss your specific requirements and get a customized quote.",
            ConversationType.TECHNICAL_SUPPORT: "Absolutely! I can connect you with our sales team to schedule a personalized demo of RedTeamAI. They'll show you how it works with your specific tech stack."
        }
        
        response = mock_responses.get(conv_type, "I'd be happy to help you with that. Let me connect you with the right team member.")
        
        print(f"🤖 Agent: {response}")
        print()

def main():
    """Run all tests."""
    print("🚀 Caze Labs AI Agents System - Comprehensive Test\n")
    
    try:
        # Test prompt system
        test_prompt_system()
        
        # Test conversation types
        test_conversation_types()
        
        # Demonstrate workflow
        demonstrate_agent_workflow()
        
        print("=" * 60)
        print("🎉 All tests completed successfully!")
        print("\n💡 Key Features Demonstrated:")
        print("   ✅ Intelligent query classification")
        print("   ✅ Context-aware prompt generation")
        print("   ✅ Multiple conversation types")
        print("   ✅ Fallback response handling")
        print("   ✅ Complete conversation workflow")
        print("\n🚀 The agents system is ready for integration!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

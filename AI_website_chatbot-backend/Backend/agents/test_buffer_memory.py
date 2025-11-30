#!/usr/bin/env python3
"""
Test script for conversation buffer memory functionality.
Demonstrates how follow-up questions work with conversation context.
"""

import sys
import os
import asyncio
from pathlib import Path

# Add necessary paths
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))
sys.path.append(str(current_dir / '..' / 'embedding'))

from conversation_memory import ConversationBufferMemory
from agents import AgentManager
from config import AzureOpenAIConfig, validate_config
from chroma_vector_store import ChromaVectorStore, ChromaVectorStoreManager
from azure_embedder import AzureEmbedder

async def test_pricing_flow():
    """Test pricing flow conversation scenario specifically."""
    print("💰 Testing Pricing Flow Conversation\n")
    
    try:
        # Validate configuration
        if not validate_config():
            print("❌ Configuration validation failed")
            return
        
        # Initialize vector store
        print("🗄️  Initializing vector store...")
        chroma_db_path = "C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory=chroma_db_path
        )
        
        embedder = AzureEmbedder(
            api_key=AzureOpenAIConfig.get_api_key(),
            api_base=AzureOpenAIConfig.get_base_url(),
            embedding_model=AzureOpenAIConfig.get_embedding_deployment()
        )
        
        vector_store_manager = ChromaVectorStoreManager(chroma_store, embedder)
        
        # Initialize agent manager with buffer memory
        print("🤖 Initializing agent manager with buffer memory...")
        agent_manager = AgentManager(vector_store_manager=vector_store_manager)
        
        # Pricing flow conversation
        session_id = "pricing_flow_session"
        pricing_questions = [
            "What are your pricing tiers for Cost Sense?",
            "How much does the premium plan cost?",
            "What features are included in it?",
            "Do you offer any discounts for annual subscriptions?",
            "Can I get a demo of the premium features?",
            "What's the difference between basic and premium?",
            "Do you have enterprise pricing?",
            "What payment methods do you accept?",
            "Is there a free trial available?",
            "What's your refund policy?"
        ]
        
        print(f"💰 Pricing Flow Questions ({len(pricing_questions)} total):")
        for i, question in enumerate(pricing_questions, 1):
            print(f"   {i:2d}. {question}")
        
        print(f"\n📋 Testing Follow-up Questions (Session: {session_id})\n")
        
        for i, query in enumerate(pricing_questions, 1):
            print(f"🔍 Query {i}: {query}")
            
            # Process query
            response = await agent_manager.handle_query(
                session_id=session_id,
                query=query,
                user_id="pricing_customer"
            )
            
            if response['success']:
                print(f"🤖 Response: {response['response'][:150]}...")
                print(f"📊 Type: {response['conversation_type']}")
                print(f"🎯 Confidence: {response['confidence']:.2f}")
                print(f"⏱️  Time: {response['processing_time']:.2f}s")
                
                # Show conversation context
                if agent_manager.conversation_memory:
                    context = agent_manager.conversation_memory.get_conversation_context(session_id, max_turns=2)
                    if context and i > 1:  # Only show context after first question
                        print(f"💭 Context: {context[:100]}...")
                
            else:
                print(f"❌ Error: {response.get('error', 'Unknown error')}")
            
            print("-" * 80)
        
        # Show conversation summary
        print(f"\n📊 Pricing Flow Summary:")
        summary = agent_manager.get_conversation_summary(session_id)
        if summary:
            print(f"   Total turns: {summary['total_turns']}")
            print(f"   Conversation types: {summary['conversation_types']}")
            print(f"   Average confidence: {summary.get('average_confidence', 0):.2f}")
            print(f"   Total processing time: {summary.get('total_processing_time', 0):.2f}s")
        
        print(f"\n✅ Pricing flow test completed successfully!")
        
    except Exception as e:
        print(f"❌ Pricing flow test failed: {e}")
        import traceback
        traceback.print_exc()

async def test_buffer_memory():
    """Test conversation buffer memory with follow-up questions."""
    print("🧠 Testing Conversation Buffer Memory\n")
    
    try:
        # Validate configuration
        if not validate_config():
            print("❌ Configuration validation failed")
            return
        
        # Initialize vector store
        print("🗄️  Initializing vector store...")
        chroma_db_path = "C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory=chroma_db_path
        )
        
        embedder = AzureEmbedder(
            api_key=AzureOpenAIConfig.get_api_key(),
            api_base=AzureOpenAIConfig.get_base_url(),
            embedding_model=AzureOpenAIConfig.get_embedding_deployment()
        )
        
        vector_store_manager = ChromaVectorStoreManager(chroma_store, embedder)
        
        # Initialize agent manager with buffer memory
        print("🤖 Initializing agent manager with buffer memory...")
        agent_manager = AgentManager(vector_store_manager=vector_store_manager)
        
        # Test conversation with follow-up questions
        session_id = "test_buffer_session_001"
        
        print(f"\n📋 Testing Follow-up Questions (Session: {session_id})\n")
        
        # Multiple conversation flows to test different scenarios
        conversation_scenarios = {
            "pricing_flow": [
                "What are your pricing tiers for Cost Sense?",
                "How much does the premium plan cost?",
                "What features are included in it?",
                "Do you offer any discounts for annual subscriptions?",
                "Can I get a demo of the premium features?"
            ],
            
            "product_comparison": [
                "What's the difference between RedTeamAI and Security Sense?",
                "Which one is better for a startup?",
                "How do they integrate with existing systems?",
                "What are the pricing differences between them?",
                "Can I try both products before deciding?"
            ],
            
            "technical_support": [
                "How do I integrate Cost Sense with AWS?",
                "What authentication methods does it support?",
                "Are there any API rate limits?",
                "What if I encounter errors during setup?",
                "Do you provide technical documentation for that?"
            ],
            
            "sales_process": [
                "I'm interested in your AI security solutions",
                "Tell me more about RedTeamAI",
                "How does it compare to traditional penetration testing?",
                "What's the implementation timeline?",
                "Can we schedule a call to discuss this further?"
            ],
            
            "feature_deep_dive": [
                "What security features do your products have?",
                "Tell me more about the AI threat detection",
                "How accurate is it in detecting false positives?",
                "What kind of reporting does it provide?",
                "Can it integrate with our SIEM system?"
            ],
            
            "company_inquiry": [
                "Tell me about the Caze Labs team",
                "Who founded the company?",
                "What's your experience in AI security?",
                "Do you have any case studies or success stories?",
                "What industries do you primarily serve?"
            ]
        }
        
        # Select scenario for testing (you can change this)
        selected_scenario = "pricing_flow"
        conversation_flow = conversation_scenarios[selected_scenario]
        
        print(f"🎯 Testing Scenario: {selected_scenario.replace('_', ' ').title()}")
        print(f"📋 Questions in this scenario:")
        for i, question in enumerate(conversation_flow, 1):
            print(f"   {i}. {question}")
        print()
        
        for i, query in enumerate(conversation_flow, 1):
            print(f"🔍 Query {i}: {query}")
            
            # Process query
            response = await agent_manager.handle_query(
                session_id=session_id,
                query=query,
                user_id="test_user"
            )
            
            if response['success']:
                print(f"🤖 Response: {response['response'][:200]}...")
                print(f"📊 Type: {response['conversation_type']}")
                print(f"🎯 Confidence: {response['confidence']:.2f}")
                print(f"⏱️  Time: {response['processing_time']:.2f}s")
                
                # Show conversation context
                if agent_manager.conversation_memory:
                    context = agent_manager.conversation_memory.get_conversation_context(session_id, max_turns=2)
                    if context:
                        print(f"💭 Context: {context[:150]}...")
                
            else:
                print(f"❌ Error: {response.get('error', 'Unknown error')}")
            
            print("-" * 80)
        
        # Show conversation summary
        print(f"\n📊 Conversation Summary:")
        summary = agent_manager.get_conversation_summary(session_id)
        if summary:
            print(f"   Total turns: {summary['total_turns']}")
            print(f"   Conversation types: {summary['conversation_types']}")
            print(f"   Average confidence: {summary.get('average_confidence', 0):.2f}")
            print(f"   Total processing time: {summary.get('total_processing_time', 0):.2f}s")
        
        # Show memory stats
        print(f"\n🧠 Memory System Stats:")
        stats = agent_manager.get_agent_stats()
        memory_stats = stats.get('memory_stats', {})
        print(f"   Total sessions: {memory_stats.get('total_sessions', 0)}")
        print(f"   Total turns: {memory_stats.get('total_turns', 0)}")
        print(f"   Average turns per session: {memory_stats.get('average_turns_per_session', 0)}")
        
        print(f"\n✅ Buffer memory test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

def test_memory_persistence():
    """Test conversation memory persistence."""
    print("\n💾 Testing Memory Persistence\n")
    
    try:
        # Create memory with persistence
        memory = ConversationBufferMemory(
            max_sessions=10,
            max_turns_per_session=20,
            session_timeout_hours=1,
            persist_directory="C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\test_memory"
        )
        
        # Add some test conversations
        test_sessions = [
            ("session_001", "user_alice"),
            ("session_002", "user_bob"),
            ("session_003", "user_charlie")
        ]
        
        for session_id, user_id in test_sessions:
            memory.add_conversation_turn(
                session_id=session_id,
                user_message="What is RedTeamAI?",
                ai_response="RedTeamAI is an advanced security testing platform...",
                conversation_type="product_inquiry",
                confidence=0.95,
                sources={"chunks": ["test chunk"], "urls": ["test.com"]},
                suggested_actions=["Learn more", "Request demo"],
                processing_time=2.5,
                metadata={"test": True},
                user_id=user_id
            )
        
        print(f"✅ Added {len(test_sessions)} test sessions")
        
        # Show stats
        stats = memory.get_stats()
        print(f"📊 Memory Stats: {stats}")
        
        # Test retrieval
        for session_id, _ in test_sessions:
            summary = memory.get_session_summary(session_id)
            print(f"📋 Session {session_id}: {summary['total_turns']} turns")
        
        print(f"\n✅ Memory persistence test completed!")
        
    except Exception as e:
        print(f"❌ Persistence test failed: {e}")

async def test_all_scenarios():
    """Test all conversation scenarios."""
    print("🎯 Testing All Conversation Scenarios\n")
    
    try:
        # Initialize components once
        if not validate_config():
            print("❌ Configuration validation failed")
            return
        
        chroma_db_path = "C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory=chroma_db_path
        )
        
        embedder = AzureEmbedder(
            api_key=AzureOpenAIConfig.get_api_key(),
            api_base=AzureOpenAIConfig.get_base_url(),
            embedding_model=AzureOpenAIConfig.get_embedding_deployment()
        )
        
        vector_store_manager = ChromaVectorStoreManager(chroma_store, embedder)
        agent_manager = AgentManager(vector_store_manager=vector_store_manager)
        
        # All conversation scenarios
        conversation_scenarios = {
            "pricing_flow": [
                "What are your pricing tiers for Cost Sense?",
                "How much does the premium plan cost?",
                "What features are included in it?",
                "Do you offer any discounts for annual subscriptions?",
                "Can I get a demo of the premium features?"
            ],
            
            "product_comparison": [
                "What's the difference between RedTeamAI and Security Sense?",
                "Which one is better for a startup?",
                "How do they integrate with existing systems?",
                "What are the pricing differences between them?",
                "Can I try both products before deciding?"
            ],
            
            "technical_support": [
                "How do I integrate Cost Sense with AWS?",
                "What authentication methods does it support?",
                "Are there any API rate limits?",
                "What if I encounter errors during setup?",
                "Do you provide technical documentation for that?"
            ],
            
            "sales_process": [
                "I'm interested in your AI security solutions",
                "Tell me more about RedTeamAI",
                "How does it compare to traditional penetration testing?",
                "What's the implementation timeline?",
                "Can we schedule a call to discuss this further?"
            ],
            
            "feature_deep_dive": [
                "What security features do your products have?",
                "Tell me more about the AI threat detection",
                "How accurate is it in detecting false positives?",
                "What kind of reporting does it provide?",
                "Can it integrate with our SIEM system?"
            ],
            
            "company_inquiry": [
                "Tell me about the Caze Labs team",
                "Who founded the company?",
                "What's your experience in AI security?",
                "Do you have any case studies or success stories?",
                "What industries do you primarily serve?"
            ],
            
            "cost_optimization": [
                "How can Cost Sense help reduce our cloud spending?",
                "What kind of savings can we expect?",
                "How does it detect cost anomalies?",
                "Can it predict future costs?",
                "What reporting capabilities does it have?"
            ],
            
            "security_concerns": [
                "What are the biggest AI security threats today?",
                "How does Security Sense protect against them?",
                "What about adversarial attacks?",
                "How do you handle data privacy?",
                "What compliance standards do you support?"
            ],
            
            "implementation": [
                "What's involved in implementing your solutions?",
                "How long does deployment typically take?",
                "What kind of training do you provide?",
                "Do you offer ongoing support?",
                "What are the system requirements?"
            ],
            
            "roi_business_case": [
                "What ROI can we expect from your solutions?",
                "How do you measure success?",
                "Do you have any customer testimonials?",
                "What's the total cost of ownership?",
                "How do you compare to competitors?"
            ]
        }
        
        # Test each scenario
        for scenario_name, questions in conversation_scenarios.items():
            session_id = f"test_scenario_{scenario_name}"
            print(f"\n🎯 Testing: {scenario_name.replace('_', ' ').title()}")
            print(f"📋 Session: {session_id}")
            print("-" * 60)
            
            for i, query in enumerate(questions, 1):
                print(f"🔍 Q{i}: {query}")
                
                response = await agent_manager.handle_query(
                    session_id=session_id,
                    query=query,
                    user_id="test_user"
                )
                
                if response['success']:
                    print(f"🤖 Response: {response['response'][:100]}...")
                    print(f"📊 Type: {response['conversation_type']} | Confidence: {response['confidence']:.2f}")
                else:
                    print(f"❌ Error: {response.get('error', 'Unknown error')}")
                
                print()
            
            # Show scenario summary
            summary = agent_manager.get_conversation_summary(session_id)
            if summary:
                print(f"📊 Scenario Summary: {summary['total_turns']} turns, Types: {summary['conversation_types']}")
            
            print("=" * 80)
        
        print(f"\n✅ All scenarios tested successfully!")
        
    except Exception as e:
        print(f"❌ Scenario testing failed: {e}")

def print_conversation_questions():
    """Print all conversation questions for reference."""
    print("📝 Complete Conversation Questions List\n")
    
    conversation_scenarios = {
        "💰 Pricing & Sales Flow": [
            "What are your pricing tiers for Cost Sense?",
            "How much does the premium plan cost?",
            "What features are included in it?",
            "Do you offer any discounts for annual subscriptions?",
            "Can I get a demo of the premium features?",
            "What's the difference between basic and premium?",
            "Do you have enterprise pricing?",
            "What payment methods do you accept?",
            "Is there a free trial available?",
            "What's your refund policy?"
        ],
        
        "🔄 Product Comparison": [
            "What's the difference between RedTeamAI and Security Sense?",
            "Which one is better for a startup?",
            "How do they integrate with existing systems?",
            "What are the pricing differences between them?",
            "Can I try both products before deciding?",
            "Which product has better API support?",
            "What are the performance differences?",
            "Which one is easier to implement?",
            "Do they work together?",
            "Which has better customer support?"
        ],
        
        "🔧 Technical Support": [
            "How do I integrate Cost Sense with AWS?",
            "What authentication methods does it support?",
            "Are there any API rate limits?",
            "What if I encounter errors during setup?",
            "Do you provide technical documentation for that?",
            "How do I troubleshoot connection issues?",
            "What are the system requirements?",
            "Do you support Docker deployment?",
            "How do I configure webhooks?",
            "What monitoring tools do you recommend?"
        ],
        
        "🎯 Sales Process": [
            "I'm interested in your AI security solutions",
            "Tell me more about RedTeamAI",
            "How does it compare to traditional penetration testing?",
            "What's the implementation timeline?",
            "Can we schedule a call to discuss this further?",
            "What information do you need for a quote?",
            "Do you offer pilot programs?",
            "What's your onboarding process?",
            "Who would be our main contact?",
            "What are the next steps?"
        ],
        
        "🔍 Feature Deep Dive": [
            "What security features do your products have?",
            "Tell me more about the AI threat detection",
            "How accurate is it in detecting false positives?",
            "What kind of reporting does it provide?",
            "Can it integrate with our SIEM system?",
            "What alerts and notifications are available?",
            "How customizable are the dashboards?",
            "What data export options do you have?",
            "How does the machine learning work?",
            "What about real-time monitoring?"
        ],
        
        "🏢 Company Inquiry": [
            "Tell me about the Caze Labs team",
            "Who founded the company?",
            "What's your experience in AI security?",
            "Do you have any case studies or success stories?",
            "What industries do you primarily serve?",
            "Where are you headquartered?",
            "How long have you been in business?",
            "What's your company mission?",
            "Do you have any partnerships?",
            "What certifications do you hold?"
        ],
        
        "💡 Cost Optimization": [
            "How can Cost Sense help reduce our cloud spending?",
            "What kind of savings can we expect?",
            "How does it detect cost anomalies?",
            "Can it predict future costs?",
            "What reporting capabilities does it have?",
            "How does it optimize resource allocation?",
            "What about multi-cloud environments?",
            "Can it recommend cost-saving actions?",
            "How accurate are the predictions?",
            "What's the typical ROI timeline?"
        ],
        
        "🛡️ Security Concerns": [
            "What are the biggest AI security threats today?",
            "How does Security Sense protect against them?",
            "What about adversarial attacks?",
            "How do you handle data privacy?",
            "What compliance standards do you support?",
            "How do you secure customer data?",
            "What about zero-day vulnerabilities?",
            "How often do you update threat definitions?",
            "What encryption do you use?",
            "How do you handle incident response?"
        ],
        
        "🚀 Implementation": [
            "What's involved in implementing your solutions?",
            "How long does deployment typically take?",
            "What kind of training do you provide?",
            "Do you offer ongoing support?",
            "What are the system requirements?",
            "Do we need dedicated hardware?",
            "How much downtime should we expect?",
            "What about data migration?",
            "How do you handle customization?",
            "What's the go-live process?"
        ],
        
        "📈 ROI & Business Case": [
            "What ROI can we expect from your solutions?",
            "How do you measure success?",
            "Do you have any customer testimonials?",
            "What's the total cost of ownership?",
            "How do you compare to competitors?",
            "What metrics should we track?",
            "How long until we see results?",
            "What are the key benefits?",
            "How do you justify the investment?",
            "What's the payback period?"
        ]
    }
    
    for category, questions in conversation_scenarios.items():
        print(f"{category}")
        for i, question in enumerate(questions, 1):
            print(f"   {i:2d}. {question}")
        print()

async def main():
    """Run all buffer memory tests."""
    print("🚀 Conversation Buffer Memory Test Suite\n")
    
    # Test options
    print("Choose test to run:")
    print("1. 💰 Pricing Flow Test (10 questions)")
    print("2. 🧠 General Buffer Memory Test (5 questions)")
    print("3. 📝 Show All Questions (100 questions)")
    print("4. 💾 Memory Persistence Test")
    print("5. 🎯 All Scenarios Test (50 questions)")
    print("6. 🚀 Run All Tests")
    
    # For automated testing, default to all scenarios
    choice = "5"  # Change this to test different scenarios
    
    if choice == "1":
        await test_pricing_flow()
    elif choice == "2":
        await test_buffer_memory()
    elif choice == "3":
        print_conversation_questions()
    elif choice == "4":
        test_memory_persistence()
    elif choice == "5":
        await test_all_scenarios()
    elif choice == "6":
        # Run all tests
        print_conversation_questions()
        print("\n" + "="*80 + "\n")
        await test_pricing_flow()
        print("\n" + "="*80 + "\n")
        await test_buffer_memory()
        print("\n" + "="*80 + "\n")
        test_memory_persistence()
    else:
        print("Invalid choice, running pricing flow test...")
        await test_pricing_flow()
    
    print(f"\n🎉 Test completed!")

if __name__ == "__main__":
    asyncio.run(main())


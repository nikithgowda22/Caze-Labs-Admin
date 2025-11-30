"""
Example usage of the Caze Labs AI Agents with Azure OpenAI configuration.
Demonstrates how to initialize and use the agent system with the provided configurations.
"""

import asyncio
import logging
import sys
import os
from pathlib import Path
from config import AzureOpenAIConfig, validate_config
from agents import AgentManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def initialize_vector_store():
    """Initialize ChromaDB vector store with existing embeddings."""
    try:
        # Add embedding directory to path
        embedding_dir = os.path.join(os.path.dirname(__file__), '..', 'embedding')
        sys.path.append(embedding_dir)
        
        from chroma_vector_store import ChromaVectorStore, ChromaVectorStoreManager
        from azure_embedder import AzureEmbedder
        
        print("🗄️  Initializing ChromaDB vector store...")
        
        # Initialize ChromaDB vector store (use root directory path)
        chroma_db_path = "C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        print(f"📁 ChromaDB path: {chroma_db_path}")
        
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory=chroma_db_path
        )
        
        # Initialize embedder for search
        embedder = AzureEmbedder(
            api_key=AzureOpenAIConfig.get_api_key(),
            api_base=AzureOpenAIConfig.get_base_url(),
            embedding_model=AzureOpenAIConfig.get_embedding_deployment()
        )
        
        # Check if ChromaDB already has data
        stats = chroma_store.get_stats()
        
        if stats.get('total_chunks', 0) > 0:
            print(f"✅ ChromaDB already contains {stats['total_chunks']} chunks")
        else:
            print("⚠️  ChromaDB is empty. You can populate it by running the chroma_vector_store.py script first.")
        
        # Create manager
        vector_store_manager = ChromaVectorStoreManager(chroma_store, embedder)
        
        print(f"✅ Vector store initialized with {stats.get('total_chunks', 0)} chunks")
        return vector_store_manager
            
    except Exception as e:
        print(f"❌ Failed to initialize vector store: {e}")
        print("   Continuing without vector store...")
        return None


async def main():
    """Example usage of the configured agent system."""
    print("🤖 Caze Labs AI Agent System - Azure OpenAI Configuration Example\n")
    
    try:
        print("🔧 Validating Azure OpenAI configuration...")
        if not validate_config():
            print("❌ Configuration validation failed. Please check your settings.")
            return
        
        print(f"✅ Configuration validated successfully!")
        
        # Display current configuration (without sensitive data)
        print(f"\n📋 Azure OpenAI Configuration:")
        print(f"   Base URL: {AzureOpenAIConfig.get_base_url()}")
        print(f"   API Version: {AzureOpenAIConfig.get_api_version()}")
        print(f"   Chat Model: {AzureOpenAIConfig.get_chat_deployment()}")
        print(f"   Embedding Model: {AzureOpenAIConfig.get_embedding_deployment()}")
        
        # Initialize vector store
        print(f"\n🗄️  Setting up vector store...")
        vector_store_manager = initialize_vector_store()
        
        # Initialize agent manager with vector store
        print(f"\n🚀 Initializing Agent Manager...")
        agent_manager = AgentManager(vector_store_manager=vector_store_manager)
        
        print("✅ Agent Manager initialized successfully!")
        
        # Test queries to demonstrate different conversation types
        test_queries = [
            "What is RedTeamAI and how does it work?",
            "How much does Cost Sense cost?",
            "Tell me about the Caze Labs team",
            "I need help integrating your API into my system",
            "What security features do your products have?"
        ]
        
        session_id = "demo_session_001"
        
        print(f"\n🧪 Testing Agent System with {len(test_queries)} queries...\n")
        
        for i, query in enumerate(test_queries, 1):
            print(f"🔍 Query {i}: {query}")
            
            try:
                # Process query through agent system
                response = await agent_manager.handle_query(session_id, query)
                
                if response['success']:
                    print(f"✅ Response: {response['response'][:150]}...")
                    print(f"📊 Conversation Type: {response['conversation_type']}")
                    print(f"🎯 Confidence Score: {response['confidence']:.2f}")
                    print(f"⏱️  Processing Time: {response['processing_time']:.2f}s")
                    
                    if response['suggested_actions']:
                        print(f"💡 Suggested Actions: {', '.join(response['suggested_actions'][:2])}")
                else:
                    print(f"❌ Error: {response['error']}")
                
            except Exception as e:
                print(f"❌ Query processing failed: {e}")
            
            print("-" * 80)
        
        # Get conversation summary
        print(f"\n📋 Conversation Summary:")
        summary = agent_manager.main_agent.get_conversation_summary(session_id)
        if 'error' not in summary:
            print(f"   Session ID: {summary['session_id']}")
            print(f"   Total Turns: {summary['total_turns']}")
            print(f"   Conversation Types: {summary['conversation_types']}")
            print(f"   Created At: {summary['created_at']}")
        
        # Get agent statistics
        print(f"\n📊 Agent Statistics:")
        stats = agent_manager.get_agent_stats()
        print(f"   Active Conversations: {stats['active_conversations']}")
        print(f"   Agent Model: {stats['agent_model']}")
        print(f"   Vector Store Available: {stats['vector_store_available']}")
        
        # Show vector store stats if available
        if vector_store_manager and hasattr(vector_store_manager, 'store'):
            vector_stats = vector_store_manager.store.get_stats()
            print(f"\n🗄️  Vector Store Statistics:")
            print(f"   Total Chunks: {vector_stats.get('total_chunks', 0)}")
            print(f"   Database Size: {vector_stats.get('database_size_mb', 0):.2f} MB")
            print(f"   Chunk Types: {vector_stats.get('chunks_by_type', {})}")
            print(f"   Embedding Dimension: {vector_stats.get('embedding_dimension', 0)}")
        
        print(f"\n🎉 Agent system demonstration completed successfully!")
        
    except Exception as e:
        logger.error(f"Demonstration failed: {e}")
        print(f"❌ Demonstration failed: {e}")
        import traceback
        traceback.print_exc()


def test_configuration():
    """Test configuration loading and validation."""
    print("🔧 Testing Configuration System\n")
    
    try:
        # Test configuration access
        print("Testing configuration access...")
        print(f"✅ API Base URL: {AzureOpenAIConfig.get_base_url()}")
        print(f"✅ API Version: {AzureOpenAIConfig.get_api_version()}")
        print(f"✅ Chat Deployment: {AzureOpenAIConfig.get_chat_deployment()}")
        print(f"✅ Embedding Deployment: {AzureOpenAIConfig.get_embedding_deployment()}")
        
        # Test client creation
        print(f"\nTesting Azure client creation...")
        from config import get_azure_client
        client = get_azure_client()
        print(f"✅ Azure OpenAI client created successfully")
        print(f"   Client type: {type(client)}")
        
        print(f"\n✅ Configuration system test completed!")
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("Choose an option:")
    print("1. Test configuration system")
    print("2. Run full agent demonstration")
    
    choice = input("\nEnter your choice (1 or 2): ").strip()
    
    if choice == "1":
        test_configuration()
    elif choice == "2":
        asyncio.run(main())
    else:
        print("Invalid choice. Running configuration test...")
        test_configuration()


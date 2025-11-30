#!/usr/bin/env python3
"""
Test script for Buffer Memory API endpoints (Flask version).
Demonstrates session-based conversation memory through REST API calls.
"""

import requests
import json
import time
from typing import Dict, Any

# API Configuration
API_BASE_URL = "http://localhost:8000"
SESSION_ID = "demo_buffer_session"

def make_request(method: str, endpoint: str, data: Dict[Any, Any] = None) -> Dict[Any, Any]:
    """Make HTTP request to API."""
    url = f"{API_BASE_URL}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url)
        elif method.upper() == "POST":
            response = requests.post(url, json=data)
        elif method.upper() == "DELETE":
            response = requests.delete(url)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return {"success": False, "error": str(e)}

def test_health_check():
    """Test system health including buffer memory."""
    print("🏥 Testing System Health...")
    
    result = make_request("GET", "/health")
    
    if result.get("success", True):  # Health endpoint doesn't return success field
        print("✅ System is healthy")
        components = result.get("components", {})
        
        for component, status in components.items():
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {component}: {status}")
        
        # Show buffer memory stats if available
        agent_stats = result.get("agent_stats", {})
        memory_stats = agent_stats.get("memory_stats", {})
        
        if memory_stats:
            print(f"\n🧠 Buffer Memory Stats:")
            print(f"   Total Sessions: {memory_stats.get('total_sessions', 0)}")
            print(f"   Total Turns: {memory_stats.get('total_turns', 0)}")
            print(f"   Avg Turns/Session: {memory_stats.get('average_turns_per_session', 0)}")
    else:
        print("❌ System health check failed")
    
    print("-" * 60)

def test_conversation_flow():
    """Test conversation with follow-up questions."""
    print("💬 Testing Conversation Flow with Buffer Memory...")
    
    # Conversation questions that test context retention
    questions = [
        "What are your pricing tiers for Cost Sense?",
        "How much does the premium plan cost?",
        "What features are included in it?",
        "Do you offer any discounts for annual subscriptions?",
        "Can I get a demo of the premium features?"
    ]
    
    for i, question in enumerate(questions, 1):
        print(f"\n🔍 Question {i}: {question}")
        
        # Send chat request
        chat_data = {
            "message": question,
            "session_id": SESSION_ID,
            "user_id": "demo_user"
        }
        
        result = make_request("POST", "/chat", chat_data)
        
        if result.get("success"):
            print(f"🤖 Response: {result['response'][:150]}...")
            print(f"📊 Type: {result['conversation_type']}")
            print(f"🎯 Confidence: {result['confidence']:.2f}")
            print(f"🔄 Turn: {result.get('turn_number', 'N/A')}")
            
            # Show conversation context (if available)
            context = result.get('conversation_context')
            if context and i > 1:  # Only show context after first question
                print(f"💭 Context: {context[:100]}...")
        else:
            print(f"❌ Error: {result.get('error', 'Unknown error')}")
        
        time.sleep(1)  # Small delay between requests
    
    print("-" * 60)

def test_memory_endpoints():
    """Test buffer memory specific endpoints."""
    print("🧠 Testing Buffer Memory Endpoints...")
    
    # 1. Get conversation summary
    print(f"\n📋 Getting conversation summary for {SESSION_ID}...")
    result = make_request("GET", f"/conversation/{SESSION_ID}")
    
    if result.get("success"):
        conversation = result["conversation"]
        print(f"   Total turns: {conversation.get('total_turns', 0)}")
        print(f"   Conversation types: {conversation.get('conversation_types', {})}")
        print(f"   Average confidence: {conversation.get('average_confidence', 0):.2f}")
    else:
        print(f"   ❌ Failed to get conversation: {result.get('error')}")
    
    # 2. Get conversation context
    print(f"\n💭 Getting conversation context...")
    result = make_request("GET", f"/conversation/{SESSION_ID}/context?max_turns=3")
    
    if result.get("success"):
        context = result["context"]
        print(f"   Context (last 3 turns): {context[:200]}...")
    else:
        print(f"   ❌ Failed to get context: {result.get('error')}")
    
    # 3. Get all conversation turns
    print(f"\n🔄 Getting all conversation turns...")
    result = make_request("GET", f"/conversation/{SESSION_ID}/turns")
    
    if result.get("success"):
        turns = result["turns"]
        print(f"   Total turns: {result['total_turns']}")
        print(f"   Created: {result['created_at']}")
        print(f"   Last updated: {result['last_updated']}")
        
        # Show first and last turn
        if turns:
            print(f"   First turn: {turns[0]['user_message'][:50]}...")
            if len(turns) > 1:
                print(f"   Last turn: {turns[-1]['user_message'][:50]}...")
    else:
        print(f"   ❌ Failed to get turns: {result.get('error')}")
    
    # 4. Get memory statistics
    print(f"\n📊 Getting memory statistics...")
    result = make_request("GET", "/memory/stats")
    
    if result.get("success"):
        stats = result["memory_stats"]
        print(f"   Total sessions: {stats.get('total_sessions', 0)}")
        print(f"   Total turns: {stats.get('total_turns', 0)}")
        print(f"   Max sessions: {stats.get('max_sessions', 0)}")
        print(f"   Session timeout: {stats.get('session_timeout_hours', 0)} hours")
    else:
        print(f"   ❌ Failed to get stats: {result.get('error')}")
    
    # 5. Get all conversations
    print(f"\n📚 Getting all conversations...")
    result = make_request("GET", "/conversations")
    
    if result.get("success"):
        conversations = result["conversations"]
        total_sessions = result["total_sessions"]
        print(f"   Total active sessions: {total_sessions}")
        
        for session_id, summary in conversations.items():
            print(f"   Session {session_id}: {summary.get('total_turns', 0)} turns")
    else:
        print(f"   ❌ Failed to get conversations: {result.get('error')}")
    
    print("-" * 60)

def test_memory_cleanup():
    """Test memory cleanup functionality."""
    print("🧹 Testing Memory Cleanup...")
    
    result = make_request("POST", "/memory/cleanup")
    
    if result.get("success"):
        cleaned_count = result["cleaned_sessions"]
        print(f"✅ Cleaned up {cleaned_count} expired sessions")
    else:
        print(f"❌ Cleanup failed: {result.get('error')}")
    
    print("-" * 60)

def main():
    """Run all buffer memory API tests."""
    print("🚀 Buffer Memory API Test Suite\n")
    
    # Test 1: Health check
    test_health_check()
    
    # Test 2: Conversation flow
    test_conversation_flow()
    
    # Test 3: Memory endpoints
    test_memory_endpoints()
    
    # Test 4: Memory cleanup
    test_memory_cleanup()
    
    print("🎉 All tests completed!")
    print(f"\n📖 Available Endpoints:")
    print(f"   GET  /health - System health including buffer memory")
    print(f"   POST /chat - Chat with session-based memory")
    print(f"   GET  /conversation/{{session_id}} - Get conversation summary")
    print(f"   GET  /conversation/{{session_id}}/context - Get conversation context")
    print(f"   GET  /conversation/{{session_id}}/turns - Get all conversation turns")
    print(f"   GET  /conversations - Get all active conversations")
    print(f"   GET  /memory/stats - Get buffer memory statistics")
    print(f"   POST /memory/cleanup - Cleanup expired sessions")
    print(f"   DELETE /conversation/{{session_id}} - Clear specific session")

if __name__ == "__main__":
    main()

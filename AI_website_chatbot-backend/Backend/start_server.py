#!/usr/bin/env python3
"""
Startup script for Caze Labs AI Chatbot Server
"""

import sys
import os
from pathlib import Path

def main():
    print("🚀 Starting Caze Labs AI Chatbot Server...")
    
    # Check if we're in the right directory
    current_dir = Path(__file__).parent
    app_file = current_dir / "app.py"
    
    if not app_file.exists():
        print("❌ app.py not found in current directory")
        return
    
    # Import and run
    try:
        import uvicorn
        print("✅ Starting FastAPI server on http://localhost:8000")
        print("📚 API Documentation: http://localhost:8000/docs")
        print("🔍 Health Check: http://localhost:8000/health")
        print("\n🛑 Press Ctrl+C to stop the server\n")
        
        uvicorn.run(
            "app:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
        
    except ImportError:
        print("❌ uvicorn not installed. Please run: pip install uvicorn[standard]")
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Server failed to start: {e}")

if __name__ == "__main__":
    main()

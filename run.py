#!/usr/bin/env python3
"""
Development runner script for Voice Chat AI
Alternative to running main.py directly
"""

import sys
import os
import asyncio
import uvicorn
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import settings

def main():
    """Run the Voice Chat AI application"""
    
    print("🎙️ Starting Real-Time AI Voice Chat...")
    print(f"Server will run on: http://{settings.host}:{settings.port}")
    print("Press Ctrl+C to stop")
    
    # Ensure logs directory exists
    logs_dir = project_root / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    try:
        uvicorn.run(
            "main:app",
            host=settings.host,
            port=settings.port,
            reload=settings.debug,
            log_level=settings.log_level.lower(),
            access_log=True,
            reload_dirs=[str(project_root)] if settings.debug else None
        )
    except KeyboardInterrupt:
        print("\n👋 Voice Chat AI stopped")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

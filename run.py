#!/usr/bin/env python
"""
Simple runner script for the agent example.
This script sets up the Python path and runs the main application.
"""

import sys
import os

# Add the current directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

# Set environment variables if not already set
if not os.getenv("DASHSCOPE_API_KEY"):
    print("Warning: DASHSCOPE_API_KEY environment variable not set")
    print("Please set it with: export DASHSCOPE_API_KEY='your-api-key'")

if not os.getenv("OPENAI_BASE_URL"):
    print("Warning: OPENAI_BASE_URL environment variable not set")
    print("Using default: https://dashscope.aliyuncs.com/compatible-mode/v1")

try:
    # Import and run the main module
    from src.main import main
    import asyncio
    
    print("Starting agent example...")
    asyncio.run(main())
    
except ImportError as e:
    print(f"Import error: {e}")
    print("\nThis project requires Python 3.11+ and specific dependencies.")
    print("Current Python version:", sys.version)
    print("\nTo fix this:")
    print("1. Upgrade to Python 3.11 or higher")
    print("2. Install dependencies with: pip install -r requirements.txt")
    print("3. Set required environment variables")
    
except Exception as e:
    print(f"Error running application: {e}")
    print("\nPlease check your configuration and dependencies.")

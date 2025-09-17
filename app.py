#!/usr/bin/env python3
"""
ClaudeQueue Standalone Application
Updated launcher with integrated functionality from HomeAssistant migration
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import configuration
from config import *

# Import core modules
try:
    from core.queue_server import create_app
    
    # print("[OK] ClaudeQueue modules loaded successfully")  # Unicode character issue
    print("ClaudeQueue modules loaded successfully")
    print(f"Starting ClaudeQueue on port {PORT}")
    print(f"Projects configured: {list(PROJECTS.keys())}")
    print(f"Ready for https://claudequeue.uk deployment")
    
    if __name__ == "__main__":
        app, socketio = create_app()
        
        # Use our configuration settings
        socketio.run(
            app, 
            debug=DEBUG, 
            host=HOST, 
            port=PORT, 
            allow_unsafe_werkzeug=True,
            load_dotenv=False  # Disable Flask's .env loading
        )
        
except ImportError as e:
    print(f"[ERROR] Could not import ClaudeQueue modules: {e}")
    print("[INFO] Migration still in progress...")
    
    # Fallback to importing from HomeAssistant during transition
    print("[INFO] Falling back to HomeAssistant location...")
    
    homeassistant_path = project_root.parent / "HomeAssistant"
    sys.path.insert(0, str(homeassistant_path))
    
    try:
        from claude_queue import app, socketio
        
        print("[OK] ClaudeQueue imported successfully from HomeAssistant")
        print(f"Starting ClaudeQueue on port {PORT}")
        
        if __name__ == "__main__":
            socketio.run(
                app, 
                debug=DEBUG, 
                host=HOST, 
                port=PORT, 
                allow_unsafe_werkzeug=True,
                load_dotenv=False  # Disable Flask's .env loading
            )
            
    except ImportError as e:
        print(f"[ERROR] Could not import from HomeAssistant either: {e}")
        print("[CRITICAL] Please complete the migration process first")
        sys.exit(1)
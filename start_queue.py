#!/usr/bin/env python3
"""
Start ClaudeQueue Server
Main entry point for running the ClaudeQueue task automation system
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Now we can import using absolute imports
from core.queue_server import create_app
from config import PORT, HOST, DEBUG

# Create the Flask app and SocketIO instance
app, socketio = create_app()

if __name__ == "__main__":
    print("=" * 60)
    print("Starting ClaudeQueue Server")
    print("=" * 60)
    print(f"Host: {HOST}")
    print(f"Port: {PORT}")
    print(f"Debug: {DEBUG}")
    print(f"URL: http://localhost:{PORT}")
    print("=" * 60)

    try:
        # Run with SocketIO
        socketio.run(app, host=HOST, port=PORT, debug=DEBUG)
    except KeyboardInterrupt:
        print("\n\nClaudeQueue server stopped by user")
    except Exception as e:
        print(f"\nError starting server: {e}")
        sys.exit(1)
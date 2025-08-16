#!/usr/bin/env python3
"""
Startup script for Interior Personalization App
Automatically starts both backend and frontend servers.
"""

import subprocess
import sys
import time
import os
import threading
import webbrowser

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import flask
        import streamlit
        import ultralytics
        import torch
        import cv2
        import numpy
        import pandas
        import sklearn
        print("✅ All dependencies are installed!")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def start_backend():
    """Start the Flask backend server"""
    print("🚀 Starting backend server...")
    try:
        subprocess.run([sys.executable, "backend.py"], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Backend server stopped")
    except Exception as e:
        print(f"❌ Error starting backend: {e}")

def start_frontend():
    """Start the Streamlit frontend"""
    print("🌐 Starting frontend...")
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Frontend stopped")
    except Exception as e:
        print(f"❌ Error starting frontend: {e}")

def main():
    print("🏠 Interior Personalization App")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Create uploads directory if it doesn't exist
    if not os.path.exists("uploads"):
        os.makedirs("uploads")
        print("📁 Created uploads directory")
    
    print("\n🚀 Starting both servers automatically...")
    print("Backend will run on http://localhost:5000")
    print("Frontend will run on http://localhost:8501")
    print("Press Ctrl+C to stop both servers")
    
    # Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend)
    backend_thread.daemon = True
    backend_thread.start()
    
    # Wait a moment for backend to start
    time.sleep(3)
    
    # Start frontend
    start_frontend()

if __name__ == "__main__":
    main() 
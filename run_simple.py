#!/usr/bin/env python3
"""
Simple Office Access Management System Runner
"""
import os
import sys
import subprocess
import time
import requests
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import fastapi
        import uvicorn
        import cv2
        import numpy
        print("✅ All dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install required packages:")
        print("pip install fastapi uvicorn opencv-python numpy python-multipart")
        return False

def setup_files():
    """Setup necessary files"""
    # Create web_interface directory if it doesn't exist
    web_dir = Path("web_interface")
    web_dir.mkdir(exist_ok=True)
    
    # Copy simple interface to web_interface directory
    if Path("simple_interface.html").exists():
        import shutil
        shutil.copy("simple_interface.html", "web_interface/index.html")
        print("✅ Web interface setup complete")
    else:
        print("❌ simple_interface.html not found")

def test_system():
    """Test if the system is running"""
    try:
        response = requests.get('http://localhost:8000/health', timeout=5)
        if response.status_code == 200:
            return True
    except:
        pass
    return False

def main():
    print("🚀 Simple Office Access Management System")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Setup files
    setup_files()
    
    # Start the system
    print("\n🎯 Starting the system...")
    print("📱 Web Interface: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("❤️  Health Check: http://localhost:8000/health")
    print("\n🎭 Features:")
    print("• Employee Management")
    print("• Face Capture & Storage")
    print("• Face Verification")
    print("• Access Logging")
    print("\n" + "=" * 50)
    print("Press Ctrl+C to stop the system")
    print("=" * 50)
    
    try:
        # Start the simple system
        subprocess.run([sys.executable, "simple_system.py"])
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting system: {e}")

if __name__ == "__main__":
    main()


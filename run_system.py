#!/usr/bin/env python3
"""
Quick start script for the Office Access Management System
"""
import sys
import os
import subprocess
import time
import requests
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    print("Checking dependencies...")
    
    try:
        import cv2
        import numpy
        import fastapi
        import elasticsearch
        print("✓ All Python dependencies are installed")
        return True
    except ImportError as e:
        print(f"✗ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def check_elasticsearch():
    """Check if Elasticsearch is running (optional for demo)"""
    print("Checking Elasticsearch connection...")
    
    try:
        response = requests.get("http://localhost:9200", timeout=5)
        if response.status_code == 200:
            print("✓ Elasticsearch is running")
            return True
        else:
            print("✗ Elasticsearch is not responding properly")
            return False
    except requests.exceptions.RequestException:
        print("⚠ Elasticsearch is not running - using in-memory database for demo")
        print("For production, install Elasticsearch: https://www.elastic.co/guide/en/elasticsearch/reference/current/install-elasticsearch.html")
        return True  # Allow demo mode without Elasticsearch

def create_directories():
    """Create necessary directories"""
    print("Creating necessary directories...")
    
    directories = ['data/employees', 'logs', 'temp']
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {directory}")

def setup_environment():
    """Set up environment file if it doesn't exist"""
    print("Setting up environment configuration...")
    
    if not os.path.exists('.env'):
        if os.path.exists('env.example'):
            import shutil
            shutil.copy('env.example', '.env')
            print("✓ Created .env file from env.example")
            print("  Please edit .env file with your configuration")
        else:
            print("✗ env.example file not found")
            return False
    else:
        print("✓ .env file already exists")
    
    return True

def start_system():
    """Start the office access management system"""
    print("Starting Office Access Management System...")
    
    try:
        # Start the main application
        subprocess.run([sys.executable, "main.py"], check=True)
    except KeyboardInterrupt:
        print("\n✓ System stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"✗ Error starting system: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False
    
    return True

def main():
    """Main function"""
    print("=" * 60)
    print("Office Access Management System - Quick Start")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not os.path.exists('main.py'):
        print("✗ Please run this script from the project root directory")
        sys.exit(1)
    
    # Run checks
    if not check_dependencies():
        sys.exit(1)
    
    if not check_elasticsearch():
        print("\nTo start Elasticsearch:")
        print("1. Download from: https://www.elastic.co/downloads/elasticsearch")
        print("2. Extract and run: bin/elasticsearch")
        print("3. Or use Docker: docker run -p 9200:9200 -e 'discovery.type=single-node' elasticsearch:8.11.0")
        sys.exit(1)
    
    create_directories()
    
    if not setup_environment():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("System is ready to start!")
    print("=" * 60)
    print("\nThe system will be available at:")
    print("  - Web Interface: http://localhost:8000")
    print("  - API Documentation: http://localhost:8000/docs")
    print("  - Health Check: http://localhost:8000/health")
    print("\nPress Ctrl+C to stop the system")
    print("=" * 60)
    
    # Start the system
    start_system()

if __name__ == "__main__":
    main()

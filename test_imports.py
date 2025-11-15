#!/usr/bin/env python3
"""
Test imports for face recognition system
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.getcwd())

try:
    print("Testing imports...")
    
    print("1. Testing basic imports...")
    import cv2
    import numpy as np
    print("✓ OpenCV and NumPy imported successfully")
    
    print("2. Testing face detection...")
    from ai.face_detection import FaceDetectionSystem
    print("✓ FaceDetectionSystem imported successfully")
    
    print("3. Testing MongoDB client...")
    from database.mongodb_client import MongoDBClient
    print("✓ MongoDBClient imported successfully")
    
    print("4. Testing face recognition service...")
    from ai.face_recognition_service import FaceRecognitionService
    print("✓ FaceRecognitionService imported successfully")
    
    print("5. Testing API main...")
    from api.main import app
    print("✓ FastAPI app imported successfully")
    
    print("\nAll imports successful!")
    
except Exception as e:
    print(f"Import error: {e}")
    import traceback
    traceback.print_exc()

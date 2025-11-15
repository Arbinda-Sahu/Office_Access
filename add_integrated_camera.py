#!/usr/bin/env python3
"""
Add integrated laptop camera to the Office Access Management System
"""
import requests
import json

API_BASE = "http://localhost:8000"
HEADERS = {"Authorization": "Bearer demo-token"}

def add_integrated_camera():
    """Add the laptop's integrated camera to the system"""
    
    # Camera configuration for integrated camera
    camera_data = {
        "camera_id": "laptop_camera",
        "name": "Laptop Integrated Camera",
        "location": [0, 0],  # Default location
        "ip_address": "0",  # Use camera index 0 for integrated camera
        "port": 0,  # Not used for local cameras
        "resolution": [640, 480],
        "fps": 30
    }
    
    print("Adding integrated laptop camera to the system...")
    print(f"Camera ID: {camera_data['camera_id']}")
    print(f"Name: {camera_data['name']}")
    print(f"Resolution: {camera_data['resolution'][0]}x{camera_data['resolution'][1]}")
    print(f"FPS: {camera_data['fps']}")
    print()
    
    try:
        # Add camera to the system
        response = requests.post(f"{API_BASE}/cameras", json=camera_data, headers=HEADERS)
        
        if response.status_code == 200:
            print("SUCCESS: Integrated camera added to the system!")
            print("You can now start the camera from the web interface.")
            return True
        else:
            print(f"ERROR: Failed to add camera - {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_camera():
    """Test the integrated camera"""
    print("\nTesting integrated camera...")
    
    try:
        # Test camera 0 directly
        import cv2
        cap = cv2.VideoCapture(0)
        
        if cap.isOpened():
            print("Camera 0 opened successfully")
            
            # Try to read a frame
            ret, frame = cap.read()
            if ret:
                print(f"Frame captured: {frame.shape}")
                print("Camera is working correctly!")
            else:
                print("Could not capture frame")
            
            cap.release()
            return True
        else:
            print("Could not open camera 0")
            return False
            
    except Exception as e:
        print(f"Error testing camera: {e}")
        return False

def main():
    print("=" * 60)
    print("Office Access Management System - Integrated Camera Setup")
    print("=" * 60)
    
    # Test camera first
    if not test_camera():
        print("Camera test failed. Please check your camera permissions.")
        return
    
    # Add camera to system
    if add_integrated_camera():
        print("\n" + "=" * 60)
        print("SETUP COMPLETE!")
        print("=" * 60)
        print("Your laptop's integrated camera has been added to the system.")
        print("You can now:")
        print("1. Go to http://localhost:8000")
        print("2. Click on 'Cameras' tab")
        print("3. Find 'Laptop Integrated Camera'")
        print("4. Click 'Start' to begin camera feed")
        print("=" * 60)
    else:
        print("Failed to add camera to the system.")

if __name__ == "__main__":
    main()


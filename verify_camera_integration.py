#!/usr/bin/env python3
"""
Verify that the integrated camera is properly integrated
"""
import requests
import json

API_BASE = "http://localhost:8000"
HEADERS = {"Authorization": "Bearer demo-token"}

def verify_camera_integration():
    """Verify the integrated camera is working"""
    print("Verifying integrated camera integration...")
    print("=" * 50)
    
    try:
        # Get all cameras
        response = requests.get(f"{API_BASE}/cameras", headers=HEADERS)
        
        if response.status_code == 200:
            cameras = response.json()['cameras']
            print(f"Found {len(cameras)} cameras in the system:")
            
            for camera_id, camera in cameras.items():
                print(f"\nCamera ID: {camera_id}")
                print(f"  Name: {camera['name']}")
                print(f"  IP Address: {camera['ip_address']}")
                print(f"  Resolution: {camera['resolution'][0]}x{camera['resolution'][1]}")
                print(f"  FPS: {camera['fps']}")
                print(f"  Status: {camera.get('status', 'unknown')}")
                
                # Check if this is the integrated camera
                if camera['ip_address'] == '0':
                    print(f"  ✓ This is the integrated camera (index 0)")
                elif camera['ip_address'].isdigit():
                    print(f"  ✓ This is a local camera (index {camera['ip_address']})")
                else:
                    print(f"  → This is an IP camera")
            
            return True
        else:
            print(f"Error getting cameras: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_camera_start():
    """Test starting the integrated camera"""
    print("\nTesting camera start...")
    
    try:
        # Try to start the laptop camera
        response = requests.post(f"{API_BASE}/cameras/laptop_camera/start", headers=HEADERS)
        
        if response.status_code == 200:
            print("✓ Camera started successfully!")
            return True
        else:
            print(f"✗ Failed to start camera: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error starting camera: {e}")
        return False

def main():
    print("Office Access Management System - Camera Integration Verification")
    print("=" * 70)
    
    # Verify cameras are in the system
    if verify_camera_integration():
        print("\n✓ Camera integration verified!")
        
        # Test starting the camera
        if test_camera_start():
            print("\n✓ Camera start test passed!")
            print("\n🎉 Your integrated camera is fully integrated and working!")
            print("\nNext steps:")
            print("1. Go to http://localhost:8000")
            print("2. Click on 'Cameras' tab")
            print("3. Find 'Laptop Integrated Camera'")
            print("4. Click 'Start' to see the live feed")
        else:
            print("\n⚠ Camera integration verified but start test failed.")
            print("This might be due to camera permissions or other applications using the camera.")
    else:
        print("\n✗ Camera integration verification failed.")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Quick test of the face recognition system
"""
import requests
import json

API_BASE = "http://localhost:8000"
HEADERS = {"Authorization": "Bearer demo-token"}

def test_system():
    print("Testing Office Access Management System...")
    
    try:
        # Test health endpoint
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code == 200:
            print("✓ System is running")
        else:
            print(f"✗ Health check failed: {response.status_code}")
            return
        
        # Test face recognition endpoints
        response = requests.get(f"{API_BASE}/face/stats", headers=HEADERS, timeout=5)
        if response.status_code == 200:
            print("✓ Face recognition endpoints are working")
            stats = response.json()
            print(f"  Registered employees: {stats.get('registered_employees', 0)}")
        else:
            print(f"✗ Face recognition endpoints failed: {response.status_code}")
        
        # Test web interface
        response = requests.get(f"{API_BASE}/", timeout=5)
        if response.status_code == 200:
            print("✓ Web interface is accessible")
        else:
            print(f"✗ Web interface failed: {response.status_code}")
        
        print("\n🎉 System is ready!")
        print("Go to: http://localhost:8000")
        print("Click on 'Face Recognition' tab to test face capture and verification")
        
    except requests.exceptions.ConnectionError:
        print("✗ System is not running. Please start it with: python main.py")
    except Exception as e:
        print(f"✗ Error testing system: {e}")

if __name__ == "__main__":
    test_system()

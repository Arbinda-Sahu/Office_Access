#!/usr/bin/env python3
"""
Test script for Office Access Management System
"""
import requests
import json
import time

API_BASE = "http://localhost:8000"

def test_health():
    """Test system health"""
    print("Testing system health...")
    try:
        response = requests.get(f"{API_BASE}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Health check passed: {data['status']}")
            print(f"  Database: {data['database']}")
            return True
        else:
            print(f"✗ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Health check error: {e}")
        return False

def test_employee_management():
    """Test employee management"""
    print("\nTesting employee management...")
    
    # Test adding employee
    employee_data = {
        "employee_id": "EMP001",
        "name": "John Doe",
        "department": "IT",
        "position": "Software Engineer",
        "access_level": 3
    }
    
    headers = {"Authorization": "Bearer demo-token"}
    
    try:
        response = requests.post(f"{API_BASE}/employees", json=employee_data, headers=headers)
        if response.status_code == 200:
            print("✓ Employee added successfully")
        else:
            print(f"✗ Failed to add employee: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"✗ Error adding employee: {e}")
        return False
    
    # Test getting all employees
    try:
        response = requests.get(f"{API_BASE}/employees", headers=headers)
        if response.status_code == 200:
            employees = response.json()
            print(f"✓ Retrieved {len(employees)} employees")
        else:
            print(f"✗ Failed to get employees: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error getting employees: {e}")
        return False
    
    # Test getting specific employee
    try:
        response = requests.get(f"{API_BASE}/employees/EMP001", headers=headers)
        if response.status_code == 200:
            employee = response.json()
            print(f"✓ Retrieved employee: {employee['name']}")
        else:
            print(f"✗ Failed to get specific employee: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error getting specific employee: {e}")
        return False
    
    return True

def test_camera_management():
    """Test camera management"""
    print("\nTesting camera management...")
    
    # Test adding camera
    camera_data = {
        "camera_id": "CAM001",
        "name": "Main Entrance Camera",
        "location": [0, 0],
        "ip_address": "192.168.1.100",
        "port": 8080,
        "resolution": [640, 480],
        "fps": 30
    }
    
    headers = {"Authorization": "Bearer demo-token"}
    
    try:
        response = requests.post(f"{API_BASE}/cameras", json=camera_data, headers=headers)
        if response.status_code == 200:
            print("✓ Camera added successfully")
        else:
            print(f"✗ Failed to add camera: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"✗ Error adding camera: {e}")
        return False
    
    # Test getting all cameras
    try:
        response = requests.get(f"{API_BASE}/cameras", headers=headers)
        if response.status_code == 200:
            cameras = response.json()
            print(f"✓ Retrieved {len(cameras['cameras'])} cameras")
        else:
            print(f"✗ Failed to get cameras: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error getting cameras: {e}")
        return False
    
    return True

def test_system_status():
    """Test system status"""
    print("\nTesting system status...")
    
    headers = {"Authorization": "Bearer demo-token"}
    
    try:
        response = requests.get(f"{API_BASE}/status", headers=headers)
        if response.status_code == 200:
            status = response.json()
            print(f"✓ System status retrieved")
            print(f"  Database healthy: {status['database_healthy']}")
            print(f"  Total cameras: {status['total_cameras']}")
            print(f"  Total employees: {status.get('total_employees', 'N/A')}")
            print(f"  Success rate: {status['success_rate']:.2%}")
        else:
            print(f"✗ Failed to get system status: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error getting system status: {e}")
        return False
    
    return True

def main():
    """Run all tests"""
    print("=" * 60)
    print("Office Access Management System - Test Suite")
    print("=" * 60)
    
    # Wait for system to be ready
    print("Waiting for system to be ready...")
    time.sleep(3)
    
    tests = [
        test_health,
        test_employee_management,
        test_camera_management,
        test_system_status
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        time.sleep(1)  # Small delay between tests
    
    print("\n" + "=" * 60)
    print(f"Test Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("🎉 All tests passed! System is working correctly.")
    else:
        print("❌ Some tests failed. Please check the system.")

if __name__ == "__main__":
    main()

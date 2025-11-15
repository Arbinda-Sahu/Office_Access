#!/usr/bin/env python3
"""
Add sample data for testing the Office Access Management System
"""
import requests
import json
from datetime import datetime, timedelta
import random

API_BASE = "http://localhost:8000"
HEADERS = {"Authorization": "Bearer demo-token"}

def add_sample_employees():
    """Add sample employees"""
    employees = [
        {
            "employee_id": "EMP001",
            "name": "John Doe",
            "department": "IT",
            "position": "Software Engineer",
            "access_level": 3
        },
        {
            "employee_id": "EMP002", 
            "name": "Jane Smith",
            "department": "HR",
            "position": "HR Manager",
            "access_level": 4
        },
        {
            "employee_id": "EMP003",
            "name": "Bob Johnson",
            "department": "Security",
            "position": "Security Guard",
            "access_level": 2
        }
    ]
    
    for emp in employees:
        try:
            response = requests.post(f"{API_BASE}/employees", json=emp, headers=HEADERS)
            if response.status_code == 200:
                print(f"✓ Added employee: {emp['name']}")
            else:
                print(f"✗ Failed to add employee {emp['name']}: {response.status_code}")
        except Exception as e:
            print(f"✗ Error adding employee {emp['name']}: {e}")

def add_sample_cameras():
    """Add sample cameras"""
    cameras = [
        {
            "camera_id": "CAM001",
            "name": "Main Entrance",
            "location": [0, 0],
            "ip_address": "192.168.1.100",
            "port": 8080,
            "resolution": [640, 480],
            "fps": 30
        },
        {
            "camera_id": "CAM002",
            "name": "Parking Lot",
            "location": [0, 0],
            "ip_address": "192.168.1.101",
            "port": 8080,
            "resolution": [1280, 720],
            "fps": 30
        }
    ]
    
    for cam in cameras:
        try:
            response = requests.post(f"{API_BASE}/cameras", json=cam, headers=HEADERS)
            if response.status_code == 200:
                print(f"✓ Added camera: {cam['name']}")
            else:
                print(f"✗ Failed to add camera {cam['name']}: {response.status_code}")
        except Exception as e:
            print(f"✗ Error adding camera {cam['name']}: {e}")

def add_sample_access_logs():
    """Add sample access logs"""
    # This would require direct database access or a specific endpoint
    # For now, we'll just print that we would add logs
    print("Sample access logs would be added here (requires database access)")

def main():
    print("Adding sample data to Office Access Management System...")
    print("=" * 60)
    
    add_sample_employees()
    print()
    add_sample_cameras()
    print()
    add_sample_access_logs()
    
    print("=" * 60)
    print("Sample data addition complete!")

if __name__ == "__main__":
    main()


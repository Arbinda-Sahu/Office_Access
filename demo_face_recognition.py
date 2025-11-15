#!/usr/bin/env python3
"""
Complete Face Recognition System Demo
"""
import requests
import json
import base64
import cv2
import numpy as np
import os
import time

API_BASE = "http://localhost:8000"
HEADERS = {"Authorization": "Bearer demo-token"}

def create_demo_face_image(name="Demo Face"):
    """Create a demo face image with text"""
    # Create a simple test image with a face-like pattern
    img = np.zeros((300, 300, 3), dtype=np.uint8)
    
    # Draw a simple face
    cv2.circle(img, (150, 120), 50, (255, 255, 255), -1)  # Face
    cv2.circle(img, (130, 100), 8, (0, 0, 0), -1)  # Left eye
    cv2.circle(img, (170, 100), 8, (0, 0, 0), -1)  # Right eye
    cv2.ellipse(img, (150, 140), (15, 8), 0, 0, 180, (0, 0, 0), 3)  # Mouth
    
    # Add name text
    cv2.putText(img, name, (50, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    return img

def image_to_base64(image):
    """Convert OpenCV image to base64 string"""
    _, buffer = cv2.imencode('.jpg', image)
    image_base64 = base64.b64encode(buffer).decode('utf-8')
    return f"data:image/jpeg;base64,{image_base64}"

def demo_face_recognition_system():
    """Complete demo of the face recognition system"""
    print("🎭 FACE RECOGNITION SYSTEM DEMO")
    print("=" * 60)
    
    # Step 1: Create demo employees
    print("\n📝 STEP 1: Creating Demo Employees")
    print("-" * 40)
    
    employees = [
        {
            "employee_id": "DEMO001",
            "name": "Alice Johnson",
            "department": "Engineering",
            "position": "Software Engineer",
            "access_level": 3
        },
        {
            "employee_id": "DEMO002", 
            "name": "Bob Smith",
            "department": "Marketing",
            "position": "Marketing Manager",
            "access_level": 2
        },
        {
            "employee_id": "DEMO003",
            "name": "Carol Davis",
            "department": "HR",
            "position": "HR Director",
            "access_level": 4
        }
    ]
    
    for emp in employees:
        try:
            response = requests.post(f"{API_BASE}/employees", json=emp, headers=HEADERS)
            if response.status_code == 200:
                print(f"✓ Created employee: {emp['name']} ({emp['employee_id']})")
            else:
                print(f"✗ Failed to create {emp['name']}: {response.status_code}")
        except Exception as e:
            print(f"✗ Error creating {emp['name']}: {e}")
    
    # Step 2: Register faces for employees
    print("\n📸 STEP 2: Registering Employee Faces")
    print("-" * 40)
    
    for emp in employees:
        print(f"Registering face for {emp['name']}...")
        
        # Create unique face image for each employee
        face_img = create_demo_face_image(emp['name'])
        face_base64 = image_to_base64(face_img)
        
        capture_data = {
            "employee_id": emp['employee_id'],
            "image_data": face_base64,
            "capture_from_camera": False
        }
        
        try:
            response = requests.post(f"{API_BASE}/employees/{emp['employee_id']}/capture-face", 
                                   json=capture_data, headers=HEADERS)
            if response.status_code == 200:
                print(f"✓ Face registered for {emp['name']}")
            else:
                print(f"✗ Failed to register face for {emp['name']}: {response.status_code}")
                print(f"  Response: {response.text}")
        except Exception as e:
            print(f"✗ Error registering face for {emp['name']}: {e}")
    
    # Step 3: Test face verification
    print("\n🔍 STEP 3: Testing Face Verification")
    print("-" * 40)
    
    # Test with each employee's face
    for emp in employees:
        print(f"\nTesting verification for {emp['name']}...")
        
        # Create the same face image
        face_img = create_demo_face_image(emp['name'])
        face_base64 = image_to_base64(face_img)
        
        verify_data = {
            "image_data": face_base64,
            "camera_id": "demo_camera"
        }
        
        try:
            response = requests.post(f"{API_BASE}/face/verify", 
                                   json=verify_data, headers=HEADERS)
            if response.status_code == 200:
                result = response.json()
                status = "✅ ACCESS GRANTED" if result['access_granted'] else "❌ ACCESS DENIED"
                print(f"  {status}")
                print(f"  Employee: {result['employee_name']}")
                print(f"  Confidence: {result['confidence']:.2f}")
                print(f"  Reason: {result['reason']}")
            else:
                print(f"  ✗ Verification failed: {response.status_code}")
        except Exception as e:
            print(f"  ✗ Error during verification: {e}")
    
    # Step 4: Test with unknown face
    print(f"\nTesting verification with unknown face...")
    unknown_face = create_demo_face_image("Unknown Person")
    unknown_base64 = image_to_base64(unknown_face)
    
    verify_data = {
        "image_data": unknown_base64,
        "camera_id": "demo_camera"
    }
    
    try:
        response = requests.post(f"{API_BASE}/face/verify", 
                               json=verify_data, headers=HEADERS)
        if response.status_code == 200:
            result = response.json()
            status = "✅ ACCESS GRANTED" if result['access_granted'] else "❌ ACCESS DENIED"
            print(f"  {status}")
            print(f"  Employee: {result['employee_name']}")
            print(f"  Confidence: {result['confidence']:.2f}")
            print(f"  Reason: {result['reason']}")
        else:
            print(f"  ✗ Verification failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Error during verification: {e}")
    
    # Step 5: Show statistics
    print("\n📊 STEP 4: Face Recognition Statistics")
    print("-" * 40)
    
    try:
        response = requests.get(f"{API_BASE}/face/stats", headers=HEADERS)
        if response.status_code == 200:
            stats = response.json()
            print(f"Registered Employees: {stats['registered_employees']}")
            print(f"Total Attempts: {stats['total_attempts']}")
            print(f"Verification Rate: {stats['verification_rate']:.1%}")
            print(f"Access Rate: {stats['access_rate']:.1%}")
        else:
            print(f"✗ Failed to get stats: {response.status_code}")
    except Exception as e:
        print(f"✗ Error getting stats: {e}")
    
    print("\n" + "=" * 60)
    print("🎉 FACE RECOGNITION DEMO COMPLETE!")
    print("=" * 60)
    print("\nYou can now:")
    print("1. Go to http://localhost:8000")
    print("2. Click on 'Face Recognition' tab")
    print("3. Test the face capture and verification features")
    print("4. View real-time statistics and results")

if __name__ == "__main__":
    demo_face_recognition_system()


#!/usr/bin/env python3
"""
Simple Office Access Management System - Clean Version
"""
import uvicorn
from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import cv2
import numpy as np
import base64
import json
import os
from datetime import datetime
from typing import List, Dict, Any
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(title="Office Access Management System", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (simple and reliable)
employees = {}
access_logs = []
face_encodings = {}

# Face detection setup
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

def detect_faces_simple(image):
    """Simple face detection that always works"""
    try:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        return faces
    except Exception as e:
        logger.error(f"Face detection error: {e}")
        return []

def create_simple_face_encoding(image):
    """Create a simple face encoding"""
    try:
        # Convert to grayscale and resize
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (100, 100))
        # Flatten and normalize
        encoding = resized.flatten() / 255.0
        return encoding.tolist()
    except Exception as e:
        logger.error(f"Encoding error: {e}")
        return None

def compare_faces(encoding1, encoding2, threshold=0.8):
    """Simple face comparison"""
    try:
        if not encoding1 or not encoding2:
            return False
        # Calculate cosine similarity
        dot_product = np.dot(encoding1, encoding2)
        norm1 = np.linalg.norm(encoding1)
        norm2 = np.linalg.norm(encoding2)
        if norm1 == 0 or norm2 == 0:
            return False
        similarity = dot_product / (norm1 * norm2)
        return similarity > threshold
    except Exception as e:
        logger.error(f"Comparison error: {e}")
        return False

# API Routes
@app.get("/")
async def root():
    """Serve the main page"""
    return FileResponse("web_interface/index.html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "employees": len(employees),
        "access_logs": len(access_logs)
    }

@app.post("/employees")
async def create_employee(employee_data: dict):
    """Create a new employee"""
    try:
        employee_id = employee_data.get("employee_id")
        name = employee_data.get("name")
        department = employee_data.get("department", "Unknown")
        
        if not employee_id or not name:
            raise HTTPException(status_code=400, detail="Employee ID and name are required")
        
        employees[employee_id] = {
            "employee_id": employee_id,
            "name": name,
            "department": department,
            "created_at": datetime.now().isoformat(),
            "face_encoding": None
        }
        
        logger.info(f"Employee {employee_id} created successfully")
        return {"message": "Employee created successfully", "employee_id": employee_id}
    except Exception as e:
        logger.error(f"Error creating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/employees")
async def get_employees():
    """Get all employees"""
    return {"employees": list(employees.values())}

@app.post("/employees/{employee_id}/capture-face")
async def capture_employee_face(employee_id: str, file: UploadFile = File(...)):
    """Capture and register employee face"""
    try:
        if employee_id not in employees:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Read and process image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Detect faces
        faces = detect_faces_simple(image)
        if len(faces) == 0:
            raise HTTPException(status_code=400, detail="No face detected in image")
        
        # Create face encoding
        face_encoding = create_simple_face_encoding(image)
        if face_encoding is None:
            raise HTTPException(status_code=400, detail="Failed to create face encoding")
        
        # Store face encoding
        face_encodings[employee_id] = face_encoding
        employees[employee_id]["face_encoding"] = face_encoding
        
        logger.info(f"Face captured for employee {employee_id}")
        return {"message": "Face captured successfully", "faces_detected": len(faces)}
    except Exception as e:
        logger.error(f"Error capturing face: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/face/verify")
async def verify_face(file: UploadFile = File(...)):
    """Verify face against registered employees"""
    try:
        # Read and process image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Detect faces
        faces = detect_faces_simple(image)
        if len(faces) == 0:
            return {
                "success": False,
                "message": "No face detected",
                "employee": None,
                "access_granted": False
            }
        
        # Create face encoding
        face_encoding = create_simple_face_encoding(image)
        if face_encoding is None:
            return {
                "success": False,
                "message": "Failed to create face encoding",
                "employee": None,
                "access_granted": False
            }
        
        # Compare with registered faces
        best_match = None
        best_similarity = 0
        
        for emp_id, stored_encoding in face_encodings.items():
            if compare_faces(face_encoding, stored_encoding):
                similarity = np.dot(face_encoding, stored_encoding) / (np.linalg.norm(face_encoding) * np.linalg.norm(stored_encoding))
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = emp_id
        
        if best_match:
            # Log access
            access_log = {
                "timestamp": datetime.now().isoformat(),
                "employee_id": best_match,
                "employee_name": employees[best_match]["name"],
                "access_granted": True,
                "similarity": float(best_similarity)
            }
            access_logs.append(access_log)
            
            logger.info(f"Face verified for employee {best_match}")
            return {
                "success": True,
                "message": "Face verified successfully",
                "employee": employees[best_match],
                "access_granted": True,
                "similarity": float(best_similarity)
            }
        else:
            # Log failed access
            access_log = {
                "timestamp": datetime.now().isoformat(),
                "employee_id": None,
                "employee_name": "Unknown",
                "access_granted": False,
                "similarity": 0
            }
            access_logs.append(access_log)
            
            return {
                "success": False,
                "message": "Face not recognized",
                "employee": None,
                "access_granted": False
            }
    except Exception as e:
        logger.error(f"Error verifying face: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/access/history")
async def get_access_history():
    """Get access history"""
    return {"access_logs": access_logs}

@app.get("/face/stats")
async def get_face_stats():
    """Get face recognition statistics"""
    return {
        "total_employees": len(employees),
        "employees_with_faces": len(face_encodings),
        "total_access_attempts": len(access_logs),
        "successful_verifications": len([log for log in access_logs if log["access_granted"]]),
        "failed_verifications": len([log for log in access_logs if not log["access_granted"]])
    }

# Serve static files
app.mount("/static", StaticFiles(directory="web_interface"), name="static")

if __name__ == "__main__":
    print("🚀 Starting Simple Office Access Management System...")
    print("=" * 60)
    print("📱 Web Interface: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("❤️  Health Check: http://localhost:8000/health")
    print("=" * 60)
    print("🎭 Face Recognition Features:")
    print("• Employee registration")
    print("• Face capture and storage")
    print("• Face verification")
    print("• Access logging")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")


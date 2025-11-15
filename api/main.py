"""
FastAPI REST API for Office Access Management System
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta
import base64
import cv2
import numpy as np
import os

from access_control.access_manager import AccessManager
from camera.camera_manager import CameraManager, CameraInfo, CameraStatus
from database.mongodb_client import MongoDBClient
from ai.face_recognition_service import FaceRecognitionService
from config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Office Access Management System",
    description="AI-powered office access control with face and body recognition",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for web interface
web_interface_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web_interface")
if os.path.exists(web_interface_path):
    app.mount("/static", StaticFiles(directory=web_interface_path), name="static")

# Serve JavaScript file directly
@app.get("/app.js")
async def serve_app_js():
    """Serve the main JavaScript file"""
    web_interface_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web_interface")
    js_file_path = os.path.join(web_interface_path, "app.js")
    
    if os.path.exists(js_file_path):
        return FileResponse(js_file_path, media_type="application/javascript")
    else:
        raise HTTPException(status_code=404, detail="JavaScript file not found")

# Initialize components
access_manager = AccessManager()
camera_manager = CameraManager()
db_client = MongoDBClient()
face_recognition_service = FaceRecognitionService()

# Pydantic models
class EmployeeCreate(BaseModel):
    employee_id: str
    name: str
    department: str
    position: Optional[str] = "Employee"
    access_level: Optional[int] = 1
    face_encoding: Optional[str] = None
    body_measurements: Optional[Dict[str, float]] = None
    photo_data: Optional[str] = None
    photo_method: Optional[str] = None

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    access_level: Optional[int] = None
    is_active: Optional[bool] = None

class CameraCreate(BaseModel):
    camera_id: str
    name: str
    location: tuple
    ip_address: str
    port: int
    resolution: tuple
    fps: int

class AccessAttempt(BaseModel):
    camera_id: str
    card_data: Optional[str] = None
    frame_data: Optional[str] = None  # Base64 encoded image

class SystemStatus(BaseModel):
    database_healthy: bool
    cameras_active: int
    total_cameras: int
    total_access_attempts: int
    successful_access_attempts: int
    tailgating_attempts: int
    success_rate: float
    last_updated: datetime

class FaceCaptureRequest(BaseModel):
    employee_id: str
    image_data: Optional[str] = None  # Base64 encoded image
    capture_from_camera: bool = False
    camera_index: int = 0

class FaceVerificationRequest(BaseModel):
    image_data: str  # Base64 encoded image
    camera_id: Optional[str] = None

class FaceVerificationResponse(BaseModel):
    access_granted: bool
    employee_id: Optional[str] = None
    employee_name: Optional[str] = None
    confidence: float
    reason: str
    timestamp: datetime

# Authentication dependency - disabled for demo
async def get_current_user():
    # Skip authentication for demo purposes
    return {"user_id": "admin"}

# API Endpoints

@app.get("/")
async def root():
    """Serve the web interface"""
    web_interface_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web_interface", "index.html")
    if os.path.exists(web_interface_path):
        return FileResponse(web_interface_path)
    else:
        return {"message": "Office Access Management System API", "version": "1.0.0"}

@app.get("/api")
async def api_info():
    """API information endpoint"""
    return {"message": "Office Access Management System API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """System health check"""
    try:
        db_healthy = db_client.health_check()
        camera_health = camera_manager.get_system_health()
        
        return {
            "status": "healthy" if db_healthy and camera_health['health_percentage'] > 50 else "unhealthy",
            "database": "healthy" if db_healthy else "unhealthy",
            "cameras": camera_health,
            "timestamp": datetime.utcnow()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}

# Employee Management Endpoints

@app.post("/employees", response_model=Dict[str, Any])
async def create_employee(employee: EmployeeCreate):
    """Create a new employee"""
    try:
        employee_data = {
            "employee_id": employee.employee_id,
            "name": employee.name,
            "department": employee.department,
            "position": employee.position,
            "access_level": employee.access_level,
            "face_encoding": employee.face_encoding,
            "body_measurements": employee.body_measurements or {},
            "is_active": True
        }
        
        # Handle photo data if provided
        if employee.photo_data and employee.photo_method:
            try:
                # Process the photo and extract face encoding
                result = face_recognition_service.register_employee_face(
                    employee.employee_id, 
                    employee.photo_data
                )
                if result:
                    employee_data["face_encoding"] = result.get("face_encoding")
                    employee_data["photo_data"] = employee.photo_data
                    employee_data["photo_method"] = employee.photo_method
            except Exception as e:
                logger.warning(f"Could not process photo for employee {employee.employee_id}: {e}")
        
        success = db_client.add_employee(employee_data)
        
        if success:
            return {"message": "Employee created successfully", "employee_id": employee.employee_id, "name": employee.name}
        else:
            raise HTTPException(status_code=400, detail="Failed to create employee")
            
    except Exception as e:
        logger.error(f"Error creating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/employees", response_model=List[Dict[str, Any]])
async def get_all_employees():
    """Get all employees"""
    try:
        employees = db_client.get_all_employees()
        return employees
        
    except Exception as e:
        logger.error(f"Error getting all employees: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/employees/{employee_id}", response_model=Dict[str, Any])
async def get_employee(employee_id: str):
    """Get employee by ID"""
    try:
        employee = db_client.get_employee(employee_id)
        
        if employee:
            return employee
        else:
            raise HTTPException(status_code=404, detail="Employee not found")
            
    except Exception as e:
        logger.error(f"Error getting employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/employees/{employee_id}", response_model=Dict[str, Any])
async def update_employee(employee_id: str, employee_update: EmployeeUpdate, 
):
    """Update employee information"""
    try:
        # Get existing employee
        existing_employee = db_client.get_employee(employee_id)
        if not existing_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Update fields
        update_data = employee_update.dict(exclude_unset=True)
        update_data['updated_at'] = datetime.utcnow()
        
        # Merge with existing data
        updated_employee = {**existing_employee, **update_data}
        
        # Update in database
        success = db_client.add_employee(updated_employee)  # This will update existing
        
        if success:
            return {"message": "Employee updated successfully", "employee_id": employee_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to update employee")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/employees/{employee_id}")
async def delete_employee(employee_id: str):
    """Delete employee (soft delete)"""
    try:
        # Get existing employee
        existing_employee = db_client.get_employee(employee_id)
        if not existing_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Soft delete by setting is_active to False
        existing_employee['is_active'] = False
        existing_employee['updated_at'] = datetime.utcnow()
        
        success = db_client.add_employee(existing_employee)
        
        if success:
            return {"message": "Employee deleted successfully", "employee_id": employee_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to delete employee")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Camera Management Endpoints

@app.post("/cameras", response_model=Dict[str, Any])
async def create_camera(camera: CameraCreate):
    """Add a new camera"""
    try:
        camera_data = {
            "camera_id": camera.camera_id,
            "name": camera.name,
            "location": camera.location,
            "ip_address": camera.ip_address,
            "port": camera.port,
            "resolution": camera.resolution,
            "fps": camera.fps,
            "status": "inactive",
            "last_seen": datetime.utcnow(),
            "error_count": 0,
            "error_message": ""
        }
        
        # Add to database
        success = db_client.add_camera(camera_data)
        
        if success:
            # Also add to camera manager
            camera_info = CameraInfo(
                camera_id=camera.camera_id,
                name=camera.name,
                location=camera.location,
                ip_address=camera.ip_address,
                port=camera.port,
                resolution=camera.resolution,
                fps=camera.fps,
                status=CameraStatus.INACTIVE,
                last_seen=datetime.utcnow(),
                error_count=0,
                error_message=""
            )
            camera_manager.add_camera(camera_info)
            
            return {"message": "Camera added successfully", "camera_id": camera.camera_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to add camera")
            
    except Exception as e:
        logger.error(f"Error adding camera: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cameras", response_model=Dict[str, Any])
async def get_cameras():
    """Get all cameras"""
    try:
        cameras = db_client.get_all_cameras()
        # Convert to dict format expected by frontend
        cameras_dict = {}
        for camera in cameras:
            cameras_dict[camera['camera_id']] = camera
        return {"cameras": cameras_dict}
        
    except Exception as e:
        logger.error(f"Error getting cameras: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cameras/{camera_id}", response_model=Dict[str, Any])
async def get_camera(camera_id: str):
    """Get camera by ID"""
    try:
        camera = camera_manager.get_camera_status(camera_id)
        
        if camera:
            return camera
        else:
            raise HTTPException(status_code=404, detail="Camera not found")
            
    except Exception as e:
        logger.error(f"Error getting camera: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/cameras/{camera_id}/start")
async def start_camera(camera_id: str):
    """Start camera"""
    try:
        success = camera_manager.start_camera(camera_id)
        
        if success:
            return {"message": f"Camera {camera_id} started successfully"}
        else:
            raise HTTPException(status_code=400, detail=f"Failed to start camera {camera_id}")
            
    except Exception as e:
        logger.error(f"Error starting camera: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/cameras/{camera_id}/stop")
async def stop_camera(camera_id: str):
    """Stop camera"""
    try:
        success = camera_manager.stop_camera(camera_id)
        
        if success:
            return {"message": f"Camera {camera_id} stopped successfully"}
        else:
            raise HTTPException(status_code=400, detail=f"Failed to stop camera {camera_id}")
            
    except Exception as e:
        logger.error(f"Error stopping camera: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Access Control Endpoints

@app.post("/access/attempt", response_model=Dict[str, Any])
async def process_access_attempt(attempt: AccessAttempt):
    """Process an access attempt"""
    try:
        frame = None
        
        # Decode frame if provided
        if attempt.frame_data:
            try:
                frame_bytes = base64.b64decode(attempt.frame_data)
                nparr = np.frombuffer(frame_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            except Exception as e:
                logger.error(f"Error decoding frame: {e}")
                raise HTTPException(status_code=400, detail="Invalid frame data")
        
        # Process access attempt
        result = access_manager.process_access_attempt(
            camera_id=attempt.camera_id,
            frame=frame,
            card_data=attempt.card_data
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing access attempt: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/access/history", response_model=List[Dict[str, Any]])
async def get_access_history(employee_id: Optional[str] = None, 
                           start_time: Optional[datetime] = None,
                           end_time: Optional[datetime] = None,
):
    """Get access history"""
    try:
        history = access_manager.get_access_history(employee_id, start_time, end_time)
        return history
        
    except Exception as e:
        logger.error(f"Error getting access history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# System Status Endpoints

@app.get("/status", response_model=SystemStatus)
async def get_system_status():
    """Get system status"""
    try:
        # Get stats from MongoDB
        stats = db_client.get_system_stats()
        
        # Get camera health
        camera_health = camera_manager.get_system_health()
        
        status = {
            "database_healthy": db_client.health_check(),
            "cameras_active": camera_health.get('active_cameras', 0),
            "total_cameras": stats.get('total_cameras', 0),
            "total_access_attempts": stats.get('total_access_attempts', 0),
            "successful_access_attempts": stats.get('successful_access_attempts', 0),
            "tailgating_attempts": stats.get('tailgating_attempts', 0),
            "success_rate": stats.get('success_rate', 0.0),
            "last_updated": datetime.utcnow()
        }
        
        return SystemStatus(**status)
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cameras/health", response_model=Dict[str, Any])
async def get_camera_health():
    """Get camera health status"""
    try:
        health = camera_manager.get_system_health()
        return health
        
    except Exception as e:
        logger.error(f"Error getting camera health: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Face Recognition Endpoints

@app.post("/employees/{employee_id}/capture-face")
async def capture_employee_face(employee_id: str, request: FaceCaptureRequest):
    """Capture and register face for an employee"""
    try:
        # Check if employee exists
        employee = db_client.get_employee(employee_id)
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        face_image = None
        
        if request.capture_from_camera:
            # Capture from camera
            face_image = face_recognition_service.capture_face_from_camera(request.camera_index)
        elif request.image_data:
            # Process uploaded image
            face_image = face_recognition_service.process_uploaded_image(request.image_data)
        else:
            raise HTTPException(status_code=400, detail="Either capture_from_camera or image_data must be provided")
        
        if face_image is None:
            raise HTTPException(status_code=400, detail="Could not capture or process face image")
        
        # Register face
        success = face_recognition_service.register_employee_face(employee_id, face_image)
        
        if success:
            return {"message": f"Face captured and registered for employee {employee_id}"}
        else:
            raise HTTPException(status_code=400, detail="Failed to register face")
            
    except Exception as e:
        logger.error(f"Error capturing employee face: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/face/verify", response_model=FaceVerificationResponse)
async def verify_face(request: FaceVerificationRequest):
    """Verify a face and process access attempt"""
    try:
        # Process uploaded image
        face_image = face_recognition_service.process_uploaded_image(request.image_data)
        
        if face_image is None:
            raise HTTPException(status_code=400, detail="Could not process face image")
        
        # Process access attempt
        result = face_recognition_service.process_access_attempt(face_image, request.camera_id)
        
        return FaceVerificationResponse(
            access_granted=result['access_granted'],
            employee_id=result['employee_id'],
            employee_name=result['employee_data']['name'] if result['employee_data'] else None,
            confidence=result['confidence'],
            reason=result['access_data']['reason'],
            timestamp=result['access_data']['timestamp']
        )
        
    except Exception as e:
        logger.error(f"Error verifying face: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/face/stats", response_model=Dict[str, Any])
async def get_face_recognition_stats():
    """Get face recognition statistics"""
    try:
        stats = face_recognition_service.get_face_verification_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Error getting face recognition stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/face/test-camera")
async def test_face_camera(camera_index: int = 0):
    """Test face detection from camera"""
    try:
        face_image = face_recognition_service.capture_face_from_camera(camera_index)
        
        if face_image is not None:
            # Test face detection
            face_locations = face_recognition_service.face_detector.detect_faces(face_image)
            
            return {
                "success": True,
                "faces_detected": len(face_locations),
                "face_locations": face_locations,
                "message": f"Face detection test successful. {len(face_locations)} face(s) detected."
            }
        else:
            return {
                "success": False,
                "message": "Could not capture image from camera"
            }
            
    except Exception as e:
        logger.error(f"Error testing face camera: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# System Control Endpoints

@app.post("/system/start")
async def start_system():
    """Start the entire system"""
    try:
        camera_manager.start_system()
        return {"message": "System started successfully"}
        
    except Exception as e:
        logger.error(f"Error starting system: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/system/stop")
async def stop_system():
    """Stop the entire system"""
    try:
        camera_manager.stop_system()
        return {"message": "System stopped successfully"}
        
    except Exception as e:
        logger.error(f"Error stopping system: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)

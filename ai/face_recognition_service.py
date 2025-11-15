"""
Face Recognition Service for Employee Management and Access Control
"""
import cv2
import numpy as np
import base64
import logging
from typing import List, Tuple, Optional, Dict, Any
from datetime import datetime
import os
import json

from .face_detection import FaceDetectionSystem
from database.mongodb_client import MongoDBClient
from config import settings

logger = logging.getLogger(__name__)

class FaceRecognitionService:
    def __init__(self):
        """Initialize face recognition service"""
        self.face_detector = FaceDetectionSystem()
        self.db_client = MongoDBClient()
        self.known_encodings = []
        self.known_employee_ids = []
        self.known_employee_data = {}
        self.load_known_faces()
        
    def load_known_faces(self):
        """Load known face encodings from database"""
        try:
            employees = self.db_client.get_all_employees()
            self.known_encodings = []
            self.known_employee_ids = []
            self.known_employee_data = {}
            
            for employee in employees:
                if 'face_encoding' in employee and employee['face_encoding']:
                    try:
                        # Decode face encoding
                        face_encoding = self.face_detector.decode_face_data(employee['face_encoding'])
                        if face_encoding is not None:
                            self.known_encodings.append(face_encoding)
                            self.known_employee_ids.append(employee['employee_id'])
                            self.known_employee_data[employee['employee_id']] = employee
                            logger.info(f"Loaded face encoding for employee {employee['employee_id']}")
                    except Exception as e:
                        logger.error(f"Error loading face encoding for employee {employee['employee_id']}: {e}")
            
            logger.info(f"Loaded {len(self.known_encodings)} face encodings")
            
        except Exception as e:
            logger.error(f"Error loading known faces: {e}")
    
    def capture_face_from_camera(self, camera_index: int = 0) -> Optional[np.ndarray]:
        """Capture a face from camera"""
        try:
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                logger.error(f"Could not open camera {camera_index}")
                return None
            
            # Set camera properties
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            print("Camera opened. Press SPACE to capture, ESC to cancel...")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    continue
                
                # Detect faces
                face_locations = self.face_detector.detect_faces(frame)
                
                # Draw face boxes
                display_frame = frame.copy()
                if face_locations:
                    display_frame = self.face_detector.draw_face_boxes(display_frame, face_locations, ["Face Detected"])
                
                # Add instructions
                cv2.putText(display_frame, "Press SPACE to capture, ESC to cancel", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                cv2.imshow('Face Capture', display_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord(' '):  # Space to capture
                    if face_locations:
                        # Get the first (largest) face
                        face_location = face_locations[0]
                        x, y, w, h = face_location
                        face_crop = frame[y:y+h, x:x+w]
                        
                        cap.release()
                        cv2.destroyAllWindows()
                        return face_crop
                    else:
                        print("No face detected. Please position your face in the camera.")
                elif key == 27:  # ESC to cancel
                    cap.release()
                    cv2.destroyAllWindows()
                    return None
            
        except Exception as e:
            logger.error(f"Error capturing face from camera: {e}")
            return None
    
    def process_uploaded_image(self, image_data: str) -> Optional[np.ndarray]:
        """Process uploaded image data (base64)"""
        try:
            # Decode base64 image
            image_bytes = base64.b64decode(image_data.split(',')[1] if ',' in image_data else image_data)
            nparr = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                logger.error("Could not decode uploaded image")
                return None
            
            # Detect faces
            face_locations = self.face_detector.detect_faces(image)
            
            if not face_locations:
                logger.error("No faces detected in uploaded image")
                return None
            
            # Get the first (largest) face
            face_location = face_locations[0]
            x, y, w, h = face_location
            face_crop = image[y:y+h, x:x+w]
            
            return face_crop
            
        except Exception as e:
            logger.error(f"Error processing uploaded image: {e}")
            return None
    
    def register_employee_face(self, employee_id: str, face_image: np.ndarray) -> bool:
        """Register a face for an employee"""
        try:
            # Get face encoding
            face_encodings = self.face_detector.get_face_encodings(face_image)
            
            if not face_encodings:
                logger.error("Could not extract face encoding from image")
                return False
            
            face_encoding = face_encodings[0]
            
            # Encode for storage
            encoded_face = self.face_detector.encode_face_data(face_encoding)
            
            # Update employee in database
            update_data = {
                'face_encoding': encoded_face,
                'face_registered_at': datetime.utcnow(),
                'face_image_path': f"data/employees/{employee_id}_face.jpg"
            }
            
            # Save face image
            face_image_path = f"data/employees/{employee_id}_face.jpg"
            os.makedirs(os.path.dirname(face_image_path), exist_ok=True)
            cv2.imwrite(face_image_path, face_image)
            
            # Update database
            success = self.db_client.update_employee(employee_id, update_data)
            
            if success:
                # Reload known faces
                self.load_known_faces()
                logger.info(f"Face registered for employee {employee_id}")
                return True
            else:
                logger.error(f"Failed to update employee {employee_id} with face data")
                return False
                
        except Exception as e:
            logger.error(f"Error registering employee face: {e}")
            return False
    
    def verify_face(self, face_image: np.ndarray) -> Tuple[Optional[str], float, Optional[Dict[str, Any]]]:
        """Verify a face against known employees"""
        try:
            # Get face encoding
            face_encodings = self.face_detector.get_face_encodings(face_image)
            
            if not face_encodings:
                return None, 0.0, None
            
            face_encoding = face_encodings[0]
            
            # Find best match
            employee_id, confidence = self.face_detector.find_best_match(
                face_encoding, 
                self.known_encodings, 
                self.known_employee_ids
            )
            
            if employee_id and confidence > 0.6:  # Minimum confidence threshold
                employee_data = self.known_employee_data.get(employee_id)
                return employee_id, confidence, employee_data
            else:
                return None, confidence, None
                
        except Exception as e:
            logger.error(f"Error verifying face: {e}")
            return None, 0.0, None
    
    def process_access_attempt(self, face_image: np.ndarray, camera_id: str = None) -> Dict[str, Any]:
        """Process an access attempt with face verification"""
        try:
            # Verify face
            employee_id, confidence, employee_data = self.verify_face(face_image)
            
            # Determine access result
            if employee_id and employee_data:
                access_granted = employee_data.get('is_active', False)
                access_result = "granted" if access_granted else "denied"
                
                # Log access attempt
                access_data = {
                    'employee_id': employee_id,
                    'employee_name': employee_data.get('name', 'Unknown'),
                    'camera_id': camera_id or 'unknown',
                    'access_result': access_result,
                    'confidence': confidence,
                    'timestamp': datetime.utcnow(),
                    'face_verified': True,
                    'reason': 'Face recognition successful' if access_granted else 'Employee inactive'
                }
            else:
                access_granted = False
                access_result = "denied"
                
                # Log unknown person attempt
                access_data = {
                    'employee_id': None,
                    'employee_name': 'Unknown Person',
                    'camera_id': camera_id or 'unknown',
                    'access_result': access_result,
                    'confidence': confidence,
                    'timestamp': datetime.utcnow(),
                    'face_verified': False,
                    'reason': 'Face not recognized' if confidence < 0.6 else 'Low confidence match'
                }
            
            # Save to database
            self.db_client.log_access_attempt(access_data)
            
            return {
                'access_granted': access_granted,
                'employee_id': employee_id,
                'employee_data': employee_data,
                'confidence': confidence,
                'access_data': access_data
            }
            
        except Exception as e:
            logger.error(f"Error processing access attempt: {e}")
            return {
                'access_granted': False,
                'employee_id': None,
                'employee_data': None,
                'confidence': 0.0,
                'access_data': {
                    'employee_id': None,
                    'employee_name': 'Unknown Person',
                    'camera_id': camera_id or 'unknown',
                    'access_result': 'denied',
                    'confidence': 0.0,
                    'timestamp': datetime.utcnow(),
                    'face_verified': False,
                    'reason': 'System error during face verification'
                }
            }
    
    def get_face_verification_stats(self) -> Dict[str, Any]:
        """Get face verification statistics"""
        try:
            # Get recent access attempts
            recent_attempts = self.db_client.get_access_history(limit=100)
            
            total_attempts = len(recent_attempts)
            successful_verifications = sum(1 for attempt in recent_attempts if attempt.get('face_verified', False))
            access_granted = sum(1 for attempt in recent_attempts if attempt.get('access_result') == 'granted')
            
            return {
                'total_attempts': total_attempts,
                'successful_verifications': successful_verifications,
                'access_granted': access_granted,
                'verification_rate': successful_verifications / total_attempts if total_attempts > 0 else 0,
                'access_rate': access_granted / total_attempts if total_attempts > 0 else 0,
                'registered_employees': len(self.known_encodings)
            }
            
        except Exception as e:
            logger.error(f"Error getting face verification stats: {e}")
            return {
                'total_attempts': 0,
                'successful_verifications': 0,
                'access_granted': 0,
                'verification_rate': 0,
                'access_rate': 0,
                'registered_employees': 0
            }


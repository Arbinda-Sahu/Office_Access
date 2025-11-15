"""
Access control management system
"""
import time
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from enum import Enum
import threading
from collections import defaultdict, deque

from database.mongodb_client import MongoDBClient
from ai.face_detection import FaceDetectionSystem
from ai.body_detection import BodyDetectionSystem
from config import settings

logger = logging.getLogger(__name__)

class AccessType(Enum):
    CARD = "card"
    FACE = "face"
    BODY = "body"
    COMBINED = "combined"

class AccessResult(Enum):
    GRANTED = "granted"
    DENIED = "denied"
    PENDING = "pending"
    ERROR = "error"

class TailgatingStatus(Enum):
    NONE = "none"
    DETECTED = "detected"
    SUSPICIOUS = "suspicious"

class AccessManager:
    def __init__(self):
        """Initialize access control manager"""
        self.db_client = MongoDBClient()
        self.face_detector = FaceDetectionSystem()
        self.body_detector = BodyDetectionSystem()
        
        # Access control state
        self.active_access_attempts = {}  # employee_id -> attempt_data
        self.access_history = deque(maxlen=1000)  # Recent access attempts
        self.tailgating_detection_window = settings.TAILGATING_DETECTION_WINDOW
        self.access_grace_period = settings.ACCESS_GRACE_PERIOD
        
        # Camera state
        self.camera_states = {}  # camera_id -> state
        self.last_camera_check = {}
        
        # Threading locks
        self.access_lock = threading.Lock()
        self.camera_lock = threading.Lock()
        
    def process_access_attempt(self, camera_id: str, frame: np.ndarray, 
                             card_data: Optional[str] = None) -> Dict[str, Any]:
        """
        Process an access attempt with card and/or biometric data
        """
        try:
            with self.access_lock:
                # Get current timestamp
                timestamp = datetime.utcnow()
                
                # Detect faces and bodies
                face_results = self.face_detector.process_frame(frame)
                body_results = self.body_detector.process_frame(frame)
                
                # Initialize result
                result = {
                    'camera_id': camera_id,
                    'timestamp': timestamp,
                    'access_type': AccessType.CARD.value,
                    'access_result': AccessResult.DENIED.value,
                    'confidence_score': 0.0,
                    'employee_id': None,
                    'tailgating_detected': False,
                    'additional_persons': 0,
                    'error_message': None
                }
                
                # Process card access if provided
                if card_data:
                    card_result = self._process_card_access(card_data)
                    if card_result['success']:
                        result['access_type'] = AccessType.CARD.value
                        result['employee_id'] = card_result['employee_id']
                        result['confidence_score'] = 1.0
                        result['access_result'] = AccessResult.GRANTED.value
                        
                        # Verify with biometrics if available
                        if face_results['faces_detected'] > 0 or body_results['persons_detected'] > 0:
                            biometric_result = self._verify_with_biometrics(
                                card_result['employee_id'], 
                                face_results, 
                                body_results
                            )
                            
                            if not biometric_result['verified']:
                                result['access_result'] = AccessResult.DENIED.value
                                result['error_message'] = "Biometric verification failed"
                            else:
                                result['confidence_score'] = biometric_result['confidence']
                                result['access_type'] = AccessType.COMBINED.value
                
                # Process biometric-only access if no card
                elif face_results['faces_detected'] > 0 or body_results['persons_detected'] > 0:
                    biometric_result = self._process_biometric_access(face_results, body_results)
                    
                    if biometric_result['success']:
                        result['access_type'] = biometric_result['access_type']
                        result['employee_id'] = biometric_result['employee_id']
                        result['confidence_score'] = biometric_result['confidence']
                        result['access_result'] = AccessResult.GRANTED.value
                    else:
                        result['access_result'] = AccessResult.DENIED.value
                        result['error_message'] = "Biometric identification failed"
                
                # Check for tailgating
                tailgating_result = self._detect_tailgating(camera_id, face_results, body_results)
                result['tailgating_detected'] = tailgating_result['detected']
                result['additional_persons'] = tailgating_result['additional_persons']
                
                # Log access attempt
                self._log_access_attempt(result)
                
                # Update access history
                self.access_history.append(result)
                
                return result
                
        except Exception as e:
            logger.error(f"Error processing access attempt: {e}")
            return {
                'camera_id': camera_id,
                'timestamp': datetime.utcnow(),
                'access_type': AccessType.CARD.value,
                'access_result': AccessResult.ERROR.value,
                'confidence_score': 0.0,
                'employee_id': None,
                'tailgating_detected': False,
                'additional_persons': 0,
                'error_message': str(e)
            }
    
    def _process_card_access(self, card_data: str) -> Dict[str, Any]:
        """
        Process card-based access
        """
        try:
            # In a real implementation, this would validate the card data
            # For now, we'll simulate card validation
            employee_id = self._validate_card_data(card_data)
            
            if employee_id:
                # Check if employee exists and is active
                employee = self.db_client.get_employee(employee_id)
                
                if employee and employee.get('is_active', False):
                    return {
                        'success': True,
                        'employee_id': employee_id,
                        'access_level': employee.get('access_level', 1)
                    }
            
            return {'success': False, 'employee_id': None}
            
        except Exception as e:
            logger.error(f"Error processing card access: {e}")
            return {'success': False, 'employee_id': None}
    
    def _validate_card_data(self, card_data: str) -> Optional[str]:
        """
        Validate card data and extract employee ID
        """
        try:
            # In a real implementation, this would decrypt and validate the card
            # For now, we'll simulate by checking if it's a valid format
            if len(card_data) >= 8 and card_data.isalnum():
                return card_data
            return None
        except Exception as e:
            logger.error(f"Error validating card data: {e}")
            return None
    
    def _process_biometric_access(self, face_results: Dict, body_results: Dict) -> Dict[str, Any]:
        """
        Process biometric-only access (face and/or body)
        """
        try:
            # Try face recognition first
            if face_results['faces_detected'] > 0 and face_results['face_encodings']:
                face_result = self._identify_by_face(face_results['face_encodings'])
                if face_result['success']:
                    return {
                        'success': True,
                        'employee_id': face_result['employee_id'],
                        'confidence': face_result['confidence'],
                        'access_type': AccessType.FACE.value
                    }
            
            # Try body recognition if face fails
            if body_results['persons_detected'] > 0 and body_results['measurements']:
                body_result = self._identify_by_body(body_results['measurements'])
                if body_result['success']:
                    return {
                        'success': True,
                        'employee_id': body_result['employee_id'],
                        'confidence': body_result['confidence'],
                        'access_type': AccessType.BODY.value
                    }
            
            return {'success': False, 'employee_id': None, 'confidence': 0.0}
            
        except Exception as e:
            logger.error(f"Error processing biometric access: {e}")
            return {'success': False, 'employee_id': None, 'confidence': 0.0}
    
    def _identify_by_face(self, face_encodings: List) -> Dict[str, Any]:
        """
        Identify employee by face encoding
        """
        try:
            if not face_encodings:
                return {'success': False, 'employee_id': None, 'confidence': 0.0}
            
            # Get all employees from database
            # In a real implementation, you'd have a more efficient search
            employees = self.db_client.search_employees_by_face(face_encodings[0])
            
            best_match_id = None
            best_confidence = 0.0
            
            for employee in employees:
                if 'face_encoding' in employee:
                    # Compare face encodings
                    stored_encoding = self.face_detector.decode_face_data(employee['face_encoding'])
                    if stored_encoding is not None:
                        matches = self.face_detector.compare_faces(face_encodings[0], [stored_encoding])
                        if matches and matches[0]:
                            # Calculate confidence
                            distances = self.face_detector.get_face_distance(face_encodings[0], [stored_encoding])
                            if distances:
                                confidence = max(0, 1 - (distances[0] / settings.FACE_ENCODING_TOLERANCE))
                                if confidence > best_confidence:
                                    best_confidence = confidence
                                    best_match_id = employee['employee_id']
            
            if best_confidence >= settings.FACE_ENCODING_TOLERANCE:
                return {
                    'success': True,
                    'employee_id': best_match_id,
                    'confidence': best_confidence
                }
            
            return {'success': False, 'employee_id': None, 'confidence': best_confidence}
            
        except Exception as e:
            logger.error(f"Error identifying by face: {e}")
            return {'success': False, 'employee_id': None, 'confidence': 0.0}
    
    def _identify_by_body(self, measurements: Dict[str, float]) -> Dict[str, Any]:
        """
        Identify employee by body measurements
        """
        try:
            if not measurements:
                return {'success': False, 'employee_id': None, 'confidence': 0.0}
            
            # Get all employees from database
            # In a real implementation, you'd have a more efficient search
            employees = self.db_client.search_employees_by_face(b"")  # Empty search to get all
            
            best_match_id = None
            best_confidence = 0.0
            
            for employee in employees:
                if 'body_measurements' in employee:
                    stored_measurements = employee['body_measurements']
                    is_match, confidence = self.body_detector.compare_body_measurements(
                        measurements, stored_measurements
                    )
                    
                    if confidence > best_confidence:
                        best_confidence = confidence
                        if is_match:
                            best_match_id = employee['employee_id']
            
            if best_confidence >= 0.7:  # Threshold for body recognition
                return {
                    'success': True,
                    'employee_id': best_match_id,
                    'confidence': best_confidence
                }
            
            return {'success': False, 'employee_id': None, 'confidence': best_confidence}
            
        except Exception as e:
            logger.error(f"Error identifying by body: {e}")
            return {'success': False, 'employee_id': None, 'confidence': 0.0}
    
    def _verify_with_biometrics(self, employee_id: str, face_results: Dict, body_results: Dict) -> Dict[str, Any]:
        """
        Verify card access with biometric data
        """
        try:
            # Get employee data
            employee = self.db_client.get_employee(employee_id)
            if not employee:
                return {'verified': False, 'confidence': 0.0}
            
            # Try face verification
            if face_results['faces_detected'] > 0 and face_results['face_encodings']:
                if 'face_encoding' in employee:
                    stored_encoding = self.face_detector.decode_face_data(employee['face_encoding'])
                    if stored_encoding is not None:
                        matches = self.face_detector.compare_faces(face_results['face_encodings'][0], [stored_encoding])
                        if matches and matches[0]:
                            return {'verified': True, 'confidence': 0.9}
            
            # Try body verification
            if body_results['persons_detected'] > 0 and body_results['measurements']:
                if 'body_measurements' in employee:
                    is_match, confidence = self.body_detector.compare_body_measurements(
                        body_results['measurements'], employee['body_measurements']
                    )
                    if is_match and confidence >= 0.7:
                        return {'verified': True, 'confidence': confidence}
            
            return {'verified': False, 'confidence': 0.0}
            
        except Exception as e:
            logger.error(f"Error verifying with biometrics: {e}")
            return {'verified': False, 'confidence': 0.0}
    
    def _detect_tailgating(self, camera_id: str, face_results: Dict, body_results: Dict) -> Dict[str, Any]:
        """
        Detect tailgating behavior
        """
        try:
            # Count detected persons
            total_persons = max(face_results['faces_detected'], body_results['persons_detected'])
            
            # Check recent access history for this camera
            recent_attempts = [
                attempt for attempt in self.access_history
                if attempt['camera_id'] == camera_id and
                (datetime.utcnow() - attempt['timestamp']).seconds <= self.tailgating_detection_window
            ]
            
            # If multiple persons detected or suspicious pattern
            if total_persons > 1:
                return {
                    'detected': True,
                    'additional_persons': total_persons - 1,
                    'confidence': min(1.0, total_persons * 0.3)
                }
            
            # Check for rapid successive access attempts (potential tailgating)
            if len(recent_attempts) > 2:
                return {
                    'detected': True,
                    'additional_persons': 0,
                    'confidence': 0.5
                }
            
            return {
                'detected': False,
                'additional_persons': 0,
                'confidence': 0.0
            }
            
        except Exception as e:
            logger.error(f"Error detecting tailgating: {e}")
            return {
                'detected': False,
                'additional_persons': 0,
                'confidence': 0.0
            }
    
    def _log_access_attempt(self, result: Dict[str, Any]):
        """
        Log access attempt to database
        """
        try:
            self.db_client.log_access_attempt(result)
        except Exception as e:
            logger.error(f"Error logging access attempt: {e}")
    
    def get_access_history(self, employee_id: str = None, 
                          start_time: datetime = None, 
                          end_time: datetime = None) -> List[Dict[str, Any]]:
        """
        Get access history with optional filters
        """
        try:
            # Get from MongoDB
            return self.db_client.get_access_history(employee_id, start_time, end_time)
            
        except Exception as e:
            logger.error(f"Error getting access history: {e}")
            return []
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Get overall system status
        """
        try:
            # Get stats from MongoDB
            stats = self.db_client.get_system_stats()
            
            return {
                'database_healthy': self.db_client.health_check(),
                'cameras_active': stats.get('active_cameras', 0),
                'total_cameras': stats.get('total_cameras', 0),
                'total_access_attempts': stats.get('total_access_attempts', 0),
                'successful_access_attempts': stats.get('successful_access_attempts', 0),
                'tailgating_attempts': stats.get('tailgating_attempts', 0),
                'success_rate': stats.get('success_rate', 0.0),
                'last_updated': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {
                'database_healthy': False,
                'cameras_active': 0,
                'total_cameras': 0,
                'total_access_attempts': 0,
                'successful_access_attempts': 0,
                'tailgating_attempts': 0,
                'success_rate': 0,
                'last_updated': datetime.utcnow(),
                'error': str(e)
            }

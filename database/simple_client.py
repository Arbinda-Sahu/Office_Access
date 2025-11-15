"""
Simple in-memory database client for demonstration purposes
"""
import json
import hashlib
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class SimpleDatabaseClient:
    def __init__(self):
        """Initialize simple in-memory database"""
        self.employees = {}
        self.access_logs = []
        self.camera_health = {}
        
    def add_employee(self, employee_data: Dict[str, Any]) -> bool:
        """Add a new employee to the database"""
        try:
            employee_id = employee_data['employee_id']
            employee_data['created_at'] = datetime.utcnow()
            employee_data['updated_at'] = datetime.utcnow()
            
            self.employees[employee_id] = employee_data
            logger.info(f"Employee {employee_id} added successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error adding employee: {e}")
            return False
    
    def get_employee(self, employee_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve employee data by ID"""
        try:
            return self.employees.get(employee_id)
        except Exception as e:
            logger.error(f"Error retrieving employee: {e}")
            return None
    
    def search_employees_by_face(self, face_encoding: bytes) -> List[Dict[str, Any]]:
        """Search for employees by face encoding"""
        try:
            # For simplicity, return all employees
            return list(self.employees.values())
        except Exception as e:
            logger.error(f"Error searching employees by face: {e}")
            return []
    
    def log_access_attempt(self, access_data: Dict[str, Any]) -> bool:
        """Log an access attempt"""
        try:
            access_data['timestamp'] = datetime.utcnow()
            self.access_logs.append(access_data)
            return True
        except Exception as e:
            logger.error(f"Error logging access attempt: {e}")
            return False
    
    def update_camera_health(self, camera_id: str, health_data: Dict[str, Any]) -> bool:
        """Update camera health status"""
        try:
            health_data['camera_id'] = camera_id
            health_data['last_seen'] = datetime.utcnow()
            self.camera_health[camera_id] = health_data
            return True
        except Exception as e:
            logger.error(f"Error updating camera health: {e}")
            return False
    
    def get_camera_health(self, camera_id: str = None) -> List[Dict[str, Any]]:
        """Get camera health status"""
        try:
            if camera_id:
                return [self.camera_health.get(camera_id, {})]
            else:
                return list(self.camera_health.values())
        except Exception as e:
            logger.error(f"Error getting camera health: {e}")
            return []
    
    def health_check(self) -> bool:
        """Check if database is healthy"""
        return True


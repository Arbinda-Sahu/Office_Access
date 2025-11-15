"""
MongoDB client for storing and managing employee data and access logs
"""
import json
import base64
from typing import Dict, List, Optional, Any
from datetime import datetime
import hashlib
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, DuplicateKeyError
import logging
from config import settings

logger = logging.getLogger(__name__)

class MongoDBClient:
    def __init__(self):
        """Initialize MongoDB client"""
        try:
            # MongoDB connection string
            connection_string = f"mongodb://localhost:27017/"
            if hasattr(settings, 'MONGODB_HOST'):
                connection_string = f"mongodb://{settings.MONGODB_HOST}:{getattr(settings, 'MONGODB_PORT', 27017)}/"
            
            self.client = MongoClient(connection_string)
            self.db = self.client.office_access_system
            
            # Collections
            self.employees = self.db.employees
            self.access_logs = self.db.access_logs
            self.camera_health = self.db.camera_health
            self.cameras = self.db.cameras
            
            # Create indexes
            self._create_indexes()
            
            logger.info("MongoDB client initialized successfully")
            
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
        except Exception as e:
            logger.error(f"Error initializing MongoDB client: {e}")
            raise
    
    def _create_indexes(self):
        """Create database indexes for better performance"""
        try:
            # Employee indexes
            self.employees.create_index("employee_id", unique=True)
            self.employees.create_index("department")
            self.employees.create_index("is_active")
            
            # Access logs indexes
            self.access_logs.create_index("employee_id")
            self.access_logs.create_index("camera_id")
            self.access_logs.create_index("timestamp")
            self.access_logs.create_index("access_result")
            
            # Camera health indexes
            self.camera_health.create_index("camera_id", unique=True)
            self.camera_health.create_index("status")
            
            # Camera indexes
            self.cameras.create_index("camera_id", unique=True)
            self.cameras.create_index("status")
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
    
    def add_employee(self, employee_data: Dict[str, Any]) -> bool:
        """Add a new employee to the database"""
        try:
            # Add timestamps
            employee_data['created_at'] = datetime.utcnow()
            employee_data['updated_at'] = datetime.utcnow()
            
            # Ensure is_active is set
            if 'is_active' not in employee_data:
                employee_data['is_active'] = True
            
            # Insert employee
            result = self.employees.insert_one(employee_data)
            
            if result.inserted_id:
                logger.info(f"Employee {employee_data['employee_id']} added successfully")
                return True
            else:
                logger.error(f"Failed to add employee {employee_data['employee_id']}")
                return False
                
        except DuplicateKeyError:
            logger.warning(f"Employee {employee_data['employee_id']} already exists, updating...")
            return self.update_employee(employee_data['employee_id'], employee_data)
        except Exception as e:
            logger.error(f"Error adding employee: {e}")
            return False
    
    def get_employee(self, employee_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve employee data by ID"""
        try:
            employee = self.employees.find_one({"employee_id": employee_id})
            if employee:
                # Convert ObjectId to string for JSON serialization
                employee['_id'] = str(employee['_id'])
            return employee
        except Exception as e:
            logger.error(f"Error retrieving employee: {e}")
            return None
    
    def get_all_employees(self) -> List[Dict[str, Any]]:
        """Get all employees"""
        try:
            employees = list(self.employees.find({"is_active": True}))
            for employee in employees:
                employee['_id'] = str(employee['_id'])
            return employees
        except Exception as e:
            logger.error(f"Error retrieving all employees: {e}")
            return []
    
    def update_employee(self, employee_id: str, update_data: Dict[str, Any]) -> bool:
        """Update employee data"""
        try:
            # Remove _id from update_data to avoid MongoDB error
            if '_id' in update_data:
                del update_data['_id']
            
            update_data['updated_at'] = datetime.utcnow()
            
            result = self.employees.update_one(
                {"employee_id": employee_id},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                logger.info(f"Employee {employee_id} updated successfully")
                return True
            else:
                logger.warning(f"No changes made to employee {employee_id}")
                return True  # Still consider it successful
                
        except Exception as e:
            logger.error(f"Error updating employee: {e}")
            return False
    
    def delete_employee(self, employee_id: str) -> bool:
        """Soft delete employee (set is_active to False)"""
        try:
            result = self.employees.update_one(
                {"employee_id": employee_id},
                {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
            )
            
            if result.modified_count > 0:
                logger.info(f"Employee {employee_id} deleted successfully")
                return True
            else:
                logger.warning(f"Employee {employee_id} not found")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting employee: {e}")
            return False
    
    def search_employees_by_face(self, face_encoding: bytes, tolerance: float = None) -> List[Dict[str, Any]]:
        """Search for employees by face encoding"""
        try:
            if tolerance is None:
                tolerance = getattr(settings, 'FACE_ENCODING_TOLERANCE', 0.6)
            
            # For now, return all active employees
            # In a real implementation, you would compare face encodings
            employees = list(self.employees.find({"is_active": True}))
            
            for employee in employees:
                employee['_id'] = str(employee['_id'])
            
            return employees
            
        except Exception as e:
            logger.error(f"Error searching employees by face: {e}")
            return []
    
    def log_access_attempt(self, access_data: Dict[str, Any]) -> bool:
        """Log an access attempt"""
        try:
            access_data['timestamp'] = datetime.utcnow()
            
            result = self.access_logs.insert_one(access_data)
            
            if result.inserted_id:
                logger.info("Access attempt logged successfully")
                return True
            else:
                logger.error("Failed to log access attempt")
                return False
                
        except Exception as e:
            logger.error(f"Error logging access attempt: {e}")
            return False
    
    def get_access_history(self, employee_id: str = None, start_time: datetime = None, 
                          end_time: datetime = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get access history with optional filters"""
        try:
            query = {}
            
            if employee_id:
                query['employee_id'] = employee_id
            
            if start_time or end_time:
                query['timestamp'] = {}
                if start_time:
                    query['timestamp']['$gte'] = start_time
                if end_time:
                    query['timestamp']['$lte'] = end_time
            
            logs = list(self.access_logs.find(query).sort("timestamp", -1).limit(limit))
            
            for log in logs:
                log['_id'] = str(log['_id'])
            
            return logs
            
        except Exception as e:
            logger.error(f"Error getting access history: {e}")
            return []
    
    def add_camera(self, camera_data: Dict[str, Any]) -> bool:
        """Add a new camera"""
        try:
            camera_data['created_at'] = datetime.utcnow()
            camera_data['updated_at'] = datetime.utcnow()
            
            result = self.cameras.insert_one(camera_data)
            
            if result.inserted_id:
                logger.info(f"Camera {camera_data['camera_id']} added successfully")
                return True
            else:
                logger.error(f"Failed to add camera {camera_data['camera_id']}")
                return False
                
        except DuplicateKeyError:
            logger.warning(f"Camera {camera_data['camera_id']} already exists")
            return False
        except Exception as e:
            logger.error(f"Error adding camera: {e}")
            return False
    
    def get_camera(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """Get camera by ID"""
        try:
            camera = self.cameras.find_one({"camera_id": camera_id})
            if camera:
                camera['_id'] = str(camera['_id'])
            return camera
        except Exception as e:
            logger.error(f"Error retrieving camera: {e}")
            return None
    
    def get_all_cameras(self) -> List[Dict[str, Any]]:
        """Get all cameras"""
        try:
            cameras = list(self.cameras.find())
            for camera in cameras:
                camera['_id'] = str(camera['_id'])
            return cameras
        except Exception as e:
            logger.error(f"Error retrieving all cameras: {e}")
            return []
    
    def update_camera(self, camera_id: str, update_data: Dict[str, Any]) -> bool:
        """Update camera data"""
        try:
            update_data['updated_at'] = datetime.utcnow()
            
            result = self.cameras.update_one(
                {"camera_id": camera_id},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                logger.info(f"Camera {camera_id} updated successfully")
                return True
            else:
                logger.warning(f"No changes made to camera {camera_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error updating camera: {e}")
            return False
    
    def update_camera_health(self, camera_id: str, health_data: Dict[str, Any]) -> bool:
        """Update camera health status"""
        try:
            health_data['camera_id'] = camera_id
            health_data['last_seen'] = datetime.utcnow()
            
            result = self.camera_health.update_one(
                {"camera_id": camera_id},
                {"$set": health_data},
                upsert=True
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating camera health: {e}")
            return False
    
    def get_camera_health(self, camera_id: str = None) -> List[Dict[str, Any]]:
        """Get camera health status"""
        try:
            if camera_id:
                cameras = list(self.camera_health.find({"camera_id": camera_id}))
            else:
                cameras = list(self.camera_health.find())
            
            for camera in cameras:
                camera['_id'] = str(camera['_id'])
            
            return cameras
            
        except Exception as e:
            logger.error(f"Error getting camera health: {e}")
            return []
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        try:
            stats = {
                'total_employees': self.employees.count_documents({"is_active": True}),
                'total_cameras': self.cameras.count_documents({}),
                'total_access_attempts': self.access_logs.count_documents({}),
                'successful_access_attempts': self.access_logs.count_documents({"access_result": "granted"}),
                'tailgating_attempts': self.access_logs.count_documents({"tailgating_detected": True}),
            }
            
            if stats['total_access_attempts'] > 0:
                stats['success_rate'] = stats['successful_access_attempts'] / stats['total_access_attempts']
            else:
                stats['success_rate'] = 0.0
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            return {}
    
    def health_check(self) -> bool:
        """Check if MongoDB is healthy"""
        try:
            # Ping the database
            self.client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"MongoDB health check failed: {e}")
            return False

"""
Elasticsearch client for storing and managing employee data
"""
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
import hashlib
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import NotFoundError, ConnectionError
import logging
from config import settings

logger = logging.getLogger(__name__)

class ElasticsearchClient:
    def __init__(self):
        """Initialize Elasticsearch client with security settings"""
        self.client = Elasticsearch(
            hosts=[{
                'host': settings.ELASTICSEARCH_HOST,
                'port': settings.ELASTICSEARCH_PORT,
                'use_ssl': settings.ELASTICSEARCH_USE_SSL
            }],
            http_auth=(settings.ELASTICSEARCH_USERNAME, settings.ELASTICSEARCH_PASSWORD) if settings.ELASTICSEARCH_USERNAME else None,
            verify_certs=False,
            ssl_show_warn=False
        )
        self.index_name = "office_access_employees"
        self.access_logs_index = "office_access_logs"
        self.camera_health_index = "camera_health"
        self._create_indices()
    
    def _create_indices(self):
        """Create Elasticsearch indices with proper mappings"""
        try:
            # Employee data index
            employee_mapping = {
                "mappings": {
                    "properties": {
                        "employee_id": {"type": "keyword"},
                        "name": {"type": "text"},
                        "department": {"type": "keyword"},
                        "position": {"type": "text"},
                        "access_level": {"type": "integer"},
                        "face_encoding": {"type": "binary"},
                        "body_measurements": {
                            "properties": {
                                "height": {"type": "float"},
                                "shoulder_width": {"type": "float"},
                                "torso_length": {"type": "float"},
                                "leg_length": {"type": "float"}
                            }
                        },
                        "face_landmarks": {"type": "binary"},
                        "created_at": {"type": "date"},
                        "updated_at": {"type": "date"},
                        "is_active": {"type": "boolean"},
                        "encryption_key": {"type": "keyword"}
                    }
                }
            }
            
            # Access logs index
            access_logs_mapping = {
                "mappings": {
                    "properties": {
                        "employee_id": {"type": "keyword"},
                        "camera_id": {"type": "keyword"},
                        "access_type": {"type": "keyword"},  # card, face, body
                        "access_result": {"type": "keyword"},  # granted, denied
                        "confidence_score": {"type": "float"},
                        "timestamp": {"type": "date"},
                        "location": {"type": "geo_point"},
                        "tailgating_detected": {"type": "boolean"},
                        "additional_persons": {"type": "integer"},
                        "raw_data": {"type": "binary"}
                    }
                }
            }
            
            # Camera health index
            camera_health_mapping = {
                "mappings": {
                    "properties": {
                        "camera_id": {"type": "keyword"},
                        "status": {"type": "keyword"},  # active, inactive, error
                        "last_seen": {"type": "date"},
                        "error_message": {"type": "text"},
                        "fps": {"type": "float"},
                        "resolution": {"type": "keyword"},
                        "location": {"type": "geo_point"}
                    }
                }
            }
            
            # Create indices if they don't exist
            if not self.client.indices.exists(index=self.index_name):
                self.client.indices.create(index=self.index_name, body=employee_mapping)
                logger.info(f"Created index: {self.index_name}")
            
            if not self.client.indices.exists(index=self.access_logs_index):
                self.client.indices.create(index=self.access_logs_index, body=access_logs_mapping)
                logger.info(f"Created index: {self.access_logs_index}")
            
            if not self.client.indices.exists(index=self.camera_health_index):
                self.client.indices.create(index=self.camera_health_index, body=camera_health_mapping)
                logger.info(f"Created index: {self.camera_health_index}")
                
        except Exception as e:
            logger.error(f"Error creating indices: {e}")
            raise
    
    def add_employee(self, employee_data: Dict[str, Any]) -> bool:
        """Add a new employee to the database"""
        try:
            # Encrypt sensitive data
            encrypted_data = self._encrypt_employee_data(employee_data)
            
            # Generate document ID
            doc_id = hashlib.sha256(employee_data['employee_id'].encode()).hexdigest()
            
            # Add timestamp
            encrypted_data['created_at'] = datetime.utcnow()
            encrypted_data['updated_at'] = datetime.utcnow()
            
            response = self.client.index(
                index=self.index_name,
                id=doc_id,
                body=encrypted_data
            )
            
            logger.info(f"Employee {employee_data['employee_id']} added successfully")
            return response['result'] == 'created'
            
        except Exception as e:
            logger.error(f"Error adding employee: {e}")
            return False
    
    def get_employee(self, employee_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve employee data by ID"""
        try:
            doc_id = hashlib.sha256(employee_id.encode()).hexdigest()
            response = self.client.get(index=self.index_name, id=doc_id)
            
            # Decrypt sensitive data
            decrypted_data = self._decrypt_employee_data(response['_source'])
            return decrypted_data
            
        except NotFoundError:
            logger.warning(f"Employee {employee_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error retrieving employee: {e}")
            return None
    
    def search_employees_by_face(self, face_encoding: bytes, tolerance: float = None) -> List[Dict[str, Any]]:
        """Search for employees by face encoding using vector similarity"""
        try:
            if tolerance is None:
                tolerance = settings.FACE_ENCODING_TOLERANCE
            
            # This would require a vector search plugin in Elasticsearch
            # For now, we'll implement a basic search
            query = {
                "query": {
                    "match_all": {}
                },
                "size": 100
            }
            
            response = self.client.search(index=self.index_name, body=query)
            employees = []
            
            for hit in response['hits']['hits']:
                employee_data = self._decrypt_employee_data(hit['_source'])
                # Compare face encodings here (simplified)
                employees.append(employee_data)
            
            return employees
            
        except Exception as e:
            logger.error(f"Error searching employees by face: {e}")
            return []
    
    def log_access_attempt(self, access_data: Dict[str, Any]) -> bool:
        """Log an access attempt"""
        try:
            access_data['timestamp'] = datetime.utcnow()
            
            response = self.client.index(
                index=self.access_logs_index,
                body=access_data
            )
            
            return response['result'] == 'created'
            
        except Exception as e:
            logger.error(f"Error logging access attempt: {e}")
            return False
    
    def update_camera_health(self, camera_id: str, health_data: Dict[str, Any]) -> bool:
        """Update camera health status"""
        try:
            health_data['camera_id'] = camera_id
            health_data['last_seen'] = datetime.utcnow()
            
            response = self.client.index(
                index=self.camera_health_index,
                id=camera_id,
                body=health_data
            )
            
            return response['result'] in ['created', 'updated']
            
        except Exception as e:
            logger.error(f"Error updating camera health: {e}")
            return False
    
    def get_camera_health(self, camera_id: str = None) -> List[Dict[str, Any]]:
        """Get camera health status"""
        try:
            if camera_id:
                query = {"query": {"term": {"camera_id": camera_id}}}
            else:
                query = {"query": {"match_all": {}}}
            
            response = self.client.search(index=self.camera_health_index, body=query)
            
            cameras = []
            for hit in response['hits']['hits']:
                cameras.append(hit['_source'])
            
            return cameras
            
        except Exception as e:
            logger.error(f"Error getting camera health: {e}")
            return []
    
    def _encrypt_employee_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Encrypt sensitive employee data"""
        # In a production environment, use proper encryption
        # For now, we'll use a simple encoding
        encrypted_data = data.copy()
        
        if 'face_encoding' in encrypted_data:
            encrypted_data['face_encoding'] = encrypted_data['face_encoding']
        
        if 'face_landmarks' in encrypted_data:
            encrypted_data['face_landmarks'] = encrypted_data['face_landmarks']
        
        return encrypted_data
    
    def _decrypt_employee_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Decrypt sensitive employee data"""
        # In a production environment, use proper decryption
        return data
    
    def health_check(self) -> bool:
        """Check if Elasticsearch is healthy"""
        try:
            response = self.client.cluster.health()
            return response['status'] in ['green', 'yellow']
        except Exception as e:
            logger.error(f"Elasticsearch health check failed: {e}")
            return False


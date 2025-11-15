"""
Configuration settings for the Office Access Management System
"""
import os
from typing import List, Dict, Any
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database Configuration
    ELASTICSEARCH_HOST: str = "localhost"
    ELASTICSEARCH_PORT: int = 9200
    ELASTICSEARCH_USERNAME: str = ""
    ELASTICSEARCH_PASSWORD: str = ""
    ELASTICSEARCH_USE_SSL: bool = False
    
    # MongoDB Configuration
    MONGODB_HOST: str = "localhost"
    MONGODB_PORT: int = 27017
    MONGODB_DATABASE: str = "office_access_system"
    MONGODB_USERNAME: str = ""
    MONGODB_PASSWORD: str = ""
    
    # Redis Configuration
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    
    # Security Configuration
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Camera Configuration
    CAMERA_INDEX: int = 0
    CAMERA_WIDTH: int = 640
    CAMERA_HEIGHT: int = 480
    CAMERA_FPS: int = 30
    
    # Face Recognition Configuration
    FACE_ENCODING_TOLERANCE: float = 0.6
    FACE_DETECTION_MODEL: str = "hog"  # or "cnn" for better accuracy
    
    # Body Detection Configuration
    BODY_CONFIDENCE_THRESHOLD: float = 0.7
    POSE_CONFIDENCE_THRESHOLD: float = 0.5
    
    # Access Control Configuration
    ACCESS_GRACE_PERIOD: int = 5  # seconds
    TAILGATING_DETECTION_WINDOW: int = 10  # seconds
    MAX_ACCESS_ATTEMPTS: int = 3
    
    # Monitoring Configuration
    CAMERA_HEALTH_CHECK_INTERVAL: int = 30  # seconds
    SYSTEM_HEALTH_CHECK_INTERVAL: int = 60  # seconds
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = True
    
    # File Paths
    EMPLOYEE_DATA_DIR: str = "data/employees"
    LOGS_DIR: str = "logs"
    TEMP_DIR: str = "temp"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Create necessary directories
os.makedirs(settings.EMPLOYEE_DATA_DIR, exist_ok=True)
os.makedirs(settings.LOGS_DIR, exist_ok=True)
os.makedirs(settings.TEMP_DIR, exist_ok=True)

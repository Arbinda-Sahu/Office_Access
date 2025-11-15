"""
Camera management system with health monitoring and auto-reporting
"""
import cv2
import time
import threading
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import psutil
import requests
from dataclasses import dataclass

from database.simple_client import SimpleDatabaseClient
from config import settings

logger = logging.getLogger(__name__)

class CameraStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    MAINTENANCE = "maintenance"

@dataclass
class CameraInfo:
    camera_id: str
    name: str
    location: tuple  # (lat, lon)
    ip_address: str
    port: int
    resolution: tuple  # (width, height)
    fps: int
    status: CameraStatus
    last_seen: datetime
    error_count: int
    error_message: str

class CameraManager:
    def __init__(self):
        """Initialize camera management system"""
        self.db_client = SimpleDatabaseClient()
        self.cameras: Dict[str, CameraInfo] = {}
        self.camera_threads: Dict[str, threading.Thread] = {}
        self.running = False
        self.health_check_interval = settings.CAMERA_HEALTH_CHECK_INTERVAL
        
        # Camera callbacks
        self.frame_callbacks: List[Callable] = []
        self.error_callbacks: List[Callable] = []
        
        # Threading locks
        self.camera_lock = threading.Lock()
        
    def add_camera(self, camera_info: CameraInfo) -> bool:
        """
        Add a new camera to the system
        """
        try:
            with self.camera_lock:
                self.cameras[camera_info.camera_id] = camera_info
                
                # Update database
                self.db_client.update_camera_health(camera_info.camera_id, {
                    'status': camera_info.status.value,
                    'location': {
                        'lat': camera_info.location[0],
                        'lon': camera_info.location[1]
                    },
                    'resolution': f"{camera_info.resolution[0]}x{camera_info.resolution[1]}",
                    'fps': camera_info.fps,
                    'ip_address': camera_info.ip_address,
                    'port': camera_info.port
                })
                
                logger.info(f"Camera {camera_info.camera_id} added successfully")
                return True
                
        except Exception as e:
            logger.error(f"Error adding camera {camera_info.camera_id}: {e}")
            return False
    
    def remove_camera(self, camera_id: str) -> bool:
        """
        Remove a camera from the system
        """
        try:
            with self.camera_lock:
                if camera_id in self.cameras:
                    # Stop camera thread if running
                    if camera_id in self.camera_threads:
                        self.camera_threads[camera_id].join(timeout=5)
                        del self.camera_threads[camera_id]
                    
                    del self.cameras[camera_id]
                    logger.info(f"Camera {camera_id} removed successfully")
                    return True
                else:
                    logger.warning(f"Camera {camera_id} not found")
                    return False
                    
        except Exception as e:
            logger.error(f"Error removing camera {camera_id}: {e}")
            return False
    
    def start_camera(self, camera_id: str) -> bool:
        """
        Start capturing from a camera
        """
        try:
            with self.camera_lock:
                if camera_id not in self.cameras:
                    logger.error(f"Camera {camera_id} not found")
                    return False
                
                camera_info = self.cameras[camera_id]
                
                # Create camera thread
                thread = threading.Thread(
                    target=self._camera_worker,
                    args=(camera_id,),
                    daemon=True
                )
                
                self.camera_threads[camera_id] = thread
                thread.start()
                
                # Update status
                camera_info.status = CameraStatus.ACTIVE
                camera_info.last_seen = datetime.utcnow()
                
                logger.info(f"Camera {camera_id} started successfully")
                return True
                
        except Exception as e:
            logger.error(f"Error starting camera {camera_id}: {e}")
            return False
    
    def stop_camera(self, camera_id: str) -> bool:
        """
        Stop capturing from a camera
        """
        try:
            with self.camera_lock:
                if camera_id in self.camera_threads:
                    self.camera_threads[camera_id].join(timeout=5)
                    del self.camera_threads[camera_id]
                
                if camera_id in self.cameras:
                    self.cameras[camera_id].status = CameraStatus.INACTIVE
                
                logger.info(f"Camera {camera_id} stopped successfully")
                return True
                
        except Exception as e:
            logger.error(f"Error stopping camera {camera_id}: {e}")
            return False
    
    def start_all_cameras(self) -> bool:
        """
        Start all cameras
        """
        try:
            success_count = 0
            for camera_id in self.cameras:
                if self.start_camera(camera_id):
                    success_count += 1
            
            logger.info(f"Started {success_count}/{len(self.cameras)} cameras")
            return success_count > 0
            
        except Exception as e:
            logger.error(f"Error starting all cameras: {e}")
            return False
    
    def stop_all_cameras(self) -> bool:
        """
        Stop all cameras
        """
        try:
            success_count = 0
            for camera_id in list(self.camera_threads.keys()):
                if self.stop_camera(camera_id):
                    success_count += 1
            
            logger.info(f"Stopped {success_count} cameras")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping all cameras: {e}")
            return False
    
    def _camera_worker(self, camera_id: str):
        """
        Worker thread for camera capture
        """
        try:
            camera_info = self.cameras[camera_id]
            
            # Initialize camera - support both local and IP cameras
            cap = None
            
            # Check if it's a local camera (camera index)
            if camera_info.ip_address.isdigit():
                camera_index = int(camera_info.ip_address)
                cap = cv2.VideoCapture(camera_index)
                logger.info(f"Trying to open local camera with index {camera_index}")
            else:
                # Try IP camera first
                cap = cv2.VideoCapture(camera_info.ip_address)
                if not cap.isOpened():
                    # Try with port
                    cap = cv2.VideoCapture(f"http://{camera_info.ip_address}:{camera_info.port}/video")
            
            if not cap.isOpened():
                raise Exception(f"Could not open camera {camera_id}")
            
            # Set camera properties
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, camera_info.resolution[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, camera_info.resolution[1])
            cap.set(cv2.CAP_PROP_FPS, camera_info.fps)
            
            frame_count = 0
            last_health_check = time.time()
            
            while self.running and camera_id in self.camera_threads:
                ret, frame = cap.read()
                
                if not ret:
                    logger.warning(f"Failed to read frame from camera {camera_id}")
                    self._handle_camera_error(camera_id, "Frame read failed")
                    time.sleep(1)
                    continue
                
                frame_count += 1
                
                # Update last seen
                with self.camera_lock:
                    if camera_id in self.cameras:
                        self.cameras[camera_id].last_seen = datetime.utcnow()
                        self.cameras[camera_id].error_count = 0
                        self.cameras[camera_id].error_message = ""
                
                # Notify frame callbacks
                for callback in self.frame_callbacks:
                    try:
                        callback(camera_id, frame)
                    except Exception as e:
                        logger.error(f"Error in frame callback: {e}")
                
                # Health check
                current_time = time.time()
                if current_time - last_health_check >= self.health_check_interval:
                    self._perform_health_check(camera_id, cap)
                    last_health_check = current_time
                
                # Control frame rate
                time.sleep(1.0 / camera_info.fps)
            
            cap.release()
            logger.info(f"Camera {camera_id} worker stopped")
            
        except Exception as e:
            logger.error(f"Camera {camera_id} worker error: {e}")
            self._handle_camera_error(camera_id, str(e))
    
    def _perform_health_check(self, camera_id: str, cap: cv2.VideoCapture):
        """
        Perform health check on camera
        """
        try:
            # Check if camera is still working
            ret, frame = cap.read()
            if not ret:
                self._handle_camera_error(camera_id, "Health check failed - no frame")
                return
            
            # Check system resources
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            
            # Update camera health in database
            health_data = {
                'status': 'active',
                'fps': cap.get(cv2.CAP_PROP_FPS),
                'resolution': f"{int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}",
                'system_cpu': cpu_percent,
                'system_memory': memory_percent,
                'last_seen': datetime.utcnow()
            }
            
            self.db_client.update_camera_health(camera_id, health_data)
            
        except Exception as e:
            logger.error(f"Health check failed for camera {camera_id}: {e}")
            self._handle_camera_error(camera_id, f"Health check error: {e}")
    
    def _handle_camera_error(self, camera_id: str, error_message: str):
        """
        Handle camera errors
        """
        try:
            with self.camera_lock:
                if camera_id in self.cameras:
                    camera_info = self.cameras[camera_id]
                    camera_info.error_count += 1
                    camera_info.error_message = error_message
                    camera_info.status = CameraStatus.ERROR
                    
                    # Update database
                    self.db_client.update_camera_health(camera_id, {
                        'status': 'error',
                        'error_message': error_message,
                        'error_count': camera_info.error_count,
                        'last_seen': datetime.utcnow()
                    })
                    
                    # Notify error callbacks
                    for callback in self.error_callbacks:
                        try:
                            callback(camera_id, error_message)
                        except Exception as e:
                            logger.error(f"Error in error callback: {e}")
                    
                    # Auto-report if error count exceeds threshold
                    if camera_info.error_count >= 5:
                        self._auto_report_camera_issue(camera_id, error_message)
            
        except Exception as e:
            logger.error(f"Error handling camera error: {e}")
    
    def _auto_report_camera_issue(self, camera_id: str, error_message: str):
        """
        Automatically report camera issues for maintenance
        """
        try:
            # In a real implementation, this would send notifications
            # to maintenance team or create tickets
            
            logger.warning(f"AUTO-REPORT: Camera {camera_id} needs maintenance - {error_message}")
            
            # Update database with maintenance request
            self.db_client.update_camera_health(camera_id, {
                'status': 'maintenance',
                'maintenance_requested': True,
                'maintenance_reason': error_message,
                'maintenance_requested_at': datetime.utcnow()
            })
            
            # Here you could integrate with:
            # - Email notifications
            # - Slack/Discord webhooks
            # - Ticketing systems (Jira, ServiceNow)
            # - SMS alerts
            
        except Exception as e:
            logger.error(f"Error auto-reporting camera issue: {e}")
    
    def get_camera_status(self, camera_id: str = None) -> Dict[str, Any]:
        """
        Get camera status information
        """
        try:
            with self.camera_lock:
                if camera_id:
                    if camera_id in self.cameras:
                        camera_info = self.cameras[camera_id]
                        return {
                            'camera_id': camera_id,
                            'name': camera_info.name,
                            'status': camera_info.status.value,
                            'last_seen': camera_info.last_seen,
                            'error_count': camera_info.error_count,
                            'error_message': camera_info.error_message,
                            'location': camera_info.location,
                            'resolution': camera_info.resolution,
                            'fps': camera_info.fps
                        }
                    else:
                        return None
                else:
                    # Return all cameras
                    return {
                        camera_id: {
                            'camera_id': camera_id,
                            'name': info.name,
                            'status': info.status.value,
                            'last_seen': info.last_seen,
                            'error_count': info.error_count,
                            'error_message': info.error_message,
                            'location': info.location,
                            'resolution': info.resolution,
                            'fps': info.fps
                        }
                        for camera_id, info in self.cameras.items()
                    }
                    
        except Exception as e:
            logger.error(f"Error getting camera status: {e}")
            return {}
    
    def add_frame_callback(self, callback: Callable):
        """
        Add callback for frame processing
        """
        self.frame_callbacks.append(callback)
    
    def add_error_callback(self, callback: Callable):
        """
        Add callback for error handling
        """
        self.error_callbacks.append(callback)
    
    def start_system(self):
        """
        Start the camera management system
        """
        try:
            self.running = True
            self.start_all_cameras()
            logger.info("Camera management system started")
            
        except Exception as e:
            logger.error(f"Error starting camera system: {e}")
            raise
    
    def stop_system(self):
        """
        Stop the camera management system
        """
        try:
            self.running = False
            self.stop_all_cameras()
            logger.info("Camera management system stopped")
            
        except Exception as e:
            logger.error(f"Error stopping camera system: {e}")
            raise
    
    def get_system_health(self) -> Dict[str, Any]:
        """
        Get overall system health
        """
        try:
            with self.camera_lock:
                total_cameras = len(self.cameras)
                active_cameras = len([c for c in self.cameras.values() if c.status == CameraStatus.ACTIVE])
                error_cameras = len([c for c in self.cameras.values() if c.status == CameraStatus.ERROR])
                maintenance_cameras = len([c for c in self.cameras.values() if c.status == CameraStatus.MAINTENANCE])
                
                return {
                    'total_cameras': total_cameras,
                    'active_cameras': active_cameras,
                    'error_cameras': error_cameras,
                    'maintenance_cameras': maintenance_cameras,
                    'health_percentage': (active_cameras / total_cameras * 100) if total_cameras > 0 else 0,
                    'last_updated': datetime.utcnow()
                }
                
        except Exception as e:
            logger.error(f"Error getting system health: {e}")
            return {
                'total_cameras': 0,
                'active_cameras': 0,
                'error_cameras': 0,
                'maintenance_cameras': 0,
                'health_percentage': 0,
                'last_updated': datetime.utcnow(),
                'error': str(e)
            }

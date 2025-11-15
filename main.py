"""
Main application entry point for Office Access Management System
"""
import asyncio
import logging
import signal
import sys
from typing import Optional
import uvicorn
from contextlib import asynccontextmanager

from camera.camera_manager import CameraManager
from access_control.access_manager import AccessManager
from database.mongodb_client import MongoDBClient
from config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'{settings.LOGS_DIR}/office_access.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class OfficeAccessSystem:
    def __init__(self):
        """Initialize the office access management system"""
        self.camera_manager = CameraManager()
        self.access_manager = AccessManager()
        self.db_client = MongoDBClient()
        self.running = False
        
    async def start(self):
        """Start the system"""
        try:
            logger.info("Starting Office Access Management System...")
            
            # Check database health
            if not self.db_client.health_check():
                logger.error("Database is not healthy. Please check Elasticsearch connection.")
                return False
            
            # Set up camera frame callback
            self.camera_manager.add_frame_callback(self._process_camera_frame)
            self.camera_manager.add_error_callback(self._handle_camera_error)
            
            # Start camera system
            self.camera_manager.start_system()
            
            self.running = True
            logger.info("Office Access Management System started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error starting system: {e}")
            return False
    
    async def stop(self):
        """Stop the system"""
        try:
            logger.info("Stopping Office Access Management System...")
            
            self.running = False
            self.camera_manager.stop_system()
            
            logger.info("Office Access Management System stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping system: {e}")
    
    def _process_camera_frame(self, camera_id: str, frame):
        """
        Process camera frame for access control
        """
        try:
            if not self.running:
                return
            
            # Process access attempt (no card data for now)
            result = self.access_manager.process_access_attempt(
                camera_id=camera_id,
                frame=frame,
                card_data=None
            )
            
            # Log result
            if result['access_result'] == 'granted':
                logger.info(f"Access granted for employee {result.get('employee_id', 'Unknown')} via camera {camera_id}")
            elif result['access_result'] == 'denied':
                logger.warning(f"Access denied via camera {camera_id}: {result.get('error_message', 'Unknown reason')}")
            
            if result['tailgating_detected']:
                logger.warning(f"Tailgating detected on camera {camera_id} with {result['additional_persons']} additional persons")
                
        except Exception as e:
            logger.error(f"Error processing camera frame: {e}")
    
    def _handle_camera_error(self, camera_id: str, error_message: str):
        """
        Handle camera errors
        """
        logger.error(f"Camera {camera_id} error: {error_message}")

# Global system instance
system: Optional[OfficeAccessSystem] = None

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down...")
    if system:
        asyncio.create_task(system.stop())
    sys.exit(0)

@asynccontextmanager
async def lifespan(app):
    """Application lifespan manager"""
    global system
    
    # Startup
    system = OfficeAccessSystem()
    success = await system.start()
    
    if not success:
        logger.error("Failed to start system")
        raise RuntimeError("System startup failed")
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    yield
    
    # Shutdown
    if system:
        await system.stop()

def main():
    """Main entry point"""
    try:
        # Import here to avoid circular imports
        from api.main import app
        
        # Add lifespan to the app
        app.router.lifespan_context = lifespan
        
        # Start the API server
        uvicorn.run(
            app,
            host=settings.API_HOST,
            port=settings.API_PORT,
            log_level="info",
            access_log=True
        )
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

# Office Access Management System

An intelligent office access management system using AI-powered object detection for accurate employee identification. The system uses face detection and body dimensions to ensure secure access to office premises, with automatic tailgating detection and camera health monitoring.

## Features

### Core Features
- **AI-Powered Employee Identification**: Uses face detection and body dimension analysis for accurate employee recognition
- **Dual Access Methods**: Supports both card-based and biometric-only access
- **Tailgating Detection**: Automatically detects and reports unauthorized persons following authorized employees
- **Multi-Camera Support**: Manages multiple cameras with interlinked data collection
- **Real-time Monitoring**: Live camera feeds and access logs with web-based dashboard

### Security Features
- **Encrypted Data Storage**: All sensitive data is encrypted before storage
- **Elasticsearch Database**: Scalable, secure database with automatic scaling
- **Access Control Levels**: Configurable access levels for different employee types
- **Audit Logging**: Comprehensive logging of all access attempts and system events

### Monitoring & Maintenance
- **Camera Health Monitoring**: Automatic detection of malfunctioning cameras
- **Auto-Reporting**: Automatic generation of maintenance requests for failed cameras
- **System Health Dashboard**: Real-time system status and performance metrics
- **Scalable Architecture**: Designed to handle multiple cameras and high access volumes

## Technology Stack

- **Backend**: Python 3.8+, FastAPI
- **AI/ML**: OpenCV, face_recognition, MediaPipe
- **Database**: Elasticsearch 8.x
- **Frontend**: HTML5, Bootstrap 5, JavaScript
- **Security**: Cryptography, JWT tokens
- **Monitoring**: Custom health checks, logging

## Installation

### Prerequisites

1. **Python 3.8+**
2. **Elasticsearch 8.x**
3. **Redis** (optional, for caching)
4. **Webcam or IP cameras**

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd office-access
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Elasticsearch**
   ```bash
   # Download and install Elasticsearch 8.x
   # Start Elasticsearch service
   # Default: http://localhost:9200
   ```

4. **Configure environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

5. **Create necessary directories**
   ```bash
   mkdir -p data/employees logs temp
   ```

6. **Run the application**
   ```bash
   python main.py
   ```

## Configuration

### Environment Variables

Key configuration options in `.env`:

```env
# Database
ELASTICSEARCH_HOST=localhost
ELASTICSEARCH_PORT=9200

# Security
SECRET_KEY=your-secret-key-change-in-production

# Camera Settings
CAMERA_WIDTH=640
CAMERA_HEIGHT=480
CAMERA_FPS=30

# AI Settings
FACE_ENCODING_TOLERANCE=0.6
BODY_CONFIDENCE_THRESHOLD=0.7
```

### Camera Configuration

The system supports both USB webcams and IP cameras:

- **USB Cameras**: Use camera index (0, 1, 2, etc.)
- **IP Cameras**: Use RTSP or HTTP stream URLs

## Usage

### Web Interface

1. **Access the dashboard**: Open `http://localhost:8000` in your browser
2. **Add cameras**: Use the camera management section to add and configure cameras
3. **Add employees**: Register employees with their biometric data
4. **Monitor access**: View real-time access logs and system status

### API Endpoints

#### Employee Management
- `POST /employees` - Create new employee
- `GET /employees/{employee_id}` - Get employee details
- `PUT /employees/{employee_id}` - Update employee
- `DELETE /employees/{employee_id}` - Delete employee

#### Camera Management
- `POST /cameras` - Add new camera
- `GET /cameras` - List all cameras
- `POST /cameras/{camera_id}/start` - Start camera
- `POST /cameras/{camera_id}/stop` - Stop camera

#### Access Control
- `POST /access/attempt` - Process access attempt
- `GET /access/history` - Get access logs

#### System Status
- `GET /health` - System health check
- `GET /status` - Detailed system status
- `GET /cameras/health` - Camera health status

### Adding Employees

1. **Via Web Interface**:
   - Go to Employees section
   - Click "Add Employee"
   - Fill in employee details
   - System will capture biometric data on first access

2. **Via API**:
   ```bash
   curl -X POST "http://localhost:8000/employees" \
        -H "Content-Type: application/json" \
        -d '{
          "employee_id": "EMP001",
          "name": "John Doe",
          "department": "IT",
          "position": "Developer",
          "access_level": 2
        }'
   ```

### Adding Cameras

1. **Via Web Interface**:
   - Go to Cameras section
   - Click "Add Camera"
   - Enter camera details (IP, port, resolution)

2. **Via API**:
   ```bash
   curl -X POST "http://localhost:8000/cameras" \
        -H "Content-Type: application/json" \
        -d '{
          "camera_id": "CAM001",
          "name": "Main Entrance",
          "location": [40.7128, -74.0060],
          "ip_address": "192.168.1.100",
          "port": 8080,
          "resolution": [640, 480],
          "fps": 30
        }'
   ```

## System Architecture

### Components

1. **Face Detection System** (`ai/face_detection.py`)
   - OpenCV-based face detection
   - face_recognition library for encoding
   - Facial landmark extraction

2. **Body Detection System** (`ai/body_detection.py`)
   - MediaPipe pose estimation
   - Body measurement calculation
   - Multi-person detection

3. **Access Control Manager** (`access_control/access_manager.py`)
   - Card and biometric verification
   - Tailgating detection
   - Access decision logic

4. **Camera Manager** (`camera/camera_manager.py`)
   - Multi-camera support
   - Health monitoring
   - Auto-reporting

5. **Database Client** (`database/elasticsearch_client.py`)
   - Encrypted data storage
   - Scalable indexing
   - Search capabilities

6. **REST API** (`api/main.py`)
   - FastAPI-based endpoints
   - Authentication
   - Real-time data

### Data Flow

1. **Camera Capture**: Cameras capture video frames
2. **AI Processing**: Face and body detection algorithms process frames
3. **Access Decision**: System determines access based on biometrics/card
4. **Logging**: All attempts are logged to Elasticsearch
5. **Monitoring**: System health and camera status are monitored
6. **Alerting**: Issues are automatically reported

## Security Considerations

### Data Protection
- All biometric data is encrypted before storage
- Face encodings are stored as binary data
- Body measurements are normalized and encrypted
- Access logs are securely stored with timestamps

### Access Control
- JWT-based authentication for API access
- Role-based access control for different user types
- Secure communication over HTTPS (in production)

### Privacy
- Biometric data is only used for access control
- Data retention policies can be configured
- Audit trails for all data access

## Troubleshooting

### Common Issues

1. **Camera not detected**:
   - Check camera permissions
   - Verify camera index in configuration
   - Test with OpenCV directly

2. **Face recognition not working**:
   - Ensure good lighting conditions
   - Check face detection model settings
   - Verify face encoding tolerance

3. **Database connection issues**:
   - Check Elasticsearch is running
   - Verify connection settings
   - Check firewall rules

4. **Performance issues**:
   - Reduce camera resolution/FPS
   - Increase face encoding tolerance
   - Check system resources

### Logs

System logs are stored in the `logs/` directory:
- `office_access.log` - Main application logs
- Camera-specific logs for debugging

### Health Checks

- **System Health**: `GET /health`
- **Database Health**: Check Elasticsearch cluster status
- **Camera Health**: Monitor camera status in dashboard

## Development

### Project Structure

```
office-access/
├── ai/                     # AI/ML components
│   ├── face_detection.py
│   └── body_detection.py
├── access_control/         # Access control logic
│   └── access_manager.py
├── camera/                 # Camera management
│   └── camera_manager.py
├── database/               # Database client
│   └── elasticsearch_client.py
├── api/                    # REST API
│   └── main.py
├── web_interface/          # Frontend
│   ├── index.html
│   └── app.js
├── config.py              # Configuration
├── main.py                # Application entry point
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### Testing

Run tests with:
```bash
pytest tests/
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review the logs for error details

## Roadmap

### Planned Features
- Mobile app for employee management
- Advanced analytics and reporting
- Integration with HR systems
- Cloud deployment options
- Machine learning model improvements
- Multi-language support

### Performance Improvements
- GPU acceleration for AI processing
- Distributed camera processing
- Advanced caching strategies
- Database optimization

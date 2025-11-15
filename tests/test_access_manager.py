"""
Tests for access control manager
"""
import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from access_control.access_manager import AccessManager, AccessType, AccessResult, TailgatingStatus

class TestAccessManager:
    def setup_method(self):
        """Set up test fixtures"""
        with patch('access_control.access_manager.ElasticsearchClient'), \
             patch('access_control.access_manager.FaceDetectionSystem'), \
             patch('access_control.access_manager.BodyDetectionSystem'):
            self.access_manager = AccessManager()
    
    def test_initialization(self):
        """Test access manager initialization"""
        assert self.access_manager.tailgating_detection_window == 10
        assert self.access_manager.access_grace_period == 5
        assert len(self.access_manager.access_history) == 0
        assert len(self.access_manager.active_access_attempts) == 0
    
    def test_process_card_access_valid(self):
        """Test processing valid card access"""
        with patch.object(self.access_manager, '_validate_card_data') as mock_validate, \
             patch.object(self.access_manager.db_client, 'get_employee') as mock_get_employee:
            
            mock_validate.return_value = "EMP001"
            mock_get_employee.return_value = {
                'employee_id': 'EMP001',
                'is_active': True,
                'access_level': 2
            }
            
            result = self.access_manager._process_card_access("CARD123")
            
            assert result['success'] is True
            assert result['employee_id'] == "EMP001"
            assert result['access_level'] == 2
    
    def test_process_card_access_invalid_card(self):
        """Test processing invalid card access"""
        with patch.object(self.access_manager, '_validate_card_data') as mock_validate:
            mock_validate.return_value = None
            
            result = self.access_manager._process_card_access("INVALID")
            
            assert result['success'] is False
            assert result['employee_id'] is None
    
    def test_process_card_access_inactive_employee(self):
        """Test processing card access for inactive employee"""
        with patch.object(self.access_manager, '_validate_card_data') as mock_validate, \
             patch.object(self.access_manager.db_client, 'get_employee') as mock_get_employee:
            
            mock_validate.return_value = "EMP001"
            mock_get_employee.return_value = {
                'employee_id': 'EMP001',
                'is_active': False,
                'access_level': 2
            }
            
            result = self.access_manager._process_card_access("CARD123")
            
            assert result['success'] is False
            assert result['employee_id'] is None
    
    def test_validate_card_data_valid(self):
        """Test validating valid card data"""
        result = self.access_manager._validate_card_data("CARD123456")
        assert result == "CARD123456"
    
    def test_validate_card_data_invalid(self):
        """Test validating invalid card data"""
        result = self.access_manager._validate_card_data("123")  # Too short
        assert result is None
        
        result = self.access_manager._validate_card_data("CARD@#$")  # Invalid characters
        assert result is None
    
    def test_identify_by_face_success(self):
        """Test successful face identification"""
        face_encodings = [np.random.rand(128)]
        
        with patch.object(self.access_manager.db_client, 'search_employees_by_face') as mock_search, \
             patch.object(self.access_manager.face_detector, 'decode_face_data') as mock_decode, \
             patch.object(self.access_manager.face_detector, 'compare_faces') as mock_compare, \
             patch.object(self.access_manager.face_detector, 'get_face_distance') as mock_distance:
            
            mock_search.return_value = [
                {'employee_id': 'EMP001', 'face_encoding': 'encoded_data'}
            ]
            mock_decode.return_value = np.random.rand(128)
            mock_compare.return_value = [True]
            mock_distance.return_value = [0.3]
            
            result = self.access_manager._identify_by_face(face_encodings)
            
            assert result['success'] is True
            assert result['employee_id'] == 'EMP001'
            assert result['confidence'] > 0
    
    def test_identify_by_face_no_match(self):
        """Test face identification with no match"""
        face_encodings = [np.random.rand(128)]
        
        with patch.object(self.access_manager.db_client, 'search_employees_by_face') as mock_search:
            mock_search.return_value = []
            
            result = self.access_manager._identify_by_face(face_encodings)
            
            assert result['success'] is False
            assert result['employee_id'] is None
            assert result['confidence'] == 0
    
    def test_identify_by_body_success(self):
        """Test successful body identification"""
        measurements = {
            'height': 180.0,
            'shoulder_width': 45.0,
            'torso_length': 60.0,
            'leg_length': 100.0
        }
        
        with patch.object(self.access_manager.db_client, 'search_employees_by_face') as mock_search, \
             patch.object(self.access_manager.body_detector, 'compare_body_measurements') as mock_compare:
            
            mock_search.return_value = [
                {'employee_id': 'EMP001', 'body_measurements': measurements}
            ]
            mock_compare.return_value = (True, 0.8)
            
            result = self.access_manager._identify_by_body(measurements)
            
            assert result['success'] is True
            assert result['employee_id'] == 'EMP001'
            assert result['confidence'] == 0.8
    
    def test_identify_by_body_no_match(self):
        """Test body identification with no match"""
        measurements = {'height': 180.0}
        
        with patch.object(self.access_manager.db_client, 'search_employees_by_face') as mock_search, \
             patch.object(self.access_manager.body_detector, 'compare_body_measurements') as mock_compare:
            
            mock_search.return_value = [
                {'employee_id': 'EMP001', 'body_measurements': {'height': 160.0}}
            ]
            mock_compare.return_value = (False, 0.3)
            
            result = self.access_manager._identify_by_body(measurements)
            
            assert result['success'] is False
            assert result['employee_id'] is None
            assert result['confidence'] == 0.3
    
    def test_detect_tailgating_multiple_persons(self):
        """Test tailgating detection with multiple persons"""
        face_results = {'faces_detected': 2}
        body_results = {'persons_detected': 2}
        
        result = self.access_manager._detect_tailgating("CAM001", face_results, body_results)
        
        assert result['detected'] is True
        assert result['additional_persons'] == 1
        assert result['confidence'] > 0
    
    def test_detect_tailgating_single_person(self):
        """Test tailgating detection with single person"""
        face_results = {'faces_detected': 1}
        body_results = {'persons_detected': 1}
        
        result = self.access_manager._detect_tailgating("CAM001", face_results, body_results)
        
        assert result['detected'] is False
        assert result['additional_persons'] == 0
        assert result['confidence'] == 0
    
    def test_detect_tailgating_rapid_attempts(self):
        """Test tailgating detection with rapid access attempts"""
        # Add multiple recent attempts to simulate rapid access
        for i in range(5):
            attempt = {
                'camera_id': 'CAM001',
                'timestamp': datetime.utcnow() - timedelta(seconds=i),
                'access_result': 'granted'
            }
            self.access_manager.access_history.append(attempt)
        
        face_results = {'faces_detected': 1}
        body_results = {'persons_detected': 1}
        
        result = self.access_manager._detect_tailgating("CAM001", face_results, body_results)
        
        assert result['detected'] is True
        assert result['confidence'] == 0.5
    
    def test_process_access_attempt_card_success(self):
        """Test successful card access attempt"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        with patch.object(self.access_manager, '_process_card_access') as mock_card, \
             patch.object(self.access_manager, '_verify_with_biometrics') as mock_verify, \
             patch.object(self.access_manager, '_detect_tailgating') as mock_tailgating, \
             patch.object(self.access_manager, '_log_access_attempt') as mock_log:
            
            mock_card.return_value = {'success': True, 'employee_id': 'EMP001', 'access_level': 2}
            mock_verify.return_value = {'verified': True, 'confidence': 0.9}
            mock_tailgating.return_value = {'detected': False, 'additional_persons': 0, 'confidence': 0.0}
            mock_log.return_value = True
            
            result = self.access_manager.process_access_attempt("CAM001", frame, "CARD123")
            
            assert result['access_result'] == 'granted'
            assert result['employee_id'] == 'EMP001'
            assert result['access_type'] == 'combined'
            assert result['confidence_score'] == 0.9
    
    def test_process_access_attempt_card_biometric_fail(self):
        """Test card access with biometric verification failure"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        with patch.object(self.access_manager, '_process_card_access') as mock_card, \
             patch.object(self.access_manager, '_verify_with_biometrics') as mock_verify, \
             patch.object(self.access_manager, '_detect_tailgating') as mock_tailgating, \
             patch.object(self.access_manager, '_log_access_attempt') as mock_log:
            
            mock_card.return_value = {'success': True, 'employee_id': 'EMP001', 'access_level': 2}
            mock_verify.return_value = {'verified': False, 'confidence': 0.3}
            mock_tailgating.return_value = {'detected': False, 'additional_persons': 0, 'confidence': 0.0}
            mock_log.return_value = True
            
            result = self.access_manager.process_access_attempt("CAM001", frame, "CARD123")
            
            assert result['access_result'] == 'denied'
            assert result['employee_id'] == 'EMP001'
            assert 'Biometric verification failed' in result['error_message']
    
    def test_process_access_attempt_biometric_only(self):
        """Test biometric-only access attempt"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        with patch.object(self.access_manager, '_process_biometric_access') as mock_biometric, \
             patch.object(self.access_manager, '_detect_tailgating') as mock_tailgating, \
             patch.object(self.access_manager, '_log_access_attempt') as mock_log:
            
            mock_biometric.return_value = {
                'success': True, 
                'employee_id': 'EMP001', 
                'confidence': 0.85,
                'access_type': 'face'
            }
            mock_tailgating.return_value = {'detected': False, 'additional_persons': 0, 'confidence': 0.0}
            mock_log.return_value = True
            
            result = self.access_manager.process_access_attempt("CAM001", frame, None)
            
            assert result['access_result'] == 'granted'
            assert result['employee_id'] == 'EMP001'
            assert result['access_type'] == 'face'
            assert result['confidence_score'] == 0.85
    
    def test_get_access_history(self):
        """Test getting access history with filters"""
        # Add some test history
        now = datetime.utcnow()
        self.access_manager.access_history.extend([
            {
                'employee_id': 'EMP001',
                'timestamp': now - timedelta(minutes=5),
                'access_result': 'granted'
            },
            {
                'employee_id': 'EMP002',
                'timestamp': now - timedelta(minutes=10),
                'access_result': 'denied'
            },
            {
                'employee_id': 'EMP001',
                'timestamp': now - timedelta(minutes=15),
                'access_result': 'granted'
            }
        ])
        
        # Test filtering by employee
        history = self.access_manager.get_access_history(employee_id='EMP001')
        assert len(history) == 2
        assert all(h['employee_id'] == 'EMP001' for h in history)
        
        # Test filtering by time range
        start_time = now - timedelta(minutes=12)
        end_time = now - timedelta(minutes=3)
        history = self.access_manager.get_access_history(start_time=start_time, end_time=end_time)
        assert len(history) == 1
        assert history[0]['employee_id'] == 'EMP001'
    
    def test_get_system_status(self):
        """Test getting system status"""
        with patch.object(self.access_manager.db_client, 'health_check') as mock_db_health, \
             patch.object(self.access_manager.db_client, 'get_camera_health') as mock_camera_health:
            
            mock_db_health.return_value = True
            mock_camera_health.return_value = [
                {'status': 'active'},
                {'status': 'active'},
                {'status': 'error'}
            ]
            
            # Add some test history
            self.access_manager.access_history.extend([
                {'access_result': 'granted'},
                {'access_result': 'granted'},
                {'access_result': 'denied'},
                {'tailgating_detected': True}
            ])
            
            status = self.access_manager.get_system_status()
            
            assert status['database_healthy'] is True
            assert status['total_cameras'] == 3
            assert status['cameras_active'] == 2
            assert status['total_access_attempts'] == 4
            assert status['successful_access_attempts'] == 2
            assert status['tailgating_attempts'] == 1
            assert status['success_rate'] == 0.5


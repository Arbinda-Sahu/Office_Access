"""
Tests for face detection system
"""
import pytest
import numpy as np
import cv2
from unittest.mock import Mock, patch
from ai.face_detection import FaceDetectionSystem

class TestFaceDetectionSystem:
    def setup_method(self):
        """Set up test fixtures"""
        self.face_detector = FaceDetectionSystem()
    
    def test_initialization(self):
        """Test face detection system initialization"""
        assert self.face_detector.tolerance == 0.6
        assert self.face_detector.model == "hog"
        assert self.face_detector.face_cascade is not None
    
    def test_detect_faces_empty_frame(self):
        """Test face detection with empty frame"""
        empty_frame = np.zeros((100, 100, 3), dtype=np.uint8)
        faces = self.face_detector.detect_faces(empty_frame)
        assert faces == []
    
    def test_detect_faces_with_faces(self):
        """Test face detection with faces (mocked)"""
        # Create a mock frame with faces
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Mock the cascade classifier
        with patch.object(self.face_detector.face_cascade, 'detectMultiScale') as mock_detect:
            mock_detect.return_value = np.array([[100, 100, 50, 50], [200, 200, 60, 60]])
            
            faces = self.face_detector.detect_faces(frame)
            assert len(faces) == 2
            assert faces[0] == [100, 100, 50, 50]
            assert faces[1] == [200, 200, 60, 60]
    
    def test_get_face_encodings_no_faces(self):
        """Test getting face encodings when no faces detected"""
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        encodings = self.face_detector.get_face_encodings(frame)
        assert encodings == []
    
    @patch('face_recognition.face_encodings')
    def test_get_face_encodings_with_faces(self, mock_face_encodings):
        """Test getting face encodings with faces"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        face_locations = [(100, 100, 50, 50)]
        
        # Mock face_recognition response
        mock_encodings = [np.random.rand(128)]
        mock_face_encodings.return_value = mock_encodings
        
        encodings = self.face_detector.get_face_encodings(frame, face_locations)
        assert len(encodings) == 1
        assert np.array_equal(encodings[0], mock_encodings[0])
    
    def test_compare_faces(self):
        """Test face comparison"""
        # Create mock encodings
        encoding1 = np.random.rand(128)
        encoding2 = np.random.rand(128)
        known_encodings = [encoding1, encoding2]
        
        with patch('face_recognition.compare_faces') as mock_compare:
            mock_compare.return_value = [True, False]
            
            matches = self.face_detector.compare_faces(encoding1, known_encodings)
            assert matches == [True, False]
    
    def test_get_face_distance(self):
        """Test face distance calculation"""
        encoding1 = np.random.rand(128)
        encoding2 = np.random.rand(128)
        known_encodings = [encoding1, encoding2]
        
        with patch('face_recognition.face_distance') as mock_distance:
            mock_distance.return_value = np.array([0.3, 0.8])
            
            distances = self.face_detector.get_face_distance(encoding1, known_encodings)
            assert distances == [0.3, 0.8]
    
    def test_find_best_match(self):
        """Test finding best face match"""
        encoding = np.random.rand(128)
        known_encodings = [np.random.rand(128), np.random.rand(128)]
        known_ids = ["person1", "person2"]
        
        with patch.object(self.face_detector, 'get_face_distance') as mock_distance:
            mock_distance.return_value = [0.3, 0.8]  # First is better match
            
            employee_id, confidence = self.face_detector.find_best_match(encoding, known_encodings, known_ids)
            assert employee_id == "person1"
            assert confidence > 0
    
    def test_find_best_match_no_match(self):
        """Test finding best match when no good match exists"""
        encoding = np.random.rand(128)
        known_encodings = [np.random.rand(128)]
        known_ids = ["person1"]
        
        with patch.object(self.face_detector, 'get_face_distance') as mock_distance:
            mock_distance.return_value = [1.0]  # Poor match
            
            employee_id, confidence = self.face_detector.find_best_match(encoding, known_encodings, known_ids)
            assert employee_id is None
            assert confidence == 0
    
    def test_encode_decode_face_data(self):
        """Test face data encoding and decoding"""
        original_encoding = np.random.rand(128)
        
        # Encode
        encoded = self.face_detector.encode_face_data(original_encoding)
        assert isinstance(encoded, str)
        assert len(encoded) > 0
        
        # Decode
        decoded = self.face_detector.decode_face_data(encoded)
        assert decoded is not None
        assert np.array_equal(original_encoding, decoded)
    
    def test_process_frame(self):
        """Test frame processing"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        with patch.object(self.face_detector, 'detect_faces') as mock_detect, \
             patch.object(self.face_detector, 'get_face_encodings') as mock_encodings, \
             patch.object(self.face_detector, 'extract_face_landmarks') as mock_landmarks:
            
            mock_detect.return_value = [(100, 100, 50, 50)]
            mock_encodings.return_value = [np.random.rand(128)]
            mock_landmarks.return_value = [{'face_location': (100, 100, 50, 50), 'landmarks': {}}]
            
            result = self.face_detector.process_frame(frame)
            
            assert result['faces_detected'] == 1
            assert len(result['face_encodings']) == 1
            assert len(result['face_locations']) == 1
            assert len(result['landmarks']) == 1
    
    def test_draw_face_boxes(self):
        """Test drawing face bounding boxes"""
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        face_locations = [(10, 10, 30, 30), (50, 50, 40, 40)]
        labels = ["Person1", "Person2"]
        confidences = [0.9, 0.8]
        
        result_frame = self.face_detector.draw_face_boxes(frame, face_locations, labels, confidences)
        
        # Check that the frame was modified
        assert not np.array_equal(frame, result_frame)
        assert result_frame.shape == frame.shape
    
    def test_draw_face_boxes_no_labels(self):
        """Test drawing face boxes without labels"""
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        face_locations = [(10, 10, 30, 30)]
        
        result_frame = self.face_detector.draw_face_boxes(frame, face_locations)
        
        # Should still draw boxes even without labels
        assert not np.array_equal(frame, result_frame)
        assert result_frame.shape == frame.shape

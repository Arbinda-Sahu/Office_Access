"""
Body detection and measurement module using OpenCV
"""
import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
import logging
import math
from config import settings

logger = logging.getLogger(__name__)

class BodyDetectionSystem:
    def __init__(self):
        """Initialize body detection system using OpenCV"""
        self.confidence_threshold = settings.BODY_CONFIDENCE_THRESHOLD
        # Initialize OpenCV HOG descriptor for person detection
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        
    def detect_persons(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect persons in a frame using OpenCV HOG descriptor
        Returns list of person bounding boxes (x, y, w, h)
        """
        try:
            # Resize frame for better detection
            frame_resized = cv2.resize(frame, (640, 480))
            
            # Detect persons
            persons, weights = self.hog.detectMultiScale(
                frame_resized,
                winStride=(8, 8),
                padding=(8, 8),
                scale=1.05,
                hitThreshold=0.0,
                finalThreshold=2.0,
                useMeanshiftGrouping=False
            )
            
            # Filter by confidence
            valid_persons = []
            for i, (x, y, w, h) in enumerate(persons):
                if i < len(weights) and weights[i] > self.confidence_threshold:
                    # Scale back to original frame size
                    scale_x = frame.shape[1] / 640
                    scale_y = frame.shape[0] / 480
                    valid_persons.append((
                        int(x * scale_x),
                        int(y * scale_y),
                        int(w * scale_x),
                        int(h * scale_y)
                    ))
            
            return valid_persons
            
        except Exception as e:
            logger.error(f"Error detecting persons: {e}")
            return []
    
    def calculate_body_measurements(self, person_box: Tuple[int, int, int, int], 
                                  frame_height: int, frame_width: int) -> Dict[str, float]:
        """
        Calculate basic body measurements from person bounding box
        """
        try:
            x, y, w, h = person_box
            
            # Basic measurements based on bounding box
            measurements = {
                'height': h,
                'width': w,
                'shoulder_width': w * 0.8,  # Estimate shoulder width
                'torso_length': h * 0.4,    # Estimate torso length
                'leg_length': h * 0.5,      # Estimate leg length
                'aspect_ratio': w / h if h > 0 else 0
            }
            
            return measurements
            
        except Exception as e:
            logger.error(f"Error calculating body measurements: {e}")
            return {}
    
    def compare_body_measurements(self, measurements1: Dict[str, float], 
                                measurements2: Dict[str, float], 
                                tolerance: float = 0.2) -> Tuple[bool, float]:
        """
        Compare two sets of body measurements
        Returns (is_match, confidence_score)
        """
        try:
            if not measurements1 or not measurements2:
                return False, 0.0
            
            # Key measurements to compare
            key_measurements = ['height', 'width', 'aspect_ratio']
            
            matches = 0
            total_measurements = 0
            confidence_scores = []
            
            for measurement in key_measurements:
                if measurement in measurements1 and measurement in measurements2:
                    val1 = measurements1[measurement]
                    val2 = measurements2[measurement]
                    
                    if val1 > 0 and val2 > 0:
                        # Calculate relative difference
                        diff = abs(val1 - val2) / max(val1, val2)
                        
                        if diff <= tolerance:
                            matches += 1
                        
                        # Calculate confidence (1 - normalized difference)
                        confidence = max(0, 1 - (diff / tolerance))
                        confidence_scores.append(confidence)
                        total_measurements += 1
            
            if total_measurements == 0:
                return False, 0.0
            
            # Calculate overall confidence
            overall_confidence = sum(confidence_scores) / len(confidence_scores)
            is_match = matches >= len(key_measurements) * 0.6  # At least 60% of measurements must match
            
            return is_match, overall_confidence
            
        except Exception as e:
            logger.error(f"Error comparing body measurements: {e}")
            return False, 0.0
    
    def detect_multiple_persons(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect multiple persons in a frame for tailgating detection
        """
        try:
            persons = self.detect_persons(frame)
            
            detected_persons = []
            for i, person_box in enumerate(persons):
                measurements = self.calculate_body_measurements(
                    person_box, frame.shape[0], frame.shape[1]
                )
                
                detected_persons.append({
                    'person_id': i,
                    'measurements': measurements,
                    'bounding_box': person_box,
                    'confidence': 0.8  # Default confidence for HOG detection
                })
            
            return detected_persons
            
        except Exception as e:
            logger.error(f"Error detecting multiple persons: {e}")
            return []
    
    def draw_person_boxes(self, frame: np.ndarray, person_boxes: List[Tuple[int, int, int, int]]) -> np.ndarray:
        """
        Draw bounding boxes around detected persons
        """
        try:
            frame_copy = frame.copy()
            
            for i, (x, y, w, h) in enumerate(person_boxes):
                # Draw rectangle
                cv2.rectangle(frame_copy, (x, y), (x + w, y + h), (0, 255, 0), 2)
                
                # Add label
                label = f"Person {i+1}"
                cv2.putText(frame_copy, label, (x, y - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            return frame_copy
            
        except Exception as e:
            logger.error(f"Error drawing person boxes: {e}")
            return frame
    
    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Process a frame and return body detection results
        """
        try:
            # Detect persons
            person_boxes = self.detect_persons(frame)
            
            if not person_boxes:
                return {
                    'persons_detected': 0,
                    'measurements': {},
                    'person_boxes': []
                }
            
            # Calculate measurements for the first person (main subject)
            measurements = self.calculate_body_measurements(
                person_boxes[0], frame.shape[0], frame.shape[1]
            )
            
            return {
                'persons_detected': len(person_boxes),
                'measurements': measurements,
                'person_boxes': person_boxes
            }
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return {
                'persons_detected': 0,
                'measurements': {},
                'person_boxes': []
            }
    
    def get_body_signature(self, measurements: Dict[str, float]) -> str:
        """
        Generate a unique body signature from measurements
        """
        try:
            # Create a normalized signature from key measurements
            key_measurements = ['height', 'width', 'aspect_ratio']
            signature_values = []
            
            for measurement in key_measurements:
                if measurement in measurements:
                    signature_values.append(str(round(measurements[measurement], 2)))
                else:
                    signature_values.append("0")
            
            return "_".join(signature_values)
            
        except Exception as e:
            logger.error(f"Error generating body signature: {e}")
            return ""
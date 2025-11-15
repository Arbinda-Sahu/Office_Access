"""
Face detection and recognition module using OpenCV
"""
import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
import logging
import base64
from config import settings

logger = logging.getLogger(__name__)

class FaceDetectionSystem:
    def __init__(self):
        """Initialize face detection system"""
        self.known_face_encodings = []
        self.known_face_ids = []
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.tolerance = settings.FACE_ENCODING_TOLERANCE
        self.model = settings.FACE_DETECTION_MODEL
        
    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces in a frame using OpenCV
        Returns list of face bounding boxes (x, y, w, h)
        """
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30),
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            # Handle different return types from detectMultiScale
            if faces is None or len(faces) == 0:
                return []
            
            # Convert to list safely - handle both numpy arrays and tuples
            if hasattr(faces, 'tolist'):
                return faces.tolist()
            elif isinstance(faces, (list, tuple)):
                return list(faces)
            else:
                # If it's a numpy array, convert to list
                try:
                    return faces.tolist()
                except:
                    return []
                    
        except Exception as e:
            logger.error(f"Error detecting faces: {e}")
            return []
    
    def get_face_encodings(self, frame: np.ndarray, face_locations: List[Tuple[int, int, int, int]] = None) -> List[np.ndarray]:
        """
        Get face encodings for detected faces using OpenCV features
        """
        try:
            if face_locations is None:
                face_locations = self.detect_faces(frame)
            
            encodings = []
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            for (x, y, w, h) in face_locations:
                # Extract face region
                face_region = gray[y:y+h, x:x+w]
                
                # Resize to standard size
                face_resized = cv2.resize(face_region, (64, 64))
                
                # Create a simple encoding using histogram features
                hist = cv2.calcHist([face_resized], [0], None, [64], [0, 256])
                hist_normalized = hist.flatten() / (hist.sum() + 1e-7)
                
                # Add some spatial features
                spatial_features = []
                for i in range(0, 64, 8):
                    for j in range(0, 64, 8):
                        region = face_resized[i:i+8, j:j+8]
                        spatial_features.append(region.mean())
                
                # Combine features
                encoding = np.concatenate([hist_normalized, spatial_features])
                encodings.append(encoding)
            
            return encodings
            
        except Exception as e:
            logger.error(f"Error getting face encodings: {e}")
            return []
    
    def compare_faces(self, face_encoding: np.ndarray, known_encodings: List[np.ndarray]) -> List[bool]:
        """
        Compare a face encoding with known encodings
        """
        try:
            matches = []
            for known_encoding in known_encodings:
                # Calculate cosine similarity
                dot_product = np.dot(face_encoding, known_encoding)
                norm_a = np.linalg.norm(face_encoding)
                norm_b = np.linalg.norm(known_encoding)
                
                if norm_a == 0 or norm_b == 0:
                    similarity = 0
                else:
                    similarity = dot_product / (norm_a * norm_b)
                
                matches.append(similarity > (1 - self.tolerance))
            
            return matches
        except Exception as e:
            logger.error(f"Error comparing faces: {e}")
            return []
    
    def get_face_distance(self, face_encoding: np.ndarray, known_encodings: List[np.ndarray]) -> List[float]:
        """
        Get face distances for better matching
        """
        try:
            distances = []
            for known_encoding in known_encodings:
                # Calculate cosine distance
                dot_product = np.dot(face_encoding, known_encoding)
                norm_a = np.linalg.norm(face_encoding)
                norm_b = np.linalg.norm(known_encoding)
                
                if norm_a == 0 or norm_b == 0:
                    distance = 1.0
                else:
                    similarity = dot_product / (norm_a * norm_b)
                    distance = 1 - similarity
                
                distances.append(distance)
            
            return distances
        except Exception as e:
            logger.error(f"Error getting face distances: {e}")
            return []
    
    def find_best_match(self, face_encoding: np.ndarray, known_encodings: List[np.ndarray], known_ids: List[str]) -> Tuple[Optional[str], float]:
        """
        Find the best matching face and return ID and confidence
        """
        try:
            if not known_encodings or not known_ids:
                return None, 0.0
            
            distances = self.get_face_distance(face_encoding, known_encodings)
            
            if not distances:
                return None, 0.0
            
            # Find the best match (lowest distance)
            best_match_index = np.argmin(distances)
            best_distance = distances[best_match_index]
            
            # Convert distance to confidence (0-1 scale)
            confidence = max(0, 1 - (best_distance / self.tolerance))
            
            if best_distance <= self.tolerance:
                return known_ids[best_match_index], confidence
            else:
                return None, confidence
                
        except Exception as e:
            logger.error(f"Error finding best match: {e}")
            return None, 0.0
    
    def extract_face_landmarks(self, frame: np.ndarray, face_locations: List[Tuple[int, int, int, int]]) -> List[Dict[str, Any]]:
        """
        Extract basic facial features for additional identification
        """
        try:
            landmarks_list = []
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            for (x, y, w, h) in face_locations:
                face_region = gray[y:y+h, x:x+w]
                
                # Basic feature extraction
                features = {
                    'face_location': (x, y, w, h),
                    'aspect_ratio': w / h if h > 0 else 0,
                    'area': w * h,
                    'center': (x + w//2, y + h//2)
                }
                
                landmarks_list.append(features)
            
            return landmarks_list
            
        except Exception as e:
            logger.error(f"Error extracting face landmarks: {e}")
            return []
    
    def encode_face_data(self, face_encoding: np.ndarray) -> str:
        """
        Encode face data for storage
        """
        try:
            # Convert numpy array to bytes
            face_bytes = face_encoding.tobytes()
            # Encode to base64 for storage
            encoded = base64.b64encode(face_bytes).decode('utf-8')
            return encoded
        except Exception as e:
            logger.error(f"Error encoding face data: {e}")
            return ""
    
    def decode_face_data(self, encoded_data: str) -> Optional[np.ndarray]:
        """
        Decode face data from storage
        """
        try:
            # Decode from base64
            face_bytes = base64.b64decode(encoded_data.encode('utf-8'))
            # Convert back to numpy array
            face_encoding = np.frombuffer(face_bytes, dtype=np.float64)
            return face_encoding
        except Exception as e:
            logger.error(f"Error decoding face data: {e}")
            return None
    
    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Process a frame and return face detection results
        """
        try:
            # Detect faces
            face_locations = self.detect_faces(frame)
            
            if not face_locations:
                return {
                    'faces_detected': 0,
                    'face_encodings': [],
                    'face_locations': [],
                    'landmarks': []
                }
            
            # Get face encodings
            face_encodings = self.get_face_encodings(frame, face_locations)
            
            # Extract landmarks
            landmarks = self.extract_face_landmarks(frame, face_locations)
            
            return {
                'faces_detected': len(face_locations),
                'face_encodings': face_encodings,
                'face_locations': face_locations,
                'landmarks': landmarks
            }
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return {
                'faces_detected': 0,
                'face_encodings': [],
                'face_locations': [],
                'landmarks': []
            }
    
    def draw_face_boxes(self, frame: np.ndarray, face_locations: List[Tuple[int, int, int, int]], 
                       labels: List[str] = None, confidences: List[float] = None) -> np.ndarray:
        """
        Draw bounding boxes around detected faces
        """
        try:
            frame_copy = frame.copy()
            
            for i, (x, y, w, h) in enumerate(face_locations):
                # Draw rectangle
                cv2.rectangle(frame_copy, (x, y), (x + w, y + h), (0, 255, 0), 2)
                
                # Add label if provided
                if labels and i < len(labels):
                    label = labels[i]
                    if confidences and i < len(confidences):
                        label += f" ({confidences[i]:.2f})"
                    
                    # Draw label background
                    cv2.rectangle(frame_copy, (x, y - 30), (x + len(label) * 10, y), (0, 255, 0), -1)
                    # Draw label text
                    cv2.putText(frame_copy, label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
            
            return frame_copy
            
        except Exception as e:
            logger.error(f"Error drawing face boxes: {e}")
            return frame
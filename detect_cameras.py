#!/usr/bin/env python3
"""
Detect available cameras on the system
"""
import cv2
import sys

def detect_cameras():
    """Detect all available cameras"""
    print("Detecting available cameras...")
    print("=" * 50)
    
    available_cameras = []
    
    # Check first 10 camera indices
    for i in range(10):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            # Get camera properties
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            print(f"Camera {i}: {width}x{height} @ {fps:.1f} FPS")
            available_cameras.append({
                'index': i,
                'width': width,
                'height': height,
                'fps': fps
            })
            
            # Test if we can read a frame
            ret, frame = cap.read()
            if ret:
                print(f"  Can read frames successfully")
            else:
                print(f"  Cannot read frames")
            
            cap.release()
        else:
            print(f"Camera {i}: Not available")
    
    print("=" * 50)
    print(f"Found {len(available_cameras)} available cameras")
    
    if available_cameras:
        print("\nRecommended camera configuration:")
        for cam in available_cameras:
            print(f"Camera Index: {cam['index']}")
            print(f"Resolution: {cam['width']}x{cam['height']}")
            print(f"FPS: {cam['fps']:.1f}")
            print()
    
    return available_cameras

def test_camera(camera_index):
    """Test a specific camera"""
    print(f"Testing camera {camera_index}...")
    
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"Could not open camera {camera_index}")
        return False
    
    print(f"Camera {camera_index} opened successfully")
    
    # Get properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"  Resolution: {width}x{height}")
    print(f"  FPS: {fps:.1f}")
    
    # Try to read a few frames
    print("  Testing frame capture...")
    for i in range(5):
        ret, frame = cap.read()
        if ret:
            print(f"    Frame {i+1}: OK ({frame.shape})")
        else:
            print(f"    Frame {i+1}: FAILED")
            break
    
    cap.release()
    return True

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Test specific camera
        camera_index = int(sys.argv[1])
        test_camera(camera_index)
    else:
        # Detect all cameras
        detect_cameras()

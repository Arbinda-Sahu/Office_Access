# Integrated Camera Setup Guide

## 🎥 How to Use Your Laptop's Integrated Camera

Your laptop's integrated camera has been successfully added to the Office Access Management System! Here's how to use it:

### ✅ **What's Already Done**
- ✅ Camera detected and configured
- ✅ Added to the system as "Laptop Integrated Camera"
- ✅ Camera index 0 (main camera) configured
- ✅ Resolution: 640x480 @ 30 FPS

### 🚀 **How to Use the Camera**

#### **Method 1: Through Web Interface**
1. **Open the web interface**: http://localhost:8000
2. **Click on "Cameras" tab**
3. **Find "Laptop Integrated Camera"** in the list
4. **Click "Start"** to begin the camera feed
5. **Click "Stop"** to stop the camera

#### **Method 2: Test Camera Directly**
```bash
python test_camera_feed.py
```
This will open a live camera window where you can:
- See the camera feed in real-time
- Press 'q' to quit
- Press 's' to save a screenshot

### 🔧 **Camera Configuration**

The integrated camera is configured with:
- **Camera ID**: `laptop_camera`
- **Name**: `Laptop Integrated Camera`
- **Index**: `0` (main camera)
- **Resolution**: `640x480`
- **FPS**: `30`
- **Location**: `(0, 0)` (default)

### 🛠️ **Troubleshooting**

#### **If Camera Doesn't Start:**
1. **Check camera permissions** - Make sure the application has camera access
2. **Close other applications** that might be using the camera (Zoom, Teams, etc.)
3. **Restart the system** if needed

#### **If You Get "Camera Not Found" Error:**
1. Run the detection script: `python detect_cameras.py`
2. Check if camera 0 is available
3. Try camera index 1 if camera 0 doesn't work

#### **If Camera Feed is Black:**
1. Check if camera is physically covered
2. Ensure good lighting
3. Try adjusting camera settings

### 📊 **Camera Features**

The integrated camera supports:
- **Real-time video capture**
- **Face detection** (when AI modules are active)
- **Body detection** (when AI modules are active)
- **Access control processing**
- **Health monitoring**

### 🔄 **Adding More Cameras**

If you have additional cameras (USB, external), you can add them by:
1. Running `python detect_cameras.py` to find available cameras
2. Using the web interface to add new cameras
3. Setting the IP address to the camera index (e.g., "1" for camera 1)

### 📝 **API Usage**

You can also control the camera via API:

```bash
# Start camera
curl -X POST http://localhost:8000/cameras/laptop_camera/start \
  -H "Authorization: Bearer demo-token"

# Stop camera
curl -X POST http://localhost:8000/cameras/laptop_camera/stop \
  -H "Authorization: Bearer demo-token"

# Get camera status
curl http://localhost:8000/cameras/laptop_camera \
  -H "Authorization: Bearer demo-token"
```

### 🎯 **Next Steps**

1. **Test the camera** using the web interface
2. **Add employees** to test face recognition
3. **Configure access control** settings
4. **Monitor access logs** for security

Your integrated camera is now ready to use for the Office Access Management System!


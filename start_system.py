#!/usr/bin/env python3
"""
Start the Office Access Management System with proper error handling
"""
import subprocess
import time
import requests
import sys
import os

def kill_processes_on_port(port):
    """Kill any processes running on the specified port"""
    try:
        # Find processes using the port
        result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        for line in lines:
            if f':{port}' in line and 'LISTENING' in line:
                parts = line.split()
                if len(parts) >= 5:
                    pid = parts[-1]
                    try:
                        subprocess.run(['taskkill', '/PID', pid, '/F'], check=True)
                        print(f"Killed process {pid} on port {port}")
                    except:
                        pass
    except Exception as e:
        print(f"Error killing processes: {e}")

def test_system():
    """Test if the system is running"""
    try:
        response = requests.get('http://localhost:8000/health', timeout=5)
        if response.status_code == 200:
            return True
    except:
        pass
    return False

def start_system():
    """Start the Office Access Management System"""
    print("🚀 Starting Office Access Management System...")
    print("=" * 60)
    
    # Kill any existing processes on port 8000
    print("1. Checking for existing processes on port 8000...")
    kill_processes_on_port(8000)
    time.sleep(2)
    
    # Start the system
    print("2. Starting the system...")
    try:
        # Start the system in the background
        process = subprocess.Popen([sys.executable, 'main.py'], 
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.PIPE)
        
        # Wait for the system to start
        print("3. Waiting for system to initialize...")
        for i in range(30):  # Wait up to 30 seconds
            if test_system():
                print("✅ System started successfully!")
                print("\n🎉 Office Access Management System is now running!")
                print("=" * 60)
                print("📱 Web Interface: http://localhost:8000")
                print("📚 API Documentation: http://localhost:8000/docs")
                print("❤️  Health Check: http://localhost:8000/health")
                print("=" * 60)
                print("\n🎭 Face Recognition Features:")
                print("• Go to http://localhost:8000")
                print("• Click on 'Face Recognition' tab")
                print("• Register employee faces")
                print("• Test face verification")
                print("=" * 60)
                print("\nPress Ctrl+C to stop the system")
                
                # Keep the process running
                try:
                    process.wait()
                except KeyboardInterrupt:
                    print("\n🛑 Stopping system...")
                    process.terminate()
                    print("✅ System stopped")
                return True
            time.sleep(1)
            print(f"   Waiting... ({i+1}/30)")
        
        print("❌ System failed to start within 30 seconds")
        process.terminate()
        return False
        
    except Exception as e:
        print(f"❌ Error starting system: {e}")
        return False

if __name__ == "__main__":
    start_system()


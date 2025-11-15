/**
 * Office Access Management System - Frontend JavaScript
 */

const API_BASE_URL = 'http://localhost:8000';

// Global state
let currentSection = 'dashboard';
let systemStatus = {};
let cameras = {};
let employees = {};
let accessLogs = [];

// Initialize the application
document.addEventListener('DOMContentLoaded', function () {
    initializeApp();
    setupEventListeners();
    loadDashboard();
    startPeriodicUpdates();
});

function initializeApp() {
    console.log('Initializing Office Access Management System...');

    // Set up navigation
    setupNavigation();

    // Load initial data
    loadSystemStatus();
    loadCameras();
    loadEmployees();
    loadAccessLogs();
}

function setupEventListeners() {
    // Navigation clicks
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const section = this.getAttribute('href').substring(1);
            showSection(section);
        });
    });
}

function setupNavigation() {
    // This function is now handled by setupEventListeners
    // Keeping for compatibility but not duplicating the logic
}

// Navigation functions
function showSection(sectionName) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(section => {
        section.classList.remove('active');
    });

    // Remove active class from all tabs
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });

    // Show selected section
    const targetSection = document.getElementById(sectionName);
    if (targetSection) {
        targetSection.classList.add('active');
    }

    // Add active class to clicked tab
    const clickedTab = document.querySelector(`[onclick="showSection('${sectionName}')"]`);
    if (clickedTab) {
        clickedTab.classList.add('active');
    }

    // Load section-specific data
    switch (sectionName) {
        case 'dashboard':
            loadStats();
            break;
        case 'employees':
            loadEmployees();
            break;
        case 'face-capture':
            loadEmployeesForCapture();
            break;
        case 'face-verify':
            loadFaceRecognitionStats();
            break;
        case 'access-logs':
            loadAccessLogs();
            break;
    }
}

function showLoading() {
    document.getElementById('loading').style.display = 'block';
}

function hideLoading() {
    document.getElementById('loading').style.display = 'none';
}

function showResult(elementId, message, type = 'info') {
    const element = document.getElementById(elementId);
    element.innerHTML = `<div class="result ${type}">${message}</div>`;
}

// Dashboard functions
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE_URL}/face/stats`);
        const data = await response.json();

        document.getElementById('totalEmployees').textContent = data.total_employees;
        document.getElementById('employeesWithFaces').textContent = data.employees_with_faces;
        document.getElementById('totalAccessAttempts').textContent = data.total_access_attempts;
        document.getElementById('successfulVerifications').textContent = data.successful_verifications;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Employee Management Functions
async function loadEmployees() {
    try {
        const response = await fetch(`${API_BASE_URL}/employees`);
        const employeeData = await response.json();
        employees = {};
        if (Array.isArray(employeeData)) {
            employeeData.forEach(emp => {
                employees[emp.employee_id] = emp;
            });
        }
        renderEmployeesList();
    } catch (error) {
        console.error('Error loading employees:', error);
    }
}

function renderEmployeesList() {
    const container = document.getElementById('employeeList');
    if (!container) return;

    container.innerHTML = '';

    Object.values(employees).forEach(employee => {
        const col = document.createElement('div');
        col.className = 'col-md-4 mb-3';
        col.innerHTML = `
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">${employee.name}</h5>
                    <p class="card-text">
                        <strong>ID:</strong> ${employee.employee_id}<br>
                        <strong>Department:</strong> ${employee.department || 'N/A'}<br>
                        <strong>Face Data:</strong> ${employee.face_encoding ? 'Yes' : 'No'}
                    </p>
                </div>
            </div>
        `;
        container.appendChild(col);
    });
}

// Create employee with optional photo
async function createEmployee() {
    const employeeId = document.getElementById('employeeId').value;
    const name = document.getElementById('employeeName').value;
    const department = document.getElementById('department').value;
    const photoMethod = document.querySelector('input[name="employeePhotoMethod"]:checked').value;

    if (!employeeId || !name) {
        showResult('employeeResult', 'Please fill in Employee ID and Name', 'error');
        return;
    }

    try {
        const employeeData = {
            employee_id: employeeId,
            name: name,
            department: department || 'General'
        };

        // Add photo if provided
        if (photoMethod === 'upload') {
            const fileInput = document.getElementById('employeePhotoFile');
            if (fileInput.files[0]) {
                const imageData = await fileToBase64(fileInput.files[0]);
                const base64Data = imageData.split(',')[1];
                employeeData.photo_data = base64Data;
                employeeData.photo_method = 'upload';
            }
        } else if (photoMethod === 'camera') {
            if (window.employeeCapturedImageData) {
                const base64Data = window.employeeCapturedImageData.split(',')[1];
                employeeData.photo_data = base64Data;
                employeeData.photo_method = 'camera';
            }
        }

        const response = await fetch(`${API_BASE_URL}/employees`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer demo-token'
            },
            body: JSON.stringify(employeeData)
        });

        if (response.ok) {
            const result = await response.json();
            showResult('employeeResult', `Employee ${result.name} created successfully!`, 'success');

            // Clear form
            document.getElementById('employeeId').value = '';
            document.getElementById('employeeName').value = '';
            document.getElementById('department').value = '';
            document.getElementById('employeePhotoFile').value = '';
            document.getElementById('employeePhotoPreview').innerHTML = '';

            // Reset photo method to none
            document.querySelector('input[name="employeePhotoMethod"][value="none"]').checked = true;
            toggleEmployeePhotoMethod();

            // Reload employees list
            loadEmployees();
        } else {
            const error = await response.json();
            showResult('employeeResult', `Error: ${error.detail}`, 'error');
        }
    } catch (error) {
        console.error('Error creating employee:', error);
        showResult('employeeResult', 'Error creating employee: ' + error.message, 'error');
    }
}

// Face Recognition Functions
async function loadFaceRecognitionStats() {
    try {
        const response = await fetch(`${API_BASE_URL}/face/stats`);
        const data = await response.json();

        document.getElementById('totalEmployees').textContent = data.total_employees;
        document.getElementById('employeesWithFaces').textContent = data.employees_with_faces;
        document.getElementById('totalAccessAttempts').textContent = data.total_access_attempts;
        document.getElementById('successfulVerifications').textContent = data.successful_verifications;
    } catch (error) {
        console.error('Error loading face recognition stats:', error);
    }
}

async function loadEmployeesForCapture() {
    try {
        const response = await fetch(`${API_BASE_URL}/employees`);
        const employeeData = await response.json();

        const select = document.getElementById('captureEmployeeId');
        select.innerHTML = '<option value="">Choose an employee...</option>';

        if (Array.isArray(employeeData)) {
            employeeData.forEach(emp => {
                const option = document.createElement('option');
                option.value = emp.employee_id;
                option.textContent = `${emp.name} (${emp.employee_id})`;
                select.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Error loading employees for capture:', error);
    }
}

// Camera capture functionality
let captureStream = null;
let verifyStream = null;
let employeeStream = null;

// Toggle capture method
function toggleCaptureMethod() {
    const method = document.querySelector('input[name="captureMethod"]:checked').value;
    const uploadMethod = document.getElementById('uploadMethod');
    const cameraMethod = document.getElementById('cameraMethod');

    if (method === 'upload') {
        uploadMethod.style.display = 'block';
        cameraMethod.style.display = 'none';
        stopCamera();
    } else {
        uploadMethod.style.display = 'none';
        cameraMethod.style.display = 'block';
    }
}

// Toggle verify method
function toggleVerifyMethod() {
    const method = document.querySelector('input[name="verifyMethod"]:checked').value;
    const uploadMethod = document.getElementById('verifyUploadMethod');
    const cameraMethod = document.getElementById('verifyCameraMethod');

    if (method === 'upload') {
        uploadMethod.style.display = 'block';
        cameraMethod.style.display = 'none';
        stopVerifyCamera();
    } else {
        uploadMethod.style.display = 'none';
        cameraMethod.style.display = 'block';
    }
}

// Toggle employee photo method
function toggleEmployeePhotoMethod() {
    const method = document.querySelector('input[name="employeePhotoMethod"]:checked').value;
    const uploadMethod = document.getElementById('employeeUploadMethod');
    const cameraMethod = document.getElementById('employeeCameraMethod');

    console.log('Photo method selected:', method);

    if (method === 'none') {
        uploadMethod.style.display = 'none';
        cameraMethod.style.display = 'none';
        stopEmployeeCamera();
    } else if (method === 'upload') {
        uploadMethod.style.display = 'block';
        cameraMethod.style.display = 'none';
        stopEmployeeCamera();
    } else if (method === 'camera') {
        uploadMethod.style.display = 'none';
        cameraMethod.style.display = 'block';
    }
}

// Start camera for capture
async function startCamera() {
    try {
        const video = document.getElementById('captureVideo');
        const startBtn = document.getElementById('startCameraBtn');
        const captureBtn = document.getElementById('captureBtn');
        const stopBtn = document.getElementById('stopCameraBtn');

        captureStream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: 320,
                height: 240,
                facingMode: 'user' // Use front camera
            }
        });

        video.srcObject = captureStream;
        video.style.display = 'block';

        startBtn.style.display = 'none';
        captureBtn.style.display = 'inline-block';
        stopBtn.style.display = 'inline-block';

        showResult('captureResult', 'Camera started successfully!', 'success');
    } catch (error) {
        console.error('Error starting camera:', error);
        showResult('captureResult', 'Error starting camera: ' + error.message, 'error');
    }
}

// Capture photo from camera
function captureFromCamera() {
    const video = document.getElementById('captureVideo');
    const canvas = document.getElementById('captureCanvas');
    const preview = document.getElementById('capturePreview');

    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, 320, 240);

    const imageData = canvas.toDataURL('image/jpeg');
    preview.innerHTML = `
        <div style="text-align: center;">
            <h4>Captured Photo:</h4>
            <img src="${imageData}" style="max-width: 320px; border: 2px solid #667eea; border-radius: 8px;">
        </div>
    `;

    // Store the captured image data for processing
    window.capturedImageData = imageData;

    showResult('captureResult', 'Photo captured successfully!', 'success');
}

// Stop camera
function stopCamera() {
    if (captureStream) {
        captureStream.getTracks().forEach(track => track.stop());
        captureStream = null;
    }

    const video = document.getElementById('captureVideo');
    const startBtn = document.getElementById('startCameraBtn');
    const captureBtn = document.getElementById('captureBtn');
    const stopBtn = document.getElementById('stopCameraBtn');

    video.style.display = 'none';
    startBtn.style.display = 'inline-block';
    captureBtn.style.display = 'none';
    stopBtn.style.display = 'none';
}

// Start camera for verification
async function startVerifyCamera() {
    try {
        const video = document.getElementById('verifyVideo');
        const startBtn = document.getElementById('startVerifyCameraBtn');
        const captureBtn = document.getElementById('verifyCaptureBtn');
        const stopBtn = document.getElementById('stopVerifyCameraBtn');

        verifyStream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: 320,
                height: 240,
                facingMode: 'user' // Use front camera
            }
        });

        video.srcObject = verifyStream;
        video.style.display = 'block';

        startBtn.style.display = 'none';
        captureBtn.style.display = 'inline-block';
        stopBtn.style.display = 'inline-block';

        showResult('verifyResult', 'Camera started successfully!', 'success');
    } catch (error) {
        console.error('Error starting camera:', error);
        showResult('verifyResult', 'Error starting camera: ' + error.message, 'error');
    }
}

// Capture photo from verification camera
function captureFromVerifyCamera() {
    const video = document.getElementById('verifyVideo');
    const canvas = document.getElementById('verifyCanvas');
    const preview = document.getElementById('verifyPreview');

    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, 320, 240);

    const imageData = canvas.toDataURL('image/jpeg');
    preview.innerHTML = `
        <div style="text-align: center;">
            <h4>Captured Photo:</h4>
            <img src="${imageData}" style="max-width: 320px; border: 2px solid #667eea; border-radius: 8px;">
        </div>
    `;

    // Store the captured image data for processing
    window.verifyCapturedImageData = imageData;

    showResult('verifyResult', 'Photo captured successfully!', 'success');
}

// Stop verification camera
function stopVerifyCamera() {
    if (verifyStream) {
        verifyStream.getTracks().forEach(track => track.stop());
        verifyStream = null;
    }

    const video = document.getElementById('verifyVideo');
    const startBtn = document.getElementById('startVerifyCameraBtn');
    const captureBtn = document.getElementById('verifyCaptureBtn');
    const stopBtn = document.getElementById('stopVerifyCameraBtn');

    video.style.display = 'none';
    startBtn.style.display = 'inline-block';
    captureBtn.style.display = 'none';
    stopBtn.style.display = 'none';
}

// Start camera for employee photo
async function startEmployeeCamera() {
    try {
        console.log('Starting employee camera...');
        const video = document.getElementById('employeeVideo');
        const startBtn = document.getElementById('startEmployeeCameraBtn');
        const captureBtn = document.getElementById('captureEmployeePhotoBtn');
        const stopBtn = document.getElementById('stopEmployeeCameraBtn');

        if (!video || !startBtn || !captureBtn || !stopBtn) {
            console.error('Required elements not found:', { video, startBtn, captureBtn, stopBtn });
            showResult('employeeResult', 'Required elements not found', 'error');
            return;
        }

        employeeStream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: 320,
                height: 240,
                facingMode: 'user' // Use front camera
            }
        });

        video.srcObject = employeeStream;
        video.style.display = 'block';

        startBtn.style.display = 'none';
        captureBtn.style.display = 'inline-block';
        stopBtn.style.display = 'inline-block';

        showResult('employeeResult', 'Camera started successfully!', 'success');
    } catch (error) {
        console.error('Error starting camera:', error);
        showResult('employeeResult', 'Error starting camera: ' + error.message, 'error');
    }
}

// Capture employee photo from camera
function captureEmployeePhoto() {
    const video = document.getElementById('employeeVideo');
    const canvas = document.getElementById('employeeCanvas');
    const preview = document.getElementById('employeePhotoPreview');

    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, 320, 240);

    const imageData = canvas.toDataURL('image/jpeg');
    preview.innerHTML = `
        <div style="text-align: center;">
            <h4>Employee Photo:</h4>
            <img src="${imageData}" style="max-width: 320px; border: 2px solid #667eea; border-radius: 8px;">
        </div>
    `;

    // Store the captured image data for processing
    window.employeeCapturedImageData = imageData;

    showResult('employeeResult', 'Employee photo captured successfully!', 'success');
}

// Stop employee camera
function stopEmployeeCamera() {
    if (employeeStream) {
        employeeStream.getTracks().forEach(track => track.stop());
        employeeStream = null;
    }

    const video = document.getElementById('employeeVideo');
    const startBtn = document.getElementById('startEmployeeCameraBtn');
    const captureBtn = document.getElementById('captureEmployeePhotoBtn');
    const stopBtn = document.getElementById('stopEmployeeCameraBtn');

    video.style.display = 'none';
    startBtn.style.display = 'inline-block';
    captureBtn.style.display = 'none';
    stopBtn.style.display = 'none';
}

// Process face capture (handles both upload and camera)
async function processFaceCapture() {
    const employeeId = document.getElementById('captureEmployeeId').value;
    const method = document.querySelector('input[name="captureMethod"]:checked').value;

    if (!employeeId) {
        showResult('captureResult', 'Please select an employee', 'error');
        return;
    }

    let imageData;

    if (method === 'upload') {
        const fileInput = document.getElementById('faceCaptureFile');
        if (!fileInput.files[0]) {
            showResult('captureResult', 'Please select a photo to upload', 'error');
            return;
        }
        imageData = await fileToBase64(fileInput.files[0]);
    } else {
        if (!window.capturedImageData) {
            showResult('captureResult', 'Please capture a photo first', 'error');
            return;
        }
        imageData = window.capturedImageData;
    }

    // Extract base64 data (remove data:image/jpeg;base64, prefix)
    const base64Data = imageData.split(',')[1];

    try {
        const response = await fetch(`${API_BASE_URL}/employees/${employeeId}/capture-face`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer demo-token'
            },
            body: JSON.stringify({
                image_data: base64Data,
                capture_method: method
            })
        });

        if (response.ok) {
            const result = await response.json();
            showResult('captureResult', `Face captured successfully for ${result.employee_name}!`, 'success');
            loadEmployeesForCapture();
        } else {
            const error = await response.json();
            showResult('captureResult', `Error: ${error.detail}`, 'error');
        }
    } catch (error) {
        console.error('Error capturing face:', error);
        showResult('captureResult', 'Error capturing face: ' + error.message, 'error');
    }
}

// Process face verification (handles both upload and camera)
async function processFaceVerification() {
    const method = document.querySelector('input[name="verifyMethod"]:checked').value;

    let imageData;

    if (method === 'upload') {
        const fileInput = document.getElementById('faceVerifyFile');
        if (!fileInput.files[0]) {
            showResult('verifyResult', 'Please select a photo to upload', 'error');
            return;
        }
        imageData = await fileToBase64(fileInput.files[0]);
    } else {
        if (!window.verifyCapturedImageData) {
            showResult('verifyResult', 'Please capture a photo first', 'error');
            return;
        }
        imageData = window.verifyCapturedImageData;
    }

    // Extract base64 data (remove data:image/jpeg;base64, prefix)
    const base64Data = imageData.split(',')[1];

    try {
        const response = await fetch(`${API_BASE_URL}/face/verify`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer demo-token'
            },
            body: JSON.stringify({
                image_data: base64Data,
                verification_method: method
            })
        });

        if (response.ok) {
            const result = await response.json();
            displayVerificationResult(result);
        } else {
            const error = await response.json();
            showResult('verifyResult', `Error: ${error.detail}`, 'error');
        }
    } catch (error) {
        console.error('Error verifying face:', error);
        showResult('verifyResult', 'Error verifying face: ' + error.message, 'error');
    }
}

// Display verification result
function displayVerificationResult(result) {
    const resultsDiv = document.getElementById('verifyResult');

    const isSuccess = result.access_granted;
    const statusClass = isSuccess ? 'success' : 'error';
    const statusIcon = isSuccess ? 'check-circle' : 'times-circle';
    const statusText = isSuccess ? 'Access Granted' : 'Access Denied';

    resultsDiv.innerHTML = `
        <div class="alert alert-${statusClass}">
            <div class="row">
                <div class="col-md-8">
                    <h5><i class="fas fa-${statusIcon} me-2"></i>${statusText}</h5>
                    <p><strong>Employee:</strong> ${result.employee_name || 'Unknown'}</p>
                    <p><strong>Employee ID:</strong> ${result.employee_id || 'N/A'}</p>
                    <p><strong>Confidence:</strong> ${(result.confidence * 100).toFixed(1)}%</p>
                    <p><strong>Reason:</strong> ${result.reason}</p>
                    <p><strong>Time:</strong> ${new Date(result.timestamp).toLocaleString()}</p>
                </div>
                <div class="col-md-4 text-center">
                    <i class="fas fa-${statusIcon} fa-5x text-${statusClass}"></i>
                </div>
            </div>
        </div>
    `;

    // Reload face recognition stats
    loadFaceRecognitionStats();
}

// Utility functions
function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.onload = () => resolve(reader.result);
        reader.onerror = error => reject(error);
    });
}

function previewImage(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);

    if (input.files && input.files[0]) {
        const reader = new FileReader();
        reader.onload = function (e) {
            preview.innerHTML = `
                <div style="text-align: center;">
                    <h4>Preview:</h4>
                    <img src="${e.target.result}" style="max-width: 320px; border: 2px solid #667eea; border-radius: 8px;">
                </div>
            `;
        };
        reader.readAsDataURL(input.files[0]);
    }
}

// Access Logs Functions
async function loadAccessLogs() {
    try {
        const response = await fetch(`${API_BASE_URL}/access/history`);
        const logs = await response.json();
        accessLogs = logs;
        renderAccessLogs();
    } catch (error) {
        console.error('Error loading access logs:', error);
    }
}

function renderAccessLogs() {
    const container = document.getElementById('accessLogsList');
    if (!container) return;

    container.innerHTML = '';

    accessLogs.forEach(log => {
        const logDiv = document.createElement('div');
        logDiv.className = `access-log ${log.access_granted ? '' : 'denied'}`;
        logDiv.innerHTML = `
            <div class="row">
                <div class="col-md-8">
                    <h6>${log.employee_name || 'Unknown Employee'}</h6>
                    <p><strong>Employee ID:</strong> ${log.employee_id || 'N/A'}</p>
                    <p><strong>Status:</strong> ${log.access_granted ? 'Granted' : 'Denied'}</p>
                    <p><strong>Reason:</strong> ${log.reason}</p>
                    <p><strong>Confidence:</strong> ${(log.confidence * 100).toFixed(1)}%</p>
                </div>
                <div class="col-md-4">
                    <p><strong>Time:</strong> ${new Date(log.timestamp).toLocaleString()}</p>
                    <p><strong>Camera:</strong> ${log.camera_id || 'N/A'}</p>
                </div>
            </div>
        `;
        container.appendChild(logDiv);
    });
}

// System Status Functions
async function loadSystemStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/status`);
        systemStatus = await response.json();
    } catch (error) {
        console.error('Error loading system status:', error);
    }
}

async function loadCameras() {
    try {
        const response = await fetch(`${API_BASE_URL}/cameras`);
        const cameraData = await response.json();
        cameras = {};
        if (Array.isArray(cameraData)) {
            cameraData.forEach(cam => {
                cameras[cam.camera_id] = cam;
            });
        }
    } catch (error) {
        console.error('Error loading cameras:', error);
    }
}

// Periodic updates
function startPeriodicUpdates() {
    setInterval(() => {
        loadSystemStatus();
        loadAccessLogs();
    }, 5000); // Update every 5 seconds
}

// Load dashboard
function loadDashboard() {
    showSection('dashboard');
    loadStats();
}

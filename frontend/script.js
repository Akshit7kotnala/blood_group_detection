// Blood Group Detection System - Frontend JavaScript
// Handles UI interactions, API calls, and data visualization

// Configuration
const API_BASE_URL = 'http://localhost:8000';
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB
const ALLOWED_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/bmp'];

// Global variables
let currentFile = null;
let predictionResults = null;
let probabilityChart = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const imagePreview = document.getElementById('imagePreview');
const previewImg = document.getElementById('previewImg');
const loadingSection = document.getElementById('loadingSection');
const resultsSection = document.getElementById('resultsSection');
const systemStatus = document.getElementById('systemStatus');
const cameraScanBtn = document.getElementById('cameraScanBtn');
const scannerHelpText = document.getElementById('scannerHelpText');
const deviceScanBtn = document.getElementById('deviceScanBtn');
const deviceScannerText = document.getElementById('deviceScannerText');

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    checkSystemStatus();
});

function initializeApp() {
    console.log('🚀 Blood Group Detection System initialized');
    configureScannerAvailability();
    checkDeviceScannerStatus();
    
    // Check if API is available
    fetch(`${API_BASE_URL}/health`)
        .then(response => response.json())
        .then(data => {
            updateSystemStatus('healthy', 'System Ready');
            console.log('✅ API connection established');
        })
        .catch(error => {
            updateSystemStatus('error', 'API Unavailable');
            console.error('❌ API connection failed:', error);
        });
}

function setupEventListeners() {
    // File input change
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag and drop
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleFileDrop);
    
    // Click to upload, but let action buttons handle their own clicks.
    uploadArea.addEventListener('click', handleUploadAreaClick);
    
    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });
}

function handleUploadAreaClick(event) {
    const interactiveTarget = event.target.closest('button, input, a');
    if (interactiveTarget) {
        return;
    }

    fileInput.click();
}

function configureScannerAvailability() {
    const supportsCamera = !!(navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function');
    const isLocalFile = window.location.protocol === 'file:';

    if (!cameraScanBtn || !scannerHelpText) {
        return;
    }

    if (supportsCamera) {
        cameraScanBtn.disabled = false;
        cameraScanBtn.title = '';
        return;
    }

    cameraScanBtn.disabled = true;
    cameraScanBtn.title = 'Camera capture is unavailable in this browser context';

    scannerHelpText.textContent = isLocalFile
        ? 'Open the app from http://localhost:8000 to use the camera. Mac Touch ID is not available to this app.'
        : 'Camera capture is unavailable in this browser. Upload a fingerprint image instead. Mac Touch ID is not available to this app.';
}

async function checkDeviceScannerStatus() {
    if (!deviceScanBtn || !deviceScannerText) {
        return;
    }

    deviceScanBtn.disabled = true;
    deviceScanBtn.title = 'Checking fingerprint device helper...';
    deviceScannerText.textContent = 'Checking for a local fingerprint device helper...';

    try {
        const response = await fetch(`${API_BASE_URL}/device-scanner/status`);
        const data = await response.json();

        if (!response.ok || !data.available) {
            deviceScanBtn.disabled = true;
            deviceScanBtn.title = 'Local fingerprint device helper is unavailable';
            deviceScannerText.textContent = data.message || 'Fingerprint device helper is unavailable.';
            return;
        }

        deviceScanBtn.disabled = false;
        deviceScanBtn.title = '';
        deviceScannerText.textContent = data.message || `Fingerprint device ready via ${data.configured_url}`;
    } catch (error) {
        deviceScanBtn.disabled = true;
        deviceScanBtn.title = 'Unable to reach the API';
        deviceScannerText.textContent = 'Unable to check fingerprint device status right now.';
    }
}

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

function handleDragOver(e) {
    uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    uploadArea.classList.remove('dragover');
}

function handleFileDrop(e) {
    uploadArea.classList.remove('dragover');
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    // Validate file
    const validation = validateFile(file);
    if (!validation.valid) {
        showError(validation.message);
        return;
    }
    
    currentFile = file;
    displayImagePreview(file);
}

function validateFile(file) {
    // Check file type
    if (!ALLOWED_TYPES.includes(file.type)) {
        return {
            valid: false,
            message: `Invalid file type. Please upload: ${ALLOWED_TYPES.join(', ')}`
        };
    }
    
    // Check file size
    if (file.size > MAX_FILE_SIZE) {
        return {
            valid: false,
            message: `File too large. Maximum size: ${(MAX_FILE_SIZE / (1024 * 1024)).toFixed(1)}MB`
        };
    }
    
    return { valid: true };
}

function displayImagePreview(file) {
    const reader = new FileReader();
    
    reader.onload = function(e) {
        previewImg.src = e.target.result;
        
        // Update file info
        document.getElementById('fileName').textContent = file.name;
        document.getElementById('fileSize').textContent = formatFileSize(file.size);
        
        // Get image dimensions
        previewImg.onload = function() {
            document.getElementById('imageDimensions').textContent = 
                `${this.naturalWidth} × ${this.naturalHeight}`;
        };
        
        // Show preview section
        uploadArea.style.display = 'none';
        imagePreview.style.display = 'block';
        imagePreview.classList.add('fade-in');
    };
    
    reader.readAsDataURL(file);
}

function displayScannedPreview(file, dataUrl, sourceLabel) {
    currentFile = file;
    previewImg.src = dataUrl;
    document.getElementById('fileName').textContent = `${file.name} (${sourceLabel})`;
    document.getElementById('fileSize').textContent = formatFileSize(file.size);

    previewImg.onload = function() {
        document.getElementById('imageDimensions').textContent =
            `${this.naturalWidth} × ${this.naturalHeight}`;
    };

    uploadArea.style.display = 'none';
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    imagePreview.style.display = 'block';
    imagePreview.classList.add('fade-in');
}

function startPrediction() {
    if (!currentFile) {
        showError('No file selected');
        return;
    }
    
    // Hide preview and show loading
    imagePreview.style.display = 'none';
    loadingSection.style.display = 'block';
    loadingSection.classList.add('fade-in');
    
    // Start prediction process
    predictBloodGroup(currentFile);
}

async function predictBloodGroup(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    // Update loading status
    updateLoadingStatus('Uploading image...');
    
    try {
        const response = await fetch(`${API_BASE_URL}/predict`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        updateLoadingStatus('Processing with AI models...');
        
        const results = await response.json();
        predictionResults = results;
        
        updateLoadingStatus('Generating results...');
        
        // Simulate processing time for better UX
        setTimeout(() => {
            displayResults(results);
        }, 1000);
        
    } catch (error) {
        console.error('Prediction error:', error);
        showError(`Prediction failed: ${error.message}`);
        resetUpload();
    }
}

function displayResults(results) {
    // Hide loading and show results
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'block';
    resultsSection.classList.add('fade-in');
    
    // Display consensus result
    displayConsensusResult(results.consensus);
    
    // Display individual model results
    displayModelResults(results.predictions);
    
    // Display detailed analysis
    displayDetailedAnalysis(results);
    
    // Update stats
    updateAnalysisStats(results);
}

function displayConsensusResult(consensus) {
    document.getElementById('consensusBloodGroup').textContent = consensus.prediction;
    document.getElementById('consensusConfidence').textContent = 
        `${(consensus.confidence * 100).toFixed(1)}%`;
    
    const details = `Based on ${consensus.voting_models || consensus.total_models} AI models`;
    document.getElementById('consensusDetails').textContent = details;
}

function displayModelResults(predictions) {
    const modelsGrid = document.getElementById('modelsGrid');
    modelsGrid.innerHTML = '';
    
    // Find best performing model
    let bestModel = null;
    let bestConfidence = 0;
    
    Object.entries(predictions).forEach(([modelName, result]) => {
        if (result.confidence > bestConfidence) {
            bestConfidence = result.confidence;
            bestModel = modelName;
        }
    });
    
    // Create model cards
    Object.entries(predictions).forEach(([modelName, result]) => {
        const modelCard = createModelCard(modelName, result, modelName === bestModel);
        modelsGrid.appendChild(modelCard);
    });
}

function createModelCard(modelName, result, isBest) {
    const card = document.createElement('div');
    card.className = `model-card ${isBest ? 'best-model' : ''}`;
    
    const confidence = result.confidence * 100;
    
    card.innerHTML = `
        <div class="model-header">
            <span class="model-name">${modelName.toUpperCase()}</span>
            <span class="model-badge ${isBest ? 'best' : ''}">${isBest ? 'BEST' : 'AI'}</span>
        </div>
        <div class="model-prediction">${result.prediction || 'Error'}</div>
        <div class="model-confidence">Confidence: ${confidence.toFixed(1)}%</div>
        <div class="confidence-bar">
            <div class="confidence-fill" style="width: ${confidence}%"></div>
        </div>
        <div class="model-description">${result.description || ''}</div>
    `;
    
    return card;
}

function displayDetailedAnalysis(results) {
    // Create probability chart
    createProbabilityChart(results.predictions);
}

function createProbabilityChart(predictions) {
    const ctx = document.getElementById('probabilityChart').getContext('2d');
    
    // Destroy existing chart
    if (probabilityChart) {
        probabilityChart.destroy();
    }
    
    // Prepare data for chart
    const bloodGroups = ['A+', 'A-', 'AB+', 'AB-', 'B+', 'B-', 'O+', 'O-'];
    const datasets = [];
    
    const colors = [
        'rgba(102, 126, 234, 0.8)',
        'rgba(72, 187, 120, 0.8)',
        'rgba(245, 101, 101, 0.8)',
        'rgba(246, 173, 85, 0.8)'
    ];
    
    let colorIndex = 0;
    Object.entries(predictions).forEach(([modelName, result]) => {
        if (result.probabilities) {
            const data = bloodGroups.map(bg => (result.probabilities[bg] * 100) || 0);
            
            datasets.push({
                label: modelName.toUpperCase(),
                data: data,
                backgroundColor: colors[colorIndex % colors.length],
                borderColor: colors[colorIndex % colors.length].replace('0.8', '1'),
                borderWidth: 2
            });
            
            colorIndex++;
        }
    });
    
    probabilityChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: bloodGroups,
            datasets: datasets
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Prediction Probabilities by Model (%)'
                },
                legend: {
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Probability (%)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Blood Groups'
                    }
                }
            }
        }
    });
}

function updateAnalysisStats(results) {
    document.getElementById('processingTime').textContent = 
        `${results.processing_time.toFixed(2)}s`;
    
    const modelsUsed = Object.keys(results.predictions).length;
    document.getElementById('modelsUsed').textContent = `${modelsUsed}/4`;
    
    document.getElementById('requestId').textContent = 
        results.request_id.substring(0, 8) + '...';
}

function updateLoadingStatus(status) {
    document.getElementById('loadingStatus').textContent = status;
}

function updateSystemStatus(status, message) {
    const statusElement = document.getElementById('systemStatus');
    const icon = statusElement.querySelector('i');
    
    // Remove existing status classes
    statusElement.classList.remove('status-healthy', 'status-error', 'status-warning');
    
    // Add new status class
    statusElement.classList.add(`status-${status}`);
    statusElement.innerHTML = `<i class="fas fa-circle"></i> ${message}`;
}

function resetUpload() {
    // Reset all sections
    imagePreview.style.display = 'none';
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    uploadArea.style.display = 'block';
    
    // Reset file input
    fileInput.value = '';
    currentFile = null;
    predictionResults = null;
    
    // Destroy chart if exists
    if (probabilityChart) {
        probabilityChart.destroy();
        probabilityChart = null;
    }
}

async function captureFromDevice() {
    if (!deviceScanBtn || deviceScanBtn.disabled) {
        showError('Fingerprint device helper is not available right now.');
        return;
    }

    deviceScanBtn.disabled = true;
    const originalLabel = deviceScanBtn.innerHTML;
    deviceScanBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Scanning...';
    deviceScannerText.textContent = 'Waiting for the fingerprint device to capture an image...';

    try {
        const response = await fetch(`${API_BASE_URL}/device-scanner/capture`, {
            method: 'POST'
        });

        if (!response.ok) {
            const errorPayload = await response.json().catch(() => ({}));
            throw new Error(errorPayload.detail || 'Device capture failed');
        }

        const blob = await response.blob();
        const contentType = blob.type || 'image/png';
        const fileExtension = contentType.includes('jpeg') ? 'jpg'
            : contentType.includes('bmp') ? 'bmp'
            : contentType.includes('tiff') ? 'tiff'
            : 'png';
        const scannedFile = new File([blob], `fingerprint_device_scan.${fileExtension}`, {
            type: contentType
        });
        const objectUrl = URL.createObjectURL(blob);

        displayScannedPreview(scannedFile, objectUrl, 'Fingerprint Device');
        deviceScannerText.textContent = 'Fingerprint captured from the external device.';
    } catch (error) {
        console.error('Device scanner error:', error);
        showError(error.message || 'Fingerprint device capture failed');
        deviceScannerText.textContent = 'Fingerprint device capture failed. Check the helper service and scanner connection.';
        checkDeviceScannerStatus();
    } finally {
        deviceScanBtn.innerHTML = originalLabel;
        if (!deviceScanBtn.title) {
            deviceScanBtn.disabled = false;
        }
    }
}

function showError(message) {
    // Create error notification
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-notification';
    errorDiv.innerHTML = `
        <div class="error-content">
            <i class="fas fa-exclamation-triangle"></i>
            <span>${message}</span>
            <button onclick="this.parentElement.parentElement.remove()">
                <i class="fas fa-times"></i>
            </button>
        </div>
    `;
    
    document.body.appendChild(errorDiv);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (errorDiv.parentElement) {
            errorDiv.remove();
        }
    }, 5000);
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// API Status and Information Functions
async function checkSystemStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/status`);
        const data = await response.json();
        
        const modelsLoaded = data.models_loaded;
        const totalModels = data.total_models;
        
        if (modelsLoaded === totalModels) {
            updateSystemStatus('healthy', `All ${totalModels} models ready`);
        } else if (modelsLoaded > 0) {
            updateSystemStatus('warning', `${modelsLoaded}/${totalModels} models ready`);
        } else {
            updateSystemStatus('error', 'No models loaded');
        }
        
    } catch (error) {
        updateSystemStatus('error', 'API Unavailable');
    }
}

function showSystemStatus() {
    fetch(`${API_BASE_URL}/status`)
        .then(response => response.json())
        .then(data => {
            const modalBody = document.getElementById('statusModalBody');
            modalBody.innerHTML = `
                <div class="status-info">
                    <h4>System Health: ${data.status}</h4>
                    <p>Models Loaded: ${data.models_loaded}/${data.total_models}</p>
                    <p>Uptime: ${data.uptime}</p>
                    
                    <h4>Model Status:</h4>
                    <div class="model-status-grid">
                        ${Object.entries(data.model_info).map(([name, info]) => `
                            <div class="model-status-item">
                                <span class="model-name">${name.toUpperCase()}</span>
                                <span class="model-status ${info.loaded ? 'loaded' : 'error'}">
                                    ${info.loaded ? '✅ Loaded' : '❌ Error'}
                                </span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
            
            document.getElementById('statusModal').style.display = 'flex';
        })
        .catch(error => {
            showError('Failed to fetch system status');
        });
}

function showApiDocs() {
    window.open(`${API_BASE_URL}/docs`, '_blank');
}

function showAbout() {
    alert('Blood Group Detection System\n\nA final year project demonstrating AI-powered blood group prediction from fingerprint images using multiple deep learning models.\n\nDeveloped with FastAPI, TensorFlow, and modern web technologies.');
}

function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Download and Share Functions
function downloadResults() {
    if (!predictionResults) {
        showError('No results to download');
        return;
    }
    
    const results = {
        timestamp: new Date().toISOString(),
        filename: currentFile ? currentFile.name : 'unknown',
        consensus: predictionResults.consensus,
        predictions: predictionResults.predictions,
        processing_time: predictionResults.processing_time,
        request_id: predictionResults.request_id
    };
    
    const blob = new Blob([JSON.stringify(results, null, 2)], {
        type: 'application/json'
    });
    
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `blood_group_prediction_${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function shareResults() {
    if (!predictionResults) {
        showError('No results to share');
        return;
    }
    
    const shareText = `Blood Group Prediction Results:\n` +
        `Consensus: ${predictionResults.consensus.prediction} ` +
        `(${(predictionResults.consensus.confidence * 100).toFixed(1)}% confidence)\n` +
        `Processed by ${Object.keys(predictionResults.predictions).length} AI models`;
    
    if (navigator.share) {
        navigator.share({
            title: 'Blood Group Detection Results',
            text: shareText
        });
    } else {
        // Fallback: copy to clipboard
        navigator.clipboard.writeText(shareText).then(() => {
            showError('Results copied to clipboard!');
        });
    }
}

// Add CSS for error notifications
const errorStyles = `
    .error-notification {
        position: fixed;
        top: 20px;
        right: 20px;
        background: #f56565;
        color: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 4px 20px rgba(245, 101, 101, 0.3);
        z-index: 3000;
        animation: slideIn 0.3s ease-out;
    }
    
    .error-content {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    
    .error-content button {
        background: none;
        border: none;
        color: white;
        cursor: pointer;
        font-size: 1.2rem;
    }
    
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    .status-healthy { background: #48bb78 !important; }
    .status-warning { background: #ed8936 !important; }
    .status-error { background: #f56565 !important; }
    
    .model-status-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 1rem;
        margin-top: 1rem;
    }
    
    .model-status-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.5rem;
        background: #f7fafc;
        border-radius: 6px;
    }
    
    .model-status.loaded {
        color: #48bb78;
        font-weight: 600;
    }
    
    .model-status.error {
        color: #f56565;
        font-weight: 600;
    }
`;

// Inject error styles
const styleSheet = document.createElement('style');
styleSheet.textContent = errorStyles;
document.head.appendChild(styleSheet);

// ================================
// FINGERPRINT SCANNER FEATURE
// ================================

let cameraStream = null;
let facingMode = 'environment'; // Start with back camera
let scannedImageBlob = null;

function openScanner() {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
        configureScannerAvailability();
        showError('Camera capture is unavailable here. Open the app at http://localhost:8000 or upload an image file.');
        return;
    }

    const overlay = document.getElementById('scannerOverlay');
    overlay.style.display = 'block';
    document.body.style.overflow = 'hidden';
    startCamera();
}

function closeScanner() {
    stopCamera();
    const overlay = document.getElementById('scannerOverlay');
    overlay.style.display = 'none';
    document.body.style.overflow = '';
    
    // Reset scanner state
    document.getElementById('scannerPreview').style.display = 'none';
    document.querySelector('.scanner-body').style.display = 'flex';
    document.getElementById('scanLine').classList.remove('scanning');
    document.getElementById('captureBtn').classList.remove('scanning');
    document.getElementById('scannerStatusText').textContent = 'Place a finger close to the camera and keep it steady';
    scannedImageBlob = null;
}

async function startCamera() {
    try {
        if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
            const isLocalFile = window.location.protocol === 'file:';
            const contextHint = isLocalFile
                ? 'Open the app through the backend server at http://localhost:8000 instead of opening index.html directly.'
                : 'Use a modern browser and open the app from http://localhost:8000 or another secure origin.';

            document.getElementById('scannerStatusText').textContent =
                `Camera not supported in this browser context. ${contextHint}`;
            configureScannerAvailability();
            return;
        }

        // Stop existing stream if any
        if (cameraStream) {
            cameraStream.getTracks().forEach(track => track.stop());
        }
        
        const constraints = {
            video: {
                facingMode: facingMode,
                width: { ideal: 1280 },
                height: { ideal: 720 },
                focusMode: 'continuous'
            }
        };
        
        cameraStream = await navigator.mediaDevices.getUserMedia(constraints);
        const video = document.getElementById('cameraFeed');
        video.srcObject = cameraStream;
        
        document.getElementById('scannerStatusText').textContent = 'Place a finger close to the camera and keep it steady';
        console.log('📷 Camera started successfully');
        
    } catch (error) {
        console.error('Camera error:', error);
        
        if (error.name === 'NotAllowedError') {
            document.getElementById('scannerStatusText').textContent = 'Camera permission denied. Please allow camera access.';
        } else if (error.name === 'NotFoundError') {
            document.getElementById('scannerStatusText').textContent = 'No camera found on this device.';
        } else {
            document.getElementById('scannerStatusText').textContent = 'Camera error: ' + error.message;
        }
    }
}

function stopCamera() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }
    const video = document.getElementById('cameraFeed');
    video.srcObject = null;
}

async function switchCamera() {
    facingMode = facingMode === 'environment' ? 'user' : 'environment';
    await startCamera();
}

function captureFingerprint() {
    const captureBtn = document.getElementById('captureBtn');
    const scanLine = document.getElementById('scanLine');
    const statusText = document.getElementById('scannerStatusText');
    
    // Start scanning animation
    captureBtn.classList.add('scanning');
    scanLine.classList.add('scanning');
    statusText.textContent = 'Capturing camera image...';
    
    // Add flash element if not exists
    let flash = document.querySelector('.scanner-flash');
    if (!flash) {
        flash = document.createElement('div');
        flash.className = 'scanner-flash';
        document.querySelector('.camera-viewport').appendChild(flash);
    }
    
    // Vibrate on mobile if available
    if (navigator.vibrate) {
        navigator.vibrate([100, 50, 100]);
    }
    
    // Capture after scanning animation plays
    setTimeout(() => {
        // Flash effect
        flash.classList.add('flash');
        setTimeout(() => flash.classList.remove('flash'), 300);
        
        // Capture the frame
        const video = document.getElementById('cameraFeed');
        const canvas = document.getElementById('scannerCanvas');
        
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        // Convert to blob for upload
        canvas.toBlob(function(blob) {
            scannedImageBlob = blob;
            
            // Show preview
            const capturedImg = document.getElementById('capturedImage');
            capturedImg.src = canvas.toDataURL('image/jpeg', 0.9);
            
            // Switch to preview mode
            document.querySelector('.scanner-body').style.display = 'none';
            document.getElementById('scannerPreview').style.display = 'flex';
            
            // Reset scan state
            captureBtn.classList.remove('scanning');
            scanLine.classList.remove('scanning');
            statusText.textContent = 'Capture complete!';
            
            // Vibrate success
            if (navigator.vibrate) {
                navigator.vibrate(200);
            }
            
            console.log('📸 Fingerprint captured successfully');
            
        }, 'image/jpeg', 0.9);
        
    }, 1800); // Match scan animation duration
}

function retakeScan() {
    scannedImageBlob = null;
    document.getElementById('scannerPreview').style.display = 'none';
    document.querySelector('.scanner-body').style.display = 'flex';
    document.getElementById('scannerStatusText').textContent = 'Place a finger close to the camera and keep it steady';
}

function analyzeScannedImage() {
    if (!scannedImageBlob) {
        showError('No scanned image available');
        return;
    }
    
    // Create a File object from the blob
    const scannedFile = new File([scannedImageBlob], 'fingerprint_scan.jpg', {
        type: 'image/jpeg'
    });
    
    // Close scanner
    closeScanner();
    
    // Set as current file and show preview in main page
    // Display the scanned image in the main preview
    const reader = new FileReader();
    reader.onload = function(e) {
        displayScannedPreview(scannedFile, e.target.result, 'Camera');
    };
    reader.readAsDataURL(scannedFile);
}

console.log('🎨 Frontend JavaScript loaded successfully');

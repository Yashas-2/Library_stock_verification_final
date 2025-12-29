/**
 * Book Scanner Application
 * Handles barcode scanning, camera scanning, and manual entry
 */

console.log('=== SCANNER.JS FILE LOADING ===');

class BookScanner {
    constructor(config) {
        this.config = config;
        this.currentMode = 'barcode';
        this.cameraStream = null;
        this.codeReader = null;
        this.soundEnabled = true;
        this.stats = {
            todayScans: 0,
            validScans: 0,
            invalidScans: 0
        };
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.loadStats();
        this.setupSounds();
    }
    
    setupEventListeners() {
        // Mode selection
        document.querySelectorAll('.btn-mode').forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.switchMode(btn.dataset.mode);
            });
        });
        
        // Barcode input
        const barcodeInput = document.getElementById('barcodeInput');
        if (barcodeInput) {
            barcodeInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.handleBarcodeScan(e.target.value);
                    e.target.value = '';
                }
            });
        }
        
        // Manual submit
        const manualSubmit = document.getElementById('manualSubmit');
        if (manualSubmit) {
            manualSubmit.addEventListener('click', () => {
                const input = document.getElementById('manualInput');
                if (input.value.trim()) {
                    this.handleBarcodeScan(input.value.trim());
                    input.value = '';
                }
            });
        }
        
        // Manual input enter key
        const manualInput = document.getElementById('manualInput');
        if (manualInput) {
            manualInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.handleBarcodeScan(e.target.value.trim());
                    e.target.value = '';
                }
            });
        }
        
        // Camera controls
        const startCamera = document.getElementById('startCamera');
        if (startCamera) {
            startCamera.addEventListener('click', () => this.startCamera());
        }
        
        const stopCamera = document.getElementById('stopCamera');
        if (stopCamera) {
            stopCamera.addEventListener('click', () => this.stopCamera());
        }
        
        const captureImage = document.getElementById('captureImage');
        if (captureImage) {
            captureImage.addEventListener('click', () => this.captureAndScan());
        }
    }
    
    switchMode(mode) {
        this.currentMode = mode;
        
        // Update buttons
        document.querySelectorAll('.btn-mode').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[data-mode="${mode}"]`).classList.add('active');
        
        // Hide all sections
        document.getElementById('barcodeSection').style.display = 'none';
        document.getElementById('cameraSection').style.display = 'none';
        document.getElementById('manualSection').style.display = 'none';
        
        // Show selected section
        switch(mode) {
            case 'barcode':
                document.getElementById('barcodeSection').style.display = 'block';
                document.getElementById('barcodeInput').focus();
                this.stopCamera();
                break;
            case 'camera':
                document.getElementById('cameraSection').style.display = 'block';
                break;
            case 'manual':
                document.getElementById('manualSection').style.display = 'block';
                document.getElementById('manualInput').focus();
                this.stopCamera();
                break;
        }
    }
    
    async handleBarcodeScan(identifier) {
        if (!identifier || identifier.trim() === '') return;
        
        // Show loading
        this.showStatus('info', 'Processing...', '', true);
        
        try {
            const response = await fetch(this.config.scanEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.config.csrfToken
                },
                body: JSON.stringify({
                    identifier: identifier,
                    method: this.currentMode.toUpperCase()
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.handleSuccessfulScan(data);
            } else {
                this.handleFailedScan(data);
            }
            
        } catch (error) {
            console.error('Scan error:', error);
            this.showStatus('error', 'Error', 'Failed to process scan. Please try again.');
            this.playSound('error');
        }
    }
    
    handleSuccessfulScan(data) {
        if (data.is_valid) {
            // Valid book scan
            this.playSound('success');
            this.stats.validScans++;
            this.stats.todayScans++;
            
            let bookInfo = '';
            if (data.book) {
                bookInfo = `
                    <div class="book-info">
                        <div class="book-info-item">
                            <span>Accession No:</span>
                            <strong>${data.book.accession_number}</strong>
                        </div>
                        <div class="book-info-item">
                            <span>Title:</span>
                            <strong>${data.book.title}</strong>
                        </div>
                        <div class="book-info-item">
                            <span>Authors:</span>
                            <strong>${data.book.authors}</strong>
                        </div>
                        ${data.book.publisher ? `
                        <div class="book-info-item">
                            <span>Publisher:</span>
                            <strong>${data.book.publisher}</strong>
                        </div>
                        ` : ''}
                    </div>
                `;
            }
            
            this.showStatus('success', 'Valid Book Scanned!', bookInfo);
            
        } else {
            // Extra book (not in catalog)
            this.playSound('warning');
            this.stats.invalidScans++;
            this.stats.todayScans++;
            
            this.showStatus(
                'warning', 
                'Extra Book Detected', 
                `<p>Accession No: <strong>${data.scanned_identifier}</strong></p>
                 <p class="text-warning">This book is not in the master catalog.</p>`
            );
        }
        
        this.updateStats();
        this.addToRecentScans(data);
    }
    
    handleFailedScan(data) {
        this.playSound('error');
        
        if (data.duplicate) {
            this.showStatus(
                'warning',
                'Duplicate Scan',
                `<p>This book has already been scanned.</p>
                 <p><small>Scanned by: ${data.scanned_by} at ${data.scanned_at}</small></p>`
            );
        } else {
            this.showStatus('error', 'Scan Failed', data.error || 'Unknown error occurred');
        }
    }
    
    showStatus(type, title, message, loading = false) {
        const statusDiv = document.getElementById('scanStatus');
        statusDiv.style.display = 'block';
        statusDiv.className = `scan-status ${type} text-center`;
        
        let icon = '';
        switch(type) {
            case 'success':
                icon = '<i class="fas fa-check-circle text-success scan-status-icon"></i>';
                break;
            case 'error':
                icon = '<i class="fas fa-times-circle text-danger scan-status-icon"></i>';
                break;
            case 'warning':
                icon = '<i class="fas fa-exclamation-triangle text-warning scan-status-icon"></i>';
                break;
            case 'info':
                icon = '<i class="fas fa-spinner fa-spin scan-status-icon"></i>';
                break;
        }
        
        statusDiv.innerHTML = `
            ${icon}
            <h4>${title}</h4>
            ${message}
        `;
        
        if (!loading) {
            setTimeout(() => {
                statusDiv.style.display = 'none';
            }, 5000);
        }
    }
    
    async startCamera() {
        try {
            this.cameraStream = await navigator.mediaDevices.getUserMedia({ 
                video: { facingMode: 'environment' } 
            });
            
            const video = document.getElementById('cameraPreview');
            video.srcObject = this.cameraStream;
            
            document.getElementById('startCamera').style.display = 'none';
            document.getElementById('stopCamera').style.display = 'inline-block';
            document.getElementById('captureImage').style.display = 'inline-block';
            
            // Initialize barcode reader
            this.initBarcodeReader();
            
        } catch (error) {
            console.error('Camera error:', error);
            alert('Unable to access camera. Please check permissions.');
        }
    }
    
    stopCamera() {
        if (this.cameraStream) {
            this.cameraStream.getTracks().forEach(track => track.stop());
            this.cameraStream = null;
        }
        
        const video = document.getElementById('cameraPreview');
        if (video) {
            video.srcObject = null;
        }
        
        document.getElementById('startCamera').style.display = 'inline-block';
        document.getElementById('stopCamera').style.display = 'none';
        document.getElementById('captureImage').style.display = 'none';
    }
    
    async initBarcodeReader() {
        // Using ZXing library for barcode detection
        if (typeof ZXing !== 'undefined') {
            this.codeReader = new ZXing.BrowserMultiFormatReader();
            this.startContinuousScanning();
        }
    }
    
    async startContinuousScanning() {
        const video = document.getElementById('cameraPreview');
        
        try {
            await this.codeReader.decodeFromVideoDevice(null, video, (result, err) => {
                if (result) {
                    this.handleBarcodeScan(result.text);
                    // Add a small delay to prevent duplicate scans
                    this.codeReader.reset();
                    setTimeout(() => {
                        if (this.cameraStream) {
                            this.startContinuousScanning();
                        }
                    }, 2000);
                }
            });
        } catch (error) {
            console.error('Scanning error:', error);
        }
    }
    
    captureAndScan() {
        const video = document.getElementById('cameraPreview');
        const canvas = document.getElementById('cameraCanvas');
        const context = canvas.getContext('2d');
        
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        context.drawImage(video, 0, 0);
        
        // Try to decode barcode from captured image
        canvas.toBlob(async (blob) => {
            try {
                const result = await this.codeReader.decodeFromImageElement(canvas);
                if (result) {
                    this.handleBarcodeScan(result.text);
                }
            } catch (error) {
                this.showStatus('error', 'No Barcode Detected', 'Please try again with better lighting.');
            }
        });
    }
    
    updateStats() {
        document.getElementById('todayScansCount').textContent = this.stats.todayScans;
        document.getElementById('validScansCount').textContent = this.stats.validScans;
        document.getElementById('invalidScansCount').textContent = this.stats.invalidScans;
        
        // Update progress bar
        const progress = Math.min((this.stats.todayScans / 50) * 100, 100); // Assuming 50 as daily target
        document.getElementById('todayProgress').style.width = `${progress}%`;
    }
    
    addToRecentScans(data) {
        const scansList = document.getElementById('recentScansList');
        const scanItem = document.createElement('div');
        scanItem.className = `scan-item ${data.is_valid ? 'valid' : 'invalid'}`;
        
        const now = new Date();
        const timeStr = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
        
        let titleText = '';
        if (data.is_valid && data.book) {
            titleText = `<small class="text-muted">${data.book.title.substring(0, 30)}...</small>`;
        } else {
            titleText = '<small class="text-warning">Not in catalog</small>';
        }
        
        scanItem.innerHTML = `
            <div class="scan-indicator"></div>
            <div class="scan-details">
                <strong>${data.scanned_identifier}</strong>
                ${titleText}
            </div>
            <small class="text-muted">${timeStr}</small>
        `;
        
        // Add animation
        scanItem.style.animation = 'slideIn 0.3s ease';
        
        // Insert at the beginning
        if (scansList.firstChild) {
            scansList.insertBefore(scanItem, scansList.firstChild);
        } else {
            scansList.appendChild(scanItem);
        }
        
        // Remove oldest if more than 10
        while (scansList.children.length > 10) {
            scansList.removeChild(scansList.lastChild);
        }
    }
    
    loadStats() {
        // Load today's stats from local storage or server
        const savedStats = localStorage.getItem('scannerStats');
        if (savedStats) {
            const stats = JSON.parse(savedStats);
            const today = new Date().toDateString();
            if (stats.date === today) {
                this.stats = stats.data;
                this.updateStats();
            }
        }
    }
    
    saveStats() {
        const today = new Date().toDateString();
        localStorage.setItem('scannerStats', JSON.stringify({
            date: today,
            data: this.stats
        }));
    }
    
    setupSounds() {
        // Create audio context for feedback sounds
        this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
    
    playSound(type) {
        if (!this.soundEnabled) return;
        
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);
        
        switch(type) {
            case 'success':
                oscillator.frequency.value = 800;
                gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
                gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.3);
                oscillator.start(this.audioContext.currentTime);
                oscillator.stop(this.audioContext.currentTime + 0.3);
                break;
            case 'warning':
                oscillator.frequency.value = 600;
                gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
                gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.5);
                oscillator.start(this.audioContext.currentTime);
                oscillator.stop(this.audioContext.currentTime + 0.5);
                break;
            case 'error':
                oscillator.frequency.value = 400;
                gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
                gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.5);
                oscillator.start(this.audioContext.currentTime);
                oscillator.stop(this.audioContext.currentTime + 0.5);
                break;
        }
    }
}

// Auto-save stats on page unload
window.addEventListener('beforeunload', () => {
    if (window.scannerApp) {
        window.scannerApp.saveStats();
    }
});

console.log('About to initialize Excel upload handler...');
console.log('Script loaded, DOM state:', document.readyState);

// Excel Upload Handler
if (document.readyState === 'loading') {
    console.log('Waiting for DOMContentLoaded...');
    document.addEventListener('DOMContentLoaded', initializeExcelUpload);
} else {
    // DOM already loaded, initialize immediately
    console.log('DOM already loaded, initializing immediately...');
    initializeExcelUpload();
}

function initializeExcelUpload() {
    console.log('=== EXCEL UPLOAD HANDLER INITIALIZATION START ===');
    console.log('DOM ready state:', document.readyState);
    
    // Add global error handler for debugging
    window.addEventListener('error', function(e) {
        // Only log errors from our scripts, ignore extension errors
        if (e.filename && e.filename.includes('scanner')) {
            console.error('Scanner error caught:', e.error);
            console.error('Error message:', e.message);
            console.error('Error line:', e.lineno);
        }
    });
    
    const uploadBtn = document.getElementById('uploadExcelBtn');
    const fileInput = document.getElementById('excelFileInput');
    const uploadProgress = document.getElementById('uploadProgress');
    const uploadResult = document.getElementById('uploadResult');
    const excelModal = document.getElementById('excelUploadModal');
    
    console.log('Excel upload handler initialized');
    console.log('Upload button:', uploadBtn);
    console.log('File input:', fileInput);
    console.log('Upload progress:', uploadProgress);
    console.log('Upload result:', uploadResult);
    console.log('Excel modal:', excelModal);
    
    if (uploadBtn && fileInput) {
        console.log('Upload button and file input found, attaching event listener');
        uploadBtn.addEventListener('click', async function(e) {
            e.preventDefault(); // Prevent any default button behavior
            e.stopPropagation(); // Stop event from bubbling
            console.log('=== UPLOAD BUTTON CLICKED ===' + new Date().toISOString());
            console.log('Upload button clicked');
            const file = fileInput.files[0];
            console.log('Selected file:', file);
            
            if (!file) {
                uploadResult.style.display = 'block';
                uploadResult.className = 'alert alert-warning';
                uploadResult.innerHTML = '<i class="fas fa-exclamation-triangle me-2"></i>Please select an Excel file first.';
                return;
            }
            
            // Validate file type
            const fileName = file.name.toLowerCase();
            console.log('Validating file type:', fileName);
            if (!fileName.endsWith('.xlsx') && !fileName.endsWith('.xls')) {
                uploadResult.style.display = 'block';
                uploadResult.className = 'alert alert-danger';
                uploadResult.innerHTML = '<i class="fas fa-exclamation-triangle me-2"></i>Please select a valid Excel file (.xlsx or .xls)';
                return;
            }
            
            console.log('File validation passed, starting upload...');
            
            // Show progress immediately
            if (uploadProgress) {
                uploadProgress.style.display = 'block';
                console.log('Progress indicator shown');
            }
            if (uploadResult) {
                uploadResult.style.display = 'none';
            }
            uploadBtn.disabled = true;
            uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i> Processing...';
            console.log('Button disabled and text updated');
            
            const formData = new FormData();
            formData.append('excel_file', file);
            console.log('FormData created with file:', file.name);
            
            // Get CSRF token from multiple possible sources
            // First try to get from the form itself
            let csrfToken = document.querySelector('#excelUploadForm [name=csrfmiddlewaretoken]')?.value;
            if (!csrfToken) {
                csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            }
            if (!csrfToken) {
                csrfToken = document.querySelector('input[name=csrfmiddlewaretoken]')?.value;
            }
            if (!csrfToken) {
                csrfToken = document.querySelector('meta[name=csrf-token]')?.content;
            }
            if (!csrfToken) {
                const cookies = document.cookie.split(';');
                for (let cookie of cookies) {
                    const [name, value] = cookie.trim().split('=');
                    if (name === 'csrftoken') {
                        csrfToken = value;
                        break;
                    }
                }
            }
            
            if (!csrfToken) {
                console.error('CSRF token not found in any location');
                console.log('Checked locations:');
                console.log('1. Form CSRF token:', document.querySelector('#excelUploadForm [name=csrfmiddlewaretoken]'));
                console.log('2. Page CSRF token:', document.querySelector('[name=csrfmiddlewaretoken]'));
                console.log('3. Meta CSRF token:', document.querySelector('meta[name=csrf-token]'));
                console.log('4. Cookies:', document.cookie);
                uploadProgress.style.display = 'none';
                uploadBtn.disabled = false;
                uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i> Upload & Process';
                uploadResult.style.display = 'block';
                uploadResult.className = 'alert alert-danger';
                uploadResult.innerHTML = `
                    <h6><i class="fas fa-exclamation-triangle me-2"></i>Security Error</h6>
                    <p class="mb-0">CSRF token not found. Please refresh the page and try again.</p>
                    <small class="text-muted d-block mt-1">If the problem persists, please contact support.</small>
                `;
                return;
            }
            
            console.log('Uploading Excel file:', file.name, 'Size:', file.size, 'bytes');
            console.log('CSRF token found and ready for upload');
            console.log('Sending POST request to /verification/upload-excel/');
            
            try {
                const response = await fetch('/verification/upload-excel/', {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrfToken
                    },
                    body: formData
                });
                
                console.log('Response received:', response);
                console.log('Response status:', response.status);
                console.log('Response ok:', response.ok);
                
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error('Response error text:', errorText);
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                
                const data = await response.json();
                console.log('Response data:', data);
                
                // Hide progress
                if (uploadProgress) {
                    uploadProgress.style.display = 'none';
                }
                uploadBtn.disabled = false;
                uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i> Upload & Process';
                
                // Show result
                if (uploadResult) {
                    uploadResult.style.display = 'block';
                }
                
                if (data.success) {
                    uploadResult.className = 'alert alert-success';
                    let resultHTML = `
                        <h6><i class="fas fa-check-circle me-2"></i>Upload Successful!</h6>
                        <ul class="mb-0">
                            <li><strong>Total Processed:</strong> ${data.processed}</li>
                            <li><strong>Successfully Scanned:</strong> ${data.success_count}</li>
                            <li><strong>Duplicates Skipped:</strong> ${data.duplicate_count}</li>
                            <li><strong>Errors:</strong> ${data.error_count}</li>
                        </ul>
                    `;
                    
                    if (data.errors && data.errors.length > 0) {
                        resultHTML += `
                            <div class="mt-2">
                                <strong>Error Details:</strong>
                                <ul class="small mb-0">
                                    ${data.errors.map(err => `<li>${err}</li>`).join('')}
                                </ul>
                            </div>
                        `;
                    }
                    
                    uploadResult.innerHTML = resultHTML;
                    
                    // Reset form after delay
                    setTimeout(() => {
                        fileInput.value = '';
                        uploadResult.style.display = 'none';
                        // Close modal using Bootstrap 5 API
                        if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
                            const modalInstance = bootstrap.Modal.getInstance(excelModal);
                            if (modalInstance) {
                                modalInstance.hide();
                            }
                        }
                        // Reload page to update stats
                        window.location.reload();
                    }, 3000);
                    
                } else {
                    uploadResult.className = 'alert alert-danger';
                    uploadResult.innerHTML = `
                        <h6><i class="fas fa-exclamation-triangle me-2"></i>Upload Failed</h6>
                        <p class="mb-0">${data.error || 'Unknown error occurred'}</p>
                    `;
                }
                
            } catch (error) {
                console.error('Upload error:', error);
                console.error('Error stack:', error.stack);
                if (uploadProgress) {
                    uploadProgress.style.display = 'none';
                }
                uploadBtn.disabled = false;
                uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i> Upload & Process';
                if (uploadResult) {
                    uploadResult.style.display = 'block';
                    uploadResult.className = 'alert alert-danger';
                    uploadResult.innerHTML = `
                        <h6><i class="fas fa-exclamation-triangle me-2"></i>Upload Failed</h6>
                        <p class="mb-0">An error occurred while uploading the file: ${error.message}</p>
                        <small class="text-muted d-block mt-2">Please check the browser console (F12) for more details.</small>
                    `;
                }
            }
        });
        
        // File input change handler to show selected file
        fileInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            console.log('File input changed, selected file:', file);
            if (file) {
                console.log('File selected:', file.name, 'Size:', file.size, 'Type:', file.type);
                
                // Display file info
                const fileInfo = document.getElementById('fileInfo');
                const fileName = document.getElementById('fileName');
                const fileSize = document.getElementById('fileSize');
                
                if (fileInfo && fileName && fileSize) {
                    fileName.textContent = file.name;
                    
                    // Format file size
                    let sizeText = '';
                    if (file.size < 1024) {
                        sizeText = file.size + ' bytes';
                    } else if (file.size < 1024 * 1024) {
                        sizeText = (file.size / 1024).toFixed(2) + ' KB';
                    } else {
                        sizeText = (file.size / (1024 * 1024)).toFixed(2) + ' MB';
                    }
                    fileSize.textContent = '(' + sizeText + ')';
                    fileInfo.style.display = 'block';
                }
            }
        });
    } else {
        console.error('Upload button or file input not found!');
        console.log('Missing elements:', {
            uploadBtn: uploadBtn,
            fileInput: fileInput
        });
    }
}
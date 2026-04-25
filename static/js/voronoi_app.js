// Global variables
let uploadedFile = null;
let isProcessing = false;

// DOM elements
const elements = {
    dropZone: document.getElementById('dropZone'),
    fileInput: document.getElementById('fileInput'),
    filePreview: document.getElementById('filePreview'),
    videoPreview: document.getElementById('videoPreview'),
    statusMessages: document.getElementById('statusMessages'),
    previewBtn: document.getElementById('previewBtn'),
    processBtn: document.getElementById('processBtn'),
    downloadBtn: document.getElementById('downloadBtn'),
    processingIndicator: document.getElementById('processingIndicator'),
    resultContent: document.getElementById('resultContent')
};

// Tab functionality
function setupTabs() {
    const tabButtons = document.querySelectorAll('.tablinks');
    const tabContents = document.querySelectorAll('.tabcontent');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabName = button.getAttribute('data-tab');
            
            // Hide all tab contents
            tabContents.forEach(content => {
                content.classList.remove('active');
            });
            
            // Deactivate all tab buttons
            tabButtons.forEach(btn => {
                btn.classList.remove('active');
            });
            
            // Show the selected tab content and activate the button
            document.getElementById(`${tabName}Tab`).classList.add('active');
            button.classList.add('active');
        });
    });
}

// File handling
function handleFiles(files) {
    if (!files || files.length === 0) {
        showStatusMessage('No file selected', 'error');
        return;
    }

    uploadedFile = files[0];
    const fileType = uploadedFile.type;
    
    // Reset previews
    elements.filePreview.style.display = 'none';
    elements.videoPreview.style.display = 'none';
    
    // Handle image files
    if (fileType.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = function(e) {
            elements.filePreview.src = e.target.result;
            elements.filePreview.style.display = 'block';
            enableControls();
            showStatusMessage('Image loaded successfully!', 'success');
        };
        reader.readAsDataURL(uploadedFile);
    } 
    // Handle video files
    else if (fileType.startsWith('video/')) {
        elements.videoPreview.src = URL.createObjectURL(uploadedFile);
        elements.videoPreview.style.display = 'block';
        elements.videoPreview.load();
        enableControls();
        showStatusMessage('Video loaded successfully!', 'success');
    } 
    // Unsupported file type
    else {
        showStatusMessage('Unsupported file type. Please upload an image or video file.', 'error');
        disableControls();
    }
}

// Status message display
function showStatusMessage(message, type = 'info') {
    if (!elements.statusMessages) return;
    
    const messageElement = document.createElement('div');
    messageElement.className = `status-message ${type}`;
    messageElement.textContent = message;
    
    elements.statusMessages.appendChild(messageElement);
    
    // Auto-remove message after 5 seconds
    setTimeout(() => {
        messageElement.remove();
    }, 5000);
}

// Control states
function enableControls() {
    elements.previewBtn.disabled = false;
    elements.processBtn.disabled = false;
}

function disableControls() {
    elements.previewBtn.disabled = true;
    elements.processBtn.disabled = true;
}

// Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    // Initialize tabs
    setupTabs();
    
    // File input change
    elements.fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });
    
    // Drag and drop functionality
    elements.dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        elements.dropZone.classList.add('drag-over');
    });
    
    elements.dropZone.addEventListener('dragleave', () => {
        elements.dropZone.classList.remove('drag-over');
    });
    
    elements.dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        elements.dropZone.classList.remove('drag-over');
        handleFiles(e.dataTransfer.files);
    });
    
    // Click to open file dialog
    elements.dropZone.addEventListener('click', () => {
        elements.fileInput.click();
    });
    
    // Process button click
    elements.processBtn.addEventListener('click', () => {
        if (!uploadedFile) {
            showStatusMessage('Please upload a file first', 'error');
            return;
        }
        
        processFile();
    });
    
    // Preview button click
    elements.previewBtn.addEventListener('click', () => {
        if (!uploadedFile) {
            showStatusMessage('Please upload a file first', 'error');
            return;
        }
        
        showPreview();
    });
});

// Process the uploaded file
async function processFile() {
    if (isProcessing) return;
    isProcessing = true;
    elements.processingIndicator.hidden = false;
    
    const formData = new FormData();
    formData.append('file', uploadedFile);
    
    // Get all parameter values
    const params = {
        num_points: document.getElementById('numPoints').value,
        stipple_size: document.getElementById('stippleSize').value,
        weight_factor: document.getElementById('lbgWeightFactor').value,
        iterations: document.getElementById('lbgIterations').value,
        line_thickness: document.getElementById('lineThickness').value,
        edge_color: document.getElementById('edgeColor').value
    };
    
    // Add parameters to form data
    for (const [key, value] of Object.entries(params)) {
        formData.append(key, value);
    }
    
    try {
        const response = await fetch('/process', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`Server responded with status: ${response.status}`);
        }
        
        const result = await response.json();
        
        if (result.error) {
            throw new Error(result.error);
        }
        
        // Display the result
        displayResult(result);
        showStatusMessage('Processing complete!', 'success');
        
    } catch (error) {
        console.error('Error processing file:', error);
        showStatusMessage(`Error: ${error.message}`, 'error');
    } finally {
        isProcessing = false;
        elements.processingIndicator.hidden = true;
    }
}

// Display the processing result
function displayResult(result) {
    if (!elements.resultContent) return;
    
    elements.resultContent.innerHTML = '';
    
    if (result.image_url) {
        const img = document.createElement('img');
        img.src = result.image_url;
        img.alt = 'Processed Result';
        img.className = 'result-image';
        elements.resultContent.appendChild(img);
        
        // Enable download button
        elements.downloadBtn.disabled = false;
        elements.downloadBtn.onclick = () => {
            const a = document.createElement('a');
            a.href = result.image_url;
            a.download = `voronoi_${uploadedFile.name}`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        };
    }
}

// Show preview of the current settings
function showPreview() {
    // This would show a preview with the current settings
    // For now, just show a message
    showStatusMessage('Preview functionality coming soon!', 'info');
}

// Initialize range value displays
document.addEventListener('DOMContentLoaded', () => {
    // Update range value displays when sliders change
    const rangeInputs = document.querySelectorAll('input[type="range"]');
    rangeInputs.forEach(input => {
        const valueDisplay = document.getElementById(`${input.id}Value`);
        if (valueDisplay) {
            // Set initial value
            valueDisplay.textContent = input.value;
            
            // Update on input
            input.addEventListener('input', () => {
                valueDisplay.textContent = input.value;
            });
        }
    });
    
    // Initialize color picker value displays
    const colorInputs = document.querySelectorAll('input[type="color"]');
    colorInputs.forEach(input => {
        const valueDisplay = document.getElementById(`${input.id}Value`);
        if (valueDisplay) {
            // Set initial value
            valueDisplay.textContent = input.value;
            
            // Update on input
            input.addEventListener('input', () => {
                valueDisplay.textContent = input.value;
            });
        }
    });
});

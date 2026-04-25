// Main application module
const VoronoiApp = (function() {
    // Application state
    let uploadedFile = null;
    
    // DOM elements
    const elements = {
        // File handling
        dropZone: document.getElementById('dropZone'),
        fileInput: document.getElementById('fileInput'),
        filePreview: document.getElementById('filePreview'),
        videoPreview: document.getElementById('videoPreview'),
        statusMessages: document.getElementById('statusMessages'),
        
        // Presets and UI
        presetSelect: document.getElementById('presetSelect'),
        presetDescription: document.getElementById('presetDescription'),
        
        // Buttons
        previewBtn: document.getElementById('previewBtn'),
        processBtn: document.getElementById('processBtn'),
        downloadBtn: document.getElementById('downloadBtn'),
        
        // Output
        resultContent: document.getElementById('resultContent'),
        processingIndicator: document.getElementById('processingIndicator')
    };

    // Style presets
    const STYLE_PRESETS = {
        artistic: {
            name: 'Artistic',
            description: 'Balanced stippling with subtle Voronoi cells',
            numPoints: 2000,
            stippleSize: 2,
            kernelRadius: 10,
            kernelScale: 1.0,
            drawKernels: true,
            lbgWeightFactor: 2.0,
            lbgIterations: 10,
            lbgRegularity: 0.5,
            threshold: 100,
            lineThickness: 1,
            drawEdges: true,
            edgeColor: '#000000',
            fillColor: '#ffffff',
            kernelColor: '#ff0000',
            stippleSizeVariation: 0.5
        },
        sketch: {
            name: 'Sketch',
            description: 'Sketch-like effect with visible strokes',
            numPoints: 1000,
            stippleSize: 1.5,
            kernelRadius: 15,
            kernelScale: 1.2,
            drawKernels: false,
            lbgWeightFactor: 1.5,
            lbgIterations: 15,
            lbgRegularity: 0.3,
            threshold: 150,
            lineThickness: 1.5,
            drawEdges: true,
            edgeColor: '#000000',
            fillColor: '#ffffff',
            kernelColor: '#ff0000',
            stippleSizeVariation: 0.7
        },
        poster: {
            name: 'Poster',
            description: 'High-contrast poster effect',
            numPoints: 3000,
            stippleSize: 2.5,
            kernelRadius: 8,
            kernelScale: 0.8,
            drawKernels: true,
            lbgWeightFactor: 2.5,
            lbgIterations: 8,
            lbgRegularity: 0.7,
            threshold: 180,
            lineThickness: 1.2,
            drawEdges: true,
            edgeColor: '#000000',
            fillColor: '#ffffff',
            kernelColor: '#ff0000',
            stippleSizeVariation: 0.3
        },
        custom: {
            name: 'Custom',
            description: 'Custom settings',
            // Values will be populated from current UI state
        }
    };

    // Helper function to show status messages
    function showStatusMessage(message, type = 'info') {
        if (!elements.statusMessages) return;
        
        const messageElement = document.createElement('div');
        messageElement.className = `status-message ${type}`;
        messageElement.textContent = message;
        
        elements.statusMessages.appendChild(messageElement);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            messageElement.remove();
        }, 5000);
    }

    // Handle file selection
    function handleFiles(files) {
        if (!files || !files.length) {
            showStatusMessage('No file selected', 'error');
            return;
        }
        
        const file = files[0];
        
        // Check file size (max 16MB)
        const maxSize = 16 * 1024 * 1024; // 16MB
        if (file.size > maxSize) {
            showStatusMessage('File is too large. Maximum size is 16MB.', 'error');
            return;
        }
        
        uploadedFile = file;
        
        // Show preview
        if (file.type.startsWith('image/')) {
            elements.filePreview.style.display = 'block';
            elements.videoPreview.style.display = 'none';
            
            const reader = new FileReader();
            reader.onload = function(e) {
                elements.filePreview.src = e.target.result;
            };
            reader.readAsDataURL(file);
            
            showStatusMessage(`Image loaded: ${file.name}`, 'success');
        } 
        else if (file.type.startsWith('video/')) {
            elements.filePreview.style.display = 'none';
            elements.videoPreview.style.display = 'block';
            
            elements.videoPreview.src = URL.createObjectURL(file);
            showStatusMessage(`Video loaded: ${file.name}`, 'success');
        } 
        else {
            showStatusMessage('Unsupported file type. Please upload an image or video file.', 'error');
            return;
        }
        
        // Enable process buttons
        elements.previewBtn.disabled = false;
        elements.processBtn.disabled = false;
    }

    // Link slider and input fields
    function linkSliderWithInput(sliderId, inputId, valueSpanId = null) {
        const slider = document.getElementById(sliderId);
        const input = document.getElementById(inputId);
        
        if (!slider || !input) return;
        
        // Update input when slider changes
        slider.addEventListener('input', function() {
            input.value = this.value;
            if (valueSpanId) {
                const valueSpan = document.getElementById(valueSpanId);
                if (valueSpan) valueSpan.textContent = this.value;
            }
        });
        
        // Update slider when input changes
        input.addEventListener('input', function() {
            slider.value = this.value;
            if (valueSpanId) {
                const valueSpan = document.getElementById(valueSpanId);
                if (valueSpan) valueSpan.textContent = this.value;
            }
        });
    }

    // Update kernel controls visibility based on drawKernels checkbox
    function updateKernelControlsVisibility() {
        const drawKernels = document.getElementById('drawKernels');
        const kernelControls = document.querySelectorAll('.kernel-controls');
        
        if (!drawKernels || !kernelControls.length) return;
        
        const isVisible = drawKernels.checked;
        kernelControls.forEach(control => {
            control.style.display = isVisible ? 'block' : 'none';
        });
    }

    // Apply preset settings
    function applyPreset(presetName) {
        const preset = STYLE_PRESETS[presetName];
        if (!preset) return;
        
        // Update UI elements
        document.getElementById('numPointsSlider').value = preset.numPoints || 2000;
        document.getElementById('numPointsInput').value = preset.numPoints || 2000;
        document.getElementById('numPointsValue').textContent = preset.numPoints || 2000;
        
        document.getElementById('stippleSizeSlider').value = preset.stippleSize || 2;
        document.getElementById('stippleSizeInput').value = preset.stippleSize || 2;
        document.getElementById('stippleSizeValue').textContent = preset.stippleSize || 2;
        
        document.getElementById('stippleSizeVariation').value = preset.stippleSizeVariation || 0.5;
        document.getElementById('stippleSizeVariationInput').value = preset.stippleSizeVariation || 0.5;
        document.getElementById('stippleSizeVariationValue').textContent = preset.stippleSizeVariation || 0.5;
        
        document.getElementById('thresholdSlider').value = preset.threshold || 100;
        document.getElementById('thresholdInput').value = preset.threshold || 100;
        document.getElementById('thresholdValue').textContent = preset.threshold || 100;
        
        document.getElementById('lineThicknessSlider').value = preset.lineThickness || 1;
        document.getElementById('lineThicknessInput').value = preset.lineThickness || 1;
        document.getElementById('lineThicknessValue').textContent = preset.lineThickness || 1;
        
        document.getElementById('drawEdges').checked = preset.drawEdges !== false;
        document.getElementById('edgeColor').value = preset.edgeColor || '#000000';
        document.getElementById('fillColor').value = preset.fillColor || '#ffffff';
        
        document.getElementById('lbgWeightFactor').value = preset.lbgWeightFactor || 2.0;
        document.getElementById('lbgWeightFactorInput').value = preset.lbgWeightFactor || 2.0;
        document.getElementById('lbgWeightFactorValue').textContent = preset.lbgWeightFactor || 2.0;
        
        document.getElementById('lbgIterations').value = preset.lbgIterations || 10;
        document.getElementById('lbgIterationsInput').value = preset.lbgIterations || 10;
        document.getElementById('lbgIterationsValue').textContent = preset.lbgIterations || 10;
        
        document.getElementById('lbgRegularity').value = preset.lbgRegularity || 0.5;
        document.getElementById('lbgRegularityInput').value = preset.lbgRegularity || 0.5;
        document.getElementById('lbgRegularityValue').textContent = preset.lbgRegularity || 0.5;
        
        document.getElementById('drawKernels').checked = preset.drawKernels !== false;
        document.getElementById('kernelRadius').value = preset.kernelRadius || 10;
        document.getElementById('kernelRadiusInput').value = preset.kernelRadius || 10;
        document.getElementById('kernelRadiusValue').textContent = preset.kernelRadius || 10;
        
        document.getElementById('kernelScale').value = preset.kernelScale || 1.0;
        document.getElementById('kernelScaleInput').value = preset.kernelScale || 1.0;
        document.getElementById('kernelScaleValue').textContent = preset.kernelScale || 1.0;
        
        document.getElementById('kernelColor').value = preset.kernelColor || '#ff0000';
        
        // Update kernel controls visibility
        updateKernelControlsVisibility();
        
        // Update preset description
        if (elements.presetDescription) {
            elements.presetDescription.textContent = preset.description || '';
        }
    }

    // Handle preview or process
    async function handlePreviewOrProcess(isPreview = true) {
        if (!uploadedFile) {
            showStatusMessage('Please upload an image or video first', 'error');
            return;
        }
        
        // Show processing indicator
        if (elements.processingIndicator) {
            elements.processingIndicator.style.display = 'block';
        }
        
        // Disable buttons during processing
        elements.previewBtn.disabled = true;
        elements.processBtn.disabled = true;
        
        try {
            const formData = new FormData();
            formData.append('file', uploadedFile);
            formData.append('isPreview', isPreview);
            
            // Append all parameters to form data
            appendAllParametersToFormData(formData);
            
            // Determine the endpoint based on whether it's a preview or full process
            const endpoint = isPreview ? '/preview' : '/process';
            
            // Send the request
            const response = await fetch(endpoint, {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error(`Server responded with status ${response.status}`);
            }
            
            const result = await response.json();
            
            if (result.error) {
                throw new Error(result.error);
            }
            
            // Display the result
            if (result.image_url) {
                elements.resultContent.innerHTML = `
                    <div class="result-image">
                        <img src="${result.image_url}" alt="Processed result" style="max-width: 100%;">
                    </div>
                `;
                
                // Enable download button for full process
                if (!isPreview) {
                    elements.downloadBtn.disabled = false;
                    elements.downloadBtn.onclick = function() {
                        const a = document.createElement('a');
                        a.href = result.image_url;
                        a.download = `voronoi_${uploadedFile.name}`;
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);
                    };
                }
                
                showStatusMessage(isPreview ? 'Preview generated successfully!' : 'Processing completed!', 'success');
            } else {
                showStatusMessage('Unexpected response from server', 'error');
            }
        } catch (error) {
            console.error('Error:', error);
            showStatusMessage(`Error: ${error.message || 'Failed to process image'}`, 'error');
        } finally {
            // Re-enable buttons
            elements.previewBtn.disabled = false;
            elements.processBtn.disabled = false;
            
            // Hide processing indicator
            if (elements.processingIndicator) {
                elements.processingIndicator.style.display = 'none';
            }
        }
    }

    // Append all form parameters to FormData
    function appendAllParametersToFormData(formData) {
        // Stippling parameters
        formData.append('num_points', document.getElementById('numPointsInput').value);
        formData.append('stipple_size', document.getElementById('stippleSizeInput').value);
        formData.append('stipple_size_variation', document.getElementById('stippleSizeVariationInput').value);
        
        // Voronoi parameters
        formData.append('threshold', document.getElementById('thresholdInput').value);
        formData.append('line_thickness', document.getElementById('lineThicknessInput').value);
        formData.append('draw_edges', document.getElementById('drawEdges').checked);
        formData.append('edge_color', document.getElementById('edgeColor').value);
        formData.append('fill_color', document.getElementById('fillColor').value);
        
        // Advanced parameters
        formData.append('lbg_weight_factor', document.getElementById('lbgWeightFactorInput').value);
        formData.append('lbg_iterations', document.getElementById('lbgIterationsInput').value);
        formData.append('lbg_regularity', document.getElementById('lbgRegularityInput').value);
        formData.append('draw_kernels', document.getElementById('drawKernels').checked);
        
        if (document.getElementById('drawKernels').checked) {
            formData.append('kernel_radius', document.getElementById('kernelRadiusInput').value);
            formData.append('kernel_scale', document.getElementById('kernelScaleInput').value);
            formData.append('kernel_color', document.getElementById('kernelColor').value);
        }
    }

    // Tab functionality
    function openTab(evt, tabName) {
        // Hide all tab content
        const tabContents = document.getElementsByClassName('tabcontent');
        for (let i = 0; i < tabContents.length; i++) {
            tabContents[i].style.display = 'none';
        }
        
        // Remove active class from all tab buttons
        const tabButtons = document.getElementsByClassName('tablinks');
        for (let i = 0; i < tabButtons.length; i++) {
            tabButtons[i].className = tabButtons[i].className.replace(' active', '');
        }
        
        // Show the current tab and add active class to the button that opened the tab
        document.getElementById(tabName).style.display = 'block';
        if (evt && evt.currentTarget) {
            evt.currentTarget.className += ' active';
        }
    }

    // Initialize the application
    function init() {
        // Set up drag and drop
        if (elements.dropZone && elements.fileInput) {
            // Prevent default drag behaviors
            ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                elements.dropZone.addEventListener(eventName, preventDefaults, false);
            });
            
            // Highlight drop zone when item is dragged over it
            ['dragenter', 'dragover'].forEach(eventName => {
                elements.dropZone.addEventListener(eventName, highlight, false);
            });
            
            ['dragleave', 'drop'].forEach(eventName => {
                elements.dropZone.addEventListener(eventName, unhighlight, false);
            });
            
            // Handle dropped files
            elements.dropZone.addEventListener('drop', handleDrop, false);
            
            // Click to select files
            elements.dropZone.addEventListener('click', () => {
                elements.fileInput.click();
            });
            
            // Handle file selection via input
            elements.fileInput.addEventListener('change', (e) => {
                if (e.target.files && e.target.files.length) {
                    handleFiles(e.target.files);
                }
            });
        }
        
        // Link slider-input pairs
        const sliderInputPairs = [
            { slider: 'numPointsSlider', input: 'numPointsInput', value: 'numPointsValue' },
            { slider: 'stippleSizeSlider', input: 'stippleSizeInput', value: 'stippleSizeValue' },
            { slider: 'stippleSizeVariation', input: 'stippleSizeVariationInput', value: 'stippleSizeVariationValue' },
            { slider: 'thresholdSlider', input: 'thresholdInput', value: 'thresholdValue' },
            { slider: 'lineThicknessSlider', input: 'lineThicknessInput', value: 'lineThicknessValue' },
            { slider: 'lbgWeightFactor', input: 'lbgWeightFactorInput', value: 'lbgWeightFactorValue' },
            { slider: 'lbgIterations', input: 'lbgIterationsInput', value: 'lbgIterationsValue' },
            { slider: 'lbgRegularity', input: 'lbgRegularityInput', value: 'lbgRegularityValue' },
            { slider: 'kernelRadius', input: 'kernelRadiusInput', value: 'kernelRadiusValue' },
            { slider: 'kernelScale', input: 'kernelScaleInput', value: 'kernelScaleValue' }
        ];
        
        sliderInputPairs.forEach(pair => {
            linkSliderWithInput(pair.slider, pair.input, pair.value);
        });
        
        // Set up kernel controls visibility
        const drawKernels = document.getElementById('drawKernels');
        if (drawKernels) {
            drawKernels.addEventListener('change', updateKernelControlsVisibility);
            updateKernelControlsVisibility();
        }
        
        // Set up preset selector
        if (elements.presetSelect) {
            elements.presetSelect.addEventListener('change', (e) => {
                applyPreset(e.target.value);
            });
            
            // Apply default preset
            applyPreset('artistic');
        }
        
        // Set up tab click handlers
        const tabButtons = document.querySelectorAll('.tablinks');
        tabButtons.forEach(button => {
            button.addEventListener('click', (e) => {
                const tabName = e.target.id.replace('-tab', '');
                openTab(e, tabName);
            });
        });
        
        // Set up buttons
        if (elements.previewBtn) {
            elements.previewBtn.addEventListener('click', () => handlePreviewOrProcess(true));
        }
        
        if (elements.processBtn) {
            elements.processBtn.addEventListener('click', () => handlePreviewOrProcess(false));
        }
        
        // Show the first tab by default
        const firstTab = document.querySelector('.tablinks');
        if (firstTab) {
            firstTab.click();
        }
    }
    
    // Helper functions for drag and drop
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    function highlight() {
        elements.dropZone.classList.add('drag-over');
    }
    
    function unhighlight() {
        elements.dropZone.classList.remove('drag-over');
    }
    
    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    }

    // Initialize the application when the DOM is loaded
    document.addEventListener('DOMContentLoaded', init);
    
    // Public API
    return {
        handleFiles,
        handlePreviewOrProcess,
        applyPreset,
        openTab
    };
})();

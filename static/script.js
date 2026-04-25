window.addEventListener('error', function(event) {
    const debugLog = document.getElementById('debugLog');
    if (debugLog) {
        debugLog.textContent += '[JS ERROR] ' + event.message + '\n';
    }
    console.error('Global JS error:', event.message);
});

document.addEventListener('DOMContentLoaded', () => {
    // Debug log setup
    let debugLog = document.getElementById('debugLog');
    if (!debugLog) {
        debugLog = document.createElement('pre');
        debugLog.id = 'debugLog';
        debugLog.style.background = '#222';
        debugLog.style.color = '#9efcba';
        debugLog.style.padding = '12px';
        debugLog.style.borderRadius = '6px';
        debugLog.style.marginTop = '24px';
        debugLog.style.maxHeight = '200px';
        debugLog.style.overflowY = 'auto';
        debugLog.style.fontSize = '0.9em';
        debugLog.textContent = '[Debug log initialized]\n';
        document.body.appendChild(debugLog);
    }
    
    let copyDebugBtn = document.getElementById('copyDebugBtn');
    if (!copyDebugBtn) {
        copyDebugBtn = document.createElement('button');
        copyDebugBtn.id = 'copyDebugBtn';
        copyDebugBtn.innerText = 'Copy Debug Log';
        copyDebugBtn.style.margin = '8px 0 12px 0';
        copyDebugBtn.onclick = () => {
            navigator.clipboard.writeText(debugLog.textContent);
            copyDebugBtn.innerText = 'Copied!';
            setTimeout(() => { copyDebugBtn.innerText = 'Copy Debug Log'; }, 1200);
        };
        document.body.appendChild(copyDebugBtn);
    }
    
    function logDebug(msg) {
        debugLog.textContent += msg + '\n';
        debugLog.scrollTop = debugLog.scrollHeight;
        console.log('[DEBUG]', msg);
    }

    // Define all DOM element variables ONCE
    const previewButton = document.getElementById('previewButton');
    const previewImage = document.getElementById('previewImage');
    const previewArea = document.getElementById('previewArea');
    const fileInput = document.getElementById('fileInput');
    
    // Set up preview error element
    const previewError = document.createElement('div');
    previewError.id = 'previewError';
    previewError.style.color = '#ff6b6b';
    previewError.style.marginTop = '10px';
    previewError.style.textAlign = 'center';
    if (previewArea) {
        previewArea.appendChild(previewError);
    }
    
    // Function to get all Voronoi parameters from the UI elements
    function getVoronoiParams() {
        return {
            // Core parameters
            n_points: parseInt(document.getElementById('nPointsSlider')?.value || 2000),
            n_iter: parseInt(document.getElementById('nIterSlider')?.value || 50),
            weight_factor: parseFloat(document.getElementById('weightSlider')?.value || 2.0),
            regularity: parseFloat(document.getElementById('regularitySlider')?.value || 0.7),
            gamma: parseFloat(document.getElementById('gammaSlider')?.value || 1.0),
            
            // Visual style parameters
            voronoi_thickness: parseFloat(document.getElementById('voronoiThicknessSlider')?.value || 1.0),
            stipple_radius: parseFloat(document.getElementById('stippleRadiusSlider')?.value || 1.0),
            bg_color: document.getElementById('bgColorPicker')?.value || '#000000',
            
            // Visual balance parameters
            edge_emphasis: parseFloat(document.getElementById('edgeEmphasisSlider')?.value || 1.0),
            stipple_size_variation: parseFloat(document.getElementById('stippleSizeVariationSlider')?.value || 0.3),
            cell_stipple_ratio: parseFloat(document.getElementById('cellStippleRatioSlider')?.value || 1.6),
            color_palette: document.getElementById('colorPaletteSelect')?.value || 'original',
            
            // Enhanced dark areas feature
            enhanced_dark_areas: document.getElementById('enhancedDarkAreasCheckbox')?.checked || true,
            
            // Random seed
            seed: 42
        };
    }
    
    // Preview button click handler
    if (previewButton) {
        previewButton.addEventListener('click', async function() {
            logDebug('--- Preview Button Clicked ---');
            
            // Validate file input
            const file = fileInput.files[0];
            if (!file) {
                previewError.textContent = 'Please select an image for preview.';
                if (previewImage) previewImage.src = '';
                logDebug('No file selected for preview.');
                return;
            }
            
            // Display loading message
            previewError.textContent = 'Generating preview...';
            if (previewImage) previewImage.src = '';
            
            // Get parameters
            const params = getVoronoiParams();
            logDebug('Preview params: ' + JSON.stringify(params));
            
            // Create form data
            const formData = new FormData();
            formData.append('image', file);
            
            // Add parameters to form
            for (const [key, value] of Object.entries(params)) {
                formData.append(key, value);
            }
            
            try {
                // Send request
                logDebug('Sending /preview_stipple_voronoi request...');
                const response = await fetch('/preview_stipple_voronoi', {
                    method: 'POST',
                    body: formData
                });
                
                logDebug('Received response: status ' + response.status);
                const result = await response.json();
                logDebug('Response JSON: ' + JSON.stringify(result));
                
                if (result.success) {
                    // Show preview
                    previewError.textContent = '';
                    if (previewImage) {
                        previewImage.src = result.image_url;
                        logDebug('Preview success, image updated: ' + result.image_url);
                    }
                    
                    // Display parameters used
                    if (result.parameters) {
                        logDebug('Preview generated with parameters: ' + JSON.stringify(result.parameters));
                    }
                } else {
                    // Show error
                    previewError.textContent = result.error || 'Preview failed.';
                    if (previewImage) previewImage.src = '';
                    logDebug('Preview error: ' + (result.error || 'Preview failed.'));
                    console.error('Preview error:', result.error);
                }
            } catch (err) {
                // Handle network errors
                previewError.textContent = 'Preview failed: ' + err;
                if (previewImage) previewImage.src = '';
                logDebug('Preview network error: ' + err);
                console.error('Preview network error:', err);
            }
        });
    }
    
    // Set up event listeners for slider value displays
    function setupSlider(sliderId, valueId) {
        const slider = document.getElementById(sliderId);
        const valueDisplay = document.getElementById(valueId);
        
        if (slider && valueDisplay) {
            slider.addEventListener('input', function() {
                valueDisplay.textContent = this.value;
            });
        }
    }
    
    // Setup all sliders
    const sliders = [
        { sliderId: 'nPointsSlider', valueId: 'nPointsVal' },
        { sliderId: 'nIterSlider', valueId: 'nIterVal' },
        { sliderId: 'weightSlider', valueId: 'weightVal' },
        { sliderId: 'regularitySlider', valueId: 'regularityVal' },
        { sliderId: 'gammaSlider', valueId: 'gammaVal' },
        { sliderId: 'voronoiThicknessSlider', valueId: 'voronoiThicknessVal' },
        { sliderId: 'stippleRadiusSlider', valueId: 'stippleRadiusVal' },
        { sliderId: 'edgeEmphasisSlider', valueId: 'edgeEmphasisVal' },
        { sliderId: 'stippleSizeVariationSlider', valueId: 'stippleSizeVariationVal' },
        { sliderId: 'cellStippleRatioSlider', valueId: 'cellStippleRatioVal' }
    ];
    
    sliders.forEach(item => setupSlider(item.sliderId, item.valueId));
    
    // Apply preset style
    window.applyPreset = function(presetName) {
        if (!STYLE_PRESETS || !STYLE_PRESETS[presetName]) {
            console.log(`Preset ${presetName} not found!`);
            return;
        }
        
        const preset = STYLE_PRESETS[presetName];
        console.log(`Applying ${presetName} preset`);
        
        // Update all sliders with preset values
        for (const [key, value] of Object.entries(preset)) {
            // Convert camelCase to proper element IDs
            let sliderId, valueId;
            
            if (key === 'nPoints') {
                sliderId = 'nPointsSlider';
                valueId = 'nPointsVal';
            } else if (key === 'nIter') {
                sliderId = 'nIterSlider';
                valueId = 'nIterVal';
            } else if (key === 'weight') {
                sliderId = 'weightSlider';
                valueId = 'weightVal';
            } else if (key === 'regularity') {
                sliderId = 'regularitySlider';
                valueId = 'regularityVal';
            } else if (key === 'gamma') {
                sliderId = 'gammaSlider';
                valueId = 'gammaVal';
            } else if (key === 'voronoiThickness') {
                sliderId = 'voronoiThicknessSlider';
                valueId = 'voronoiThicknessVal';
            } else if (key === 'stippleRadius') {
                sliderId = 'stippleRadiusSlider';
                valueId = 'stippleRadiusVal';
            } else if (key === 'edgeEmphasis') {
                sliderId = 'edgeEmphasisSlider';
                valueId = 'edgeEmphasisVal';
            } else if (key === 'stippleSizeVariation') {
                sliderId = 'stippleSizeVariationSlider';
                valueId = 'stippleSizeVariationVal';
            } else if (key === 'cellStippleRatio') {
                sliderId = 'cellStippleRatioSlider';
                valueId = 'cellStippleRatioVal';
            } else if (key === 'backgroundColor') {
                const bgColorPicker = document.getElementById('bgColorPicker');
                if (bgColorPicker) bgColorPicker.value = value;
                continue;
            } else if (key === 'colorPalette') {
                const colorPaletteSelect = document.getElementById('colorPaletteSelect');
                if (colorPaletteSelect) colorPaletteSelect.value = value;
                continue;
            } else {
                continue; // Skip unknown properties
            }
            
            // Update slider and value display
            const slider = document.getElementById(sliderId);
            const valueDisplay = document.getElementById(valueId);
            
            if (slider && valueDisplay) {
                slider.value = value;
                valueDisplay.textContent = value;
            }
        }
        
        // Generate preview with new settings
        if (previewButton) {
            previewButton.click();
        }
    };
    
    // --- MAIN PROCESS BUTTON LOGIC ---
    // Dynamically add a main process button and output area if not present
    let processButton = document.getElementById('processButton');
    let outputLinkDiv = document.getElementById('outputLink');
    let statusDiv = document.getElementById('status');
    if (!processButton) {
        processButton = document.createElement('button');
        processButton.id = 'processButton';
        processButton.textContent = 'Process (Full Output)';
        processButton.style = 'padding: 10px 30px; font-size: 1.1em; background: #28b463; color: #fff; margin: 1em auto; display: block;';
        previewArea.parentNode.insertBefore(processButton, previewArea.nextSibling);
    }
    if (!outputLinkDiv) {
        outputLinkDiv = document.createElement('div');
        outputLinkDiv.id = 'outputLink';
        outputLinkDiv.style = 'margin: 1em 0; text-align: center;';
        processButton.parentNode.insertBefore(outputLinkDiv, processButton.nextSibling);
    }
    if (!statusDiv) {
        statusDiv = document.createElement('div');
        statusDiv.id = 'status';
        statusDiv.style = 'margin: 1em 0; text-align: center; font-weight: bold;';
        outputLinkDiv.parentNode.insertBefore(statusDiv, outputLinkDiv.nextSibling);
    }

    if (processButton && fileInput && previewArea && outputLinkDiv && statusDiv) {
        processButton.addEventListener('click', async function () {
            const files = fileInput.files;
            const params = getVoronoiParams();
            if (!files.length) {
                statusDiv.textContent = 'Please select file(s) to process.';
                statusDiv.style.color = 'red';
                return;
            }
            statusDiv.textContent = 'Processing...';
            statusDiv.style.color = '';
            outputLinkDiv.innerHTML = '';
            previewArea.innerHTML = '';
            const formData = new FormData();
            for (let i = 0; i < files.length; i++) {
                formData.append('files[]', files[i]);
            }
            // Detect input type (single image, sequence, video)
            let inputType;
            if (files.length > 1) inputType = 'image_sequence';
            else if (files[0].type.startsWith('video/')) inputType = 'video';
            else inputType = 'single_image';
            formData.append('inputType', inputType);
            for (const [key, value] of Object.entries(params)) {
                formData.append(key, value);
            }
            try {
                const response = await fetch('/process', {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) {
                    throw new Error(`Server returned ${response.status}: ${response.statusText}`);
                }
                let result = null;
                const contentType = response.headers.get('content-type');
                if (contentType && contentType.includes('application/json')) {
                    try {
                        result = await response.json();
                    } catch (err) {
                        statusDiv.textContent = 'Processing failed: Invalid JSON returned from server.';
                        statusDiv.style.color = 'red';
                        return;
                    }
                } else {
                    statusDiv.textContent = 'Processing failed: Server did not return JSON.';
                    statusDiv.style.color = 'red';
                    return;
                }
                if (result.success && result.output_url) {
                    statusDiv.textContent = 'Processing complete!';
                    statusDiv.style.color = 'green';
                    // Show download/view link
                    const link = document.createElement('a');
                    link.href = result.output_url;
                    link.textContent = 'Download/View Output';
                    link.target = '_blank';
                    outputLinkDiv.appendChild(link);
                    // Show output in preview area
                    const url = result.output_url;
                    previewArea.innerHTML = '';
                    if (url.match(/\.gif$/i)) {
                        const img = document.createElement('img');
                        img.src = url;
                        img.alt = 'GIF Output';
                        img.style.maxWidth = '100%';
                        previewArea.appendChild(img);
                    } else if (url.match(/\.mp4$/i) || url.match(/\.webm$/i) || url.match(/\.ogg$/i)) {
                        const vid = document.createElement('video');
                        vid.src = url;
                        vid.controls = true;
                        vid.loop = true;
                        vid.autoplay = true;
                        vid.style.maxWidth = '100%';
                        previewArea.appendChild(vid);
                    } else if (url.match(/\.png$/i) || url.match(/\.jpg$/i) || url.match(/\.jpeg$/i)) {
                        const img = document.createElement('img');
                        img.src = url;
                        img.alt = 'Image Output';
                        img.style.maxWidth = '100%';
                        previewArea.appendChild(img);
                    } else {
                        previewArea.textContent = 'Output ready: ' + url;
                    }
                } else {
                    statusDiv.textContent = 'Error: ' + (result.error || 'Unknown error.');
                    statusDiv.style.color = 'red';
                }
            } catch (error) {
                statusDiv.textContent = 'An error occurred: ' + error;
                statusDiv.style.color = 'red';
                console.error('Processing error:', error);
            } finally {
                processButton.disabled = false;
            }
        });
    }
    // END MAIN PROCESS OUTPUT LOGIC

    // Log initialization complete
    logDebug('Stipple Voronoi Preview UI initialized');
});

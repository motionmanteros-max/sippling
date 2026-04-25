// Functions for handling visual balance in stippled Voronoi effect

// Initialize all event handlers when the DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('Initializing visual balance controls');
    
    // Get the preview button by ID
    const previewButton = document.getElementById('generatePreviewButton');
    if (previewButton) {
        console.log('Preview button found by ID, adding event listener');
        // Add event listener directly
        previewButton.addEventListener('click', function() {
            console.log('Preview button clicked via event listener');
            updateStipplePreview();
        });
    } else {
        console.log('Preview button not found in DOM');
    }
    
    // Initialize file input change handler
    const fileInputElement = document.getElementById('fileInput');
    if (fileInputElement) {
        console.log('File input found, adding change handler');
        fileInputElement.addEventListener('change', function() {
            console.log('File input changed:', this.files[0] ? this.files[0].name : 'No file');
        });
    }
    
    // Add event listeners for all balance sliders
    const balanceSliders = [
        { slider: 'edgeEmphasisSlider', value: 'edgeEmphasisVal' },
        { slider: 'stippleSizeVariationSlider', value: 'stippleSizeVariationVal' },
        { slider: 'cellStippleRatioSlider', value: 'cellStippleRatioVal' },
        { slider: 'pulseRateSlider', value: 'pulseRateVal' },
        { slider: 'tempoVariationSlider', value: 'tempoVariationVal' }
    ];
    
    balanceSliders.forEach(item => {
        const slider = document.getElementById(item.slider);
        const valueDisplay = document.getElementById(item.value);
        
        if (slider && valueDisplay) {
            slider.addEventListener('input', function() {
                valueDisplay.textContent = this.value;
            });
        }
    });
    
    // Show/hide animation controls based on whether multiple files are selected
    function updateAnimationControlsVisibility() {
        const animationControls = document.getElementById('animationControls');
        const fileInput = document.getElementById('fileInput');
        if (!animationControls || !fileInput) return;
        
        const files = fileInput.files;
        if (files && files.length > 1) {
            // For multiple files (sequences), show animation controls
            animationControls.style.display = 'block';
        } else {
            // For single files, hide animation controls
            animationControls.style.display = 'none';
        }
    }
    
    // Update animation controls visibility when files are selected
    const fileInput = document.getElementById('fileInput');
    if (fileInput) {
        fileInput.addEventListener('change', updateAnimationControlsVisibility);
        // Initial check
        updateAnimationControlsVisibility();
    }
});

// Update the stipple preview with current parameters
async function updateStipplePreview() {
    console.log('updateStipplePreview called');
    // Get file from all possible file input elements
    const fileInput = document.getElementById('fileInput') || document.getElementById('uploadInput') || document.getElementById('imageInput');
    console.log('File input element found:', !!fileInput);
    
    const previewImage = document.getElementById('previewImage');
    let previewError = document.getElementById('previewError');
    
    // Create preview error element if it doesn't exist
    if (!previewError) {
        previewError = document.createElement('div');
        previewError.id = 'previewError';
        previewError.style.color = '#ff6b6b';
        previewError.style.marginTop = '10px';
        previewError.style.textAlign = 'center';
        
        // Insert after preview image
        if (previewImage) {
            previewImage.insertAdjacentElement('afterend', previewError);
        }
    }
    
    // Validate file input
    const file = fileInput ? fileInput.files[0] : null;
    console.log('File selected:', !!file);
    if (!file) {
        previewError.textContent = 'Please select an image for preview.';
        if (previewImage) previewImage.src = '';
        console.log('No file selected for preview.');
        return;
    }
    
    // Display loading message
    previewError.textContent = 'Generating preview...';
    if (previewImage) previewImage.src = '';
    
    // Since we have two competing preview routes, decide which one to use
    // Based on the console logs, our app has both routes active
    
    // Create form data
    const formData = new FormData();
    // Need to use 'previewFile' for the /preview route
    formData.append('previewFile', file);
    
    // Get parameters for the specific route
    const params = getStippleVoronoiParams();
    console.log('Stippled Voronoi Preview params:', params);
    
    // Convert our new parameters to the expected format for the backend
    formData.append('threshold', '70'); // Default threshold
    formData.append('numPointsFactor', '0.025');
    formData.append('lineThickness', '1');
    formData.append('outlineColor', '#000000');
    formData.append('fillMethod', 'none');
    formData.append('backgroundColor', params.bg_color);
    formData.append('useLBG', 'true');
    formData.append('lbgIterations', params.n_iter);
    formData.append('lbgWeightFactor', params.weight_factor);
    formData.append('lbgRegularity', params.regularity);
    
    try {
        // Send request to the existing /preview route that uses VoronoiEffect from lulux.py
        console.log('Sending /preview request to use VoronoiEffect from lulux.py...');
        const response = await fetch('/preview', {
            method: 'POST',
            body: formData
        });
        
        console.log('Received response:', response.status);
        const result = await response.json();
        console.log('Response JSON:', result);
        
        if (result.success) {
            // Show preview
            previewError.textContent = '';
            if (previewImage) {
                // The preview endpoint returns a base64 image in 'image' field, not a URL
                previewImage.src = result.image;
                console.log('Preview success, image updated');
            }
            
            // Log the parameters that were used
            console.log('Preview generated with the following parameters:', {
                'n_points': params.n_points,
                'weight_factor': params.weight_factor,
                'regularity': params.regularity,
                'bg_color': params.bg_color
            });
        } else {
            // Show error
            previewError.textContent = result.error || 'Preview failed.';
            if (previewImage) previewImage.src = '';
            console.log('Preview error:', result.error || 'Preview failed.');
        }
    } catch (err) {
        // Handle network errors
        previewError.textContent = 'Preview failed: ' + err;
        if (previewImage) previewImage.src = '';
        console.log('Preview network error:', err);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Add event listeners for all balance sliders
    const balanceSliders = [
        { slider: 'edgeEmphasisSlider', value: 'edgeEmphasisVal' },
        { slider: 'stippleSizeVariationSlider', value: 'stippleSizeVariationVal' },
        { slider: 'cellStippleRatioSlider', value: 'cellStippleRatioVal' },
        { slider: 'pulseRateSlider', value: 'pulseRateVal' },
        { slider: 'tempoVariationSlider', value: 'tempoVariationVal' }
    ];
    
    balanceSliders.forEach(item => {
        const slider = document.getElementById(item.slider);
        const valueDisplay = document.getElementById(item.value);
        
        if (slider && valueDisplay) {
            slider.addEventListener('input', function() {
                valueDisplay.textContent = this.value;
            });
        }
    });
    
    // Show/hide animation controls based on whether multiple files are selected
    function updateAnimationControlsVisibility() {
        const animationControls = document.getElementById('animationControls');
        const fileInput = document.getElementById('fileInput');
        if (!animationControls || !fileInput) return;
        
        const files = fileInput.files;
        if (files && files.length > 1) {
            // For multiple files (sequences), show animation controls
            animationControls.style.display = 'block';
        } else {
            // For single files, hide animation controls
            animationControls.style.display = 'none';
        }
    }
    
    // Update animation controls visibility when files are selected
    const fileInput = document.getElementById('fileInput');
    if (fileInput) {
        fileInput.addEventListener('change', updateAnimationControlsVisibility);
        // Initial check
        updateAnimationControlsVisibility();
    }
});

// Get all Voronoi parameters including visual balance settings
function getStippleVoronoiParams() {
    // Get values from the UI controls
    const nPointsSlider = document.getElementById('nPointsSlider');
    const nIterSlider = document.getElementById('nIterSlider');
    const weightSlider = document.getElementById('weightSlider');
    const regularitySlider = document.getElementById('regularitySlider');
    const gammaSlider = document.getElementById('gammaSlider');
    const voronoiThicknessSlider = document.getElementById('voronoiThicknessSlider');
    const stippleRadiusSlider = document.getElementById('stippleRadiusSlider');
    const bgColorPicker = document.getElementById('bgColorPicker');
    
    // Visual balance controls
    const edgeEmphasisSlider = document.getElementById('edgeEmphasisSlider');
    const stippleSizeVariationSlider = document.getElementById('stippleSizeVariationSlider');
    const cellStippleRatioSlider = document.getElementById('cellStippleRatioSlider');
    const colorPaletteSelect = document.getElementById('colorPaletteSelect');
    
    // Animation controls
    const pulseRateSlider = document.getElementById('pulseRateSlider');
    const tempoVariationSlider = document.getElementById('tempoVariationSlider');
    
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
        
        // Animation parameters (for sequences)
        pulse_rate: parseInt(document.getElementById('pulseRateSlider')?.value || 24),
        tempo_variation: parseFloat(document.getElementById('tempoVariationSlider')?.value || 0.2),
        region_focus: document.getElementById('regionFocusCheckbox')?.checked || false,
        
        // Random seed
        seed: 42
    };
}

// Update the stipple preview with current parameters
async function updateStipplePreview() {
    const fileInput = document.getElementById('fileInput');
    const previewImage = document.getElementById('previewImage');
    const previewError = document.createElement('div');
    previewError.id = 'previewError';
    previewError.style.color = '#ff6b6b';
    previewError.style.marginTop = '10px';
    previewError.style.textAlign = 'center';
    
    // Insert or update error element
    if (!document.getElementById('previewError')) {
        previewImage.insertAdjacentElement('afterend', previewError);
    }
    
    previewError.textContent = '';
    console.log('--- Generate Preview Button Clicked ---');
    
    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
        previewError.textContent = 'Please select a file first.';
        console.log('No file selected');
        return;
    }

    // For single file processing
    if (fileInput.files.length === 1) {
        const file = fileInput.files[0];
        const formData = new FormData();
        formData.append('image', file);
        const params = getStippleVoronoiParams();
        console.log('Parameters:', params);
        
        for (const key in params) {
            formData.append(key, params[key]);
        }
        
        try {
            console.log('Sending preview request for single image...');
            const response = await fetch('/preview_stipple_voronoi', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error(`Server returned ${response.status}: ${response.statusText}`);
            }

            // Defensive JSON parsing
            let result = null;
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                try {
                    result = await response.json();
                } catch (err) {
                    previewError.textContent = 'Preview failed: Invalid JSON returned from server.';
                    console.log('Preview failed: Invalid JSON returned from server.');
                    return;
                }
            } else {
                previewError.textContent = 'Preview failed: Server did not return JSON.';
                console.log('Preview failed: Server did not return JSON.');
                return;
            }

            if (result.success) {
                previewImage.src = result.image_url;
                console.log('Preview generated successfully');
            } else {
                previewError.textContent = result.error || 'Preview generation failed';
                console.log('Preview error: ' + (result.error || 'unknown error'));
            }
        } catch (error) {
            previewError.textContent = 'Error: ' + error.message;
            console.log('Preview request error: ' + error.message);
            console.error('Preview error:', error);
        }
    } 
    // For sequence processing
    else {
        // Use the sequence preview functionality 
        console.log('Using client-side sequence preview for multiple files');
        // The sequence preview is handled by the file input change event in script.js
    }
}

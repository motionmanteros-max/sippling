// Style presets for different artistic effects
const STYLE_PRESETS = {
    // High contrast with bold colors
    vibrant: {
        name: 'Vibrant',
        description: 'High contrast with bold, saturated colors',
        nPoints: 1500,
        nIter: 50,
        weight: 2.8,
        regularity: 0.8,
        gamma: 1.4,
        voronoiThickness: 1.8,
        stippleRadius: 2.5,
        backgroundColor: '#000000',
        outlineColor: '#FF3366',
        fillColor: '#33CCFF',
        kernelColor: '#FFCC00',
        edgeEmphasis: 1.8,
        stippleSizeVariation: 0.5,
        cellStippleRatio: 2.2,
        colorPalette: 'vibrant'
    },
    // Neon Glow effect
    neon_glow: {
        name: 'Neon Glow',
        description: 'Vibrant neon colors with glowing effect',
        nPoints: 1200,
        nIter: 60,
        weight: 3.0,
        regularity: 0.9,
        gamma: 1.6,
        voronoiThickness: 2.0,
        stippleRadius: 3.0,
        backgroundColor: '#0A0A1A',
        outlineColor: '#00F0FF',
        fillColor: '#FF00FF',
        kernelColor: '#00FF00',
        edgeEmphasis: 2.0,
        stippleSizeVariation: 0.6,
        cellStippleRatio: 2.5,
        colorPalette: 'neon'
    },
    // Electric Pop
    electric_pop: {
        name: 'Electric Pop',
        description: 'Bold colors with high contrast and energy',
        nPoints: 1800,
        nIter: 65,
        weight: 2.7,
        regularity: 0.75,
        gamma: 1.5,
        voronoiThickness: 1.6,
        stippleRadius: 2.8,
        backgroundColor: '#1A1A2E',
        outlineColor: '#FF2D75',
        fillColor: '#00E5FF',
        kernelColor: '#FFD700',
        edgeEmphasis: 1.9,
        stippleSizeVariation: 0.55,
        cellStippleRatio: 2.3,
        colorPalette: 'electric'
    },
    // Cyberpunk
    cyberpunk: {
        name: 'Cyberpunk',
        description: 'Neon cyberpunk style with vibrant pinks and cyans',
        nPoints: 1400,
        nIter: 70,
        weight: 2.9,
        regularity: 0.85,
        gamma: 1.7,
        voronoiThickness: 1.9,
        stippleRadius: 2.7,
        backgroundColor: '#1A1B41',
        outlineColor: '#FF2A6D',
        fillColor: '#05D9E8',
        kernelColor: '#D300C5',
        edgeEmphasis: 2.1,
        stippleSizeVariation: 0.65,
        cellStippleRatio: 2.4,
        colorPalette: 'cyberpunk'
    },
    // Sunset Glow
    sunset_glow: {
        name: 'Sunset Glow',
        description: 'Warm sunset colors with glowing effect',
        nPoints: 1600,
        nIter: 60,
        weight: 2.6,
        regularity: 0.8,
        gamma: 1.5,
        voronoiThickness: 1.7,
        stippleRadius: 2.6,
        backgroundColor: '#2D1B69',
        outlineColor: '#FF6B35',
        fillColor: '#FFA630',
        kernelColor: '#FFE045',
        edgeEmphasis: 1.9,
        stippleSizeVariation: 0.6,
        cellStippleRatio: 2.3,
        colorPalette: 'sunset'
    },
    // Deep Ocean
    deep_ocean: {
        name: 'Deep Ocean',
        description: 'Cool blues and teals with high contrast',
        nPoints: 1700,
        nIter: 65,
        weight: 2.7,
        regularity: 0.82,
        gamma: 1.6,
        voronoiThickness: 1.8,
        stippleRadius: 2.7,
        backgroundColor: '#051923',
        outlineColor: '#00A6FB',
        fillColor: '#00A6FB',
        kernelColor: '#00F5D4',
        edgeEmphasis: 2.0,
        stippleSizeVariation: 0.58,
        cellStippleRatio: 2.4,
        colorPalette: 'ocean'
    }
};

// Set default preset
const DEFAULT_PRESET = 'artistic';

// Apply a style preset to all controls
function applyPreset(presetName) {
    if (!STYLE_PRESETS[presetName]) {
        console.log(`Preset ${presetName} not found!`);
        return;
    }
    
    const preset = STYLE_PRESETS[presetName];
    console.log(`Applying ${presetName} preset`);
    
    // Update all sliders and their display values
    updateSliderAndValue('nPointsSlider', 'nPointsVal', preset.nPoints);
    updateSliderAndValue('nIterSlider', 'nIterVal', preset.nIter);
    updateSliderAndValue('weightSlider', 'weightVal', preset.weight);
    updateSliderAndValue('regularitySlider', 'regularityVal', preset.regularity);
    updateSliderAndValue('gammaSlider', 'gammaVal', preset.gamma);
    updateSliderAndValue('voronoiThicknessSlider', 'voronoiThicknessVal', preset.voronoiThickness);
    updateSliderAndValue('stippleRadiusSlider', 'stippleRadiusVal', preset.stippleRadius);
    updateSliderAndValue('edgeEmphasisSlider', 'edgeEmphasisVal', preset.edgeEmphasis);
    updateSliderAndValue('stippleSizeVariationSlider', 'stippleSizeVariationVal', preset.stippleSizeVariation);
    updateSliderAndValue('cellStippleRatioSlider', 'cellStippleRatioVal', preset.cellStippleRatio);
    
    // Update the color pickers with correct IDs from the HTML
    const backgroundColorPicker = document.getElementById('backgroundColorPicker');
    const outlineColorPicker = document.getElementById('outlineColorPicker');
    const fillColorPicker = document.getElementById('fillColorPicker');
    const kernelColorPicker = document.getElementById('kernelColorPicker');
    const colorPalette = document.getElementById('colorPalette');
    
    if (backgroundColorPicker) backgroundColorPicker.value = preset.backgroundColor || '#333333';
    if (outlineColorPicker) outlineColorPicker.value = preset.outlineColor || '#FFFFFF';
    if (fillColorPicker) fillColorPicker.value = preset.fillColor || '#FFFFFF';
    if (kernelColorPicker) kernelColorPicker.value = preset.kernelColor || '#FFFFFF';
    if (colorPalette) colorPalette.value = preset.colorPalette || 'original';
    
    // Generate preview with new settings
    updateStipplePreview();
}

// Helper function to update a slider and its display value
function updateSliderAndValue(sliderId, valueId, newValue) {
    const slider = document.getElementById(sliderId);
    const valueDisplay = document.getElementById(valueId);
    
    if (slider && valueDisplay) {
        slider.value = newValue;
        valueDisplay.textContent = newValue;
    }
}

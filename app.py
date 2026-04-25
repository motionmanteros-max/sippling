from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os
import shutil
import time
import numpy as np
import cv2
import base64
# Import the VoronoiEffect class from your script
from lulux import VoronoiEffect
from lbg_stippling import balanced_rgb_voronoi_stipple

import logging
app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'

# Create upload directories if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Configure upload settings
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_EXTENSIONS'] = ['.jpg', '.jpeg', '.png', '.gif', '.mp4', '.webm']
app.config['UPLOAD_PATH'] = UPLOAD_FOLDER

# Set up logging
logging.basicConfig(level=logging.INFO)

@app.before_request
def log_request_info():
    logging.info(f"Request: {request.method} {request.path}")
    logging.info(f"Form: {request.form}")
    logging.info(f"Files: {request.files}")

@app.errorhandler(500)
def handle_500(e):
    logging.error(f"Internal server error: {e}")
    import traceback
    traceback.print_exc()
    return jsonify({'success': False, 'error': 'Internal server error (500). See server logs.'}), 500

@app.errorhandler(Exception)
def handle_exception(e):
    logging.error(f"Unhandled exception: {e}")
    import traceback
    traceback.print_exc()
    return jsonify({'success': False, 'error': str(e)}), 500


def img_to_base64(img_array):
    if len(img_array.shape) == 2:
        img_array_bgr = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
    elif img_array.shape[2] == 4:
        img_array_bgr = cv2.cvtColor(img_array, cv2.COLOR_BGRA2BGR)
    else:
        img_array_bgr = img_array
    ret, buffer = cv2.imencode('.png', img_array_bgr)
    if not ret:
        return None
    png_as_text = base64.b64encode(buffer).decode('utf-8')
    return f"data:image/png;base64,{png_as_text}"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/voronoi_stippling')
def voronoi_stippling_page():
    return render_template('voronoi_stippling.html')

@app.route('/voronoi_stippling_clean')
def voronoi_stippling_clean_page():
    return render_template('voronoi_stippling_clean.html')



@app.route('/voronoi_stippling/preview', methods=['POST'])
def voronoi_stippling_preview():
    # Check if the post request has the file part
    if 'previewFile' not in request.files:
        return jsonify({'success': False, 'error': 'No file part in the request'}), 400
    
    file = request.files['previewFile']
    
    # If user does not select file, browser also submit an empty part without filename
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected file'}), 400
        
    # Check file extension
    filename = secure_filename(file.filename)
    if not filename:
        return jsonify({'success': False, 'error': 'Invalid filename'}), 400
        
    file_ext = os.path.splitext(filename)[1].lower()
    if file_ext not in app.config['UPLOAD_EXTENSIONS']:
        allowed_types = ', '.join(app.config['UPLOAD_EXTENSIONS'])
        error_msg = 'Invalid file type. Allowed types: ' + allowed_types
        return jsonify({
            'success': False, 
            'error': error_msg
        }), 400
    
    # Check file size (in case client-side check was bypassed)
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)  # Reset file pointer
    
    if file_size > app.config['MAX_CONTENT_LENGTH']:
        max_size_mb = app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)
        error_msg = f'File too large. Maximum size is {max_size_mb}MB'
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    parameters = {
        'threshold': request.form.get('threshold'),
        'numPointsFactor': request.form.get('numPointsFactor'),
        'lineThickness': request.form.get('lineThickness'),
        'outlineColor': request.form.get('outlineColor'),
        'fillMethod': request.form.get('fillMethod'),
        'fillColor': request.form.get('fillColor'),
        'backgroundColor': request.form.get('backgroundColor'),
        'drawKernels': request.form.get('drawKernels', 'false'),
        'kernelRadius': request.form.get('kernelRadius', 3),
        'kernelScale': request.form.get('kernelScale', 0.6),
        'kernelColor': request.form.get('kernelColor', '#FFFFFF'),
        'lbgIterations': request.form.get('lbgIterations', 50),
        'lbgWeightFactor': request.form.get('lbgWeightFactor', 2.0),
        'lbgRegularity': request.form.get('lbgRegularity', 0.7),
        'rgbStippling': request.form.get('rgbStippling', 'false'),
        'stippleSizeVariation': request.form.get('stippleSizeVariation', 0.3),
        'edgeEmphasis': request.form.get('edgeEmphasis', 1.0),
        'cellStippleRatio': request.form.get('cellStippleRatio', 1.6),
        'colorPalette': request.form.get('colorPalette', 'original'),
        'gamma': request.form.get('gamma', 1.0),
        'seed': request.form.get('seed', 42),
        'enhancedDarkAreas': request.form.get('enhancedDarkAreas', 'true')
    }
    try:
        # Check if file is a video by extension
        filename = file.filename.lower()
        is_video = filename.endswith(('.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv'))
        
        # Process image or first frame of video
        temp_path = None
        if is_video:
            import tempfile
            # Save the uploaded file to a temp location
            temp_fd, temp_path = tempfile.mkstemp(suffix=os.path.splitext(filename)[1])
            os.close(temp_fd)
            file.save(temp_path)
            
            # Open video and extract first frame
            cap = cv2.VideoCapture(temp_path)
            ret, img_array = cap.read()
            cap.release()
            
            if not ret or img_array is None:
                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)
                return jsonify({'success': False, 'error': 'Could not read video file'}), 400
        else:
            # Read the uploaded image
            file_bytes = file.read()
            nparr = np.frombuffer(file_bytes, np.uint8)
            img_array = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img_array is None:
                return jsonify({'success': False, 'error': 'Could not read image file'}), 400
        
        # Helper function to convert hex to BGR safely
        def safe_hex_to_bgr(hex_color, default_bgr):
            if hex_color is None or not isinstance(hex_color, str) or not hex_color.startswith('#'):
                return default_bgr
            try:
                hex_color = hex_color.lstrip('#')
                if len(hex_color) == 3:  # Short form like #ABC
                    hex_color = ''.join([c*2 for c in hex_color])
                b = int(hex_color[4:6], 16)
                g = int(hex_color[2:4], 16)
                r = int(hex_color[0:2], 16)
                return (b, g, r)
            except Exception as e:
                logging.error(f"Error converting hex to BGR: {e}, returning default.")
                return default_bgr
                
        # Convert parameters to appropriate types
        threshold = int(parameters.get('threshold', 100))
        n_points = int(parameters.get('numPointsFactor', 2000))
        line_thickness = float(parameters.get('lineThickness', 1.0))
        outline_color = safe_hex_to_bgr(parameters.get('outlineColor', '#FFFFFF'), (255, 255, 255))
        fill_method = parameters.get('fillMethod', 'fixed_color')
        fill_color = safe_hex_to_bgr(parameters.get('fillColor', '#FFFFFF'), (255, 255, 255))
        bg_color = parameters.get('backgroundColor', '#333333')
        draw_kernels = parameters.get('drawKernels', 'false').lower() == 'true'
        kernel_radius = int(parameters.get('kernelRadius', 3))
        kernel_scale = float(parameters.get('kernelScale', 0.6))
        kernel_color = safe_hex_to_bgr(parameters.get('kernelColor', '#FFFFFF'), (255, 255, 255))
        n_iter = int(parameters.get('lbgIterations', 50))
        weight_factor = float(parameters.get('lbgWeightFactor', 2.0))
        regularity = float(parameters.get('lbgRegularity', 0.7))
        rgb_stippling = parameters.get('rgbStippling', 'false').lower() == 'true'
        stipple_radius = float(parameters.get('stippleRadius', 1.0))
        stipple_size_variation = float(parameters.get('stippleSizeVariation', 0.3))
        edge_emphasis = float(parameters.get('edgeEmphasis', 1.0))
        cell_stipple_ratio = float(parameters.get('cellStippleRatio', 1.6))
        color_palette = parameters.get('colorPalette', 'original')
        gamma = float(parameters.get('gamma', 1.0))
        seed = int(parameters.get('seed', 42))
        enhanced_dark_areas = parameters.get('enhancedDarkAreas', 'true').lower() == 'true'
        
        # Create VoronoiEffect object and apply to the image
        voronoi_effect = VoronoiEffect(
            threshold=threshold,
            num_points_factor=n_points / (img_array.shape[0] * img_array.shape[1]),  # Convert to proper factor
            line_thickness=line_thickness,
            outline_color=outline_color,
            fill_method=fill_method,
            fill_color=fill_color,  # Renamed from fixed_fill_color to match parameter name
            background_color=safe_hex_to_bgr(bg_color, (51, 51, 51)), # dark gray as default
            draw_kernels=draw_kernels,
            kernel_radius=kernel_radius,
            kernel_scale=kernel_scale,
            kernel_color=kernel_color,
            enhanced_dark_areas=enhanced_dark_areas
        )
        
        # Apply the effect to get preview with error tracing
        try:
            print("Starting Voronoi processing with parameters:")
            print(f"  - Threshold: {threshold}")
            print(f"  - Points: {n_points}")
            print(f"  - Dimensions: {img_array.shape}")
            output_img = voronoi_effect._process_image_array(img_array)
            print("Voronoi processing completed successfully")
        except Exception as e:
            print(f"ERROR in Voronoi processing: {str(e)}")
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Processing error: {str(e)}'}), 500
        
        # Clean up temp file if needed
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        
        # Save the result as temporary file
        timestamp = int(time.time())
        output_filename = f"voronoi_stippling_preview_{timestamp}.png"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        cv2.imwrite(output_path, output_img)
        
        # Return the URL to the generated image
        image_url = f"/outputs/{output_filename}"
        return jsonify({
            'success': True, 
            'image_url': image_url,
            'parameters': {
                'threshold': threshold,
                'n_points': n_points,
                'edge_emphasis': edge_emphasis,
                'fill_method': fill_method
            }
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        logging.error(f"Error in voronoi_stippling_preview: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/preview', methods=['POST'])
def preview_frame():
    if 'previewFile' not in request.files:
        return jsonify({'success': False, 'error': 'No preview file part in the request'}), 400
    file = request.files['previewFile']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected preview file'}), 400
    parameters = {
        'threshold': request.form.get('threshold'),
        'numPointsFactor': request.form.get('numPointsFactor'),
        'lineThickness': request.form.get('lineThickness'),
        'outlineColor': request.form.get('outlineColor'),
        'fillMethod': request.form.get('fillMethod'),
        'fillColor': request.form.get('fillColor'),
        'backgroundColor': request.form.get('backgroundColor'),
        'drawKernels': request.form.get('drawKernels', 'false'),
        'kernelRadius': request.form.get('kernelRadius', 3),
        'kernelScale': request.form.get('kernelScale', 0.6),
        'kernelColor': request.form.get('kernelColor', '#FFFFFF'),
        # Add support for LBG and RGB stippling
        'useLBG': request.form.get('useLBG', 'false'),
        'lbgIterations': request.form.get('lbgIterations', 50),
        'lbgWeightFactor': request.form.get('lbgWeightFactor', 2.0),
        'lbgRegularity': request.form.get('lbgRegularity', 0.7),
        'rgbStippling': request.form.get('rgbStippling', 'false')
    }
    try:
        # Check if file is a video by extension
        filename = file.filename.lower()
        is_video = filename.endswith(('.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv'))
        
        # Create temporary file for video processing
        temp_path = None
        if is_video:
            import tempfile
            # Save the uploaded file to a temp location
            temp_fd, temp_path = tempfile.mkstemp(suffix=os.path.splitext(filename)[1])
            os.close(temp_fd)
            file.save(temp_path)
            
            # Open video and extract first frame
            cap = cv2.VideoCapture(temp_path)
            ret, img_array = cap.read()
            cap.release()
            
            if not ret or img_array is None:
                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)
                return jsonify({'success': False, 'error': 'Could not read first frame from video'}), 400
        else:
            # Regular image processing
            try:
                # Save to temporary file to ensure it's valid
                temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f'temp_preview_{time.time()}.jpg')
                file.save(temp_path)
                logging.info(f"Saved temp file for preview: {temp_path}")
                
                # Read file using OpenCV
                img_array = cv2.imread(temp_path, cv2.IMREAD_UNCHANGED)
                
                # If reading fails, try alternate method
                if img_array is None:
                    logging.error(f"Failed to decode preview file using cv2.imread")
                    with open(temp_path, 'rb') as f:
                        file_bytes = np.frombuffer(f.read(), np.uint8)
                        img_array = cv2.imdecode(file_bytes, cv2.IMREAD_UNCHANGED)
                
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                    
                if img_array is None:
                    logging.error(f"All attempts to decode preview file failed")
                    return jsonify({'success': False, 'error': 'Could not decode file. Please try another file format.'}), 400
                
                logging.info(f"Successfully read preview file, shape: {img_array.shape}")
            except Exception as e:
                logging.error(f"Error during preview processing: {e}")
                return jsonify({'success': False, 'error': str(e)}), 500
        
        voronoi_effect = VoronoiEffect()
        processed_img_array = voronoi_effect.process_preview_frame(img_array, parameters)
        if processed_img_array is None:
            return jsonify({'success': False, 'error': 'Failed to process preview image'}), 500
        base64_img = img_to_base64(processed_img_array)
        # Clean up temp file if it exists
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
            
        if base64_img:
            return jsonify({'success': True, 'image': base64_img})
        else:
            return jsonify({'success': False, 'error': 'Failed to encode processed image'}), 500
    except Exception as e:
        print(f"Error during preview processing: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/process', methods=['POST'])
@app.route('/voronoi_stippling/process', methods=['POST'])
def process_files():
    import traceback
    
    # Check for either files[] or previewFile in the request (for compatibility)
    files = []
    if 'files[]' in request.files:
        files = request.files.getlist('files[]')
    elif 'previewFile' in request.files:
        files = [request.files['previewFile']]
    else:
        logging.error('No file part in the request (neither files[] nor previewFile found)')
        return jsonify({'success': False, 'error': 'No file part in the request'}), 400
    input_type = request.form.get('inputType')
    logging.info(f"Received /process request: input_type={input_type}")
    logging.info(f"Files: {[f.filename for f in files]}")
    # Get all parameters from the form data for full processing
    parameters = {
        'threshold': request.form.get('threshold'),
        'numPointsFactor': request.form.get('numPointsFactor'),
        'lineThickness': request.form.get('lineThickness'),
        'outlineColor': request.form.get('outlineColor'),
        'fillMethod': request.form.get('fillMethod'),
        'fillColor': request.form.get('fillColor'),
        'backgroundColor': request.form.get('backgroundColor'),
        'outputFps': request.form.get('outputFps'),
        'drawKernels': request.form.get('drawKernels', 'false'),
        'kernelRadius': request.form.get('kernelRadius', 3),
        'kernelScale': request.form.get('kernelScale', 0.6),
        'kernelColor': request.form.get('kernelColor', '#FFFFFF')
    }
    output_gif = request.form.get('outputGif', 'false').lower() == 'true'
    logging.info(f"Parameters: {parameters}")
    logging.info(f"output_gif: {output_gif}")

    if not files:
        logging.error('No selected file')
        return jsonify({'success': False, 'error': 'No selected file'}), 400

    timestamp = int(time.time())
    # No subfolders, all outputs go directly to outputs with unique names
    job_output_dir = app.config['OUTPUT_FOLDER']

    try:
        def hex_to_bgr(hex_color, default):
            try:
                hex_color = hex_color.lstrip('#')
                if len(hex_color) == 6:
                    r = int(hex_color[0:2], 16)
                    g = int(hex_color[2:4], 16)
                    b = int(hex_color[4:6], 16)
                    return (b, g, r)
            except Exception:
                pass
            return default
        # Safe parameter handling to prevent None values from causing type errors
        def safe_int(val, default):
            try:
                if val is None:
                    return default
                return int(val)
            except (ValueError, TypeError):
                return default
                
        def safe_float(val, default):
            try:
                if val is None:
                    return default
                return float(val)
            except (ValueError, TypeError):
                return default
                
        def safe_hex_to_bgr(hex_color, default_bgr):
            if not hex_color or not isinstance(hex_color, str):
                return default_bgr
            try:
                hex_color = hex_color.lstrip('#')
                if len(hex_color) == 6:
                    r = int(hex_color[0:2], 16)
                    g = int(hex_color[2:4], 16)
                    b = int(hex_color[4:6], 16)
                    return (b, g, r)
            except Exception:
                pass
            return default_bgr
            
        # Extract and validate all parameters with safe defaults
        threshold = safe_int(parameters.get('threshold'), 100)
        num_points_factor = safe_float(parameters.get('numPointsFactor'), 0.005)
        line_thickness = safe_int(parameters.get('lineThickness'), 1)
        fill_method = parameters.get('fillMethod', "color_at_point")
        
        # Default colors
        default_outline = (0, 0, 0)      # Black
        default_fill = (0, 0, 0)         # Black
        default_background = (255, 255, 255)  # White
        
        # Extract color parameters safely
        outline_color = safe_hex_to_bgr(parameters.get('outlineColor'), default_outline)
        fill_color = safe_hex_to_bgr(parameters.get('fillColor'), default_fill)
        background_color = safe_hex_to_bgr(parameters.get('backgroundColor'), default_background)
        
        logging.info(f"Safe parameters: threshold={threshold}, num_points_factor={num_points_factor}")
        
        voronoi_effect = VoronoiEffect(
            threshold=threshold,
            num_points_factor=num_points_factor,
            line_thickness=line_thickness,
            outline_color=outline_color,
            fill_method=fill_method,
            fill_color=fill_color,
            background_color=background_color,
            draw_kernels=parameters.get('drawKernels', 'false') in [True, 'true', 'True', 'on', 1, '1'],
            kernel_radius=safe_int(parameters.get('kernelRadius'), 3),
            kernel_scale=safe_float(parameters.get('kernelScale'), 0.6),
            kernel_color=safe_hex_to_bgr(parameters.get('kernelColor'), (255,255,255))
        )
        processed_output_path = None

        if input_type == 'single_image':
            file = files[0]
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            output_filename = f"processed_{timestamp}_{filename}"
            output_filepath = os.path.join(job_output_dir, output_filename)
            voronoi_effect.process_image(filepath, output_filepath)
            processed_output_path = os.path.join('outputs', output_filename)
            os.remove(filepath)

        elif input_type == 'image_sequence':
            temp_upload_dir = os.path.join(app.config['UPLOAD_FOLDER'], f'sequence_{timestamp}')
            os.makedirs(temp_upload_dir, exist_ok=True)
            for file in files:
                filename = secure_filename(file.filename)
                filepath = os.path.join(temp_upload_dir, filename)
                file.save(filepath)
            # For output, save processed frames directly to outputs with unique names
            frame_prefix = f"sequence_{timestamp}_"
            voronoi_effect.process_sequence(temp_upload_dir, job_output_dir, input_format="png", output_format="png", frame_prefix=frame_prefix)
            shutil.rmtree(temp_upload_dir)
            if output_gif:
                gif_filename = f"output_{timestamp}.gif"
                gif_path = os.path.join(job_output_dir, gif_filename)
                voronoi_effect.create_gif_from_frames(job_output_dir, gif_path, duration=0.1, frame_prefix=frame_prefix)
                processed_output_path = os.path.join('outputs', gif_filename)
            else:
                # Return list of frame files
                frame_files = sorted([f for f in os.listdir(job_output_dir) if f.startswith(frame_prefix) and f.endswith('.png')])
                processed_output_path = [os.path.join('outputs', f) for f in frame_files]

        elif input_type == 'video':
            file = files[0]
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            output_filename = f"processed_{timestamp}_{os.path.splitext(filename)[0]}.mp4"
            output_filepath = os.path.join(job_output_dir, output_filename)
            # Safe parsing of FPS with handling for 'undefined' values
            output_fps_value = parameters.get('outputFps')
            if not output_fps_value or output_fps_value == 'undefined':
                output_fps = 30
            else:
                try:
                    output_fps = int(output_fps_value)
                except ValueError:
                    output_fps = 30
            voronoi_effect.process_video(filepath, output_filepath, fps=output_fps)
            processed_output_path = os.path.join('outputs', output_filename)
            os.remove(filepath)

        else:
            return jsonify({'success': False, 'error': 'Invalid input type specified'}), 400

        logging.info(f"Returning output: {processed_output_path}")
        return jsonify({'success': True, 'message': 'Processing complete!', 'output_url': processed_output_path})

    except Exception as e:
        logging.error(f"Exception in /process: {e}")
        traceback_str = traceback.format_exc()
        logging.error(traceback_str)
        return jsonify({'success': False, 'error': str(e), 'traceback': traceback_str}), 500

@app.route('/outputs/<path:filename>')
def download_output(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename)


@app.route('/preview_stipple_voronoi', methods=['POST'])
def preview_stipple_voronoi():
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image file in the request'}), 400
    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected image file'}), 400
    
    # Get parameters from form with defaults from visual balance analysis
    try:
        # Core parameters
        n_points = int(request.form.get('n_points', 2000))
        n_iter = int(request.form.get('n_iter', 50))
        weight_factor = float(request.form.get('weight_factor', 2.0))
        regularity = float(request.form.get('regularity', 0.7))
        gamma = float(request.form.get('gamma', 1.0))
        
        # Visual style parameters
        voronoi_thickness = float(request.form.get('voronoi_thickness', 1.0))
        stipple_radius = float(request.form.get('stipple_radius', 1.0))
        bg_color = request.form.get('bg_color', '#000000')
        
        # Visual balance parameters
        edge_emphasis = float(request.form.get('edge_emphasis', 1.0))
        stipple_size_variation = float(request.form.get('stipple_size_variation', 0.3))
        cell_stipple_ratio = float(request.form.get('cell_stipple_ratio', 1.6))
        color_palette = request.form.get('color_palette', 'original')
        
        # Random seed for reproducibility
        seed = int(request.form.get('seed', 42))
        
        # Read image with detailed error handling
        temp_path = None
        try:
            # Save file to disk temporarily to ensure it's valid
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f'temp_preview_{time.time()}.jpg')
            file.save(temp_path)
            logging.info(f"Saved temp file for preview: {temp_path}")
            
            # Read with OpenCV directly from disk
            img_array = cv2.imread(temp_path)
            if img_array is None:
                logging.error(f"Failed to decode image file {temp_path} with cv2.imread")
                # Try using another method as fallback
                with open(temp_path, 'rb') as f:
                    file_bytes = np.frombuffer(f.read(), np.uint8)
                    img_array = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
            
            if img_array is None:
                logging.error(f"All attempts to decode image file failed")
                return jsonify({'success': False, 'error': 'Could not decode image file. Please try another image.'}), 400
                
            logging.info(f"Successfully decoded image, shape: {img_array.shape}")
            
            # Check image dimensions and resize if too large to prevent memory issues
            h, w = img_array.shape[:2]
            max_dimension = 1200  # Maximum dimension to prevent memory issues
            
            if max(h, w) > max_dimension:
                # Calculate scaling factor to maintain aspect ratio
                scale_factor = max_dimension / max(h, w)
                new_width = int(w * scale_factor)
                new_height = int(h * scale_factor)
                
                # Resize image
                img_array = cv2.resize(img_array, (new_width, new_height), interpolation=cv2.INTER_AREA)
                print(f"Image resized from {w}x{h} to {new_width}x{new_height} to prevent memory issues")
            
            print(f"Processing with: n_points={n_points}, edge_emphasis={edge_emphasis}, stipple_size_variation={stipple_size_variation}")
        except Exception as e:
            logging.error(f"Error loading image file: {str(e)}")
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'error': f'Error processing image: {str(e)}'}), 500
        finally:
            # Clean up temp file
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
        
        # Process the image with balanced RGB Voronoi stippling
        try:
            logging.info(f"Running balanced_rgb_voronoi_stipple with n_points={n_points}, edge_emphasis={edge_emphasis}")
            # Ensure all parameters are properly formatted
            logging.info(f"bg_color value: {bg_color}")
            
            # Make sure bg_color is a proper hex string
            if bg_color is None or not isinstance(bg_color, str):
                bg_color = '#333333'  # Default to dark gray instead of pure black
            
            # Ensure all numeric parameters have default values if they're None
            safe_n_points = n_points if n_points is not None else 2000
            safe_n_iter = n_iter if n_iter is not None else 50
            safe_weight_factor = weight_factor if weight_factor is not None else 2.0
            safe_regularity = regularity if regularity is not None else 0.7
            safe_gamma = gamma if gamma is not None else 1.0
            safe_voronoi_thickness = voronoi_thickness if voronoi_thickness is not None else 1.0
            safe_stipple_radius = stipple_radius if stipple_radius is not None else 1.0
            safe_edge_emphasis = edge_emphasis if edge_emphasis is not None else 1.0
            safe_stipple_size_variation = stipple_size_variation if stipple_size_variation is not None else 0.3
            safe_cell_stipple_ratio = cell_stipple_ratio if cell_stipple_ratio is not None else 1.6
            safe_color_palette = color_palette if color_palette is not None else 'original'
            safe_seed = seed if seed is not None else 42
            
            # Log processed parameters for debugging
            logging.info(f"Processed parameters: n_points={safe_n_points}, weight_factor={safe_weight_factor}, bg_color={bg_color}")
            
            result = balanced_rgb_voronoi_stipple(
                img_array,
                n_points=safe_n_points,
                n_iter=safe_n_iter,
                weight_factor=safe_weight_factor,
                regularity=safe_regularity,
                gamma=safe_gamma,
                voronoi_thickness=safe_voronoi_thickness,
                stipple_radius=safe_stipple_radius,
                bg_color=bg_color,
                # New visual balance parameters
                edge_emphasis=safe_edge_emphasis,
                stipple_size_variation=safe_stipple_size_variation,
                cell_stipple_ratio=safe_cell_stipple_ratio,
                color_palette=safe_color_palette,
                seed=safe_seed
            )
            logging.info(f"Successfully processed with balanced_rgb_voronoi_stipple, result shape: {result.shape if result is not None else None}")
        except Exception as e:
            logging.error(f"Error in balanced_rgb_voronoi_stipple: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'error': f'Processing error: {str(e)}'}), 500
        
        # Save the result as temporary file
        timestamp = int(time.time())
        output_filename = f"stipple_preview_{timestamp}.png"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        cv2.imwrite(output_path, result['composite'])
        
        # Return the URL to the generated image
        image_url = f"/outputs/{output_filename}"
        return jsonify({
            'success': True, 
            'image_url': image_url,
            'parameters': {
                'n_points': n_points,
                'edge_emphasis': edge_emphasis,
                'stipple_size_variation': stipple_size_variation,
                'cell_stipple_ratio': cell_stipple_ratio,
                'color_palette': color_palette
            }
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

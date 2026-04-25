import cv2
import numpy as np
import os
import glob # To handle sequences of files
import imageio
import base64
from lbg_stippling import lbg_stippling

class VoronoiEffect:
    def create_gif_from_frames(self, frames_dir, output_gif_path, duration=0.1, frame_prefix=None):
        """
        Create an animated GIF from a directory of PNG frames.
        Args:
            frames_dir (str): Directory containing PNG frames.
            output_gif_path (str): Path to save the output GIF.
            duration (float): Duration of each frame in seconds (default 0.1).
            frame_prefix (str, optional): Prefix to filter frames (default None, uses all PNG files).
        """
        if frame_prefix:
            frame_files = sorted(glob.glob(os.path.join(frames_dir, f"{frame_prefix}*.png")))
        else:
            frame_files = sorted(glob.glob(os.path.join(frames_dir, '*.png')))

        if not frame_files:
            print(f"No PNG frames found in {frames_dir} for GIF creation.")
            return
        
        print(f"Creating GIF from {len(frame_files)} frames...")
        try:
            images = [imageio.v3.imread(f) for f in frame_files]
            imageio.mimsave(output_gif_path, images, duration=duration)
            print(f"Animated GIF saved to {output_gif_path}")
        except Exception as e:
            print(f"Error creating GIF: {e}")
            import traceback
            traceback.print_exc()

    def __init__(self, threshold=100, num_points_factor=0.005,
                 line_thickness=1, outline_color=(0, 0, 0),
                 fill_method="fixed_color", fill_color=(200, 200, 200),
                 background_color=(51, 51, 51),  # #333333 in BGR format
                 draw_kernels=True, kernel_radius=3,
                 kernel_scale=0.6, kernel_color=(255,255,255),
                 enhanced_dark_areas=True):
        """
        Initializes the Voronoi effect processor with customizable parameters.

        Args:
            threshold (int): Grayscale threshold value (0-255).
            num_points_factor (float): Factor for point density in dark areas.
            line_thickness (int): Thickness of the Voronoi cell outlines.
            outline_color (tuple): BGR tuple for the color of the cell outlines.
            fill_method (str): Method for filling cells ("none", "fixed_color", "color_at_point").
            fill_color (tuple): BGR tuple for the fill color if fill_method is "fixed_color".
            background_color (tuple): BGR tuple for the background color.
            draw_kernels (bool): Whether to draw a small kernel in filled cells.
            kernel_radius (int): Radius of the kernel circle (legacy, unused for polygonal kernel).
            kernel_scale (float): Scale factor for the polygonal kernel (0 < scale < 1).
            kernel_color (tuple): BGR tuple for the kernel color.
            enhanced_dark_areas (bool): Whether to use enhanced rendering for dark areas.
        """
        self.threshold = threshold
        self.num_points_factor = num_points_factor
        self.line_thickness = line_thickness
        self.outline_color = outline_color
        self.fill_method = fill_method
        # Store as both names for compatibility
        self.fill_color = fill_color
        self.fixed_fill_color = fill_color
        self.background_color = background_color
        self.draw_kernels = draw_kernels
        self.kernel_radius = kernel_radius
        self.kernel_scale = kernel_scale
        self.kernel_color = kernel_color
        self.rgb_stippling = False  # Always ensure this attribute exists
        self.enhanced_dark_areas = enhanced_dark_areas

    def _safe_color(self, color):
        """
        Ensures a color value is safe for OpenCV (tuple of 3 integers)
        """
        try:
            if isinstance(color, tuple) and len(color) == 3:
                return tuple(int(c) for c in color)
            elif isinstance(color, np.ndarray):
                return tuple(int(c) for c in color.astype(int))
            else:
                # Default fallback color if conversion fails
                return (200, 200, 200)  # Light gray
        except Exception:
            return (200, 200, 200)  # Light gray
            
    def _process_image_array(self, img_array):
        """
        Applies the Voronoi effect to a numpy image array (BGR format).
        Returns the processed image array.
        """
        if img_array is None:
            print("Error: Input image array is None.")
            return None

        height, width, channels = img_array.shape
        rect = (0, 0, width, height)

        # Ensure image is in BGR format if not already (cv2.imread usually does BGR)
        if channels == 1:
            img_array_bgr = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
        else:
            img_array_bgr = img_array.copy()

        gray = cv2.cvtColor(img_array_bgr, cv2.COLOR_BGR2GRAY)
        _, binary_mask = cv2.threshold(gray, self.threshold, 255, cv2.THRESH_BINARY_INV)

        # Either use direct hexagonal grid or dark pixel sampling
        use_lbg = hasattr(self, 'parameters') and self.parameters.get('useLBG', False) in [True, 'true', 'True', 'on', 1, '1']
        points = np.array([], dtype=np.float32).reshape(0, 2)
        
        if use_lbg:
            # Enhanced density-based hexagonal grid approach
            gray_img = cv2.cvtColor(img_array_bgr, cv2.COLOR_BGR2GRAY)
            
            # Apply contrast enhancement
            p2, p98 = np.percentile(gray_img, (2, 98))
            stretched = np.clip((gray_img - p2) / (p98 - p2) * 255, 0, 255).astype(np.uint8)
            
            # Get weight factor (higher makes dark areas denser)
            weight_factor = float(getattr(self, 'lbg_weight_factor', 3.0))
            
            # Apply gamma correction to emphasize dark areas
            gamma_img = np.power(stretched/255.0, weight_factor) * 255.0
            
            # Create density map - higher values mean denser points
            density_map = 255 - gamma_img
            
            # Create a hexagonal grid of candidate points
            grid_spacing = int(12 / (self.num_points_factor * 10))  # Higher points factor = smaller spacing
            grid_spacing = max(4, min(20, grid_spacing))  # Constrain between 4-20 pixels
            
            # Create hexagonal grid (approximated by offset grid)
            y_coords = np.arange(0, height, grid_spacing)
            x_coords_even = np.arange(0, width, grid_spacing)
            x_coords_odd = np.arange(grid_spacing//2, width, grid_spacing)
            
            all_points = []
            # Even rows
            for y in y_coords[::2]:
                for x in x_coords_even:
                    all_points.append((x, y))
            # Odd rows - offset to create hexagonal pattern
            for y in y_coords[1::2]:
                for x in x_coords_odd:
                    all_points.append((x, y))
            
            # Convert to numpy array
            candidate_points = np.array(all_points).astype(np.int32)
            
            # Calculate acceptance probability for each point based on density_map
            probabilities = []
            for x, y in candidate_points:
                if 0 <= y < height and 0 <= x < width:
                    # Higher density value = higher probability
                    prob = (density_map[y, x] / 255.0) ** weight_factor
                    probabilities.append(prob)
                else:
                    probabilities.append(0.0)
            
            # Normalize probabilities
            probabilities = np.array(probabilities)
            if probabilities.sum() > 0:
                probabilities = probabilities / probabilities.sum()
            else:
                probabilities = np.ones_like(probabilities) / len(probabilities)
            
            # Sample points based on probabilities
            num_points = min(len(candidate_points), int(height * width * self.num_points_factor * 0.5))
            if num_points > 0 and len(candidate_points) > 0:
                indices = np.random.choice(len(candidate_points), size=num_points, replace=False, p=probabilities)
                points = candidate_points[indices].astype(np.float32)
            
        else:
            # Original method based on dark pixel sampling
            dark_pixel_coords_yx = np.where(binary_mask > 0)
            dark_pixel_coords = np.column_stack((dark_pixel_coords_yx[1], dark_pixel_coords_yx[0])).astype(int)
            num_dark_pixels = len(dark_pixel_coords)
            num_points = int(num_dark_pixels * self.num_points_factor)
            if num_dark_pixels > 0:
                num_points_to_sample = max(1, num_points) if self.num_points_factor > 0 else 0
                num_points_to_sample = min(num_points_to_sample, num_dark_pixels)
                if num_points_to_sample > 0:
                    point_indices = np.random.choice(num_dark_pixels, num_points_to_sample, replace=False)
                    points = dark_pixel_coords[point_indices].astype(np.float32)
        if len(points) == 0:
            return np.full((height, width, 3), self.background_color, dtype=np.uint8)
        # Create output image with background color
        output_img = np.full((height, width, 3), self.background_color, dtype=np.uint8)
        
        # Add visual indicator if no points to process
        if len(points) < 10:  # If very few points, add text warning
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.8
            font_color = (255, 255, 255)  # White text
            cv2.putText(output_img, f"Few points detected ({len(points)})", (30, 30), font, font_scale, font_color, 2)
            cv2.putText(output_img, "Try lowering threshold", (30, 70), font, font_scale, font_color, 2)
            cv2.putText(output_img, "or increasing points factor", (30, 110), font, font_scale, font_color, 2)
        
        # Create a new approach for the Voronoi subdivision to avoid type errors
        # First create a rectangular boundary for the Voronoi diagram
        rect = (0, 0, width, height)
        
        # Initialize output image with background color
        output_img = np.full((height, width, 3), self.background_color, dtype=np.uint8)
        
        # Ensure we have points to process
        if len(points) == 0 or len(points) < 10:
            # Add random points if we don't have enough
            num_random_points = 100
            random_points = np.zeros((num_random_points, 2), dtype=np.float32)
            for i in range(num_random_points):
                random_points[i, 0] = np.random.randint(10, width-10)  # x coordinate
                random_points[i, 1] = np.random.randint(10, height-10)  # y coordinate
            
            # If we had some points, combine them; otherwise just use random ones
            if len(points) > 0:
                print(f"Adding {num_random_points} random points to {len(points)} existing points")
                points = np.vstack((points, random_points))
            else:
                print(f"Using {num_random_points} random points")
                points = random_points
        
        # The manual approach: instead of using OpenCV's Subdiv2D (which can be problematic),
        # we'll manually compute the Voronoi cells using scipy's Voronoi
        try:
            # Use scipy Voronoi implementation which is more stable
            from scipy.spatial import Voronoi as ScipyVoronoi
            
            # Convert points to the format scipy expects
            scipy_points = points.astype(np.float64)  # Ensure double precision
            
            # Add some boundary points to ensure all cells are bounded
            boundary_points = np.array([
                [0, 0], [width//2, 0], [width-1, 0],
                [0, height//2], [width-1, height//2],
                [0, height-1], [width//2, height-1], [width-1, height-1]
            ])
            all_points = np.vstack((scipy_points, boundary_points))
            
            # Compute Voronoi using scipy
            vor = ScipyVoronoi(all_points)
            
            # Extract regions and vertices
            regions = vor.regions
            vertices = vor.vertices
            point_region = vor.point_region
            
            # Map points to their regions
            facets = []
            centers = []
            
            # Process each point (excluding boundary points)
            for i in range(len(scipy_points)):
                region_index = point_region[i]
                if region_index >= 0:  # Valid region
                    region = regions[region_index]
                    if -1 not in region and len(region) > 0:  # No unbounded regions
                        # Get vertices for this region
                        cell_vertices = []
                        for vertex_idx in region:
                            v = vertices[vertex_idx]
                            # Clip vertices to image boundaries
                            x, y = max(0, min(width-1, int(v[0]))), max(0, min(height-1, int(v[1])))
                            cell_vertices.append([x, y])
                        
                        if len(cell_vertices) >= 3:  # Need at least 3 points for a polygon
                            facets.append(np.array(cell_vertices, dtype=np.int32))
                            centers.append([float(scipy_points[i][0]), float(scipy_points[i][1])])
            
            print(f"Created {len(facets)} Voronoi cells using scipy")
            
        except ImportError:
            # Fallback to simpler approach if scipy is not available
            print("scipy not available - using simpler approach")
            # Create grid of facets as a fallback
            facets = []
            centers = []
            
            grid_size = min(width, height) // 20
            for y in range(grid_size, height, grid_size):
                for x in range(grid_size, width, grid_size):
                    # Create a simple square facet
                    facet = np.array([
                        [x-grid_size//2, y-grid_size//2],
                        [x+grid_size//2, y-grid_size//2],
                        [x+grid_size//2, y+grid_size//2],
                        [x-grid_size//2, y+grid_size//2]
                    ], dtype=np.int32)
                    facets.append(facet)
                    centers.append([x, y])
                    
        # If something went wrong and we have no facets, create a simple grid
        if len(facets) == 0:
            print("No valid Voronoi cells created, using grid pattern")
            grid_size = min(width, height) // 20
            for y in range(grid_size, height, grid_size):
                for x in range(grid_size, width, grid_size):
                    # Create a simple square facet
                    facet = np.array([
                        [x-grid_size//2, y-grid_size//2],
                        [x+grid_size//2, y-grid_size//2],
                        [x+grid_size//2, y+grid_size//2],
                        [x-grid_size//2, y+grid_size//2]
                    ], dtype=np.int32)
                    facets.append(facet)
                    centers.append([x, y])
        
        # The facets and centers are now created by our custom code above
        # So we no longer need to extract them from OpenCV's Subdiv2D
        
        # Ensure we have valid facet data to work with
        # Determine if background is dark
        bg_is_dark = sum(self.background_color) < 300  # Threshold for considering background dark
        
        # Set visible colors based on background
        if bg_is_dark:
            # For dark backgrounds, use bright colors
            visible_fill_color = (200, 200, 200)  # Light gray
            visible_outline_color = (255, 255, 255)  # White
        else:
            # For light backgrounds, use darker colors
            visible_fill_color = (50, 50, 50)  # Dark gray
            visible_outline_color = self.outline_color
            
            # Process each facet
        for i, (facet, center) in enumerate(zip(facets, centers)):
            if facet is not None and len(facet) > 0:
                # Convert facet points to integer array for drawing
                try:
                    facet_pts = np.array(facet, np.int32)
                except Exception as e:
                    print(f"Error converting facet points: {e}")
                    continue
                
                # Always draw outline
                # Ensure line_thickness is an integer for cv2.polylines
                thickness = int(max(1, self.line_thickness))
                cv2.polylines(output_img, [facet_pts], True, self._safe_color(visible_outline_color), thickness)
                
                # Fill cells based on criteria, but always ensure visibility
                if i < len(points):
                    try:
                        original_point_float = points[i]
                        x, y = int(original_point_float[0]), int(original_point_float[1])
                    except Exception as e:
                        # Use center point as fallback
                        try:
                            x, y = int(center[0]), int(center[1])
                        except Exception:
                            continue
                        
                        # Determine if this cell should be filled (more cells filled = more visible output)
                        should_fill = True  # Always fill cells for better visibility
                        
                        if 0 <= y < height and 0 <= x < width:
                            grayscale_value = gray[y, x]
                            
                            # Determine cell color
                            if hasattr(self, 'rgb_stippling') and self.rgb_stippling:
                                # RGB stippling: use color at each seed point, but ensure visibility
                                orig_color = np.array(img_array_bgr[y, x].tolist())
                                # Blend with white/visible color for visibility
                                if bg_is_dark:
                                    # On dark backgrounds, boost brightness
                                    color = tuple(np.clip(orig_color + 100, 0, 255).astype(int))
                                else:
                                    # On light backgrounds, ensure contrast
                                    color = tuple(np.clip(orig_color * 0.7, 0, 255).astype(int))
                            elif self.fill_method == "color_at_point":
                                # Use image color but ensure visibility
                                orig_color = np.array(img_array_bgr[y, x].tolist())
                                if bg_is_dark:
                                    # On dark backgrounds, boost brightness
                                    color = tuple(np.clip(orig_color + 100, 0, 255).astype(int))
                                else:
                                    # On light backgrounds, ensure contrast
                                    color = tuple(np.clip(orig_color * 0.7, 0, 255).astype(int))
                            else:
                                # Use fixed color but ensure visibility against background
                                color = visible_fill_color
                                
                            # Fill the cell
                            if should_fill:
                                # Ensure color is a valid tuple of integers for OpenCV
                                try:
                                    safe_color = self._safe_color(color)
                                    cv2.fillConvexPoly(output_img, facet_pts, safe_color)
                                except Exception as e:
                                    # If filling fails, at least we have the outline
                                    pass
                                
                                # Check if this is a dark area that needs special handling
                                is_dark_area = grayscale_value < self.threshold * 0.7  # Darker areas get special treatment
                                
                                # Enable enhanced dark area rendering if the parameter is enabled
                                enable_dark_enhancement = getattr(self, 'enhanced_dark_areas', True)
                                
                                # Always use the enhanced rendering if enabled - without excessive logging
                                if enable_dark_enhancement and not hasattr(self, 'rgb_stippling'):
                                    # For very dark areas, use cell-based rendering instead of circles
                                    # Calculate density based on grayscale - darker = more dense pattern
                                    density = 1.0 - (grayscale_value / 255.0)
                                    
                                    # Create nested Voronoi cells with varying levels based on darkness
                                    center_pt = np.mean(facet_pts, axis=0)
                                    
                                    # Calculate the number of nested cells based on darkness
                                    # Darker areas get more nested cells (better detail)
                                    num_nested = max(1, min(3, int(density * 4)))
                                    
                                    # Start with the original cell colored with the fill color
                                    prev_scale = 1.0
                                    
                                    # Create nested cells with alternating colors
                                    for j in range(num_nested):
                                        scale = 1.0 - (j+1) * (1.0 - getattr(self, 'kernel_scale', 0.6)) / num_nested
                                        scaled_pts = ((facet_pts - center_pt) * scale + center_pt).astype(np.int32)
                                        
                                        # Ensure cell interiors and kernels are always visible against any background
                                        if j % 2 == 0:
                                            # For kernel or inner cells, ensure they're visible by using a light color
                                            # or contrasting with the background
                                            kernel_color = getattr(self, 'kernel_color', (255,255,255))
                                            
                                            # Check if background is dark (close to black)
                                            bg_is_dark = sum(self.background_color) < 200
                                            
                                            if bg_is_dark:
                                                # On dark backgrounds, use medium gray for contrast
                                                alt_color = (180, 180, 180)  # Light gray
                                            else:
                                                # On light backgrounds, use a darkened cell color
                                                darker_color = tuple([max(0, c-50) for c in color])
                                                alt_color = darker_color
                                enable_dark_enhancement = getattr(self, 'enhanced_dark_areas', True)
                                
                                # Always use the enhanced rendering if enabled - without excessive logging
                                if enable_dark_enhancement and not hasattr(self, 'rgb_stippling'):
                                    # For very dark areas, use cell-based rendering instead of circles
                                    # Calculate density based on grayscale - darker = more dense pattern
                                    density = 1.0 - (grayscale_value / 255.0)
                                    
                                    # Create nested Voronoi cells with varying levels based on darkness
                                    center_pt = np.mean(facet_pts, axis=0)
                                    
                                    # Calculate the number of nested cells based on darkness
                                    # Darker areas get more nested cells (better detail)
                                    num_nested = max(1, min(3, int(density * 4)))
                                    
                                    # Start with the original cell colored with the fill color
                                    prev_scale = 1.0
                                    
                                    # Create nested cells with alternating colors
                                    for j in range(num_nested):
                                        scale = 1.0 - (j+1) * (1.0 - getattr(self, 'kernel_scale', 0.6)) / num_nested
                                        scaled_pts = ((facet_pts - center_pt) * scale + center_pt).astype(np.int32)
                                        
                                        # Ensure cell interiors and kernels are always visible against any background
                                        if j % 2 == 0:
                                            # For kernel or inner cells, ensure they're visible by using a light color
                                            # or contrasting with the background
                                            kernel_color = getattr(self, 'kernel_color', (255,255,255))
                                            
                                            # Check if background is dark (close to black)
                                            bg_is_dark = sum(self.background_color) < 200
                                            
                                            if bg_is_dark:
                                                # On dark backgrounds, use white/light inner cells
                                                kernel_color = (255, 255, 255)  # White
                                            else:
                                                # On light backgrounds, use darker inner cells
                                                kernel_color = (100, 100, 100)  # Dark gray
                                                
                                            # If original color is available, blend it in
                                            if self.fill_method == "color_at_point" and 0 <= y < height and 0 <= x < width:
                                                try:
                                                    orig_color = np.array(img_array_bgr[y, x].tolist())
                                                    # Ensure visible blend (at least 50% bright)
                                                    color_array = (np.array(kernel_color) * 0.5 + 
                                                                  np.clip(orig_color, 100, 255) * 0.5).astype(int)
                                                    kernel_color = tuple(int(c) for c in color_array)
                                                except Exception:
                                                    # Fallback if there's any error processing colors
                                                    kernel_color = (255, 255, 255)
                                            
                                            # Use safe color wrapper for OpenCV
                                            try:
                                                cv2.fillConvexPoly(output_img, scaled_pts, self._safe_color(kernel_color))
                                            except Exception:
                                                # Continue if filling fails
                                                pass
                                        else:
                                            # For outer/alternating cells
                                            bg_is_dark = sum(self.background_color) < 200
                                            
                                            if bg_is_dark:
                                                # On dark backgrounds, use medium gray for contrast
                                                alt_color = (180, 180, 180)  # Light gray
                                            else:
                                                # On light backgrounds, use a darkened cell color
                                                darker_color = tuple([max(0, c-50) for c in color])
                                                alt_color = darker_color
                                                
                                            try:
                                                cv2.fillConvexPoly(output_img, scaled_pts, self._safe_color(alt_color))
                                            except Exception:
                                                pass
                                        
                                        # Add thin dividing lines between nested cells for definition
                                        if j > 0:
                                            # Ensure thickness is an integer
                                            thickness = int(max(1, self.line_thickness // 2))
                                            # Use safe color for outlines too
                                            try:
                                                cv2.polylines(output_img, [scaled_pts], True, (0, 0, 0), thickness)
                                            except Exception:
                                                pass
                                        
                                        prev_scale = scale
                                elif getattr(self, 'draw_kernels', False):
                                    # Original kernel drawing for non-dark areas
                                    # Compute scaled-down vertices towards the center
                                    center_pt = np.mean(facet_pts, axis=0)
                                    scale = getattr(self, 'kernel_scale', 0.6)
                                    scaled_pts = ((facet_pts - center_pt) * scale + center_pt).astype(np.int32)
                                    kernel_color = getattr(self, 'kernel_color', (255,255,255))
                                    try:
                                        # Use safe color for filling
                                        cv2.fillConvexPoly(output_img, scaled_pts, self._safe_color(kernel_color))
                                        # Ensure thickness is an integer
                                        thickness = int(self.line_thickness)
                                        cv2.polylines(output_img, [scaled_pts], True, (0, 0, 0), thickness)
                                    except Exception as e:
                                        # Just continue if drawing fails
                                        pass


        return output_img

    def process_preview_frame(self, img_array, parameters):
        """
        Processes a single image array for preview purposes using provided parameters.
        Parameters are passed as a dictionary.
        Returns the processed image array.
        """
        # Store parameters for use in _process_image_array
        self.parameters = parameters
        
        def safe_int(val, default):
            try:
                if val in [None, '', 'undefined']:
                    return default
                return int(val)
            except Exception:
                return default
        def safe_float(val, default):
            try:
                if val in [None, '', 'undefined']:
                    return default
                return float(val)
            except Exception:
                return default

        self.threshold = safe_int(parameters.get('threshold'), 70)
        self.num_points_factor = safe_float(parameters.get('numPointsFactor'), 0.025)
        self.line_thickness = safe_int(parameters.get('lineThickness'), 1)
        self.lbg_iterations = safe_int(parameters.get('lbgIterations'), 50)
        self.lbg_weight_factor = safe_float(parameters.get('lbgWeightFactor'), 2.0)
        self.lbg_regularity = safe_float(parameters.get('lbgRegularity'), 0.7)
        # Process RGB stippling parameter
        self.rgb_stippling = bool(parameters.get('rgbStippling', False))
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
        self.outline_color = hex_to_bgr(parameters.get('outlineColor', '#000000'), (0, 0, 0))
        self.fill_method = parameters.get('fillMethod', self.fill_method)
        if self.fill_method == "fixed_color":
            self.fixed_fill_color = hex_to_bgr(parameters.get('fillColor', '#000000'), (0, 0, 0))
        self.background_color = hex_to_bgr(parameters.get('backgroundColor', '#FFFFFF'), (255, 255, 255))
        # Handle kernel parameters
        self.draw_kernels = parameters.get('drawKernels', False) in [True, 'true', 'True', 'on', 1, '1']
        # Add support for enhanced dark areas rendering
        self.enhanced_dark_areas = parameters.get('enhanced_dark_areas', True) in [True, 'true', 'True', 'on', 1, '1']
        try:
            self.kernel_radius = int(parameters.get('kernelRadius', self.kernel_radius))
        except Exception:
            self.kernel_radius = 3
        try:
            self.kernel_scale = float(parameters.get('kernelScale', getattr(self, 'kernel_scale', 0.6)))
        except Exception:
            self.kernel_scale = 0.6
        self.kernel_color = hex_to_bgr(parameters.get('kernelColor', '#FFFFFF'), (255,255,255))
        processed_img = self._process_image_array(img_array)
        return processed_img

    def process_image(self, image_path, output_path):
        """
        Applies the Voronoi effect to a single image file.

        Args:
            image_path (str): Path to the input image file.
            output_path (str): Path to save the processed output image file.
        """
        # Load the image from the specified path
        img = cv2.imread(image_path)
        if img is None:
            print(f"Error: Could not load image from {image_path}")
            return

        # Process the loaded image array
        processed_img = self._process_image_array(img)

        if processed_img is not None:
            # Save the processed image to the specified output path
            cv2.imwrite(output_path, processed_img)
            print(f"Processed '{image_path}' and saved to '{output_path}'")

    def process_sequence(self, input_dir, output_dir, input_format="png", output_format="png"):
        """
        Applies the Voronoi effect to a sequence of images in a directory.

        Args:
            input_dir (str): Directory containing input images (e.g., PNG sequence).
                             Images should be named such that they are processed in the correct order
                             when sorted alphabetically/numerically (e.g., frame_0001.png, frame_0002.png).
            output_dir (str): Directory to save the processed images.
            input_format (str): Input image format (e.g., "png", "jpg").
            output_format (str): Output image format (e.g., "png", "jpg").
        """
        # Create the output directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # Get a sorted list of image files in the input directory based on the specified format
        image_files = sorted(glob.glob(os.path.join(input_dir, f"*.{input_format}")))

        # Check if any image files were found
        if not image_files:
            print(f"No image files found in '{input_dir}' with format '*.{input_format}'")
            return

        print(f"Found {len(image_files)} image files in '{input_dir}'.")

        # Process each image file in the sequence
        for i, image_file in enumerate(image_files):
            print(f"Processing {image_file} (frame {i})...")
            # Load the current image
            img = cv2.imread(image_file)
            if img is None:
                print(f"Error: Could not load image from {image_file}. Skipping.")
                continue

            # Process the image array
            processed_img = self._process_image_array(img)

            if processed_img is not None:
                # Construct the output filename with leading zeros for proper ordering
                output_filename = os.path.join(output_dir, f"frame_{i:04d}.{output_format}")
                # Save the processed image
                cv2.imwrite(output_filename, processed_img)
                print(f"Saved {output_filename}")

        print(f"Finished processing image sequence in '{input_dir}'. Processed frames saved to '{output_dir}'.")


    def process_video(self, input_video_path, output_video_path, fps=None):
        """
        Applies the Voronoi effect to a video file.

        Args:
            input_video_path (str): Path to the input video file.
            output_video_path (str): Path to save the processed video file.
            fps (int, optional): Frames per second for the output video. If None,
                                 uses the input video's FPS.
        """
        # Open the input video file
        cap = cv2.VideoCapture(input_video_path)
        if not cap.isOpened():
            print(f"Error: Could not open video file {input_video_path}")
            return

        # Get video properties
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        # Get input FPS, default to 30 if not available or invalid
        input_fps = cap.get(cv2.CAP_PROP_FPS) if cap.get(cv2.CAP_PROP_FPS) > 0 else 30
        # Use provided FPS or the input FPS for the output video
        output_fps = fps if fps is not None else input_fps

        print(f"Input video: {input_video_path}")
        print(f"Resolution: {frame_width}x{frame_height}")
        print(f"Input FPS: {input_fps}, Output FPS: {output_fps}")

        # Define the video codec and create a VideoWriter object to save the output video.
        # 'mp4v' is a common codec, but you might need to try others ('XVID', 'MJPG', etc.)
        # depending on your system and desired output container format (.mp4, .avi, etc.).
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        try:
            out = cv2.VideoWriter(output_video_path, fourcc, output_fps, (frame_width, frame_height))
        except Exception as e:
            print(f"Error creating VideoWriter with codec 'mp4v': {e}")
            print("Trying 'XVID' codec...")
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            try:
                 out = cv2.VideoWriter(output_video_path, fourcc, output_fps, (frame_width, frame_height))
            except Exception as e2:
                 print(f"Error creating VideoWriter with codec 'XVID': {e2}")
                 print("Could not initialize video writer with common codecs. Please check your OpenCV installation and available codecs.")
                 cap.release()
                 return


        frame_count = 0
        # Read and process video frames one by one
        while cap.isOpened():
            ret, frame = cap.read() # Read a frame
            if not ret:
                # Break the loop if no more frames are returned
                break

            print(f"Processing frame {frame_count}...")
            # Process the current frame (numpy array)
            processed_frame = self._process_image_array(frame)

            if processed_frame is not None:
                # Ensure the processed frame has the correct dimensions and is 3-channel BGR
                # before writing to the video file.
                if processed_frame.shape[:2] == (frame_height, frame_width) and processed_frame.shape[2] == 3:
                     out.write(processed_frame) # Write the processed frame to the output video
                     print(f"Processed frame {frame_count}")
                else:
                    print(f"Warning: Processed frame {frame_count} has incorrect dimensions or channels ({processed_frame.shape}). Skipping.")


            frame_count += 1

        # Release the video capture and writer objects
        cap.release()
        out.release()
        print(f"Finished processing video from '{input_video_path}'. Output saved to '{output_video_path}'.")


# --- Example Usage ---
if __name__ == "__main__":
    print("Voronoi effect application using OpenCV.")
    print("Make sure you have the necessary libraries installed:")
    print("pip install opencv-python numpy glob2")
    print("\nTo use, uncomment one of the examples below and modify the input/output paths and parameters.")

    # --- Example 1: Process a single image ---
    # input_single_image = "input_image.png" # Replace with the path to your input image file
    # output_single_image = "output_image.png" # Replace with the desired path for the output image file
    # # Initialize the effect with desired parameters (adjust threshold and num_points_factor)
    # effect_single = VoronoiEffect(threshold=100, num_points_factor=0.005)
    # # Run the processing for a single image
    # effect_single.process_image(input_single_image, output_single_image)

    # --- Example 2: Process a sequence of images (like the ones you uploaded) ---
    # Create a directory named 'input_frames' and put your PNG sequence files inside.
    # Create an empty directory named 'output_frames' where the results will be saved.
    input_sequence_dir = "input_frames" # Replace with the directory containing your input image sequence
    output_sequence_dir = "output_frames" # Replace with the directory to save the processed frames
    # Initialize the effect with desired parameters (adjust threshold and num_points_factor)
    # Experiment with num_points_factor to control the density of the Voronoi cells.
    # Lower values (e.g., 0.001) result in fewer points and larger cells.
    # Higher values (e.g., 0.01 or 0.02) result in more points and smaller cells, capturing more detail.
    effect_sequence = VoronoiEffect(threshold=100, num_points_factor=0.005)
    # Run the processing for the image sequence
    effect_sequence.process_sequence(input_sequence_dir, output_sequence_dir, input_format="png", output_format="png")
    # Note: After processing, you can combine the output frames from 'output_frames' into a video
    # using external tools like FFmpeg if needed.

    # --- Example 3: Process a video file ---
    # input_video_path = "input_video.mp4" # Replace with the path to your input video file
    # output_video_path = "output_video.mp4" # Replace with the desired path for the output video file
    # # Initialize the effect with desired parameters (adjust threshold and num_points_factor)
    # effect_video = VoronoiEffect(threshold=100, num_points_factor=0.005)
    # # Run the processing for a video file (optional: specify output FPS)
    # effect_video.process_video(input_video_path, output_video_path, fps=30)

    print("\nProcessing finished (check the directories/files specified in the uncommented examples).")
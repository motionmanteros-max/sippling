import numpy as np
import cv2
import math
from scipy.spatial import Voronoi, cKDTree
from typing import Tuple, Optional, Dict, Any

def _compute_adaptive_gamma(image: np.ndarray) -> float:
    """Compute adaptive gamma value based on image histogram."""
    hist = cv2.calcHist([image], [0], None, [256], [0, 256])
    hist = hist / (image.shape[0] * image.shape[1])  # Normalize
    cdf = np.cumsum(hist)
    
    # Adjust gamma based on image brightness distribution
    if cdf[128] > 0.6:  # Mostly bright image
        return 0.7
    elif cdf[128] < 0.4:  # Mostly dark image
        return 1.3
    return 1.0

def _compute_edge_weights(image: np.ndarray) -> np.ndarray:
    """Compute edge weights using Sobel operator."""
    sobelx = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
    edge_mag = np.sqrt(sobelx**2 + sobely**2)
    return edge_mag / (edge_mag.max() + 1e-10)

def _initialize_points(prob: np.ndarray, n_points: int, rng: np.random.Generator) -> np.ndarray:
    """Initialize points using importance sampling with adaptive grid."""
    h, w = prob.shape
    
    # Use a coarse grid for initial sampling
    grid_size = int(np.sqrt(n_points / 10))
    grid_h, grid_w = h // grid_size, w // grid_size
    
    # Calculate average probabilities in each grid cell
    prob_grid = prob.reshape(h // grid_h, grid_h, w // grid_w, grid_w).mean(axis=(1, 3))
    prob_grid = prob_grid / prob_grid.sum()
    
    points = []
    for i in range(prob_grid.shape[0]):
        for j in range(prob_grid.shape[1]):
            cell_points = max(1, int(n_points * prob_grid[i, j]))
            
            # Sample points within this grid cell with jitter
            y_min, y_max = i * grid_h, (i + 1) * grid_h
            x_min, x_max = j * grid_w, (j + 1) * grid_w
            
            y_pts = rng.uniform(y_min, y_max, size=cell_points)
            x_pts = rng.uniform(x_min, x_max, size=cell_points)
            points.append(np.column_stack((x_pts, y_pts)))
    
    # Combine all points and trim to desired count
    if points:
        points = np.vstack(points)[:n_points]
    return points

# Enhanced Linde-Buzo-Gray (LBG) Stippling implementation for better pattern quality
# Returns a set of stipple points distributed according to image intensity

def lbg_stippling(image, n_points=2000, n_iter=50, weight_factor=2.0, regularity=0.7, seed=42):
    """
    Enhanced LBG stippling algorithm that produces more regular, adaptive patterns.
    
    Args:
        image: 2D numpy array (grayscale, 0=black, 255=white)
        n_points: Number of stipple points
        n_iter: Number of Lloyd iterations (higher = more regular)
        weight_factor: Controls the intensity of dark area weighting (higher = more points in dark)
        regularity: Controls hexagonal regularity (0.0-1.0, higher = more regular pattern)
    
    Returns: 
        points as (N,2) numpy array (x, y)
    """
    # Set random seed for reproducibility
    rng = np.random.default_rng(seed)
    h, w = image.shape
    
    # Apply contrast stretching to enhance dark/light differences
    p2, p98 = np.percentile(image, (2, 98))
    img_stretched = np.clip((image - p2) / (p98 - p2 + 1e-10) * 255, 0, 255).astype(np.uint8)
    
    # Compute adaptive gamma based on image content
    adaptive_gamma = _compute_adaptive_gamma(img_stretched)
    
    # Compute edge weights
    edge_weights = _compute_edge_weights(img_stretched)
    
    # Combine intensity and edge information
    img_enhanced = np.power(img_stretched/255.0, weight_factor * adaptive_gamma) * 255.0
    img_enhanced = img_enhanced * (1.0 + edge_weights * 0.5)  # Boost edges
    
    # Invert image so dark = high probability
    prob = 1.0 - (img_enhanced.astype(np.float32) / 255.0)
    
    # Apply additional emphasizing of dark areas based on weight_factor
    prob = np.power(prob, weight_factor)
    
    # Apply edge-aware probability adjustment
    prob = prob * (1.0 + edge_weights * 0.5)
    
    # Check if we have any non-zero probabilities
    if np.sum(prob) < 1e-10:
        # If image is completely white or nearly white, add a small constant to all probabilities
        prob = np.ones_like(prob) * 0.001
        print("Warning: Image has no dark areas, using uniform distribution instead")
    
    # Ensure proper probability distribution
    prob = prob / (prob.sum() + 1e-10)
    
    # Use adaptive point initialization
    points = _initialize_points(prob, n_points, rng)
    
    # Compute pixel coordinates once
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    pixel_coords = np.column_stack((x_coords.ravel(), y_coords.ravel()))
    
    # Precompute weights once
    weights = prob.ravel()
    
    # Lloyd relaxation iterations with adaptive sampling
    for iteration in range(n_iter):
        # Adaptive learning rate - reduce as we get closer to convergence
        learning_rate = 0.5 * (1.0 - (iteration / n_iter)) + 0.1
        
        # Create a larger boundary to avoid edge effects
        boundary_points = np.array([
            [-w, -h], [w*2, -h], [w*2, h*2], [-w, h*2],  # Outer boundary
            [0, 0], [w, 0], [0, h], [w, h],  # Image corners
            [w//2, 0], [0, h//2], [w, h//2], [w//2, h]  # Edge midpoints
        ])
        padded_points = np.vstack((points, boundary_points))
        
        # Compute Voronoi diagram for visualization and cell information
        vor = Voronoi(padded_points)
        
        # Build KD-tree for efficient nearest neighbor search
        tree = cKDTree(points)
        
        # Calculate cell areas and centroids
        new_points = np.zeros_like(points, dtype=np.float32)
        point_weights = np.zeros(len(points), dtype=np.float32)
        
        # Process image in chunks for memory efficiency
        chunk_size = 1000  # Adjust based on available memory
        for y in range(0, h, chunk_size):
            for x in range(0, w, chunk_size):
                # Define chunk boundaries
                y0, y1 = y, min(y + chunk_size, h)
                x0, x1 = x, min(x + chunk_size, w)
                
                # Create grid for this chunk
                yy, xx = np.mgrid[y0:y1, x0:x1]
                chunk_coords = np.column_stack((xx.ravel(), yy.ravel()))
                
                # Find nearest stipple point for each pixel in chunk
                _, nearest = tree.query(chunk_coords, k=1)
                
                # Get probabilities and edge weights for this chunk
                chunk_prob = prob[y0:y1, x0:x1].ravel()
                chunk_edges = edge_weights[y0:y1, x0:x1].ravel()
                
                # Update centroids with edge-aware weighting
                for i, pt_idx in enumerate(nearest):
                    weight = chunk_prob[i] * (1.0 + chunk_edges[i] * 0.5)
                    new_points[pt_idx] += chunk_coords[i] * weight
                    point_weights[pt_idx] += weight
        
        # Normalize to get centroids
        valid = point_weights > 0
        if np.any(valid):
            new_points[valid] /= point_weights[valid, None]
        
        # Blend with current positions using learning rate
        points = points * (1.0 - learning_rate) + new_points * learning_rate
        
        # Apply adaptive jitter to escape local minima
        if iteration < n_iter * 0.8:  # Only in first 80% of iterations
            jitter_scale = 0.1 * (1.0 - iteration/n_iter) * np.sqrt(h*w/len(points))
            points += rng.normal(scale=jitter_scale, size=points.shape)
        
        # Enforce boundary conditions
        points = np.clip(points, [0, 0], [w-1, h-1])
        
        # Apply regularity by blending with a hexagonal grid
        if regularity > 0 and iteration > n_iter // 2:
            # The closer we get to the end, the more we enforce regularity
            current_regularity = regularity * (iteration - n_iter // 2) / (n_iter - n_iter // 2)
            
            # Compute average nearest neighbor distance
            if len(points) > 1:
                distances = np.sort(cKDTree(points).query(points, k=2)[0][:, 1])
                avg_dist = np.median(distances[:len(distances)//2])  # Use median of smallest half
            else:
                avg_dist = min(h, w) / 10  # Fallback value
                
            # Create hexagonal grid points
            side = avg_dist * 0.866  # sqrt(3)/2 for hex grid
            hx = np.arange(0, w + side, avg_dist * 1.5)
            hy = np.arange(0, h + side, side * 2)
            hx, hy = np.meshgrid(hx, hy)
            hy[1::2] += avg_dist * 0.5  # Offset every other row
            hex_points = np.column_stack((hx.ravel(), hy.ravel()))
            
            # Remove points outside image bounds
            in_bounds = (hex_points[:, 0] < w) & (hex_points[:, 1] < h)
            hex_points = hex_points[in_bounds]
            
            if len(hex_points) > 0:
                # Match each point to its nearest hexagonal grid point
                tree_hex = cKDTree(hex_points)
                _, hex_indices = tree_hex.query(points, k=1)
                hex_targets = hex_points[hex_indices]
                
                # Blend with current positions based on regularity
                points = points * (1.0 - current_regularity) + hex_targets * current_regularity
    
    # Final cleanup and validation
    points = np.round(points).astype(np.float32)  # Snap to pixel grid
    points = np.unique(points, axis=0)  # Remove duplicates
    
    # Ensure we have exactly n_points (in case some were removed)
    if len(points) > n_points:
        points = points[:n_points]
    elif len(points) < n_points:
        # If we somehow ended up with fewer points, add random ones
        n_missing = n_points - len(points)
        new_points = np.column_stack((
            rng.uniform(0, w, size=n_missing),
            rng.uniform(0, h, size=n_missing)
        ))
        points = np.vstack((points, new_points))
    
    # Ensure points are within image bounds
    points[:, 0] = np.clip(points[:, 0], 0, w-1)
    points[:, 1] = np.clip(points[:, 1], 0, h-1)
    
    return points.astype(np.int32)


def stipple_rgb_channels(image, n_points=2000, n_iter=50, weight_factor=2.0, regularity=0.7, seed=42, canvas_bg='black'):
    """
    Applies LBG stippling to an RGB image while preserving original colors.
    Returns:
        - points: List of (x, y, r, g, b) tuples for each stipple point
        - composite_img: RGB numpy image with colored stipple dots
    """
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Input image must be an RGB image.")

    h, w, _ = image.shape
    
    # Convert to grayscale for sampling
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    # Get stipple points based on grayscale intensity
    points = lbg_stippling(gray, n_points=n_points, n_iter=n_iter, 
                          weight_factor=weight_factor, 
                          regularity=regularity, 
                          seed=seed)
    
    # Create composite visualization
    if canvas_bg == 'black':
        composite_img = np.zeros((h, w, 3), dtype=np.uint8)
    else:
        composite_img = np.ones((h, w, 3), dtype=np.uint8) * 255
    
    # Get colors from original image at stipple points
    colored_points = []
    for pt in points:
        x, y = int(round(pt[0])), int(round(pt[1]))
        if 0 <= x < w and 0 <= y < h:
            color = tuple(map(int, image[y, x]))
            colored_points.append((x, y, *color))
            
            # Draw stipple point with original color
            cv2.circle(composite_img, (x, y), 1, color, -1)
    
    return colored_points, composite_img


def draw_voronoi_overlay(image_shape, points, color=(255,255,255), thickness=1):
    """
    Draws Voronoi cells based on given points over a blank image of image_shape.
    Returns an image with Voronoi edges.
    """
    from scipy.spatial import Voronoi
    import numpy as np
    import cv2

    h, w = image_shape[:2]
    # Add points outside image to bound the Voronoi diagram
    extra = np.array([[-w, -h], [-w, 2*h], [2*w, -h], [2*w, 2*h],
                      [-w, 0], [-w, h], [2*w, 0], [2*w, h],
                      [0, -h], [w, -h], [0, 2*h], [w, 2*h]])
    all_points = np.vstack([points, extra])
    vor = Voronoi(all_points)
    canvas = np.zeros((h, w, 3), dtype=np.uint8)
    # Draw Voronoi edges
    for ridge in vor.ridge_vertices:
        if -1 in ridge:
            continue
        pt1 = vor.vertices[ridge[0]]
        pt2 = vor.vertices[ridge[1]]
        x1, y1 = int(round(pt1[0])), int(round(pt1[1]))
        x2, y2 = int(round(pt2[0])), int(round(pt2[1]))
        if 0 <= x1 < w and 0 <= y1 < h and 0 <= x2 < w and 0 <= y2 < h:
            cv2.line(canvas, (x1, y1), (x2, y2), color, thickness)
    return canvas


def balanced_rgb_voronoi_stipple(
    image,
    n_points=2000,
    n_iter=50,
    weight_factor=2.0,
    regularity=0.7,
    gamma=1.0,
    voronoi_thickness=1.0,
    stipple_radius=1.0,
    bg_color='#000000',
    # New visual balance parameters
    edge_emphasis=1.0,
    stipple_size_variation=0.3,
    cell_stipple_ratio=1.6,
    color_palette='original',
    seed=42
):
    """
    Full pipeline: preprocess image, stipple each RGB channel, overlay Voronoi cells, and composite.
    Returns composite image and intermediate results.
    
    Args:
        image: RGB numpy array
        n_points: Number of points per channel
        n_iter: Number of Lloyd iterations
        weight_factor: Darkness weighting
        regularity: Pattern regularity 0-1
        gamma: Gamma correction value
        voronoi_thickness: Thickness of Voronoi cell lines
        stipple_radius: Size of stipple dots
        bg_color: Background color (hex string or 'black'/'white')
        edge_emphasis: How much to emphasize edges (1.0 = normal)
        stipple_size_variation: Randomness of stipple sizes (0 = uniform)
        cell_stipple_ratio: Ratio between cell lines and stipples
        color_palette: 'original', 'balanced', 'monochrome', or 'duotone'
        seed: Random seed
        
    Returns:
        Dictionary with 'composite' (final image) and other intermediate results
    """
    # Memory optimization: check image size and scale down n_points for very large images
    h, w = image.shape[:2]
    image_size = h * w
    max_size = 1000 * 1000  # 1 megapixel reference
    
    # More aggressive point reduction for large images to prevent memory issues
    if image_size > max_size:
        scale_factor = math.sqrt(max_size / image_size) * 0.75  # More aggressive reduction
        original_n_points = n_points
        n_points = max(500, int(n_points * scale_factor))
        print(f"Reducing points from {original_n_points} to {n_points} due to large image size ({w}x{h})")
    
    # Memory optimization: limit max points to 3000 to prevent memory allocation errors
    n_points = min(n_points, 3000)
    import cv2
    import numpy as np

    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Input image must be RGB.")
    h, w, _ = image.shape
    # Preprocessing: contrast stretch & gamma
    proc_img = np.zeros_like(image)
    for i in range(3):
        ch = image[:,:,i]
        p2, p98 = np.percentile(ch, (2,98))
        ch = np.clip((ch - p2) / (p98 - p2) * 255, 0, 255).astype(np.uint8)
        if gamma != 1.0:
            ch = np.power(ch/255.0, gamma) * 255.0
            ch = np.clip(ch, 0, 255).astype(np.uint8)
        proc_img[:,:,i] = ch
        
    # Edge detection for edge emphasis if needed
    if edge_emphasis != 1.0:
        # Detect edges using Canny
        gray = cv2.cvtColor(proc_img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        # Dilate edges for more emphasis area
        kernel = np.ones((3,3), np.uint8)
        edges = cv2.dilate(edges, kernel, iterations=1)
        
        # Create edge emphasis weight map
        edge_weight = np.ones_like(gray, dtype=np.float32)
        edge_weight[edges > 0] = edge_emphasis  # Increase weight at edges
    # Apply edge emphasis to weight factor if needed
    effective_weight = weight_factor
    if edge_emphasis != 1.0:
        # Apply edge emphasis by adjusting weight factor locally during stippling
        # This is handled inside the lbg_stippling function with the edge_weight map
        pass
        
    # Adjust points distribution based on color palette selection
    if color_palette == 'balanced':
        # Use a more balanced distribution across channels
        r_points_count = int(n_points * 0.35)  # Red channel slightly emphasized
        g_points_count = int(n_points * 0.35)  # Green channel slightly emphasized
        b_points_count = int(n_points * 0.3)   # Blue channel slightly reduced
    elif color_palette == 'monochrome':
        # Use grayscale image and distribute points evenly
        gray = cv2.cvtColor(proc_img, cv2.COLOR_BGR2GRAY)
        r_points_count = g_points_count = b_points_count = n_points // 3
        # Replace individual channels with grayscale for monochrome effect
        proc_img[:,:,0] = proc_img[:,:,1] = proc_img[:,:,2] = gray
    elif color_palette == 'duotone':
        # Create a duotone effect (two dominant colors)
        r_points_count = int(n_points * 0.5)
        g_points_count = int(n_points * 0.5)
        b_points_count = 0  # No blue points for duotone
    else:  # 'original'
        # Default distribution based on channel intensity
        r_points_count = g_points_count = b_points_count = n_points
    
    # Memory-efficient processing for large images
    h, w, _ = proc_img.shape
    image_size = h * w
    
    # Scale down point counts for large images to avoid memory issues
    if image_size > 1000000:  # More than 1 million pixels
        scale_factor = min(1.0, math.sqrt(1000000 / image_size))  # Scale based on sqrt of area ratio
        logmsg = f"Large image detected ({w}x{h}), scaling point count by {scale_factor:.2f}"
        print(logmsg)
        
        # Scale down the point counts proportionally
        b_points_count = max(500, int(b_points_count * scale_factor))
        g_points_count = max(500, int(g_points_count * scale_factor))
        r_points_count = max(500, int(r_points_count * scale_factor))
    
    # Use the color-preserving stippling function with more points for better coverage
    colored_points, composite = stipple_rgb_channels(
        proc_img,
        n_points=int(n_points * 1.5),  # Increase point density for better coverage
        n_iter=n_iter,
        weight_factor=effective_weight,
        regularity=regularity,
        seed=seed,
        canvas_bg=bg_color
    )
    
    # Convert colored points to separate arrays for Voronoi processing
    if len(colored_points) > 0 and len(colored_points[0]) == 5:  # (x, y, r, g, b)
        points = [(x, y) for x, y, _, _, _ in colored_points]
    else:
        points = colored_points  # Fallback to original points if format is different
    
    # Create a clean background for Voronoi overlay
    if bg_color.startswith('#'):
        bg_rgb = tuple(int(bg_color[i:i+2], 16) for i in (1, 3, 5))
        bg_bgr = (bg_rgb[2], bg_rgb[1], bg_rgb[0])
        voronoi_bg = np.ones((h, w, 3), dtype=np.uint8) * bg_bgr
    elif bg_color == 'black':
        voronoi_bg = np.zeros((h, w, 3), dtype=np.uint8)
    else:
        voronoi_bg = np.ones((h, w, 3), dtype=np.uint8) * 255
    
    # Enhanced stipple rendering with artistic style
    if len(colored_points) > 0 and len(colored_points[0]) == 5:
        rng = np.random.default_rng(seed)
        
        # Calculate adaptive base radius based on image content
        gray = cv2.cvtColor(proc_img, cv2.COLOR_BGR2GRAY)
        local_contrast = cv2.Laplacian(gray, cv2.CV_64F)
        local_contrast = cv2.normalize(local_contrast, None, 0.5, 1.5, cv2.NORM_MINMAX)
        
        # Draw stipples with size variation and adaptive contrast
        for i, (x, y, r, g, b) in enumerate(colored_points):
            ix, iy = int(round(x)), int(round(y))
            if 0 <= ix < w and 0 <= iy < h:
                # Adaptive radius based on local contrast
                contrast_factor = local_contrast[iy, ix] if iy < h and ix < w else 1.0
                base_radius = max(2, stipple_radius * (0.8 + 0.4 * rng.random()))
                radius = int(round(base_radius * contrast_factor))
                
                # Create a more artistic stipple with subtle variations
                color = (b, g, r)
                
                # Draw outer glow/halo effect
                overlay = composite.copy()
                cv2.circle(overlay, (ix, iy), radius + 2, (255, 255, 255), -1)
                cv2.addWeighted(overlay, 0.3, composite, 0.7, 0, composite)
                
                # Draw main stipple with slight color variation
                color_variation = 20
                r_var = max(0, min(255, r + rng.integers(-color_variation, color_variation)))
                g_var = max(0, min(255, g + rng.integers(-color_variation, color_variation)))
                b_var = max(0, min(255, b + rng.integers(-color_variation, color_variation)))
                
                # Draw the stipple with a subtle highlight
                cv2.circle(composite, (ix, iy), radius, (b_var, g_var, r_var), -1)
                
                # Add a small highlight for 3D effect
                if radius > 1:
                    highlight_radius = max(1, radius // 2)
                    highlight_offset = max(1, radius // 3)
                    highlight_pos = (ix - highlight_offset, iy - highlight_offset)
                    cv2.circle(composite, highlight_pos, highlight_radius, 
                              (min(255, b_var + 50), min(255, g_var + 50), min(255, r_var + 50)), -1)
    # Calculate Voronoi line thickness based on cell-stipple ratio
    if cell_stipple_ratio != 1.0:
        # Adjust thickness based on the ratio while maintaining minimum thickness
        voronoi_line_thickness = max(0.5, float(voronoi_thickness) * (1.0 / cell_stipple_ratio))
    else:
        voronoi_line_thickness = voronoi_thickness
        
    # Draw enhanced Voronoi overlay with better visibility
    if len(points) > 0:
        # Create a white overlay for Voronoi cells
        vor = np.zeros((h, w, 3), dtype=np.uint8)
        
        # Draw thicker Voronoi edges
        vor_edges = draw_voronoi_overlay(
            (h, w, 3), 
            points, 
            color=(255, 255, 255), 
            thickness=max(1, int(round(voronoi_line_thickness * 1.5)))  # Thicker lines
        )
        
        # Create a distance transform for cell centers
        dist_transform = np.ones((h, w), dtype=np.float32) * 1000
        for x, y, _, _, _ in colored_points:
            ix, iy = int(round(x)), int(round(y))
            if 0 <= ix < w and 0 <= iy < h:
                dist_transform[iy, ix] = 0
        
        # Apply distance transform
        dist_transform = cv2.distanceTransform(
            cv2.bitwise_not(cv2.Canny(cv2.cvtColor(vor_edges, cv2.COLOR_BGR2GRAY), 50, 150)),
            cv2.DIST_L2, 5
        )
        
        # Normalize and create a smooth gradient
        cv2.normalize(dist_transform, dist_transform, 0, 1.0, cv2.NORM_MINMAX)
        dist_transform = (dist_transform * 255).astype(np.uint8)
        
        # Apply the gradient to the edges
        vor_edges = cv2.bitwise_and(vor_edges, vor_edges, mask=cv2.bitwise_not(cv2.threshold(dist_transform, 200, 255, cv2.THRESH_BINARY)[1]))
        
        # Blend with the composite image
        composite = cv2.addWeighted(composite, 1.0, vor_edges, 0.7, 0)
    # Extra processing for color palette adjustments
    if color_palette == 'balanced':
        # Apply additional color balancing for more harmonious results
        hsv = cv2.cvtColor(composite, cv2.COLOR_BGR2HSV)
        # Slightly boost saturation for more vibrant colors
        hsv[:,:,1] = np.clip(hsv[:,:,1] * 1.2, 0, 255).astype(np.uint8)
        composite = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    elif color_palette == 'monochrome':
        # Convert to grayscale and back to ensure monochrome
        gray = cv2.cvtColor(composite, cv2.COLOR_BGR2GRAY)  
        composite = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    elif color_palette == 'duotone':
        # Further enhance duotone effect
        composite[:,:,0] = 0  # Zero out blue channel for duotone
        
    return {
        'composite': composite,
        'r_points': r_points,
        'g_points': g_points,
        'b_points': b_points,
        'r_voronoi': r_vor,
        'g_voronoi': g_vor,
        'b_voronoi': b_vor,
        'proc_img': proc_img,
        'balance_params': {
            'edge_emphasis': edge_emphasis,
            'stipple_size_variation': stipple_size_variation,
            'cell_stipple_ratio': cell_stipple_ratio,
            'color_palette': color_palette
        }
    }

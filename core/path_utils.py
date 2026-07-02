import math

def distance(p1, p2):
    """Calculate Euclidean distance between two points."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

def path_length(points):
    """Calculate the total length of a 2D path."""
    d = 0.0
    for i in range(1, len(points)):
        d += distance(points[i - 1], points[i])
    return d

def resample(points, n=64):
    """Resample a path of 2D points into exactly n points spaced at equal intervals."""
    if not points:
        return []
    if len(points) == 1:
        return [points[0]] * n

    interval = path_length(points) / (n - 1)
    if interval == 0:
        return [points[0]] * n

    new_points = [points[0]]
    d_accumulated = 0.0
    
    # Work on a copy of points since we might modify points in the process
    pts = list(points)
    i = 1
    while i < len(pts):
        pt1 = pts[i - 1]
        pt2 = pts[i]
        d = distance(pt1, pt2)
        
        if d_accumulated + d >= interval:
            # Interpolate a new point
            t = (interval - d_accumulated) / d
            q_x = pt1[0] + t * (pt2[0] - pt1[0])
            q_y = pt1[1] + t * (pt2[1] - pt1[1])
            q = (q_x, q_y)
            new_points.append(q)
            # Insert q as the new start point of the segment
            pts.insert(i, q)
            d_accumulated = 0.0
        else:
            d_accumulated += d
        i += 1

    # In case of floating point precision issues, fill the remaining points
    while len(new_points) < n:
        new_points.append(pts[-1])
        
    # In case there are too many, truncate
    if len(new_points) > n:
        new_points = new_points[:n]
        
    return new_points

def bounding_box(points):
    """Return the bounding box (min_x, max_x, min_y, max_y) of a point path."""
    if not points:
        return 0, 0, 0, 0
    min_x = min(p[0] for p in points)
    max_x = max(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_y = max(p[1] for p in points)
    return min_x, max_x, min_y, max_y

def scale_to(points, size=250.0):
    """Scale a path of 2D points to fit inside a bounding box of size x size."""
    if not points:
        return []
    min_x, max_x, min_y, max_y = bounding_box(points)
    width = max_x - min_x
    height = max_y - min_y
    
    # Aspect ratio check for 1D gestures (like straight lines/swipes)
    # If the smaller dimension is less than 20% of the larger dimension, scale uniformly
    aspect_threshold = 0.20
    is_1d = False
    if width > 0 and height > 0:
        min_dim = min(width, height)
        max_dim = max(width, height)
        if min_dim / max_dim < aspect_threshold:
            is_1d = True
            
    scaled_points = []
    if is_1d or width == 0 or height == 0:
        # Scale uniformly using the larger dimension
        scale = size / max(width, height) if max(width, height) > 0 else 1.0
        for p in points:
            x_new = (p[0] - min_x) * scale
            y_new = (p[1] - min_y) * scale
            scaled_points.append((x_new, y_new))
    else:
        # Scale non-uniformly to fit the box
        for p in points:
            x_new = (p[0] - min_x) * (size / width)
            y_new = (p[1] - min_y) * (size / height)
            scaled_points.append((x_new, y_new))
    return scaled_points

def centroid(points):
    """Calculate the centroid of a point path."""
    if not points:
        return 0, 0
    sum_x = sum(p[0] for p in points)
    sum_y = sum(p[1] for p in points)
    n = len(points)
    return sum_x / n, sum_y / n

def translate_to(points, target_pt=(0.0, 0.0)):
    """Translate a path of 2D points so its centroid is at target_pt."""
    if not points:
        return []
    cx, cy = centroid(points)
    tx, ty = target_pt
    dx = tx - cx
    dy = ty - cy
    return [(p[0] + dx, p[1] + dy) for p in points]

def path_distance(path1, path2):
    """Calculate the average distance between corresponding points in two paths of equal length."""
    if len(path1) != len(path2) or not path1:
        return float('inf')
    d = 0.0
    for i in range(len(path1)):
        d += distance(path1[i], path2[i])
    return d / len(path1)

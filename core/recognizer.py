import math
from . import path_utils

class GestureRecognizer:
    def __init__(self, size=250.0, num_points=64, threshold=0.75):
        self.size = size
        self.num_points = num_points
        self.threshold = threshold
        # Half diagonal of the bounding box size x size
        self.half_diagonal = 0.5 * math.sqrt(2 * (self.size ** 2))

    def normalize_path(self, raw_points):
        """Prepare raw coordinate strokes for template comparison."""
        if not raw_points or len(raw_points) < 2:
            return []
        resampled = path_utils.resample(raw_points, self.num_points)
        scaled = path_utils.scale_to(resampled, self.size)
        translated = path_utils.translate_to(scaled, (0.0, 0.0))
        return translated

    def rotate_by(self, points, radians):
        """Rotate points around (0, 0) by given angle in radians."""
        cos_val = math.cos(radians)
        sin_val = math.sin(radians)
        return [(p[0] * cos_val - p[1] * sin_val, p[0] * sin_val + p[1] * cos_val) for p in points]

    def distance_at_angle(self, points, template, radians):
        """Calculate path distance after rotating candidate by radians."""
        rotated = self.rotate_by(points, radians)
        return path_utils.path_distance(rotated, template)

    def distance_at_best_angle(self, points, template, min_deg=-20.0, max_deg=20.0, step_deg=2.0):
        """Find the minimum distance within a safe range of rotation tilts."""
        min_rad = math.radians(min_deg)
        max_rad = math.radians(max_deg)
        step_rad = math.radians(step_deg)
        
        best_dist = float('inf')
        angle = min_rad
        while angle <= max_rad:
            dist = self.distance_at_angle(points, template, angle)
            if dist < best_dist:
                best_dist = dist
            angle += step_rad
        return best_dist

    def recognize(self, raw_points, gestures_templates, rotation_tolerance=20.0):
        """
        Compare user's raw drawing with saved templates.
        
        :param raw_points: List of (x, y) coordinates representing drawing.
        :param gestures_templates: Dictionary mapping gesture_id to dictionary with keys:
                                   - 'name': name of gesture
                                   - 'action_type': action type
                                   - 'action_value': action details
                                   - 'templates': list of normalized point lists (each is list of (x,y))
        :param rotation_tolerance: Max degrees of rotation permitted when searching for best fit.
        :return: (best_match_gesture, score) where best_match_gesture is a dict from gestures_templates or None
        """
        candidate = self.normalize_path(raw_points)
        if not candidate:
            return None, 0.0

        best_score = -1.0
        best_match = None

        for g_id, g_data in gestures_templates.items():
            templates = g_data.get('templates', [])
            for t_points in templates:
                if not t_points or len(t_points) != self.num_points:
                    continue
                
                # Check distance with small tilt search to allow drawing tolerance
                if rotation_tolerance > 0:
                    dist = self.distance_at_best_angle(
                        candidate, t_points, 
                        min_deg=-rotation_tolerance, 
                        max_deg=rotation_tolerance, 
                        step_deg=2.0
                    )
                else:
                    dist = path_utils.path_distance(candidate, t_points)
                
                # Calculate similarity score
                score = 1.0 - (dist / self.half_diagonal)
                if score > best_score:
                    best_score = score
                    best_match = {
                        'id': g_id,
                        'name': g_data['name'],
                        'action_type': g_data['action_type'],
                        'action_value': g_data['action_value']
                    }

        if best_match and best_score >= self.threshold:
            return best_match, best_score
        
        return None, best_score

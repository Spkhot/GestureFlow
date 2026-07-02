import unittest
import math
from core import path_utils
from core.recognizer import GestureRecognizer

class TestPathUtils(unittest.TestCase):
    def test_distance(self):
        self.assertAlmostEqual(path_utils.distance((0, 0), (3, 4)), 5.0)
        self.assertAlmostEqual(path_utils.distance((1, 1), (1, 10)), 9.0)

    def test_path_length(self):
        line = [(0, 0), (100, 0), (100, 50)]
        self.assertAlmostEqual(path_utils.path_length(line), 150.0)

    def test_resample(self):
        # Draw a simple straight line of arbitrary points
        raw_line = [(0, 0), (10, 0), (15, 0), (50, 0), (120, 0)]
        resampled_64 = path_utils.resample(raw_line, 64)
        self.assertEqual(len(resampled_64), 64)
        
        # Verify first and last points are roughly unchanged
        self.assertAlmostEqual(resampled_64[0][0], 0.0)
        self.assertAlmostEqual(resampled_64[-1][0], 120.0)
        
        # Check that distances between adjacent points are uniform
        dists = [path_utils.distance(resampled_64[i-1], resampled_64[i]) for i in range(1, len(resampled_64))]
        first_dist = dists[0]
        for d in dists[1:]:
            self.assertAlmostEqual(d, first_dist, places=4)

    def test_scale_to(self):
        line = [(0, 0), (100, 50)]
        scaled = path_utils.scale_to(line, 250.0)
        min_x, max_x, min_y, max_y = path_utils.bounding_box(scaled)
        self.assertAlmostEqual(min_x, 0.0)
        self.assertAlmostEqual(max_x, 250.0)
        self.assertAlmostEqual(min_y, 0.0)
        self.assertAlmostEqual(max_y, 250.0)

    def test_translate_to(self):
        pts = [(10, 10), (20, 20), (30, 30)] # centroid is (20, 20)
        translated = path_utils.translate_to(pts, (0.0, 0.0))
        cx, cy = path_utils.centroid(translated)
        self.assertAlmostEqual(cx, 0.0)
        self.assertAlmostEqual(cy, 0.0)


class TestGestureRecognizer(unittest.TestCase):
    def setUp(self):
        self.recognizer = GestureRecognizer(size=250.0, num_points=64, threshold=0.80)

    def test_normalize_path(self):
        raw_pts = [(5, 5), (10, 10), (15, 15)]
        normalized = self.recognizer.normalize_path(raw_pts)
        self.assertEqual(len(normalized), 64)
        # Centroid should be 0, 0
        cx, cy = path_utils.centroid(normalized)
        self.assertAlmostEqual(cx, 0.0)
        self.assertAlmostEqual(cy, 0.0)

    def test_recognition_accuracy(self):
        # 1. Setup templates
        # Horizontal stroke (Left to Right)
        horiz_template_raw = [(10, 100), (50, 100), (100, 100), (200, 100)]
        horiz_normalized = self.recognizer.normalize_path(horiz_template_raw)

        # Vertical stroke (Top to Bottom)
        vert_template_raw = [(100, 10), (100, 50), (100, 100), (100, 200)]
        vert_normalized = self.recognizer.normalize_path(vert_template_raw)

        templates_db = {
            1: {
                'name': 'Horizontal Swipe',
                'action_type': 'Open URL',
                'action_value': 'google.com',
                'templates': [horiz_normalized]
            },
            2: {
                'name': 'Vertical Swipe',
                'action_type': 'Media Control',
                'action_value': 'Volume Up',
                'templates': [vert_normalized]
            }
        }

        # 2. Test candidate drawing representing a horizontal line (with slight noise)
        candidate_horiz = [(12, 105), (55, 102), (108, 98), (195, 101)]
        match, score = self.recognizer.recognize(candidate_horiz, templates_db)
        
        self.assertIsNotNone(match)
        self.assertEqual(match['name'], 'Horizontal Swipe')
        self.assertGreaterEqual(score, 0.85)

        # 3. Test candidate drawing representing a vertical line
        candidate_vert = [(98, 15), (103, 60), (97, 120), (102, 185)]
        match, score = self.recognizer.recognize(candidate_vert, templates_db)
        
        self.assertIsNotNone(match)
        self.assertEqual(match['name'], 'Vertical Swipe')
        self.assertGreaterEqual(score, 0.85)

        # 4. Test rotation sensitivity: drawing a swipe that is tilted, but outside limits
        # If we draw a line at 45 degrees, it shouldn't score high on pure horizontal unless tolerance allows.
        # Let's test that horizontal drawing does not mismatch vertical drawing.
        match, score = self.recognizer.recognize(candidate_horiz, {2: templates_db[2]})
        # Should be below threshold (0.80) because horizontal and vertical are perpendicular
        self.assertIsNone(match)

if __name__ == '__main__':
    unittest.main()

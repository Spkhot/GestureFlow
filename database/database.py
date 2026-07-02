import sqlite3
import json
import os
from typing import List, Tuple, Dict, Any

class DatabaseManager:
    def __init__(self, db_path="gesture_flow.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self):
        """Initialize SQLite tables for gestures and templates."""
        with self._get_connection() as conn:
            # Table for gestures & mapping actions
            conn.execute("""
                CREATE TABLE IF NOT EXISTS gestures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    action_type TEXT NOT NULL,
                    action_value TEXT NOT NULL
                )
            """)
            # Table for template strokes
            conn.execute("""
                CREATE TABLE IF NOT EXISTS templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gesture_id INTEGER NOT NULL,
                    points TEXT NOT NULL,
                    FOREIGN KEY(gesture_id) REFERENCES gestures(id) ON DELETE CASCADE
                )
            """)
            conn.commit()

    def add_gesture(self, name: str, action_type: str, action_value: str) -> int:
        """Create a new gesture and action mapping. Return inserted gesture ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO gestures (name, action_type, action_value) VALUES (?, ?, ?)",
                (name, action_type, action_value)
            )
            conn.commit()
            return cursor.lastrowid

    def update_gesture_action(self, gesture_id: int, action_type: str, action_value: str):
        """Update the action mapping for an existing gesture."""
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE gestures SET action_type = ?, action_value = ? WHERE id = ?",
                (action_type, action_value, gesture_id)
            )
            conn.commit()

    def update_gesture_name(self, gesture_id: int, new_name: str):
        """Update a gesture name."""
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE gestures SET name = ? WHERE id = ?",
                (new_name, gesture_id)
            )
            conn.commit()

    def add_template(self, gesture_id: int, points: List[Tuple[float, float]]):
        """Add a template stroke path for a gesture."""
        points_json = json.dumps(points)
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO templates (gesture_id, points) VALUES (?, ?)",
                (gesture_id, points_json)
            )
            conn.commit()

    def delete_gesture(self, gesture_id: int):
        """Delete a gesture and all its templates (via CASCADE)."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM gestures WHERE id = ?", (gesture_id,))
            conn.commit()

    def get_all_gestures(self) -> List[Dict[str, Any]]:
        """Return list of all gestures (without points details)."""
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM gestures ORDER BY name ASC").fetchall()
            return [dict(row) for row in rows]

    def get_all_gestures_with_templates(self) -> Dict[int, Dict[str, Any]]:
        """
        Fetch all gestures and their normalized template stroke points.
        Returns a dict structured for the recognizer:
        {
            gesture_id: {
                'name': name,
                'action_type': action_type,
                'action_value': action_value,
                'templates': [ [ (x,y), (x,y), ... ], ... ]
            }
        }
        """
        data = {}
        with self._get_connection() as conn:
            # Fetch all gestures
            gestures = conn.execute("SELECT * FROM gestures").fetchall()
            for g in gestures:
                data[g['id']] = {
                    'name': g['name'],
                    'action_type': g['action_type'],
                    'action_value': g['action_value'],
                    'templates': []
                }
            
            # Fetch templates
            templates = conn.execute("SELECT * FROM templates").fetchall()
            for t in templates:
                g_id = t['gesture_id']
                if g_id in data:
                    try:
                        points_list = json.loads(t['points'])
                        # Convert inner lists to tuples for consistency
                        points_tuples = [tuple(p) for p in points_list]
                        data[g_id]['templates'].append(points_tuples)
                    except Exception as e:
                        print(f"Error parsing points for template {t['id']}: {e}")
        return data

    def delete_templates(self, gesture_id: int):
        """Delete templates for a gesture."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM templates WHERE gesture_id = ?", (gesture_id,))
            conn.commit()

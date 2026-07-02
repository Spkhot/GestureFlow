from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple

class ActionType(str, Enum):
    OPEN_APP = "Open App"
    OPEN_URL = "Open URL"
    KEYBOARD_SHORTCUT = "Keyboard Shortcut"
    RUN_COMMAND = "Run Command"
    MEDIA_CONTROL = "Media Control"
    BRIGHTNESS_CONTROL = "Brightness Control"

@dataclass
class Gesture:
    id: int
    name: str
    action_type: ActionType
    action_value: str

@dataclass
class Template:
    id: int
    gesture_id: int
    points: List[Tuple[float, float]]

"""
Constants for Code Blue System
"""

# MQTT Topics
TOPIC_CODE_BLUE_TRIGGER = "puskesmas/codeblue/trigger"

# Event Types
EVENT_TYPE_CODE_BLUE = "CODE_BLUE"

# Available Zones
ZONES = [
    "IGD",
    "Rawat Inap",
    "Rawat Jalan",
    "Laboratorium", 
    "Parkir", 
    "Ruang Tata Usaha",
]

# Zone to Audio File mapping
ZONE_AUDIO_FILES = {
    "IGD": "codeblue_igd.mp3",
    "Rawat Inap": "codeblue_rawat_inap.mp3",
    "Rawat Jalan": "codeblue_rawat_jalan.mp3",
    "Laboratorium": "codeblue_laboratorium.mp3",
    "Parkir": "codeblue_parkir.mp3",
    "Ruang Tata Usaha": "codeblue_ruang_tata_usaha.mp3",
}

# Cooldown Settings
TRIGGER_COOLDOWN_SECONDS = 3  # Cooldown after button press
DEVICE_COOLDOWN_SECONDS = 600  # 10 minutes per device (optional)

# Audio Settings
AUDIO_REPEAT_COUNT = 1  # Repeat announcement 2 times
AUDIO_PAUSE_BETWEEN_REPEATS = 1.0  # seconds

# UI Colors
COLOR_ONLINE = "#4CAF50"  # Green
COLOR_OFFLINE = "#F44336"  # Red
COLOR_CODE_BLUE = "#2196F3"  # Blue
COLOR_CODE_BLUE_DISABLED = "#90CAF9"  # Light blue
COLOR_SUCCESS = "#4CAF50"  # Green
COLOR_ERROR = "#F44336"  # Red

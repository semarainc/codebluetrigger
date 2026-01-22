"""
Generate Code Blue Audio Files using gTTS (Google Text-to-Speech)

Run this script to create audio files for each zone.
Requires: pip install gTTS
"""

import os
from gtts import gTTS

# Output directory
OUTPUT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "windows_app", "assets", "audio"
)

# Audio configurations
AUDIO_CONFIG = {
    "codeblue_igd.mp3": {
        "text": "Code Blue zona IGD. Code Blue zona IGD. Segera menuju IGD.",
        "lang": "id"
    },
    "codeblue_rawat_inap.mp3": {
        "text": "Code Blue zona Rawat Inap. Code Blue zona Rawat Inap. Segera menuju Rawat Inap.",
        "lang": "id"
    },
    "codeblue_rawat_jalan.mp3": {
        "text": "Code Blue zona Rawat Jalan. Code Blue zona Rawat Jalan. Segera menuju Rawat Jalan.",
        "lang": "id"
    },
}


def generate_audio():
    """Generate all audio files"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    for filename, config in AUDIO_CONFIG.items():
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        print(f"Generating: {filename}")
        
        tts = gTTS(text=config["text"], lang=config["lang"], slow=False)
        tts.save(filepath)
        
        print(f"  ✓ Saved to {filepath}")
    
    print("\nDone! Audio files generated successfully.")


if __name__ == "__main__":
    generate_audio()

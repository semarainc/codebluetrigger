"""
Audio Manager for Windows Code Blue Announcer
Handles queue management and sequential playback
"""

import os
import queue
import threading
import time
from typing import Optional, Set

import pygame

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.constants import (
    ZONE_AUDIO_FILES,
    AUDIO_REPEAT_COUNT,
    AUDIO_PAUSE_BETWEEN_REPEATS,
)
from shared.message import CodeBlueEvent


class AudioManager:
    """Manages audio queue and playback"""
    
    def __init__(self, audio_dir: str):
        self.audio_dir = audio_dir
        self._queue: queue.Queue[CodeBlueEvent] = queue.Queue()
        self._processed_events: Set[str] = set()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._current_event: Optional[CodeBlueEvent] = None
        
        # Initialize pygame mixer
        pygame.mixer.init()
    
    @property
    def queue_size(self) -> int:
        return self._queue.qsize()
    
    @property
    def current_event(self) -> Optional[CodeBlueEvent]:
        return self._current_event
    
    def start(self):
        """Start the audio playback thread"""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop the audio playback"""
        self._running = False
        pygame.mixer.music.stop()
    
    def add_event(self, event: CodeBlueEvent) -> bool:
        """
        Add event to playback queue
        
        Returns:
            True if added, False if duplicate
        """
        # Deduplicate by event_id
        if event.event_id in self._processed_events:
            print(f"Duplicate event ignored: {event.event_id}")
            return False
        
        self._processed_events.add(event.event_id)
        self._queue.put(event)
        print(f"Event added to queue: {event.zone} (queue size: {self.queue_size})")
        return True
    
    def _playback_loop(self):
        """Main playback loop - processes queue sequentially"""
        while self._running:
            try:
                # Get next event from queue (blocking with timeout)
                event = self._queue.get(timeout=1.0)
                self._current_event = event
                
                # Play the audio
                self._play_audio(event)
                
                self._current_event = None
                self._queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Playback error: {e}")
                self._current_event = None
    
    def _play_audio(self, event: CodeBlueEvent):
        """Play audio file for the given event"""
        audio_file = ZONE_AUDIO_FILES.get(event.zone)
        if not audio_file:
            print(f"No audio file for zone: {event.zone}")
            return
        
        audio_path = os.path.join(self.audio_dir, audio_file)
        
        if not os.path.exists(audio_path):
            print(f"Audio file not found: {audio_path}")
            return
        
        print(f"Playing audio for {event.zone}: {audio_path}")
        
        # Repeat the audio announcement
        for i in range(AUDIO_REPEAT_COUNT):
            if not self._running:
                break
            
            try:
                pygame.mixer.music.load(audio_path)
                pygame.mixer.music.play()
                
                # Wait for playback to complete
                while pygame.mixer.music.get_busy() and self._running:
                    time.sleep(0.1)
                
                # Pause between repeats
                if i < AUDIO_REPEAT_COUNT - 1:
                    time.sleep(AUDIO_PAUSE_BETWEEN_REPEATS)
                    
            except Exception as e:
                print(f"Error playing audio: {e}")
                break
        
        print(f"Finished playing audio for {event.zone}")
    
    def clear_processed_events(self):
        """Clear the processed events set (for memory management)"""
        # Keep only recent events to prevent memory leak
        if len(self._processed_events) > 1000:
            self._processed_events.clear()

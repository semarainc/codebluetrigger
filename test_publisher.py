"""
Test Publisher - Simulates Android app for testing
Publishes Code Blue events to MQTT broker
"""

import sys
import os
import json
import uuid
import time
import ssl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paho.mqtt.client as mqtt

from shared.config import (
    MQTT_BROKER,
    MQTT_PORT,
    MQTT_ANDROID_USERNAME,
    MQTT_ANDROID_PASSWORD,
    MQTT_USE_TLS,
    MQTT_TLS_VERSION,
    MQTT_QOS,
)
from shared.constants import TOPIC_CODE_BLUE_TRIGGER, ZONES


def create_event(zone: str) -> dict:
    """Create a Code Blue event payload"""
    return {
        "event_id": str(uuid.uuid4()),
        "type": "CODE_BLUE",
        "zone": zone,
        "device_id": "test-device-" + str(uuid.uuid4())[:8],
        "timestamp": int(time.time())
    }


def main():
    print("=" * 50)
    print("Code Blue Test Publisher")
    print("=" * 50)
    print()
    
    # Select zone
    print("Available zones:")
    for i, zone in enumerate(ZONES, 1):
        print(f"  {i}. {zone}")
    
    try:
        choice = int(input("\nSelect zone (1-3): ")) - 1
        if choice < 0 or choice >= len(ZONES):
            print("Invalid choice")
            return
        zone = ZONES[choice]
    except ValueError:
        print("Invalid input")
        return
    
    print(f"\nConnecting to {MQTT_BROKER}:{MQTT_PORT}...")
    
    # Create MQTT client
    client_id = f"test-publisher-{uuid.uuid4().hex[:8]}"
    client = mqtt.Client(client_id=client_id)
    
    # Set credentials
    client.username_pw_set(MQTT_ANDROID_USERNAME, MQTT_ANDROID_PASSWORD)
    
    # Configure TLS
    if MQTT_USE_TLS:
        client.tls_set(tls_version=MQTT_TLS_VERSION)
    
    # Connect
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_start()
        time.sleep(2)  # Wait for connection
        
        # Create and publish event
        event = create_event(zone)
        payload = json.dumps(event)
        
        print(f"\nPublishing Code Blue event:")
        print(f"  Zone: {zone}")
        print(f"  Event ID: {event['event_id']}")
        print(f"  Payload: {payload}")
        
        result = client.publish(
            TOPIC_CODE_BLUE_TRIGGER,
            payload,
            qos=MQTT_QOS
        )
        
        result.wait_for_publish(timeout=10)
        
        if result.is_published():
            print("\n✓ Event published successfully!")
        else:
            print("\n✗ Failed to publish event")
        
        client.loop_stop()
        client.disconnect()
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


if __name__ == "__main__":
    main()

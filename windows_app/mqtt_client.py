"""
MQTT Client for Windows Code Blue Announcer
Handles simultaneous connections to multiple MQTT clusters from settings
"""

import ssl
import time
import threading
from typing import Callable, Optional, List, Set

import paho.mqtt.client as mqtt

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.constants import TOPIC_CODE_BLUE_TRIGGER
from settings_manager import settings_manager, MQTTCluster

# Default reconnect delays
MQTT_RECONNECT_DELAY_MIN = 1
MQTT_RECONNECT_DELAY_MAX = 30
MQTT_QOS = 1


def get_client_id(cluster_index: int) -> str:
    """Generate unique client ID with random suffix to avoid conflicts"""
    import uuid
    import platform
    short_uuid = str(uuid.uuid4())[:8]
    hostname = platform.node()[:8] if platform.node() else "win"
    return f"cb-{hostname}-{cluster_index}-{short_uuid}"


class SingleMQTTConnection:
    """Single MQTT connection handler for a specific cluster"""
    
    def __init__(
        self,
        cluster_index: int,
        broker: str,
        port: int,
        username: str,
        password: str,
        on_message_callback: Callable[[str], None],
        on_status_callback: Callable[[int, bool], None],
    ):
        self.cluster_index = cluster_index
        self.broker = broker
        self.port = port
        self.username = username
        self.password = password
        self.on_message_callback = on_message_callback
        self.on_status_callback = on_status_callback
        
        self._client: Optional[mqtt.Client] = None
        self._connected = False
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._reconnect_delay = MQTT_RECONNECT_DELAY_MIN
    
    @property
    def is_connected(self) -> bool:
        return self._connected
    
    def start(self):
        """Start this connection in background thread"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop this connection"""
        self._running = False
        if self._client:
            try:
                self._client.disconnect()
                self._client.loop_stop()
            except:
                pass
        # Wait for thread to finish (max 2 seconds)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
    
    def _run(self):
        """Main loop with reconnection logic using non-blocking loop"""
        while self._running:
            try:
                self._connect()
                self._client.loop_start()  # Non-blocking
                
                # Wait while connected, checking _running frequently
                while self._running:
                    if not self._client._thread or not self._client._thread.is_alive():
                        break
                    time.sleep(0.3)
                
                # Stop the loop
                try:
                    self._client.disconnect()
                    self._client.loop_stop()
                except:
                    pass
                
            except Exception as e:
                print(f"[Cluster-{self.cluster_index}] MQTT Error: {e}")
                self._set_connected(False)
            
            # Interruptible reconnection delay
            if self._running:
                wait_time = 0
                while self._running and wait_time < self._reconnect_delay:
                    time.sleep(0.3)
                    wait_time += 0.3
                self._reconnect_delay = min(self._reconnect_delay * 2, MQTT_RECONNECT_DELAY_MAX)
    
    def _connect(self):
        """Establish MQTT connection to cluster"""
        client_id = get_client_id(self.cluster_index)
        self._client = mqtt.Client(client_id=client_id)
        
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        
        self._client.username_pw_set(self.username, self.password)
        
        # Only use TLS for secure ports (8883, 8884)
        if self.port in (8883, 8884):
            import ssl
            # Create a relaxed SSL context for compatibility
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            self._client.tls_set_context(context)
        
        print(f"[Cluster-{self.cluster_index}] Connecting to {self.broker}:{self.port} as {self.username}...")
        self._client.connect(self.broker, self.port, keepalive=60)
    
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print(f"[Cluster-{self.cluster_index}] Connected to {self.broker}!")
            self._reconnect_delay = MQTT_RECONNECT_DELAY_MIN
            client.subscribe(TOPIC_CODE_BLUE_TRIGGER, qos=MQTT_QOS)
            self._set_connected(True)
        else:
            print(f"[Cluster-{self.cluster_index}] Failed (rc={rc})")
            self._set_connected(False)
    
    def _on_disconnect(self, client, userdata, rc):
        print(f"[Cluster-{self.cluster_index}] Disconnected (rc={rc})")
        self._set_connected(False)
    
    def _on_message(self, client, userdata, msg):
        try:
            payload = msg.payload.decode("utf-8")
            print(f"[Cluster-{self.cluster_index}] Received message")
            # Pass cluster_index along with payload
            self.on_message_callback(payload, self.cluster_index)
        except Exception as e:
            print(f"[Cluster-{self.cluster_index}] Error: {e}")
    
    def _set_connected(self, connected: bool):
        self._connected = connected
        self.on_status_callback(self.cluster_index, connected)


class MQTTSubscriber:
    """Multi-connection MQTT Subscriber with per-cluster status tracking"""
    
    def __init__(
        self,
        on_message_callback: Callable[[str, int], None],  # (payload, cluster_index)
        on_connect_callback: Optional[Callable[[bool], None]] = None,
        on_cluster_status_callback: Optional[Callable[[int, bool], None]] = None,  # (cluster_index, connected)
    ):
        self.on_message_callback = on_message_callback
        self.on_connect_callback = on_connect_callback
        self.on_cluster_status_callback = on_cluster_status_callback
        
        self._connections: List[SingleMQTTConnection] = []
        self._connection_status: List[bool] = []
        self._processed_event_ids: Set[str] = set()
        self._lock = threading.Lock()
    
    @property
    def is_connected(self) -> bool:
        """Returns True if at least one connection is active"""
        return any(self._connection_status)
    
    def start(self):
        """Start all MQTT cluster connections from settings"""
        clusters = settings_manager.get_enabled_clusters()
        
        if not clusters:
            print("No enabled MQTT clusters configured. Please configure in Settings.")
            self._set_overall_status(False)
            return
        
        # Reset connection status list based on cluster count
        self._connection_status = [False] * len(clusters)
        
        for i, cluster in enumerate(clusters):
            conn = SingleMQTTConnection(
                cluster_index=i,
                broker=cluster.broker,
                port=cluster.port,
                username=cluster.username,
                password=cluster.password,
                on_message_callback=self._deduplicated_message_handler,
                on_status_callback=self._on_connection_status_change,
            )
            self._connections.append(conn)
            conn.start()
        
        print(f"Started {len(self._connections)} MQTT cluster connections")
    
    def stop(self):
        """Stop all connections"""
        for conn in self._connections:
            conn.stop()
        self._connections.clear()
    
    def restart(self):
        """Restart all connections"""
        self.stop()
        time.sleep(0.5)
        self.start()
    
    def _deduplicated_message_handler(self, payload: str, cluster_index: int):
        """Handle message with deduplication across connections"""
        import json
        try:
            data = json.loads(payload)
            event_id = data.get("event_id", "")
            
            with self._lock:
                if event_id in self._processed_event_ids:
                    return  # Duplicate, ignore
                self._processed_event_ids.add(event_id)
                
                # Cleanup old event IDs (keep max 500)
                if len(self._processed_event_ids) > 500:
                    self._processed_event_ids.clear()
            
            # Forward to actual handler with cluster info
            self.on_message_callback(payload, cluster_index)
            
        except Exception as e:
            print(f"Dedup error: {e}")
            self.on_message_callback(payload, cluster_index)
    
    def _on_connection_status_change(self, index: int, connected: bool):
        """Track connection status and notify UI"""
        if index < len(self._connection_status):
            self._connection_status[index] = connected
        
        # Notify per-cluster status if callback provided
        if self.on_cluster_status_callback:
            self.on_cluster_status_callback(index, connected)
        
        # Notify overall status (any connected = True)
        self._set_overall_status(self.is_connected)
    
    def _set_overall_status(self, connected: bool):
        """Notify UI of overall connection status"""
        if self.on_connect_callback:
            self.on_connect_callback(connected)
    
    def get_cluster_statuses(self) -> List[bool]:
        """Get current connection status of all clusters"""
        return self._connection_status.copy()



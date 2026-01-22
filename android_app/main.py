"""
Code Blue Trigger - Android Application
Kivy app for triggering Code Blue alerts
"""

import os
import uuid
import time
import json
import threading
from functools import partial

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.graphics import Color, Ellipse, Rectangle
from kivy.storage.jsonstore import JsonStore
from kivy.properties import BooleanProperty, StringProperty
from kivy.core.text import LabelBase

# Register emoji font for Android
try:
    LabelBase.register(
        name='NotoEmoji',
        fn_regular='assets/NotoColorEmoji.ttf'
    )
except Exception as e:
    print(f"Could not load emoji font: {e}")

import paho.mqtt.client as mqtt
import ssl

# Import or inline the shared modules for Android
# Since we're building an APK, we'll inline the necessary code

# Constants
TOPIC_CODE_BLUE_TRIGGER = "puskesmas/codeblue/trigger"
MQTT_QOS = 1

# 3 MQTT Publisher Clusters for layered fallback
# Each cluster has: broker, port, username, password
MQTT_CLUSTERS = [
    {
        "broker": "e16d5c2bfc724ccaa0e06fcf9f1aadaa.s1.eu.hivemq.cloud",
        "port": 8883,
        "username": "poster",
        "password": "Poster123!",
    },
    {
        "broker": "dc0e7690677445de8b93daa9bda339e3.s1.eu.hivemq.cloud",
        "port": 8883,
        "username": "poster",
        "password": "Poster123!",
    },
    {
        "broker": "1e9afa78658049a890fd6b0f4fec5555.s1.eu.hivemq.cloud",
        "port": 8883,
        "username": "poster",
        "password": "Poster123!",
    },
]

ZONES = ["IGD", "Rawat Inap", "Rawat Jalan", "Laboratorium", "Parkir", "Ruang Tata Usaha"]

COOLDOWN_SECONDS = 3

# Colors
COLOR_ONLINE = "#4CAF50"
COLOR_OFFLINE = "#F44336"
COLOR_CODE_BLUE = "#2196F3"
COLOR_CODE_BLUE_DISABLED = "#90CAF9"
COLOR_SUCCESS = "#4CAF50"
COLOR_ERROR = "#F44336"


class CircularButton(Button):
    """Circular button for Code Blue trigger - Modern flat design"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_color = (0, 0, 0, 0)  # Transparent background
        self.bind(size=self._update_shape, pos=self._update_shape)
        # Flat colors
        self._disabled_color = get_color_from_hex("#3a3a4a")  # Dark gray when disabled
        self._enabled_color = get_color_from_hex("#2196F3")   # Blue when enabled
        self._shadow_color = (0, 0, 0, 0.3)  # Subtle shadow
    
    def _update_shape(self, *args):
        if not self.canvas:
            return
            
        self.canvas.before.clear()
        with self.canvas.before:
            # Calculate circle dimensions
            min_size = min(self.width, self.height)
            x = self.center_x - min_size / 2
            y = self.center_y - min_size / 2
            
            # Shadow (offset slightly down)
            Color(*self._shadow_color)
            Ellipse(pos=(x + 2, y - 4), size=(min_size, min_size))
            
            # Main circle
            if self.disabled:
                Color(*self._disabled_color)
            else:
                Color(*self._enabled_color)
            Ellipse(pos=(x, y), size=(min_size, min_size))
    
    def on_disabled(self, instance, value):
        self._update_shape()


class MQTTClient:
    """MQTT Publisher client for Android with layered fallback (3 clusters)"""
    
    def __init__(self, on_connect_callback=None, on_publish_callback=None):
        self.on_connect_callback = on_connect_callback
        self.on_publish_callback = on_publish_callback
        self._client = None
        self._connected = False
        self._lock = threading.Lock()
        self._current_cluster_index = 0
        self._max_clusters = len(MQTT_CLUSTERS)
    
    @property
    def is_connected(self):
        return self._connected
    
    def connect(self):
        """Connect to MQTT broker in background thread"""
        self._current_cluster_index = 0  # Start with first cluster
        thread = threading.Thread(target=self._connect_with_fallback, daemon=True)
        thread.start()
    
    def _connect_with_fallback(self):
        """Try to connect with layered fallback through all clusters"""
        while self._current_cluster_index < self._max_clusters:
            cluster = MQTT_CLUSTERS[self._current_cluster_index]
            print(f"Trying cluster {self._current_cluster_index + 1}: {cluster['broker']}")
            
            success = self._try_connect(cluster)
            if success:
                return  # Connected successfully
            
            # Move to next cluster
            self._current_cluster_index += 1
            print(f"Cluster {self._current_cluster_index} failed, trying next...")
            time.sleep(1)  # Brief pause before trying next
        
        # All clusters failed
        print("All MQTT clusters failed to connect")
        self._set_connected(False)
    
    def _try_connect(self, cluster):
        """Attempt connection with specific cluster"""
        try:
            device_uuid = self._get_device_uuid()
            client_id = f"codeblue-android-{device_uuid[:8]}-c{self._current_cluster_index}"
            
            # Use VERSION1 to maintain compatibility with existing callbacks
            self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id=client_id)
            self._client.on_connect = self._on_connect
            self._client.on_disconnect = self._on_disconnect
            
            self._client.username_pw_set(cluster["username"], cluster["password"])
            
            # TLS with relaxed verification for Android compatibility
            import certifi
            self._client.tls_set(
                ca_certs=certifi.where(),
                cert_reqs=ssl.CERT_NONE,
                tls_version=ssl.PROTOCOL_TLS
            )
            self._client.tls_insecure_set(True)
            
            # Connect to this cluster's broker
            self._client.connect(cluster["broker"], cluster["port"], keepalive=60)
            self._client.loop_start()
            
            # Wait briefly to see if connection succeeds
            time.sleep(2)
            return self._connected
            
        except Exception as e:
            print(f"Connection error with {cluster['broker']}: {e}")
            return False
    
    def _get_device_uuid(self):
        """Get or create device UUID"""
        store = JsonStore("codeblue_device.json")
        if store.exists("device"):
            return store.get("device")["uuid"]
        else:
            device_uuid = str(uuid.uuid4())
            store.put("device", uuid=device_uuid)
            return device_uuid
    
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print(f"Connected to MQTT broker with account {self._current_cluster_index + 1}")
            self._set_connected(True)
        else:
            print(f"Connection failed: {rc}")
            self._set_connected(False)
    
    def _on_disconnect(self, client, userdata, rc):
        print(f"Disconnected: {rc}")
        self._set_connected(False)
        # Auto-reconnect with fallback
        if rc != 0:
            Clock.schedule_once(lambda dt: self.connect(), 5)
    
    def _set_connected(self, connected):
        self._connected = connected
        if self.on_connect_callback:
            Clock.schedule_once(lambda dt: self.on_connect_callback(connected), 0)

    
    def publish(self, zone: str, callback=None):
        """Publish Code Blue event"""
        if not self._connected or not self._client:
            if callback:
                Clock.schedule_once(lambda dt: callback(False, "Not connected"), 0)
            return
        
        def _do_publish():
            try:
                device_uuid = self._get_device_uuid()
                
                event = {
                    "event_id": str(uuid.uuid4()),
                    "type": "CODE_BLUE",
                    "zone": zone,
                    "device_id": device_uuid,
                    "timestamp": int(time.time())
                }
                
                payload = json.dumps(event)
                result = self._client.publish(
                    TOPIC_CODE_BLUE_TRIGGER,
                    payload,
                    qos=MQTT_QOS
                )
                
                # Wait for publish to complete
                result.wait_for_publish(timeout=5)
                
                if result.is_published():
                    if callback:
                        Clock.schedule_once(lambda dt: callback(True, "Success"), 0)
                else:
                    if callback:
                        Clock.schedule_once(lambda dt: callback(False, "Publish failed"), 0)
                        
            except Exception as e:
                print(f"Publish error: {e}")
                if callback:
                    Clock.schedule_once(lambda dt: callback(False, str(e)), 0)
        
        thread = threading.Thread(target=_do_publish, daemon=True)
        thread.start()


class CodeBlueApp(App):
    """Main Kivy Application"""
    
    mqtt_connected = BooleanProperty(False)
    status_text = StringProperty("Connecting...")
    status_color = StringProperty(COLOR_OFFLINE)
    
    def build(self):
        Window.clearcolor = get_color_from_hex("#1a1a2e")
        
        self.cooldown_active = False
        self.selected_zone = ZONES[0]
        
        # Initialize MQTT
        self.mqtt = MQTTClient(
            on_connect_callback=self._on_mqtt_connect
        )
        
        # Build UI
        root = self._build_ui()
        
        # Connect to MQTT
        Clock.schedule_once(lambda dt: self.mqtt.connect(), 1)
        
        return root
    
    def _build_ui(self):
        """Build the main UI with enhanced styling"""
        from kivy.uix.image import Image
        from kivy.uix.anchorlayout import AnchorLayout
        
        layout = BoxLayout(orientation='vertical', padding=24, spacing=16)
        
        # Header with Chibi Icon as Logo
        header_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=120, spacing=8)
        
        # Chibi nurse as logo
        header_icon = Image(
            source='assets/nurse_chibi.png',
            size_hint=(None, None),
            size=(70, 70),
            pos_hint={'center_x': 0.5}
        )
        header_layout.add_widget(header_icon)
        
        header_title = Label(
            text="Code Blue Trigger",
            font_size='26sp',
            bold=True,
            size_hint_y=None,
            height=40,
            color=get_color_from_hex("#2196F3")
        )
        header_layout.add_widget(header_title)
        
        layout.add_widget(header_layout)
        
        # Status Card - Modern rounded style
        status_card = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=56,
            padding=[20, 12, 20, 12],
            spacing=12
        )
        with status_card.canvas.before:
            Color(*get_color_from_hex("#252545"))
            self._status_bg = Rectangle(pos=status_card.pos, size=status_card.size)
        status_card.bind(pos=self._update_status_bg, size=self._update_status_bg)
        
        # Status indicator - Canvas based circle (reliable)
        from kivy.uix.widget import Widget
        
        self.status_dot = Widget(size_hint=(None, None), size=(20, 20), pos_hint={'center_y': 0.5})
        with self.status_dot.canvas:
            self.status_color_instr = Color(*get_color_from_hex("#FFEB3B"))
            self.status_circle = Ellipse(pos=self.status_dot.pos, size=self.status_dot.size)
            
        self.status_dot.bind(pos=self._update_status_circle, size=self._update_status_circle)
        status_card.add_widget(self.status_dot)
        
        self.mqtt_status = Label(
            text="Connecting...",
            color=get_color_from_hex("#FFEB3B"),  # Yellow
            halign='left',
            font_size='16sp',
            bold=True
        )
        status_card.add_widget(self.mqtt_status)
        
        layout.add_widget(status_card)
        
        # Zone Selector Card
        zone_card = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=100,
            padding=[16, 12, 16, 12],
            spacing=10
        )
        with zone_card.canvas.before:
            Color(1, 1, 1, 0.05)
            self._zone_bg = Rectangle(pos=zone_card.pos, size=zone_card.size)
        zone_card.bind(pos=self._update_zone_bg, size=self._update_zone_bg)
        
        zone_header = BoxLayout(size_hint_y=None, height=24, spacing=8)
        zone_label = Label(
            text="Pilih Lokasi:",
            halign='left',
            text_size=(200, None),
            color=get_color_from_hex("#a0a0a0"),
            font_size='14sp'
        )
        zone_header.add_widget(zone_label)
        zone_card.add_widget(zone_header)
        
        self.zone_spinner = Spinner(
            text=ZONES[0],
            values=ZONES,
            size_hint_y=None,
            height=50,
            font_size='18sp',
            bold=True,
            background_color=get_color_from_hex("#16213e"),
            color=get_color_from_hex("#ffffff")
        )
        self.zone_spinner.bind(text=self._on_zone_change)
        zone_card.add_widget(self.zone_spinner)
        
        layout.add_widget(zone_card)
        
        # Code Blue button - Use AnchorLayout for GUARANTEED centering
        from kivy.uix.anchorlayout import AnchorLayout
        from kivy.uix.relativelayout import RelativeLayout
        
        # AnchorLayout centers its children by default
        button_container = AnchorLayout(anchor_x='center', anchor_y='center', padding=[0, 20, 0, 20])
        
        # Fixed size container for the button and its content
        button_wrapper = RelativeLayout(
            size_hint=(None, None),
            size=(280, 280)
        )
        
        # 1. The Button Background (Bottom Layer)
        # It fills the wrapper (280x280)
        self.trigger_button = CircularButton(
            size_hint=(1, 1),
            pos_hint={'center_x': 0.5, 'center_y': 0.5},
            disabled=True
        )
        self.trigger_button.bind(on_press=self._on_trigger_press)
        button_wrapper.add_widget(self.trigger_button)
        
        # 2. Content Overlay (Top Layer)
        # We use a vertical boxlayout centered in the RelativeLayout
        content_overlay = BoxLayout(
            orientation='vertical',
            size_hint=(None, None),
            size=(200, 130),
            pos_hint={'center_x': 0.5, 'center_y': 0.5},
            spacing=8
        )
        
        # Chibi nurse icon
        btn_chibi = Image(
            source='assets/nurse_chibi.png',
            size_hint=(None, None),
            size=(80, 80),
            pos_hint={'center_x': 0.5}
        )
        content_overlay.add_widget(btn_chibi)
        
        # Text
        button_text = Label(
            text="CODE BLUE",
            font_size='22sp',
            bold=True,
            size_hint_y=None,
            height=35,
            color=(1, 1, 1, 1)
        )
        content_overlay.add_widget(button_text)
        
        # Add overlay to wrapper (after button, so it renders on top)
        button_wrapper.add_widget(content_overlay)
        
        button_container.add_widget(button_wrapper)
        layout.add_widget(button_container)
        
        # Subtext BELOW the button - changes based on connection status
        self.button_hint = Label(
            text="Menghubungkan...",
            font_size='14sp',
            size_hint_y=None,
            height=30,
            color=get_color_from_hex("#a0a0a0")
        )
        layout.add_widget(self.button_hint)
        
        # Send status feedback
        self.send_status = Label(
            text="",
            font_size='16sp',
            size_hint_y=None,
            height=40,
            bold=True
        )
        layout.add_widget(self.send_status)
        
        # Footer with credits
        footer = Label(
            text="Puskesmas Kubu I | @semarainc",
            font_size='10sp',
            size_hint_y=None,
            height=24,
            color=get_color_from_hex("#666666")
        )
        layout.add_widget(footer)
        
        return layout
    
    def _update_status_bg(self, instance, value):
        """Update status card background"""
        self._status_bg.pos = instance.pos
        self._status_bg.size = instance.size
    
    def _update_status_circle(self, instance, value):
        """Update status circle position/size"""
        self.status_circle.pos = instance.pos
        self.status_circle.size = instance.size
    
    def _update_zone_bg(self, instance, value):
        """Update zone card background"""
        self._zone_bg.pos = instance.pos
        self._zone_bg.size = instance.size
    
    def _on_mqtt_connect(self, connected):
        """Handle MQTT connection change"""
        self.mqtt_connected = connected
        
        if connected:
            self.status_color_instr.rgba = get_color_from_hex(COLOR_ONLINE)  # Green
            self.mqtt_status.text = "Online"
            self.mqtt_status.color = get_color_from_hex(COLOR_ONLINE)
            self.trigger_button.disabled = False
            self.button_hint.text = "Tekan untuk Kirim Alert"
        else:
            self.status_color_instr.rgba = get_color_from_hex(COLOR_OFFLINE)  # Red
            self.mqtt_status.text = "Offline"
            self.mqtt_status.color = get_color_from_hex(COLOR_OFFLINE)
            self.trigger_button.disabled = True
            self.button_hint.text = "Menghubungkan..."
        
        self.trigger_button._update_shape()
    
    def _on_zone_change(self, spinner, text):
        """Handle zone selection change"""
        self.selected_zone = text
    
    def _on_trigger_press(self, instance):
        """Handle trigger button press"""
        if self.cooldown_active or not self.mqtt_connected:
            return
        
        # Show confirmation dialog
        self._show_confirmation()
    
    def _show_confirmation(self):
        """Show confirmation popup"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        message = Label(
            text=f"Kirim Code Blue untuk zona:\n\n[b]{self.selected_zone}[/b]\n\nLanjutkan?",
            markup=True,
            halign='center'
        )
        content.add_widget(message)
        
        buttons = BoxLayout(size_hint_y=None, height=50, spacing=10)
        
        no_btn = Button(
            text="Tidak",
            background_color=get_color_from_hex("#666666")
        )
        
        yes_btn = Button(
            text="Ya, Kirim!",
            background_color=get_color_from_hex(COLOR_CODE_BLUE)
        )
        
        buttons.add_widget(no_btn)
        buttons.add_widget(yes_btn)
        content.add_widget(buttons)
        
        popup = Popup(
            title="Konfirmasi Code Blue",
            content=content,
            size_hint=(0.8, 0.4),
            auto_dismiss=False
        )
        
        no_btn.bind(on_press=popup.dismiss)
        yes_btn.bind(on_press=lambda x: self._confirm_trigger(popup))
        
        popup.open()
    
    def _confirm_trigger(self, popup):
        """Confirm and send Code Blue trigger"""
        popup.dismiss()
        
        # Disable button and start cooldown
        self.cooldown_active = True
        self.trigger_button.disabled = True
        self.trigger_button._update_shape()
        
        # Update status
        self.send_status.text = "Mengirim..."
        self.send_status.color = get_color_from_hex("#ffffff")
        
        # Publish event
        self.mqtt.publish(self.selected_zone, self._on_publish_result)
    
    def _on_publish_result(self, success, message):
        """Handle publish result"""
        if success:
            self.send_status.text = "✓ Berhasil dikirim!"
            self.send_status.color = get_color_from_hex(COLOR_SUCCESS)
        else:
            self.send_status.text = f"✗ Gagal: {message}"
            self.send_status.color = get_color_from_hex(COLOR_ERROR)
        
        # Start cooldown timer
        Clock.schedule_once(self._end_cooldown, COOLDOWN_SECONDS)
    
    def _end_cooldown(self, dt):
        """End cooldown period"""
        self.cooldown_active = False
        
        if self.mqtt_connected:
            self.trigger_button.disabled = False
            self.trigger_button._update_shape()
        
        # Clear status after a while
        Clock.schedule_once(lambda dt: setattr(self.send_status, 'text', ''), 3)
    
    def on_stop(self):
        """Clean up on app stop"""
        if self.mqtt._client:
            self.mqtt._client.loop_stop()
            self.mqtt._client.disconnect()


if __name__ == "__main__":
    CodeBlueApp().run()

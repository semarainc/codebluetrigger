"""
Settings Dialog for Multi-Cluster MQTT Configuration
PyQt5 dialog for configuring multiple HiveMQ clusters
"""

from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QGroupBox,
    QMessageBox,
    QTabWidget,
    QWidget,
    QScrollArea,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from settings_manager import settings_manager, MQTTCluster


class ClusterTab(QWidget):
    """Single cluster configuration tab"""
    
    def __init__(self, cluster: MQTTCluster, index: int, parent=None):
        super().__init__(parent)
        self.cluster = cluster
        self.index = index
        self._setup_ui()
        self._load_cluster_data()
    
    def _setup_ui(self):
        layout = QFormLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Enabled checkbox
        self.enabled_cb = QCheckBox("Enable this cluster")
        self.enabled_cb.setStyleSheet("color: #4CAF50; font-weight: bold;")
        layout.addRow("", self.enabled_cb)
        
        # Name
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g., Primary Cluster")
        layout.addRow("Name:", self.name_input)
        
        # Broker
        self.broker_input = QLineEdit()
        self.broker_input.setPlaceholderText("e.g., abc123.s1.eu.hivemq.cloud")
        layout.addRow("Broker:", self.broker_input)
        
        # Port
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(8883)
        layout.addRow("Port:", self.port_input)
        
        # Username
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("MQTT username")
        layout.addRow("Username:", self.username_input)
        
        # Password
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("MQTT password")
        layout.addRow("Password:", self.password_input)
        
        # Show password
        self.show_pw_cb = QCheckBox("Show password")
        self.show_pw_cb.stateChanged.connect(self._toggle_password)
        layout.addRow("", self.show_pw_cb)
        
        # Test button
        test_btn = QPushButton("🔗 Test Connection")
        test_btn.clicked.connect(self._test_connection)
        layout.addRow("", test_btn)
    
    def _load_cluster_data(self):
        self.enabled_cb.setChecked(self.cluster.enabled)
        self.name_input.setText(self.cluster.name)
        self.broker_input.setText(self.cluster.broker)
        self.port_input.setValue(self.cluster.port)
        self.username_input.setText(self.cluster.username)
        self.password_input.setText(self.cluster.password)
    
    def _toggle_password(self, state):
        if state == Qt.Checked:
            self.password_input.setEchoMode(QLineEdit.Normal)
        else:
            self.password_input.setEchoMode(QLineEdit.Password)
    
    def get_cluster(self) -> MQTTCluster:
        """Get current cluster data from form"""
        return MQTTCluster(
            name=self.name_input.text().strip() or f"Cluster {self.index + 1}",
            broker=self.broker_input.text().strip(),
            port=self.port_input.value(),
            username=self.username_input.text().strip(),
            password=self.password_input.text(),
            enabled=self.enabled_cb.isChecked(),
        )
    
    def _test_connection(self):
        """Test connection to this cluster"""
        cluster = self.get_cluster()
        
        if not cluster.broker:
            QMessageBox.warning(self, "Error", "Broker address is required.")
            return
        if not cluster.username:
            QMessageBox.warning(self, "Error", "Username is required.")
            return
        if not cluster.password:
            QMessageBox.warning(self, "Error", "Password is required.")
            return
        
        import ssl
        import paho.mqtt.client as mqtt
        
        result = {"connected": False, "error": None}
        
        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                result["connected"] = True
            else:
                result["error"] = f"Connection failed (rc={rc})"
            client.disconnect()
        
        try:
            client = mqtt.Client(client_id=f"test-{cluster.name}")
            client.on_connect = on_connect
            client.username_pw_set(cluster.username, cluster.password)
            client.tls_set(tls_version=ssl.PROTOCOL_TLS)
            client.connect(cluster.broker, cluster.port, keepalive=10)
            client.loop_start()
            
            import time
            for _ in range(100):
                if result["connected"] or result["error"]:
                    break
                time.sleep(0.1)
            
            client.loop_stop()
            
            if result["connected"]:
                QMessageBox.information(self, "Success", f"✅ Connected to {cluster.broker}!")
            elif result["error"]:
                QMessageBox.warning(self, "Failed", f"❌ {result['error']}")
            else:
                QMessageBox.warning(self, "Timeout", "❌ Connection timed out.")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"❌ {str(e)}")


class SettingsDialog(QDialog):
    """Multi-cluster settings dialog"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MQTT Cluster Settings")
        self.setMinimumSize(500, 500)
        self.setModal(True)
        
        self.cluster_tabs = []
        self._setup_ui()
        self._load_clusters()
    
    def _setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QLabel {
                color: #ffffff;
            }
            QTabWidget::pane {
                border: 1px solid #3d3d3d;
                border-radius: 5px;
                background-color: #252525;
            }
            QTabBar::tab {
                background: #2d2d2d;
                color: #aaa;
                padding: 8px 16px;
                border: 1px solid #3d3d3d;
                border-bottom: none;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: #252525;
                color: #2196F3;
                font-weight: bold;
            }
            QLineEdit, QSpinBox {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 6px;
            }
            QLineEdit:focus, QSpinBox:focus {
                border-color: #2196F3;
            }
            QCheckBox {
                color: #ffffff;
            }
            QPushButton {
                background-color: #3d3d3d;
                color: #ffffff;
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #4d4d4d;
            }
            QPushButton#saveBtn {
                background-color: #2196F3;
            }
            QPushButton#saveBtn:hover {
                background-color: #1976D2;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header = QLabel("🔧 Multi-Cluster MQTT Configuration")
        header.setFont(QFont("Segoe UI", 14, QFont.Bold))
        header.setStyleSheet("color: #2196F3;")
        layout.addWidget(header)
        
        # Info
        info = QLabel("Configure multiple MQTT clusters for redundancy. All enabled clusters will be used simultaneously.")
        info.setStyleSheet("color: #888; font-size: 11px;")
        info.setWordWrap(True)
        layout.addWidget(info)
        
        # Tab widget for clusters
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        add_btn = QPushButton("+ Add Cluster")
        add_btn.clicked.connect(self._add_cluster)
        btn_layout.addWidget(add_btn)
        
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        save_btn = QPushButton("Save All")
        save_btn.setObjectName("saveBtn")
        save_btn.clicked.connect(self._save_all)
        btn_layout.addWidget(save_btn)
        
        layout.addLayout(btn_layout)
    
    def _load_clusters(self):
        """Load clusters from settings"""
        clusters = settings_manager.settings.clusters
        
        for i, cluster in enumerate(clusters):
            tab = ClusterTab(cluster, i, self)
            self.cluster_tabs.append(tab)
            icon = "✓" if cluster.enabled and cluster.is_configured() else "○"
            self.tab_widget.addTab(tab, f"{icon} {cluster.name}")
    
    def _add_cluster(self):
        """Add a new cluster tab"""
        new_index = len(self.cluster_tabs)
        new_cluster = MQTTCluster(name=f"Cluster {new_index + 1}")
        
        tab = ClusterTab(new_cluster, new_index, self)
        self.cluster_tabs.append(tab)
        self.tab_widget.addTab(tab, f"○ {new_cluster.name}")
        self.tab_widget.setCurrentIndex(new_index)
    
    def _save_all(self):
        """Save all cluster configurations"""
        clusters = []
        
        for tab in self.cluster_tabs:
            cluster = tab.get_cluster()
            clusters.append(cluster)
        
        # Update settings
        settings_manager.settings.clusters = clusters
        settings_manager.save()
        
        # Count configured
        enabled_count = len([c for c in clusters if c.enabled and c.is_configured()])
        
        QMessageBox.information(
            self,
            "Settings Saved",
            f"✅ Saved {len(clusters)} clusters ({enabled_count} enabled & configured).\n\n"
            "Restart the application for changes to take effect."
        )
        
        self.accept()

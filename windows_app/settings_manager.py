"""
Settings Manager for Windows Code Blue Announcer
Handles JSON configuration storage with multi-cluster MQTT support
"""

import os
import sys
import json
from dataclasses import dataclass, asdict, field
from typing import Optional, List


def get_app_path() -> str:
    """
    Get the application directory path.
    Works both when running as script and as frozen exe (PyInstaller).
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


@dataclass
class MQTTCluster:
    """Single MQTT cluster configuration"""
    name: str = "Cluster 1"
    broker: str = ""
    port: int = 8883
    username: str = ""
    password: str = ""
    enabled: bool = True
    
    def is_configured(self) -> bool:
        """Check if cluster is properly configured"""
        return bool(self.broker and self.username and self.password)
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'MQTTCluster':
        return cls(
            name=data.get('name', 'Cluster'),
            broker=data.get('broker', ''),
            port=data.get('port', 8883),
            username=data.get('username', ''),
            password=data.get('password', ''),
            enabled=data.get('enabled', True),
        )


@dataclass  
class AppSettings:
    """Application settings with multi-cluster support"""
    clusters: List[MQTTCluster] = field(default_factory=list)
    auto_start: bool = False
    
    def __post_init__(self):
        if not self.clusters:
            # Add 3 default empty clusters
            self.clusters = [
                MQTTCluster(name="Cluster 1"),
                MQTTCluster(name="Cluster 2"),
                MQTTCluster(name="Cluster 3"),
            ]
    
    def get_enabled_clusters(self) -> List[MQTTCluster]:
        """Get only enabled and configured clusters"""
        return [c for c in self.clusters if c.enabled and c.is_configured()]
    
    def has_configured_clusters(self) -> bool:
        """Check if at least one cluster is configured"""
        return len(self.get_enabled_clusters()) > 0


class SettingsManager:
    """Manages application settings with JSON persistence"""
    
    CONFIG_FILENAME = "codeblue_config.json"
    
    def __init__(self):
        self.app_path = get_app_path()
        self.config_path = os.path.join(self.app_path, self.CONFIG_FILENAME)
        self._settings: Optional[AppSettings] = None
    
    @property
    def settings(self) -> AppSettings:
        """Get current settings, loading from file if needed"""
        if self._settings is None:
            self._settings = self.load()
        return self._settings
    
    def load(self) -> AppSettings:
        """Load settings from JSON file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Parse clusters
                clusters_data = data.get('clusters', [])
                clusters = [MQTTCluster.from_dict(c) for c in clusters_data]
                
                # Ensure we have at least 3 clusters
                while len(clusters) < 3:
                    clusters.append(MQTTCluster(name=f"Cluster {len(clusters) + 1}"))
                
                return AppSettings(
                    clusters=clusters,
                    auto_start=data.get('auto_start', False),
                )
        except Exception as e:
            print(f"Error loading settings: {e}")
        
        return AppSettings()
    
    def save(self, settings: AppSettings = None):
        """Save settings to JSON file"""
        if settings is not None:
            self._settings = settings
        
        if self._settings is None:
            return
        
        try:
            data = {
                'clusters': [c.to_dict() for c in self._settings.clusters],
                'auto_start': self._settings.auto_start,
            }
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"Settings saved to {self.config_path}")
            
        except Exception as e:
            print(f"Error saving settings: {e}")
    
    def update_cluster(self, index: int, cluster: MQTTCluster):
        """Update a specific cluster"""
        if 0 <= index < len(self.settings.clusters):
            self.settings.clusters[index] = cluster
            self.save()
    
    def add_cluster(self, cluster: MQTTCluster):
        """Add a new cluster"""
        self.settings.clusters.append(cluster)
        self.save()
    
    def remove_cluster(self, index: int):
        """Remove a cluster by index"""
        if 0 <= index < len(self.settings.clusters) and len(self.settings.clusters) > 1:
            del self.settings.clusters[index]
            self.save()
    
    def get_enabled_clusters(self) -> List[MQTTCluster]:
        """Get all enabled and configured clusters"""
        return self.settings.get_enabled_clusters()


# Global settings manager instance
settings_manager = SettingsManager()


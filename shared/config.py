"""
MQTT Configuration for Code Blue System

Multi-cluster setup for redundancy:
- Windows: 3 simultaneous connections to different clusters
- Web: Random 1 of 3 clusters
- Android: Layered fallback (cluster1 → cluster2 → cluster3)
"""

import random

# =========================================
# MQTT CLUSTERS CONFIGURATION
# Each cluster has: broker, port, port_ws, username, password
# =========================================

# Publisher Clusters (for Android and Web)
MQTT_PUBLISHER_CLUSTERS = [
    {
        "broker": "cluster1.s1.eu.hivemq.cloud",
        "port": 8883,       # TLS port
        "port_ws": 8884,    # WebSocket port
        "username": "akun1",
        "password": "akunpass1",
    },
    {
        "broker": "cluster2.s1.eu.hivemq.cloud",
        "port": 8883,
        "port_ws": 8884,
        "username": "akun2",
        "password": "akunpass2",
    },
    {
        "broker": "cluster3.s1.eu.hivemq.cloud",
        "port": 8883,
        "port_ws": 8884,
        "username": "akun3",
        "password": "akunpass3",
    },
]

# Subscriber Clusters (for Windows)
MQTT_SUBSCRIBER_CLUSTERS = [
    {
        "broker": "cluster1.s1.eu.hivemq.cloud",
        "port": 8883,
        "username": "akun1",
        "password": "akunpass1",
    },
    {
        "broker": "cluster2.s1.eu.hivemq.cloud",
        "port": 8883,
        "username": "akun2",
        "password": "akunpass2",
    },
    {
        "broker": "cluster3.s1.eu.hivemq.cloud",
        "port": 8883,
        "username": "akun3",
        "password": "akunpass3",
    },
]

# QoS Level
MQTT_QOS = 1

# Reconnect settings
MQTT_RECONNECT_DELAY_MIN = 1
MQTT_RECONNECT_DELAY_MAX = 60


def get_random_publisher_cluster():
    """Get a random publisher cluster (for Web app)"""
    return random.choice(MQTT_PUBLISHER_CLUSTERS)


def get_all_subscriber_clusters():
    """Get all subscriber clusters (for Windows simultaneous connections)"""
    return MQTT_SUBSCRIBER_CLUSTERS


def get_publisher_clusters_for_fallback():
    """Get publisher clusters in order for Android fallback"""
    return MQTT_PUBLISHER_CLUSTERS


# Client IDs
def get_android_client_id(device_uuid: str, cluster_index: int = 0) -> str:
    """Generate unique client ID for Android device"""
    return f"codeblue-android-{device_uuid[:8]}-c{cluster_index}"


def get_windows_client_id(cluster_index: int = 0) -> str:
    """Generate unique client ID for Windows app"""
    import platform
    return f"codeblue-windows-{platform.node()[:8]}-c{cluster_index}"



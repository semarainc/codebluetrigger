/**
 * Code Blue PWA - Main Application
 * Client-side MQTT with Google Apps Script authentication
 */

// ===================================
// Configuration
// ===================================

const CONFIG = {
    // Google Apps Script endpoint for authentication
    // Replace with your deployed Apps Script URL
    AUTH_ENDPOINT: 'https://script.google.com/macros/s/SCRIPT_ID/exec',

    // MQTT Topic
    MQTT_TOPIC: 'puskesmas/codeblue/trigger',
    MQTT_QOS: 1,

    // Cooldown after trigger (seconds)
    COOLDOWN_SECONDS: 3,

    // Credential storage duration (days)
    CREDENTIAL_EXPIRY_DAYS: 90,

    // LocalStorage keys
    STORAGE_KEYS: {
        CREDENTIALS: 'codeblue_mqtt_credentials',
        DEVICE_ID: 'codeblue_device_id'
    }
};

// ===================================
// Utility Functions
// ===================================

function generateUUID() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

function getDeviceId() {
    let deviceId = localStorage.getItem(CONFIG.STORAGE_KEYS.DEVICE_ID);
    if (!deviceId) {
        deviceId = generateUUID();
        localStorage.setItem(CONFIG.STORAGE_KEYS.DEVICE_ID, deviceId);
    }
    return deviceId;
}

function getStoredCredentials() {
    try {
        const stored = localStorage.getItem(CONFIG.STORAGE_KEYS.CREDENTIALS);
        if (!stored) return null;

        const data = JSON.parse(stored);
        const expiryDate = new Date(data.expiry);

        if (expiryDate < new Date()) {
            // Credentials expired
            localStorage.removeItem(CONFIG.STORAGE_KEYS.CREDENTIALS);
            return null;
        }

        return data.credentials;
    } catch (e) {
        console.error('Error reading credentials:', e);
        return null;
    }
}

function storeCredentials(credentials) {
    const expiry = new Date();
    expiry.setDate(expiry.getDate() + CONFIG.CREDENTIAL_EXPIRY_DAYS);

    const data = {
        credentials: credentials,
        expiry: expiry.toISOString()
    };

    localStorage.setItem(CONFIG.STORAGE_KEYS.CREDENTIALS, JSON.stringify(data));
}

function clearCredentials() {
    localStorage.removeItem(CONFIG.STORAGE_KEYS.CREDENTIALS);
}

// ===================================
// App State
// ===================================

const state = {
    mqttClient: null,
    isConnected: false,
    isCooldown: false,
    credentials: null
};

// ===================================
// DOM Elements
// ===================================

const elements = {
    // Screens
    loginScreen: document.getElementById('login-screen'),
    mainScreen: document.getElementById('main-screen'),

    // Login
    passwordInput: document.getElementById('password'),
    loginBtn: document.getElementById('login-btn'),
    loginError: document.getElementById('login-error'),

    // Main
    mqttStatus: document.getElementById('mqtt-status'),
    zoneSelect: document.getElementById('zone-select'),
    triggerBtn: document.getElementById('trigger-btn'),
    sendStatus: document.getElementById('send-status'),
    logoutBtn: document.getElementById('logout-btn'),

    // Modal
    confirmModal: document.getElementById('confirm-modal'),
    confirmZone: document.getElementById('confirm-zone'),
    confirmNo: document.getElementById('confirm-no'),
    confirmYes: document.getElementById('confirm-yes')
};

// ===================================
// Screen Navigation
// ===================================

function showScreen(screenId) {
    document.querySelectorAll('.screen').forEach(screen => {
        screen.classList.remove('active');
    });
    document.getElementById(screenId).classList.add('active');
}

// ===================================
// MQTT Functions
// ===================================

function connectMQTT(credentials) {
    const { broker, port, username, password } = credentials;

    // Construct WebSocket URL for HiveMQ
    const wsUrl = `wss://${broker}:${port}/mqtt`;

    console.log('Connecting to MQTT:', wsUrl);
    updateMQTTStatus('connecting');

    const clientId = `codeblue-web-${getDeviceId().substring(0, 8)}`;

    state.mqttClient = mqtt.connect(wsUrl, {
        clientId: clientId,
        username: username,
        password: password,
        protocol: 'wss',
        reconnectPeriod: 5000,
        connectTimeout: 10000
    });

    state.mqttClient.on('connect', () => {
        console.log('MQTT Connected');
        state.isConnected = true;
        updateMQTTStatus('online');
        updateTriggerButton();
    });

    state.mqttClient.on('error', (err) => {
        console.error('MQTT Error:', err);
        state.isConnected = false;
        updateMQTTStatus('offline');
        updateTriggerButton();
    });

    state.mqttClient.on('close', () => {
        console.log('MQTT Disconnected');
        state.isConnected = false;
        updateMQTTStatus('offline');
        updateTriggerButton();
    });

    state.mqttClient.on('reconnect', () => {
        console.log('MQTT Reconnecting...');
        updateMQTTStatus('connecting');
    });
}

function disconnectMQTT() {
    if (state.mqttClient) {
        state.mqttClient.end();
        state.mqttClient = null;
    }
    state.isConnected = false;
}

function publishCodeBlue(zone) {
    return new Promise((resolve, reject) => {
        if (!state.mqttClient || !state.isConnected) {
            reject(new Error('Not connected'));
            return;
        }

        const event = {
            event_id: generateUUID(),
            type: 'CODE_BLUE',
            zone: zone,
            device_id: getDeviceId(),
            timestamp: Math.floor(Date.now() / 1000)
        };

        const payload = JSON.stringify(event);

        state.mqttClient.publish(CONFIG.MQTT_TOPIC, payload, { qos: CONFIG.MQTT_QOS }, (err) => {
            if (err) {
                reject(err);
            } else {
                resolve(event);
            }
        });
    });
}

// ===================================
// UI Updates
// ===================================

function updateMQTTStatus(status) {
    const statusEl = elements.mqttStatus;

    statusEl.classList.remove('online', 'offline', 'connecting');

    switch (status) {
        case 'online':
            statusEl.textContent = '● Online';
            statusEl.classList.add('online');
            break;
        case 'offline':
            statusEl.textContent = '● Offline';
            statusEl.classList.add('offline');
            break;
        case 'connecting':
            statusEl.textContent = '● Connecting...';
            statusEl.classList.add('connecting');
            break;
    }
}

function updateTriggerButton() {
    elements.triggerBtn.disabled = !state.isConnected || state.isCooldown;
}

function showSendStatus(message, type) {
    elements.sendStatus.textContent = message;
    elements.sendStatus.className = 'send-status ' + type;

    // Clear after 5 seconds
    setTimeout(() => {
        elements.sendStatus.textContent = '';
        elements.sendStatus.className = 'send-status';
    }, 5000);
}

function setLoginLoading(loading) {
    const btnText = elements.loginBtn.querySelector('.btn-text');
    const btnLoading = elements.loginBtn.querySelector('.btn-loading');

    if (loading) {
        btnText.classList.add('hidden');
        btnLoading.classList.remove('hidden');
        elements.loginBtn.disabled = true;
    } else {
        btnText.classList.remove('hidden');
        btnLoading.classList.add('hidden');
        elements.loginBtn.disabled = false;
    }
}

function showLoginError(message) {
    elements.loginError.textContent = message;
    elements.loginError.classList.remove('hidden');
}

function hideLoginError() {
    elements.loginError.classList.add('hidden');
}

// ===================================
// Modal Functions
// ===================================

function showConfirmModal(zone) {
    elements.confirmZone.textContent = zone;
    elements.confirmModal.classList.remove('hidden');
}

function hideConfirmModal() {
    elements.confirmModal.classList.add('hidden');
}

// ===================================
// Authentication
// ===================================

async function authenticate(password) {
    try {
        // Google Apps Script requires special handling
        // Use no-cors mode with a workaround via GET with parameters
        // Or use the redirect-following approach

        const response = await fetch(CONFIG.AUTH_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'text/plain'  // Use text/plain to avoid preflight
            },
            body: JSON.stringify({ password: password }),
            redirect: 'follow'  // Google Apps Script uses redirects
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();

        if (data.success && data.credentials) {
            return data.credentials;
        } else {
            throw new Error(data.message || 'Authentication failed');
        }
    } catch (error) {
        console.error('Auth error:', error);
        throw error;
    }
}

// ===================================
// Event Handlers
// ===================================

async function handleLogin() {
    const password = elements.passwordInput.value.trim();

    if (!password) {
        showLoginError('Masukkan sandi');
        return;
    }

    hideLoginError();
    setLoginLoading(true);

    try {
        const credentials = await authenticate(password);

        // Store credentials
        storeCredentials(credentials);
        state.credentials = credentials;

        // Switch to main screen
        showScreen('main-screen');

        // Connect to MQTT
        connectMQTT(credentials);

    } catch (error) {
        showLoginError(error.message || 'Sandi salah atau koneksi gagal');
    } finally {
        setLoginLoading(false);
    }
}

function handleTriggerClick() {
    if (!state.isConnected || state.isCooldown) return;

    const zone = elements.zoneSelect.value;
    showConfirmModal(zone);
}

async function handleConfirmTrigger() {
    hideConfirmModal();

    const zone = elements.zoneSelect.value;

    // Start cooldown
    state.isCooldown = true;
    updateTriggerButton();

    try {
        await publishCodeBlue(zone);
        showSendStatus('✓ Berhasil dikirim!', 'success');
    } catch (error) {
        showSendStatus('✗ Gagal: ' + error.message, 'error');
    }

    // End cooldown after delay
    setTimeout(() => {
        state.isCooldown = false;
        updateTriggerButton();
    }, CONFIG.COOLDOWN_SECONDS * 1000);
}

function handleLogout() {
    disconnectMQTT();
    clearCredentials();
    state.credentials = null;
    elements.passwordInput.value = '';
    showScreen('login-screen');
}

// ===================================
// Initialize App
// ===================================

function initApp() {
    // Check for stored credentials
    const storedCredentials = getStoredCredentials();

    if (storedCredentials) {
        state.credentials = storedCredentials;
        showScreen('main-screen');
        connectMQTT(storedCredentials);
    } else {
        showScreen('login-screen');
    }

    // Event listeners
    elements.loginBtn.addEventListener('click', handleLogin);
    elements.passwordInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handleLogin();
    });

    elements.triggerBtn.addEventListener('click', handleTriggerClick);
    elements.confirmNo.addEventListener('click', hideConfirmModal);
    elements.confirmYes.addEventListener('click', handleConfirmTrigger);
    elements.logoutBtn.addEventListener('click', handleLogout);

    // Close modal on overlay click
    elements.confirmModal.querySelector('.modal-overlay').addEventListener('click', hideConfirmModal);

    // Register service worker
    registerServiceWorker();
}

// ===================================
// Service Worker Registration
// ===================================

async function registerServiceWorker() {
    if ('serviceWorker' in navigator) {
        try {
            const registration = await navigator.serviceWorker.register('sw.js');
            console.log('Service Worker registered:', registration.scope);
        } catch (error) {
            console.error('Service Worker registration failed:', error);
        }
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', initApp);

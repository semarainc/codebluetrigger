[app]
title = Code Blue Trigger
package.name = codeblue
package.domain = org.puskesmas

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
source.include_patterns = assets/*

version = 1.0.0

requirements = python3,kivy,paho-mqtt,certifi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE

android.api = 33
android.minapi = 21
android.ndk = 25b

# Use archs instead of arch (new format)
android.archs = arm64-v8a

# Presplash background color
android.presplash_color = #1a1a2e

# Presplash image
presplash.filename = %(source.dir)s/assets/nurse_chibi.png

# App icon
icon.filename = %(source.dir)s/assets/nurse_chibi.png

# Skip SDK update for faster builds
android.skip_update = False

# Accept SDK license
android.accept_sdk_license = True

# Force use of latest python-for-android
p4a.branch = master


[buildozer]
log_level = 2
warn_on_root = 0

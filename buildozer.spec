[app]

title = Flappy
package.name = flappybird
package.domain = com.egorbabich

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,ogg,ttf
source.exclude_dirs = .venv,__pycache__,.git,bin,build,.github

version = 0.1
requirements = python3,kivy

orientation = portrait
fullscreen = 1

# --- Android ---
android.api = 34
android.minapi = 21
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.skip_update = True

android.sdk_path = /usr/local/lib/android/sdk
android.ndk_path = /usr/local/lib/android/sdk/ndk/28.2.13676358

android.archs = arm64-v8a
android.permissions = INTERNET

# Собираем именно APK (не AAB)
android.release_artifact = apk

# ВАЖНО: никаких android.signing_key_store_password здесь нет —
# пароли передаются через P4A_RELEASE_* в GitHub Actions

[buildozer]

log_level = 2
warn_on_root = 1

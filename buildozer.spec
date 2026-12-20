[app]

# Название приложения (без чужих торговых марок вроде "Flappy Bird")
title = Flappy

# Имя пакета и уникальный домен
package.name = flappybird
package.domain = com.egorbabich

# Исходники в текущей папке
source.dir = .

# Какие файлы включать
source.include_exts = py,png,jpg,kv,atlas,wav,ogg,ttf
source.exclude_dirs = .venv,__pycache__,.git,bin,build,.github

# Версия
version = 0.1

# Зависимости
requirements = python3,kivy

# Портретная ориентация и полный экран
orientation = portrait
fullscreen = 1

# --- Android SDK / NDK ---
android.api = 34
android.minapi = 21
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.skip_update = True

# Системный SDK/NDK на GitHub Actions (устанавливаются в workflow)
android.sdk_path = /usr/local/lib/android/sdk
android.ndk_path = /usr/local/lib/android/sdk/ndk/28.2.13676358

# Архитектура и разрешения
android.archs = arm64-v8a
android.permissions = INTERNET

# --- Подпись release APK ---
# Пароли берутся из GitHub Secrets (KEYSTORE_PASSWORD и KEY_PASSWORD)
android.release_artifact = apk
android.signing_key_store = release.keystore
android.signing_key_alias = production
android.signing_key_store_password = %(env_KEYSTORE_PASSWORD)s
android.signing_key_password = %(env_KEY_PASSWORD)s


[buildozer]

log_level = 2
warn_on_root = 1

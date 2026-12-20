[app]

# Название приложения
title = Flappy

# Имя пакета (латиница, без пробелов)
package.name = flappybird

# Уникальный идентификатор (замени на свой ник/домен)
package.domain = com.egorbabich

# Исходники лежат в текущей папке
source.dir = .

# Какие файлы включать в APK
source.include_exts = py,png,jpg,kv,atlas,wav,ogg,ttf

# Что исключить из сборки
source.exclude_dirs = .venv,__pycache__,.git,bin,build,.github

# Версия приложения
version = 0.1

# Зависимости Python
requirements = python3,kivy

# Портретная ориентация
orientation = portrait

# Полный экран
fullscreen = 1

# --- Настройки Android ---

# Целевая версия Android API
android.api = 34

# Минимальная версия Android
android.minapi = 21

# Стабильная версия build-tools (вместо нестабильной 38.0.0rc2)
android.build_tools_version = 34.0.0

# Автоматически принимать лицензии SDK
android.accept_sdk_license = True

# Не пытаться обновлять/доустанавливать SDK внутри Buildozer
# (пакеты уже установлены шагом workflow через android-actions/setup-android)
android.skip_update = True

# Путь к системному Android SDK на GitHub Actions
android.sdk_path = /usr/local/lib/android/sdk

# Архитектура (обязательно 64-bit для RuStore)
android.archs = arm64-v8a

# Разрешения
android.permissions = INTERNET

# --- Для будущей release-подписи (пока закомментировано) ---
# android.signing_key_store = release.keystore
# android.signing_key_alias = production
# android.signing_key_store_password = %(env_KEYSTORE_PASSWORD)s
# android.signing_key_password = %(env_KEY_PASSWORD)s
# android.release_artifact = apk


[buildozer]

# Уровень логов (2 = подробно)
log_level = 2

# Предупреждать при запуске от root
warn_on_root = 1

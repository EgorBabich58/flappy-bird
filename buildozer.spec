[app]

# Название приложения (то, что увидят пользователи)
title = Flappy

# Имя пакета (латиница, без пробелов)
package.name = flappybird

# Уникальный домен-идентификатор (поменяй на свой ник/название)
package.domain = com.egorbabich

# Где лежат исходники (точка = текущая папка)
source.dir = .

# Какие файлы брать в сборку
source.include_exts = py,png,jpg,kv,atlas,wav,ogg,ttf

# Что исключить из сборки (чтобы .venv и мусор не попали в APK)
source.exclude_dirs = .venv,__pycache__,.git,bin,build,.github

# Версия приложения
version = 0.1

# Зависимости Python (Kivy подтянет свои библиотеки сам)
requirements = python3,kivy

# Ориентация экрана: портрет (вертикально)
orientation = portrait

# Полноэкранный режим
fullscreen = 1

# --- Исправление ошибки сборки Android SDK ---

# Стабильная версия API Android
android.api = 34

# Минимальная поддерживаемая версия Android
android.minapi = 21

# Явно задаём стабильную версию build-tools (вместо нестабильной 38.0.0rc2)
android.build_tools_version = 34.0.0

# Автоматически принимать лицензии Android SDK
android.accept_sdk_license = True

# Не обновлять SDK автоматически (чтобы не тянуло rc-версии)
android.skip_update = True

# 64-битная архитектура (обязательно для RuStore и современных устройств)
android.archs = arm64-v8a

# Разрешения (для офлайн-игры интернет не обязателен)
android.permissions = INTERNET

# --- Для будущей подписи release APK (пока закомментировано) ---
# android.signing_key_store = release.keystore
# android.signing_key_alias = production
# android.signing_key_store_password = %(env_KEYSTORE_PASSWORD)s
# android.signing_key_password = %(env_KEY_PASSWORD)s
# android.release_artifact = apk


[buildozer]

# Подробность логов (2 = подробно)
log_level = 2

# Предупреждать при запуске от root
warn_on_root = 1

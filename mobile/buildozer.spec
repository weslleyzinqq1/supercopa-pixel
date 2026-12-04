[app]
title = Supercopa Pixel Mobile
package.name = supercopapixel
package.domain = com.supercopa
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,wav,json,ttf
source.exclude_dirs = tests,bin,.git,__pycache__
version = 1.0.2
icon.filename = assets/supercopapixel.png
requirements = python3,kivy,pillow,pyjnius
orientation = landscape
fullscreen = 1
android.permissions = INTERNET,VIBRATE,WAKE_LOCK
android.api = 33
android.minapi = 23
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = False
android.enable_androidx = True
p4a.bootstrap = sdl2
# Fixa o python-for-android em uma versao estavel com Python 3.11.
# Evita o Python 3.14 do branch mais recente, que falha no NDK r25b (preadv/pwritev).
p4a.branch = v2024.01.21
[buildozer]
log_level = 2
warn_on_root = 1

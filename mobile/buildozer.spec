[app]
title = Supercopa Pixel Mobile
package.name = supercopapixel
package.domain = com.supercopa
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,wav,json,ttf
source.exclude_dirs = tests,bin,.git,__pycache__
version = 1.0.4
icon.filename = assets/supercopapixel.png
requirements = python3==3.12.10,hostpython3==3.12.10,kivy,pillow,pyjnius
orientation = landscape
fullscreen = 1
android.permissions = INTERNET,VIBRATE,WAKE_LOCK
android.api = 35
android.minapi = 24
android.ndk_api = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = False
android.enable_androidx = True
p4a.bootstrap = sdl2
# Usa a linha estavel do python-for-android e fixa Python 3.12.
# API 24 e obrigatoria para os simbolos preadv/pwritev usados pelo Python 3.14+.
p4a.branch = master
[buildozer]
log_level = 2
warn_on_root = 1

[app]
title = Supercopa Pixel Mobile
package.name = supercopapixel
package.domain = com.supercopa
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,wav,json,ttf
source.exclude_dirs = tests,bin,.git,__pycache__
version = 1.0.0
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
[buildozer]
log_level = 2
warn_on_root = 1

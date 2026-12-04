[app]
title = Calorimetrie
package.name = calorimetrie
package.domain = org.abdoulaziz
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 1.0
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0
p4a.branch = v2024.01.21
icon.filename = %(source.dir)s/icon.png
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 35
android.minapi = 21
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1

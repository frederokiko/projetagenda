
[app]
title = Notre Agenda
package.name = notreagenda
package.domain = org.notreagenda

source.dir = .
source.include_exts = py,kv,png,jpg,atlas,ttf,json,md

version = 0.1.0
requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions = POST_NOTIFICATIONS, RECEIVE_BOOT_COMPLETED, SCHEDULE_EXACT_ALARM

android.api = 35
android.minapi = 24
android.ndk = 29
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

p4a.branch = issue_fix

[buildozer]
log_level = 2
warn_on_root = 1

[app]
title = Suivi Bambu Lab
package.name = suivibambulab
package.domain = org.bambusuivi
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 2.0
icon.filename = %(source.dir)s/icone.png
requirements = python3,kivy==2.3.0,requests,urllib3,chardet,idna,certifi
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.build_tools_version = 34.0.0
android.ndk = 25b
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1

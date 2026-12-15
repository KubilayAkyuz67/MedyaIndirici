[app]
title = Medya Indirici
package.name = medyaindirici
package.domain = org.kubilay
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.1
requirements = python3,kivy,certifi,charset-normalizer==3.3.2
orientation = portrait
icon.filename = %(source.dir)s/logo.png
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.build_tools = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 0

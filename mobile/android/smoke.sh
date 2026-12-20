#!/bin/bash
# For the ephemeral Linux CI runner only. The distributed APK stays ARM64.
set -euo pipefail
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
cd mobile/build
mkdir -p jniLibs/x86_64
unzip -p ort.aar jni/x86_64/libonnxruntime.so > jniLibs/x86_64/libonnxruntime.so
"$ANDROID_HOME/ndk/27.2.12479018/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android26-clang++" \
  -O2 -std=c++17 -fPIC -shared -static-libstdc++ -Iheaders -I../core ../core/speech.cpp ../android/bridge.cpp \
  -Wl,-z,max-page-size=16384 -Wl,--no-undefined -LjniLibs/x86_64 -lonnxruntime -o jniLibs/x86_64/libtini.so
cd ../..
gradle -p mobile/android :app:assembleDebug
sdkmanager 'emulator' 'system-images;android-35;default;x86_64'
echo no | avdmanager create avd -n tini -k 'system-images;android-35;default;x86_64' --force
sudo chown "$USER" /dev/kvm
"$ANDROID_HOME/emulator/emulator" -avd tini -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader_indirect > /tmp/emu.log 2>&1 &
trap 'adb emu kill || true' EXIT
timeout 240 bash -c 'until adb shell getprop sys.boot_completed 2>/dev/null | grep -q 1; do sleep 3; done' || { tail -40 /tmp/emu.log; exit 1; }
adb shell input keyevent 82
adb install mobile/android/app/build/outputs/apk/debug/app-debug.apk
adb shell am start -W -n studio.tini/.MainActivity
sleep 4
adb shell pidof studio.tini || { adb logcat -d -b crash; exit 1; }
adb exec-out screencap -p > first-launch.png
adb shell uiautomator dump /sdcard/first.xml
adb shell cat /sdcard/first.xml | grep -q 'Ses profilim'

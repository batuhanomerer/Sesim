#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
device=$(xcrun simctl list devices available -j | python3 -c '
import json,sys
available=json.load(sys.stdin)["devices"]
print(next(d["udid"] for os,ds in reversed(list(available.items())) if "iOS" in os for d in ds if d["name"].startswith("iPhone")))')
xcrun simctl boot "$device"
trap 'xcrun simctl shutdown "$device" || true' EXIT
xcodebuild -project Tini.xcodeproj -scheme Tini -configuration Debug -destination "id=$device" -derivedDataPath ../build/apple build
xcrun simctl bootstatus "$device" -b
xcrun simctl install "$device" ../build/apple/Build/Products/Debug-iphonesimulator/Tini.app
xcrun simctl launch "$device" studio.tini.local
sleep 5
xcrun simctl io "$device" screenshot ../build/first-launch.png
xcrun simctl spawn "$device" launchctl list | grep -E '^[0-9]+[[:space:]].*studio\.tini\.local'

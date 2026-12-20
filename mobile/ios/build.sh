#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 ../prepare.py
python3 icon.py
cd ../build
if [[ ! -f ort.nupkg ]]; then
  curl -fLsS --retry 3 https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/1.23.2/microsoft.ml.onnxruntime.1.23.2.nupkg -o ort.nupkg
fi
echo "25fe172f7fcdf34f2b5b02c8b997f6b88abc282956849d4af4335af23d0c4e4a  ort.nupkg" | shasum -a 256 -c -
unzip -p ort.nupkg runtimes/ios/native/onnxruntime.xcframework.zip > runtime.zip
unzip -qo runtime.zip
cd ../ios
xcodegen generate
xcodebuild -project Tini.xcodeproj -scheme Tini -configuration Release -destination 'generic/platform=iOS' -derivedDataPath ../build/apple CODE_SIGNING_ALLOWED=NO build
cd ../build
mkdir -p Payload
ditto apple/Build/Products/Release-iphoneos/Tini.app Payload/Tini.app
/usr/libexec/PlistBuddy -c 'Print :NSMicrophoneUsageDescription' Payload/Tini.app/Info.plist
test -s Payload/Tini.app/Assets/tokens.tsv
ditto -c -k --keepParent Payload Tini-unsigned.ipa

#!/usr/bin/env bash
# Construit PhotoSync.ipa sur macOS (ou runner GitHub macOS).
# Produit un .ipa NON signe, installable via TrollStore.
# Pour un iPhone normal (sans TrollStore), il faut signer : cf. README-BUILD.md.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v xcodegen >/dev/null 2>&1; then
  echo "xcodegen manquant. Installe : brew install xcodegen"
  exit 1
fi

xcodegen generate

xcodebuild \
  -project PhotoSync.xcodeproj \
  -scheme PhotoSync \
  -configuration Release \
  -sdk iphoneos \
  -derivedDataPath build \
  CODE_SIGNING_ALLOWED=NO \
  CODE_SIGNING_REQUIRED=NO \
  build

APP="build/Build/Products/Release-iphoneos/PhotoSync.app"
if [ ! -d "$APP" ]; then
  echo "build echoue : $APP introuvable"
  exit 1
fi

rm -rf Payload PhotoSync.ipa
mkdir Payload
cp -R "$APP" Payload/
zip -qr PhotoSync.ipa Payload
rm -rf Payload

echo "OK -> $(pwd)/PhotoSync.ipa  (non signe, pour TrollStore)"

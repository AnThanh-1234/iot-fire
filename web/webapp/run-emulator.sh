#!/usr/bin/env bash
# Chay Firebase Emulator (Auth + Realtime Database + Hosting) de thu web app tren may, khong can tai khoan.
# Can: Node 18+ va Java 11+ (JAVA_HOME). Lan dau: npm i -g firebase-tools  (hoac dung npx o duoi)
cd "$(dirname "$0")"
exec npx --yes firebase-tools@13 emulators:start --project demo-fireturret --only auth,database,hosting

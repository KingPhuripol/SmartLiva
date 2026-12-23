#!/bin/sh
# Download the model files from Hugging Face and check them.
# Sign in first with `hf auth login`, using an account that has access to the model page.
set -e
cd "$(dirname "$0")/.."
hf=hf; [ -x .venv/bin/hf ] && hf=.venv/bin/hf
"$hf" download Nano2527/SmartLiva --include "*.onnx" --include "*.json" --local-dir weights/app
cd weights/app
if command -v sha256sum >/dev/null; then sha256sum -c ../../scripts/models.sha256; else shasum -a 256 -c ../../scripts/models.sha256; fi

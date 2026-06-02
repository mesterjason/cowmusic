#!/bin/bash
# Auto-download FFmpeg if missing

if ! command -v ffmpeg &> /dev/null && [ ! -f "./ffmpeg" ]; then
    echo "=== FFmpeg not found. Downloading static build... ==="
    curl -L -o ffmpeg.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
    tar -xf ffmpeg.tar.xz
    mv ffmpeg-*-static/ffmpeg .
    mv ffmpeg-*-static/ffprobe .
    rm -rf ffmpeg-*-static/ ffmpeg.tar.xz
    chmod +x ffmpeg ffprobe
    echo "=== FFmpeg downloaded ==="
fi

# Verify
if [ -f "./ffmpeg" ]; then
    export PATH="$PATH:$(pwd)"
    echo "FFmpeg ready: $(./ffmpeg -version 2>&1 | head -1)"
fi

# Start bot
python run.py

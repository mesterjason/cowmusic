#!/usr/bin/env python3
"""CowMusic Discord Bot - Entry Point

Usage:
    python run.py          # Run the bot
    python run.py --help   # Show help
"""

import sys
import os
import subprocess


def ensure_requirements():
    try:
        import discord
        major = discord.version_info.major
        minor = discord.version_info.minor
        if major < 2 or (major == 2 and minor < 5):
            print(f"Upgrading discord.py from {major}.{minor} to >=2.5.0...")
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--upgrade", "discord.py>=2.5.0,<3.0.0"]
            )
            print("discord.py upgraded successfully!")
    except ImportError:
        print("Installing requirements...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]
        )

    try:
        import davey
    except ImportError:
        print("Installing davey voice library...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "davey"]
        )

    try:
        import dotenv
    except ImportError:
        print("Installing python-dotenv...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "python-dotenv"]
        )


def check_ffmpeg():
    try:
        import shutil
        ffmpeg_path = shutil.which("ffmpeg")
        if ffmpeg_path:
            print(f"FFmpeg found: {ffmpeg_path}")
            return True
        else:
            print("WARNING: FFmpeg not found in PATH. Music playback will fail.")
            print("Install FFmpeg from: https://ffmpeg.org/download.html")
            print("Or place ffmpeg.exe in the bot directory.")
            return False
    except Exception:
        return False


def main():
    if sys.version_info < (3, 10):
        print("Error: Python 3.10 or higher is required")
        sys.exit(1)

    ensure_requirements()
    check_ffmpeg()

    from bot.main import run_bot

    try:
        run_bot()
    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

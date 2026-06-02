# Deploy CowMusic on Free Hosting (No Credit Card Required)

## Requirements
- Python 3.10+
- FFmpeg (for audio)
- 256MB+ RAM
- Discord bot token
- Spotify API credentials (optional)

---

## Option 1: Lunafy (Recommended)

**Specs:** 512MB RAM / 0.5 vCPU — no credit card, no billing info.
**Renewal:** Click "Renew" on the dashboard every 7 days.

### Step 1 — Create an account
1. Go to https://lunafy.run/en
2. Click **Login** and authenticate with Discord
3. Click **Create a server**

### Step 2 — Create a server
- **Name:** `CowMusic` (or any name)
- **Type:** Python
- **Python Version:** 3.11 or 3.12
- **Startup Command:** `python run.py`

### Step 3 — Upload your bot
1. Go to the **File Manager** tab
2. Delete any default files
3. Upload all files from your local `CowMusic/` folder:
   - `run.py`
   - `config.py`
   - `requirements.txt`
   - `bot/` (entire folder)
   - `assets/` (entire folder)
   - `data/` (entire folder)
   - `.env.example` (rename to `.env`)
4. Edit `.env` and set your `DISCORD_BOT_TOKEN` and Spotify credentials

### Step 4 — Install FFmpeg
Lunafy may not have FFmpeg pre-installed. Create a startup script that downloads it:

Create a file called `start.sh` in the File Manager with:

```bash
# Download static FFmpeg if missing
if ! command -v ffmpeg &> /dev/null; then
    echo "Downloading FFmpeg..."
    curl -L -o ffmpeg.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
    tar -xf ffmpeg.tar.xz
    mv ffmpeg-*-static/ffmpeg .
    mv ffmpeg-*-static/ffprobe .
    rm -rf ffmpeg-*.tar.xz ffmpeg-*-static/
    chmod +x ffmpeg ffprobe
    echo "FFmpeg downloaded"
fi

# Start bot
python run.py
```

Then in the **Startup** tab, change the command to: `bash start.sh`

The bot's `config.py` already sets `FFMPEG_BINARY = "ffmpeg"`. If the static download is in the same directory, run.py will find it.

### Step 5 — Start
Click **Start** in the Lunafy dashboard. Check the **Console** tab for logs.

> Note: If FFmpeg still isn't found, edit `config.py` to set `FFMPEG_BINARY = "./ffmpeg"` (points to current directory).

---

## Option 2: Kerit Cloud

**Specs:** Free tier — no credit card, no billing info.
**URL:** https://kerit.cloud

### Step 1 — Create an account
1. Go to https://kerit.cloud
2. Click **Create Account** (Discord login)
3. Verify your Discord account

### Step 2 — Create a server
1. From the dashboard, click **Create Server** or **Deploy**
2. Select **Python** as the type
3. Choose the nearest region (US East, EU, India, etc.)

### Step 3 — Set up the bot
1. Go to **File Manager** in your server panel
2. Upload all files from your local `CowMusic/` folder
3. Edit `.env` with your `DISCORD_BOT_TOKEN`

### Step 4 — Install dependencies
Use the **Console** tab to run:
```bash
pip install -r requirements.txt
```

### Step 5 — Install FFmpeg
```bash
# Download static FFmpeg
wget https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
tar -xf ffmpeg-release-amd64-static.tar.xz
mv ffmpeg-*-static/ffmpeg .
mv ffmpeg-*-static/ffprobe .
rm -rf ffmpeg-*-static/ ffmpeg-release-amd64-static.tar.xz
chmod +x ffmpeg ffprobe
```

### Step 6 — Start
1. Set the **Startup Command** to: `python run.py`
2. Click **Start**
3. Monitor via the **Console** tab

---

## Option 3: Other Hosts
- **HeavenCloud** (heavencloud.in) — 256MB RAM, no credit card
- **fps.ms** — 128MB RAM (may be tight for a music bot)

---

## Bot Configuration

Edit `.env` in the File Manager:

```
DISCORD_BOT_TOKEN=your_token_here
SPOTIFY_CLIENT_ID=your_spotify_id
SPOTIFY_CLIENT_SECRET=your_spotify_secret
BOT_STATUS=online
BOT_ACTIVITY=CowMusic | /play
ANNOUNCE_ROLE_NAME=Admin
```

---

## Troubleshooting

### FFmpeg not found
- The bot prints `WARNING: FFmpeg not found in PATH` on startup
- Use the static download method above (Step 4 for Lunafy, Step 5 for Kerit)
- Or set `FFMPEG_BINARY` to the direct path in `.env`

### Voice disconnects
- The bot auto-reconnects on `on_ready`
- Check `voice.log` for details

### Bot goes offline
- Both hosts provide auto-restart for process crashes
- Check the **Console** tab for crash logs
- Common causes: token expired, rate limited, memory exceeded

### Out of memory
- Music bots with large queues can use more memory
- Limit queue size or restart periodically
- Lunafy's 512MB is usually sufficient

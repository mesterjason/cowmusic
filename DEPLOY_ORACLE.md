# CowMusic — Oracle Cloud Free Tier Deployment Guide

## 1. Oracle Cloud Account Setup

1. Go to https://signup.cloud.oracle.com
2. Fill in: country, name, email, password
3. Verify email with the code sent
4. Add payment card (Oracle will charge $0 but needs it for identity — you won't be billed)
5. Complete phone verification
6. Choose **"Free Tier"** — do NOT upgrade to paid
7. Wait 1-2 minutes for account provisioning

---

## 2. VM Creation Steps

1. Log in to Oracle Cloud Console: https://cloud.oracle.com
2. Click ☰ (hamburger menu) → **Compute** → **Instances**
3. Click **Create Instance**

**Basic configuration:**
- **Name:** `CowMusic`
- **Placement:** leave defaults
- **Image:** Click **Change Image** → select **Canonical Ubuntu 24.04 LTS** (ARM64)
- **Shape:** Click **Change Shape**
  - Check **"Specialty and previous generation"**
  - Select **VM.Standard.A1.Flex** (Ampere Altra, ARM)
  - Set **OCPU count: 4**
  - Set **Memory: 24 GB**
  - *(All free — 4 OCPUs and 24GB RAM are part of Always Free Tier)*

**Networking:**
- **Virtual cloud network:** Create new VCN (or use existing)
- **Subnet:** leave defaults
- **Public IPv4 address:** ✅ **Assign a public IPv4 address**

**Add SSH keys:**
- Choose **"Generate a key pair for me"**
- Click **Save Private Key** and **Save Public Key** — store them safely
- OR paste your existing public key if you have one

**Boot volume:**
- Leave default (200GB, free)

3. Click **Create Instance**
4. Wait ~2 minutes for instance to reach **Running** state
5. Copy the **Public IP Address**

---

## 3. Connect to VM

On **Windows** (PowerShell):

```powershell
# If you generated new keys, they're in your Downloads folder
ssh -i ~/Downloads/ssh-key-2025-xx-xx.key ubuntu@<PUBLIC_IP>

# Fix permission error if needed
icacls ~/Downloads/ssh-key-2025-xx-xx.key /inheritance:r /grant:r "%USERNAME%:(R)"
```

On **Linux/macOS:**

```bash
chmod 400 ~/Downloads/ssh-key-2025-xx-xx.key
ssh -i ~/Downloads/ssh-key-2025-xx-xx.key ubuntu@<PUBLIC_IP>
```

---

## 4. Firewall Configuration

Oracle has two firewalls: **Cloud Console Security Lists** AND **VM's internal firewall (iptables)**.

### A. Oracle Cloud Security List

1. In Oracle Console → **Compute** → **Instances** → click your instance
2. Under **Resources**, click **Attached VNICs** → click the VNIC
3. Under **Resources**, click **Security Lists**
4. Click the default security list
5. Click **Add Ingress Rules**
6. Add this rule (required for Discord voice):

```
Source CIDR:    0.0.0.0/0
IP Protocol:    UDP
Destination Port Range: 1-65535
Description:    Discord Voice
```

### B. VM Internal Firewall

SSH into the VM and run:

```bash
# Allow SSH (already open)
sudo ufw allow 22/tcp

# Allow Discord voice connections
sudo ufw allow out 1:65535/udp
sudo ufw allow in 1:65535/udp

# Enable firewall
sudo ufw --force enable
sudo ufw status verbose
```

---

## 5. System Update & Packages

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3 python3-pip python3-venv ffmpeg git curl wget nano

# Verify versions
python3 --version       # Should be 3.12.x
ffmpeg -version         # Should show FFmpeg 7.x
git --version

# Install yt-dlp (latest)
sudo curl -L https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -o /usr/local/bin/yt-dlp
sudo chmod a+rx /usr/local/bin/yt-dlp
yt-dlp --version
```

---

## 6. Create Non-Root Bot User

```bash
# Create dedicated user for the bot (no login shell)
sudo useradd -r -s /usr/sbin/nologin -m -d /opt/cowmusic cowmusic

# Verify
id cowmusic
```

---

## 7. Upload Project

### Option A: Direct clone (if repo is on GitHub)

```bash
# Install your SSH key on GitHub first, then:
cd /opt
sudo git clone <YOUR_REPO_URL> cowmusic
sudo chown -R cowmusic:cowmusic /opt/cowmusic
```

### Option B: SCP from local machine

On your **local machine** (PowerShell):

```powershell
# From the CowMusic directory
cd C:\Users\SETUP GAME\Desktop\CowBotDis\CowMusic

# Upload everything
scp -i ~/Downloads/ssh-key-2025-xx-xx.key -r * ubuntu@<PUBLIC_IP>:/tmp/cowmusic/
```

Then on the VM:

```bash
sudo mkdir -p /opt/cowmusic
sudo mv /tmp/cowmusic/* /opt/cowmusic/
sudo chown -R cowmusic:cowmusic /opt/cowmusic
```

### Option C: Rsync (recommended for updates)

On your **local machine**:

```powershell
# Install rsync via WSL or use:
# Windows: Use WinSCP or GitHub
```

---

## 8. Virtual Environment & Dependencies

```bash
# Navigate to project
cd /opt/cowmusic

# Create virtual environment as bot user
sudo -u cowmusic python3 -m venv venv

# Activate and install dependencies
sudo -u cowmusic bash -c "source venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt"

# Verify key packages
sudo -u cowmusic bash -c "source venv/bin/activate && python -c 'import discord; import yt_dlp; import spotipy; import davey; print(f\"discord.py {discord.__version__}\"); print(\"All packages OK\")'"
```

---

## 9. Environment Configuration

```bash
# Create .env file
sudo nano /opt/cowmusic/.env
```

Paste this content (fill in your actual values):

```env
# Discord Bot Token (required) — get from https://discord.com/developers/applications
DISCORD_BOT_TOKEN=YOUR_DISCORD_BOT_TOKEN_HERE

# Spotify API Credentials (required for Spotify) — get from https://developer.spotify.com/dashboard
SPOTIFY_CLIENT_ID=YOUR_SPOTIFY_CLIENT_ID_HERE
SPOTIFY_CLIENT_SECRET=YOUR_SPOTIFY_CLIENT_SECRET_HERE

# Bot Configuration
BOT_PREFIX=/
BOT_VERSION=1.0.0
BOT_STATUS=online
BOT_ACTIVITY=CowMusic | /play

# Database
DATABASE_PATH=/opt/cowmusic/data/database/cowmusic.db

# Logging
LOG_LEVEL=INFO
LOG_FILE=/opt/cowmusic/data/logs/cowmusic.log

# Music Settings
DEFAULT_VOLUME=100
MAX_VOLUME=150
FFMPEG_BINARY=ffmpeg

# Announce Settings
ANNOUNCE_ROLE_NAME=Admin
ANNOUNCE_COLOR=#2b2d31
```

Set secure permissions:

```bash
sudo chown cowmusic:cowmusic /opt/cowmusic/.env
sudo chmod 600 /opt/cowmusic/.env
```

---

## 10. Create Data Directories

```bash
sudo mkdir -p /opt/cowmusic/data/database
sudo mkdir -p /opt/cowmusic/data/logs
sudo chown -R cowmusic:cowmusic /opt/cowmusic/data
sudo chmod 755 /opt/cowmusic/data
sudo chmod 755 /opt/cowmusic/data/logs
```

---

## 11. Systemd Service File

Create the service file:

```bash
sudo nano /etc/systemd/system/cowmusic.service
```

Paste this:

```ini
[Unit]
Description=CowMusic Discord Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=cowmusic
Group=cowmusic
WorkingDirectory=/opt/cowmusic
EnvironmentFile=/opt/cowmusic/.env
ExecStart=/opt/cowmusic/venv/bin/python /opt/cowmusic/run.py
Restart=always
RestartSec=10
StartLimitInterval=60
StartLimitBurst=3

# Security hardening
ProtectSystem=full
ProtectHome=true
NoNewPrivileges=true
PrivateTmp=true
CapabilityBoundingSet=
AmbientCapabilities=

# Resource limits
LimitNOFILE=65536
LimitNPROC=4096
CPUQuota=50%
MemoryMax=1024M
MemoryHigh=768M

# Logging
StandardOutput=append:/opt/cowmusic/data/logs/cowmusic.log
StandardError=append:/opt/cowmusic/data/logs/error.log

[Install]
WantedBy=multi-user.target
```

---

## 12. Enable & Start Service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable auto-start on boot
sudo systemctl enable cowmusic

# Start the bot
sudo systemctl start cowmusic

# Check status
sudo systemctl status cowmusic

# View live logs
sudo journalctl -u cowmusic -f
```

### Service Management Commands

```bash
# Status
sudo systemctl status cowmusic

# Start
sudo systemctl start cowmusic

# Stop
sudo systemctl stop cowmusic

# Restart
sudo systemctl restart cowmusic

# Disable (remove auto-start)
sudo systemctl disable cowmusic

# View recent logs
sudo journalctl -u cowmusic -n 100

# Follow live logs (Ctrl+C to exit)
sudo journalctl -u cowmusic -f
```

---

## 13. Monitor Resource Usage

```bash
# Bot status shortcut
sudo systemctl status cowmusic --no-pager -l

# CPU & RAM
htop
# Or if htop not installed:
sudo apt install htop -y

# Quick resource check
ps -o pid,%cpu,%mem,rss,vsz,cmd -p $(pgrep -f "python /opt/cowmusic/run.py")

# Disk usage
df -h /opt/cowmusic

# Log sizes
du -sh /opt/cowmusic/data/logs/*

# Recent errors
tail -50 /opt/cowmusic/data/logs/error.log
```

### One-liner Status Check

```bash
echo "=== CowMusic Status ===" && sudo systemctl is-active cowmusic && echo "=== Resources ===" && ps -o pid,%cpu,%mem,rss,cmd --sort=-%mem | grep python && echo "=== Disk ===" && df -h /opt/cowmusic | tail -1
```

---

## 14. Auto-Recovery Verification

### Test Crash Recovery

```bash
# Simulate a crash
sudo systemctl status cowmusic                    # Check it's running
sudo kill -9 $(pgrep -f "python /opt/cowmusic")   # Force kill
sleep 12                                          # Wait for restart delay
sudo systemctl status cowmusic                    # Verify it restarted
```

Expected output: bot shows **"active (running)"** after 10-12 seconds.

### Test Reboot Recovery

```bash
sudo reboot
# Wait 30 seconds, then reconnect SSH
sudo systemctl status cowmusic
```

Expected: bot is **"active (running)"** automatically without manual start.

---

## 15. Log Rotation (Prevent Disk Fill)

```bash
sudo nano /etc/logrotate.d/cowmusic
```

Paste:

```
/opt/cowmusic/data/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
    maxsize 50M
}
```

Test:

```bash
sudo logrotate -d /etc/logrotate.d/cowmusic
```

---

## 16. Bot Update Procedure

When you update the code locally, deploy with:

```bash
cd /opt/cowmusic

# Pull changes (if using git)
sudo -u cowmusic git pull

# If using SCP, re-upload files then:
sudo chown -R cowmusic:cowmusic /opt/cowmusic

# Update dependencies if requirements.txt changed
sudo -u cowmusic bash -c "source venv/bin/activate && pip install -r requirements.txt --upgrade"

# Restart bot
sudo systemctl restart cowmusic

# Verify
sudo systemctl status cowmusic
```

---

## 17. Security Hardening Checklist

- ✅ Bot runs as **non-root user** (`cowmusic`)
- ✅ `.env` file is **chmod 600** — only readable by owner
- ✅ **UFW firewall** active
- ✅ **NoNewPrivileges=true** in systemd service
- ✅ **PrivateTmp=true** — isolate temp files
- ✅ **ProtectSystem=full** — read-only /usr and /etc
- ✅ **SSH key only** — password auth disabled (Oracle default)
- ✅ Logs don't contain tokens (the bot token is in .env, never logged)

---

## 18. Troubleshooting

### Bot won't start

```bash
sudo journalctl -u cowmusic -n 50 --no-pager
```

### "Permission denied" errors

```bash
sudo chown -R cowmusic:cowmusic /opt/cowmusic
sudo chmod -R 755 /opt/cowmusic
sudo chmod 600 /opt/cowmusic/.env
```

### Discord doesn't see bot online

Check token and network:

```bash
sudo systemctl restart cowmusic
sudo journalctl -u cowmusic -f
```

### Voice not working

Ensure UDP ports are open:

```bash
sudo ufw status verbose
```

Also verify in Oracle Console that the security list ingress rule for UDP (ports 1-65535) was added.

### Database errors

```bash
ls -la /opt/cowmusic/data/database/
sudo chown cowmusic:cowmusic /opt/cowmusic/data/database/*.db
```

---

## 19. Oracle Free Tier Limits

| Resource | Free Limit | CowMusic Usage |
|----------|-----------|----------------|
| OCPUs | 4 ARM | 4 (allocated) |
| Memory | 24 GB | ~100-300 MB |
| Boot Volume | 200 GB | ~1-2 GB |
| Bandwidth | 10 TB/month | Minimal |

The bot uses approximately **100-300 MB RAM** and **<5% CPU** during normal operation, well within free tier limits.

---

## 20. Final Verification Checklist

- [ ] VM created with Ubuntu 24.04 ARM64
- [ ] SSH access works
- [ ] UFW firewall enabled with UDP rules
- [ ] Oracle Security List has UDP ingress rule
- [ ] Python 3.12+ installed
- [ ] FFmpeg installed
- [ ] yt-dlp installed
- [ ] Non-root user `cowmusic` created
- [ ] Project files in `/opt/cowmusic`
- [ ] Virtual environment created and dependencies installed
- [ ] `.env` configured with secrets
- [ ] `.env` permissions set to 600
- [ ] Systemd service created and enabled
- [ ] Bot starts automatically (`sudo systemctl start cowmusic`)
- [ ] Bot status shows **active (running)**
- [ ] `/play` command works in Discord
- [ ] `/announce` command works in Discord
- [ ] Queue survives restart
- [ ] Kill test: `sudo kill -9 $(pgrep -f "python")` — bot auto-restarts
- [ ] Reboot test: `sudo reboot` — bot auto-starts
- [ ] Log rotation configured
- [ ] Discord voice works (UDP ports open)
- [ ] No paid services used

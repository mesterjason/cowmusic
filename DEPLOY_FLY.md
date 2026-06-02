# CowMusic — Fly.io Deployment Guide

## 1. Fly.io Account Setup

1. Go to https://fly.io
2. Click **"Get started for free"**
3. Sign up using **GitHub account** (easiest — no credit card needed)
4. Verify email
5. You now have the **Free Tier**:
   - 3 shared-CPU VMs
   - 256MB RAM each
   - 3GB persistent storage per VM
   - 160GB outbound bandwidth/month
   - No credit card required

---

## 2. Install Fly CLI

**Windows (PowerShell):**

```powershell
# Download and install Fly CLI
powershell -Command "iwr https://fly.io/install.ps1 -useb | iex"

# Close and reopen PowerShell, then verify
fly version
```

**Alternative - Using Winget:**

```powershell
winget install flyctl
fly version
```

---

## 3. Login to Fly.io

```powershell
fly auth login
```

Your browser will open. Click **"Log in"** → **"Authorize"**.

Verify:

```powershell
fly auth whoami
```

Should show your Fly.io email/username.

---

## 4. Prepare Your Project

Navigate to your bot folder:

```powershell
cd C:\Users\SETUP GAME\Desktop\CowBotDis\CowMusic
```

Make sure these files exist (they were created by the guide):
- `Dockerfile`
- `fly.toml`
- `.dockerignore`
- `requirements.txt`
- `run.py`
- `bot/` folder with all bot code
- `config.py`

---

## 5. Create Fly App

```powershell
fly launch --name cowmusic --no-deploy --region iad
```

- `--name cowmusic` — your app's name (must be unique — if taken, use `cowmusic-xxx` or similar)
- `--no-deploy` — don't deploy yet, we need to set up secrets and storage first
- `--region iad` — Virginia, USA (change to `lhr` for London, `hkg` for Hong Kong, or the one closest to your Discord server)

If the name is taken, try:

```powershell
fly launch --name cowmusic-bot --no-deploy --region iad
```

---

## 6. Create Persistent Storage

```powershell
fly volumes create cowmusic_data --size 1 --region iad
```

- `--size 1` — 1GB (free tier includes this)
- This stores your SQLite database, so queue, history, and settings survive restarts

---

## 7. Set Secrets (Environment Variables)

```powershell
fly secrets set DISCORD_BOT_TOKEN=YOUR_TOKEN_HERE
fly secrets set SPOTIFY_CLIENT_ID=YOUR_ID_HERE
fly secrets set SPOTIFY_CLIENT_SECRET=YOUR_SECRET_HERE
```

**IMPORTANT:** Replace `YOUR_TOKEN_HERE` with your actual bot token from https://discord.com/developers/applications

To verify secrets are set:

```powershell
fly secrets list
```

Secrets are encrypted and never visible in logs.

---

## 8. Deploy the Bot

```powershell
fly deploy
```

This will:
1. Build the Docker image (takes 2-5 minutes first time)
2. Upload to Fly.io
3. Start the machine
4. Mount the persistent volume to `/data`

Watch the output — you should see:

```
Deploying...
  Machine xxxxxx started, state: started
```

---

## 9. Verify the Bot is Running

```powershell
# Check status
fly status

# Watch live logs (Ctrl+C to exit)
fly logs

# Check recent logs
fly logs -n 50
```

In the logs, you should see:

```
FFmpeg found: /usr/bin/ffmpeg
CowMusic bot setup complete
Logged in as YourBot#1234
Connected to N guilds
```

---

## 10. Verify in Discord

Go to your Discord server and test:

- `/play <song>` — music plays?
- `/announce` — announcements work?
- `/info` — bot responds?

If everything works, you're deployed.

---

## 11. Monitoring Commands

```powershell
# Bot status
fly status

# Live logs (like watching in real-time)
fly logs

# Last 100 log lines
fly logs -n 100

# Deployment history
fly releases

# Machine details
fly machine list

# Resource usage
fly machine status <MACHINE_ID>
```

---

## 12. Management Commands

```powershell
# Restart the bot (after updates)
fly deploy

# Quick restart (no build)
fly machine update <MACHINE_ID> --restart now

# Stop the bot
fly machine stop <MACHINE_ID>

# Start the bot
fly machine start <MACHINE_ID>

# Check app details
fly info
```

---

## 13. Updating the Bot

After making code changes locally:

```powershell
cd C:\Users\SETUP GAME\Desktop\CowBotDis\CowMusic
fly deploy
```

That's it. Fly.io rebuilds and redeploys.

To update secrets:

```powershell
fly secrets set DISCORD_BOT_TOKEN=NEW_TOKEN
fly deploy   # restart to apply new secrets
```

---

## 14. Auto-Recovery

**Fly.io machines restart automatically on crash — no extra configuration needed.**

If the bot crashes:
1. The Python process exits with non-zero code
2. Fly.io detects the machine stopped
3. Fly.io starts a new machine with the same configuration
4. The bot boots up fresh
5. SQLite data persists from `/data` volume
6. The queue restores from database
7. Persistent views re-register

If the Fly.io host VM reboots (rare — happens for maintenance):
1. Fly.io automatically starts your machine on another host
2. The bot connects to Discord again
3. Everything works

**Test crash recovery:**

```powershell
# SSH into the running machine
fly ssh console

# Inside the machine, simulate a crash
kill -9 1
exit

# Wait 10 seconds, then check
fly status
```

The bot should show as "started" again automatically.

---

## 15. Troubleshooting

### Bot not starting

```powershell
fly logs -n 50
```

Common errors:
- **"Invalid token"** → set the correct `DISCORD_BOT_TOKEN` secret
- **"ModuleNotFoundError"** → Docker build failed, check `fly logs` for build errors
- **"Permission denied"** → Files not owned correctly, rebuild the Docker image

### Bot starts but doesn't connect

```powershell
fly logs -n 100 | grep -i error
```

### Voice not working

Make sure your firewall/security group allows outbound UDP. Fly.io supports UDP by default — no extra configuration needed.

### Database errors

```powershell
fly ssh console
ls -la /data/
```

Should show `cowmusic.db` (or whatever DB file exists).

### Reset everything

```powershell
fly app destroy cowmusic
# Then start fresh from Step 5
```

---

## 16. Free Tier Limits

| Resource | Fly.io Free Limit | CowMusic Usage |
|----------|------------------|----------------|
| VMs | 3 | 1 |
| RAM per VM | 256MB | ~80-150MB |
| Persistent Storage | 3GB per VM | ~1-10MB |
| Outbound Bandwidth | 160GB/month | Minimal |
| Inbound Bandwidth | Unlimited | None needed |

The bot uses approximately **80-150MB RAM** during normal operation, well within free tier limits.

---

## 17. Final Verification Checklist

- [ ] Fly.io account created (no credit card)
- [ ] Fly CLI installed and logged in
- [ ] `fly launch` created the app successfully
- [ ] Volume created: `fly volumes create cowmusic_data --size 1`
- [ ] Secrets set: bot token, Spotify credentials
- [ ] `fly deploy` completed without errors
- [ ] `fly status` shows machine as **started**
- [ ] Discord shows bot as **online**
- [ ] `/play` works
- [ ] `/announce` works
- [ ] Queue survives restart (test with `/queue` after restart)
- [ ] Logs show no errors
- [ ] Bot auto-restarts after crash (test with `kill -9 1`)
- [ ] All inside free tier (no charges)
- [ ] 24/7 uptime confirmed

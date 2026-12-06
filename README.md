# Immanuel Promise — Official Ministry Hub & 24/7 Auto-Notifier

A mobile-first **Creator & Ministry Link-in-Bio Hub** (hosted free 24/7 on **GitHub Pages**) paired with a **GitHub Actions automated notifier** that checks your YouTube channel (`UCvVdqz_EBmK-BVqBinXPGXg`) every 30 minutes and notifies your opted-in subscribers whenever a new video goes live.

---

## 5-Minute Launch Guide

### 1. Push This Folder to GitHub & Turn On GitHub Pages
1. Create a new **Public** repository on GitHub named `immanuel-promise-hub`.
2. Push this repository to `main`:
   ```bash
   git remote add origin https://github.com/immanuelpromise18-oss/immanuel-promise-hub.git
   git push -u origin main
   ```
3. On GitHub, go to **Settings → Pages → Build and deployment**:
   - **Source:** `Deploy from a branch`
   - **Branch:** `main` / `/ (root)` → click **Save**.
   - Your live 24/7 site will appear at `https://immanuelpromise18-oss.github.io/immanuel-promise-hub/`!
4. Paste that link into your **TikTok bio**, **YouTube description**, and **Facebook bio**.

---

### 2. Add Your Official WhatsApp & Telegram Channel Links
1. **WhatsApp Channel (on your Android phone):**
   - Open **WhatsApp → Updates tab → ⋮ (top right) → Create channel** → name it **Immanuel Promise**.
   - Copy your Channel link (`https://whatsapp.com/channel/...`) and paste it into `"whatsappChannel"` inside `data/config.json`.
2. **Telegram Channel + Free Auto-Bot (100% Automatic 24/7 Alerts):**
   - In Telegram, create a public channel (e.g. `@ImmanuelPromise`) and paste `https://t.me/ImmanuelPromise` into `"telegramChannel"` inside `data/config.json`.
   - Message `@BotFather` on Telegram → send `/newbot` → copy the **Bot Token** → add your bot as an **Admin** of your channel.
   - On GitHub, go to **Settings → Secrets and variables → Actions → New repository secret** and add:
     - `TELEGRAM_BOT_TOKEN`: your token from `@BotFather`
     - `TELEGRAM_CHAT_ID`: `@ImmanuelPromise` (your channel's `@handle`)

From that moment on, every time you upload a new video on YouTube, GitHub automatically updates your website AND pushes the thumbnail + Watch link straight to all your Telegram subscribers!

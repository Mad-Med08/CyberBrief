# CyberBrief 7:30 AM — Click-by-Click Setup Guide (No Terminal Required)

Follow these 5 steps in your web browser. Once done, your app will refresh automatically every morning before **7:30 AM IST** and work like an Android app on your phone.

---

### Step 1: Get a Free Gemini API Key (2 minutes)
1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and sign in with your Google account.
2. Click **Create API key** → choose **Create API key in new project**.
3. Copy the key (starts with `AIza...`) and keep it handy for Step 3.

---

### Step 2: Upload These Files to GitHub (3 minutes)
1. Unzip `cyberbrief_github_pack.zip` on your computer.
2. Go to [github.com](https://github.com) and sign in (or create a free account).
3. Click the **+** icon in the top-right → **New repository**.
4. Name it **`cyberbrief`** (you can leave it Public—or Private if you have GitHub Pro; GitHub Pages works on Public repos for free). Click **Create repository**.
5. On the new repository page, click **uploading an existing file**.
6. Open the unzipped folder on your computer, select **all files and folders** (`index.html`, `manifest.json`, `requirements.txt`, `README.md`, `.github`, `data`, `scripts`), and drag them into the GitHub upload box.
   > **Tip:** Make sure hidden folders like `.github` are visible on Windows (File Explorer → **View → Show → Hidden items**) before dragging, so `.github/workflows/daily_brief.yml` is included!
7. Click **Commit changes**.

---

### Step 3: Add Your Gemini API Key Safely (1 minute)
1. In your `cyberbrief` repository on GitHub, click **Settings** (top tab).
2. In the left sidebar, click **Secrets and variables → Actions**.
3. Click **New repository secret**.
4. Set **Name** to `GEMINI_API_KEY` (exact spelling) and paste your `AIza...` key into **Secret**.
5. Click **Add secret**.

---

### Step 4: Turn On Your Live Android App Link (1 minute)
1. Still in **Settings**, click **Pages** in the left sidebar.
2. Under **Build and deployment → Branch**, change `None` to **`main`** (and keep `/ (root)`), then click **Save**.
3. Wait ~1 minute and refresh the **Pages** page—your live app URL will appear at the top (for example: `https://yourusername.github.io/cyberbrief/`).

---

### Step 5: Test the Daily Updater & Install on Android
1. Click the **Actions** tab at the top of your repository.
2. Click **Daily CyberBrief Update** on the left → click **Run workflow** → **Run workflow**.
3. Wait ~1–2 minutes until you see a green checkmark ✅.
4. Open your GitHub Pages link in **Chrome on your Android phone**, tap the **⋮ menu → Add to Home screen → Install**.

From tomorrow onward, GitHub Actions will automatically wake up around **6:45–7:15 AM IST**, fetch the latest RSS feeds across all 8 topics, rank the Top 10 per category, write your Cyber Crime Angles, Core Concepts, and non-repeating Glossary, and update your app before **7:30 AM**.

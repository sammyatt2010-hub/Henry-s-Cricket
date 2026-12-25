# 🏏 Henry's Cricket Pavilion

A Christmas present for Henry, from Uncle Sam.

- **🔴 Live:** live scores, upcoming fixtures and recent results (Tests, ODIs and T20s), England first
- **📒 My cricket:** log each match (batting, bowling, fielding) for averages, strike rate, economy, best figures, form charts and badges
- **⛅ Match day:** forecast for his home ground with "game on / rain breaks / washout" and swing-bowling verdicts

## Deploy
1. Make a new GitHub repo and upload `app.py`, `requirements.txt` and `.streamlit/config.toml`
   (on GitHub use **Add file → Create new file** and type `.streamlit/config.toml` as the name).
2. On share.streamlit.io, choose **Create app**, pick the repo, set the main file to `app.py`, then Deploy.

## Live scores (free key, one-time setup)
1. Sign up free at https://cricketdata.org (the free plan is 100 updates a day; the app saves each update for 15 minutes).
2. In the app's **Settings → Secrets**, add:
   ```
   CRICKET_API_KEY = "your-key"
   ```
Until then the Live tab shows these steps. Everything else works without a key.

## Optional PIN
Add `APP_PIN = "1234"` (any PIN) to Secrets to lock the app.

## Where's his data?
His matches are saved in his phone's browser. If he switches phone or clears browser data they'd be lost,
so there's a **Download backup / Restore** option under **⚙️ Settings & backup**.

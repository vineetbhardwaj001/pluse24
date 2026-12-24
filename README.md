# PULSE24

Extract the archive to C:\New folder (2). The project lives in the pluse24 subfolder.

## Start on Windows

Install Python 3.12 or 3.13 with PATH enabled. Double-click Start.cmd. First run requires internet for the isolated Python dependencies. Open http://127.0.0.1:8080 and leave the terminal running. Stop with Ctrl+C. The compiled frontend is included.

To try the demo, create an account with a test email and a unique password of at least 12 characters. Email verification is disabled. Choose Use sample profile, then Save and match. In Auto-apply, review the matched roles and confirm practice applications. Demo mode never sends applications or messages. Use synthetic data only. Delete local account records in Profile.

## Deploy on Render

Create or sync a Blueprint using `render.yaml` at the repository root. It provisions a web service and Render Postgres, then connects them through `DATABASE_URL`. `PUBLIC_URL` is set to the custom domain. Email verification is not used; `RESEND_KEY` and `MAIL_FROM` are optional and only needed for notification emails. The Free Postgres database expires after 30 days; upgrade it before expiration to retain account data.

## Code map

- web/brand.jsx contains the landing page and ticket artwork. site.css, app.css and mobile.css control styling.
- web/main.jsx contains navigation, API calls, sign-in and profile editing. workspace.jsx contains the jobs, reviews, applications and assessment views.
- server/main.py provides FastAPI endpoints, password authentication, secure sessions, PostgreSQL connection pooling, persistent rate limits and database indexes. SQLite is the local fallback. catalog.py normalizes feeds and computes matches. screening.py extracts resumes and holds the five sample question sets. delivery.py handles optional external calls.
- tests/test_portal.py exercises the Python logic. Run python -m unittest discover tests. For the optional browser smoke test install Playwright, run python -m playwright install chromium and python tests/browser.py.
- dist contains the built app. For frontend edits install Node 22, run npm install then npm run build. For manual startup install requirements.txt in a virtual environment and run python -m uvicorn server.main:app --host 127.0.0.1 --port 8080.

## Integrations

Start.cmd creates .env from .env.example when missing. Keep it private. Restart after editing. MODE=demo is the default. MODE=live uses DATABASE_URL when set and secure cookies. Accounts use passwords; email verification is disabled. Rate limits are stored in the database and shared across app workers. Set PUBLIC_URL to the deployed HTTPS domain for notification links. RESEND_KEY and a verified MAIL_FROM are needed only for optional emails. Back up PostgreSQL separately; local SQLite uses a filename prefix in DATABASE.

ASHBY, GREENHOUSE and LEVER accept comma-separated employer board slugs. Use only approved boards. The service polls every five minutes. It discards undated and expired jobs, screens titles and locations and deduplicates company/title/location. It cannot establish employer legitimacy by itself. These links take candidates to the hiring site. The source directory on the landing page is illustrative.

FEED_URL can supply vetted partner jobs as a JSON array over HTTPS. EMPLOYER_HOSTS allowlists exact destination hosts separated by commas. Each record needs company, title, location, url, posted (ISO with timezone or Unix seconds), track (one of the five UI names) and skills (string array). Optional fields include min, streams, description, mode, salary and partner. Only partner=true enables in-app live applications when PARTNER_URL and PARTNER_TOKEN are configured. The partner receives a bearer-authenticated JSON POST containing job URLs, profile, email and token, with the token as Idempotency-Key. Expect accepted=true and optional slot. Verify this contract with your partner. No unofficial application automation.

Optional WhatsApp delivery requires a full HTTPS Meta messages endpoint in META_URL, META_TOKEN, META_LANGUAGE and an approved META_TEMPLATE with one body text parameter. Manual mail and WhatsApp links open drafts. Never put secrets in web or dist.

## Boundaries

MVP. Profile extraction uses patterns and a skill dictionary, so review fields before saving. Scanned PDFs need pasted text. The app stores extracted profile data in the configured database and does not archive raw resumes. Assessment questions are practice content without proctoring. Private job network feeds, employer-side integrations, verified notifications, durable queues, recruiter dashboards, production load and compliance review require additional work before a public launch.

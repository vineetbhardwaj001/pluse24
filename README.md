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

ASHBY, GREENHOUSE and LEVER accept comma-separated employer board slugs. Use only approved boards. The service polls these boards every five minutes. It discards undated and expired jobs, screens titles and locations and deduplicates company/title/location. Optional Gemini Search discovery runs at most once per `GEMINI_REFRESH_SECONDS` (default 3600), requires `GEMINI_API_KEY`, and accepts only candidate job URLs cited by Google Search grounding on approved job-board hosts. Gemini results still require review; dates and job details can be incomplete or stale. Applications open on the original job listing. The source directory on the landing page is illustrative.

FEED_URL can supply vetted partner jobs as a JSON array over HTTPS. EMPLOYER_HOSTS allowlists exact destination hosts separated by commas. Each record needs company, title, location, url, posted (ISO with timezone or Unix seconds), track (one of the five UI names) and skills (string array). Optional fields include min, streams, description, mode, salary and partner. Only partner=true enables in-app live applications when PARTNER_URL and PARTNER_TOKEN are configured. The partner receives a bearer-authenticated JSON POST containing job URLs, profile, email and token, with the token as Idempotency-Key. Expect accepted=true and optional slot. Verify this contract with your partner. No unofficial application automation.

Optional WhatsApp delivery requires a full HTTPS Meta messages endpoint in META_URL, META_TOKEN, META_LANGUAGE and an approved META_TEMPLATE with one body text parameter. Manual mail and WhatsApp links open drafts. Never put secrets in web or dist.

## Boundaries

MVP. Profile extraction uses patterns and a skill dictionary, so review fields before saving. Scanned PDFs need pasted text. The app stores extracted profile data in the configured database and does not archive raw resumes. Assessment questions are practice content without proctoring. Private job network feeds, employer-side integrations, verified notifications, durable queues, recruiter dashboards, production load and compliance review require additional work before a public launch.

## Developer Intelligence hub
- Home now opens Today; Jobs, Resume, Applications and Round 1 remain accessible.
- Set GEMINI_API_KEY on Render to discover cited engineering articles and developer tools. Results are cached in PostgreSQL, with a daily refresh while the service is awake and an hourly retry after errors. Until a successful fetch, curated starter items are clearly identified.
- Set YOUTUBE_API_KEY (YouTube Data API v3) for embeddable lesson tutorials in English/Hindi. Without it, lessons link to YouTube search and official documentation. No client-side API keys.
- Course completion stores assignments and validates multiple-choice knowledge checks server-side. Assignments are self-reported, not instructor-graded. Complete all modules with a named profile to issue a certificate. Public verification uses a random certificate ID, PDF download is owner-only and includes a verification QR code.
- Instagram: no scraping or automatic ingestion. Only approved official integrations should be added.
- Free Render web instances sleep; a guaranteed daily background refresh requires an always-on service or an independently configured scheduler.
- Build: npm run build. Deploy using existing Render service and PostgreSQL migrations run on startup. Check /health, /api/developer, then sign in and complete a lesson.

### Tool field guides and AI tutor
The directory includes 23 curated tool guides (all eight categories), practical setup checklists, prompt templates, model selection guidance, mini projects and knowledge checks. Signed-in users save setup progress in PostgreSQL. The AI tutor is available in both tool guides and academy lessons; it uses server-only GROQ_API_KEY / GROQ_MODEL and GEMINI_API_KEY / GEMINI_MODEL. Auto mode tries Groq first, then Gemini on provider failure. No model receives account data or secrets automatically. Questions are limited to 1200 characters, eight per signed-in user per hour, with IP and global caps.
English starter videos are curated across all current modules. Configure YOUTUBE_API_KEY (YouTube Data API v3) for automatic Hindi/English discovery. Videos are played in the privacy-enhanced YouTube iframe on PULSE24, not downloaded or rehosted. Public links can also be entered manually. Availability depends on the creator's permissions.

### Public landing, account and routes
The unauthenticated entry URL opens the landing page. Signup and login both redirect to Today. Protected workspace links require login, while jobs, certificate verification and the landing page remain public. The Profile page uses real session data, existing learning progress and saved items. Profile education and AI tutor language are optional persisted account preferences, compatible with previous accounts. Run `node --test tests/routes.test.mjs` to check client route resolution.

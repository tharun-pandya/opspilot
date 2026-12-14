# Deploy on Render

The repository contains a `render.yaml` Blueprint that creates three things:

- `opspilot-db`: a PostgreSQL database
- `opspilot-api`: the FastAPI back end, built from the `Dockerfile` (Tesseract is installed there and the time model is trained during the build)
- `opspilot-web`: the React front end as a static site

## Steps

1. Push this repository to GitHub.
2. In the Render dashboard choose **New -> Blueprint**, connect GitHub and select the repository. Render reads `render.yaml`.
3. Render asks for the values marked `sync: false`. Enter any placeholder text for now.
4. Wait for the first deploy. Copy the two URLs, for example `https://opspilot-api.onrender.com` and `https://opspilot-web.onrender.com`.
5. Set the real values (**Environment** tab of each service):

| Service | Variable | Value |
|---|---|---|
| `opspilot-api` | `DATABASE_URL` | set automatically from the database |
| `opspilot-api` | `CORS_ORIGINS` | the website URL, no trailing slash |
| `opspilot-api` | `GEMINI_API_KEY` | optional; leave empty to run without a language model |
| `opspilot-web` | `VITE_API_URL` | the API URL |
| `opspilot-web` | `NODE_VERSION` | `20` (already in the Blueprint) |

6. Redeploy `opspilot-web` after changing `VITE_API_URL`. Vite writes this value into the site at build time, so a rebuild is required.
7. Check `https://<api>/health`, then open the website.
8. To add demo orders, run this on your own computer (after `make data`):

```
OPSPILOT_API_URL=https://<api>.onrender.com python scripts/seed_demo.py --run-schedule
```

## Things to know about the free plan

- A free web service sleeps after about 15 minutes without traffic. The first request afterwards can take around a minute.
- The disk of a free service is not permanent. Uploaded images are lost when the service restarts or redeploys, so the Review page may show a missing picture for old orders. The database rows stay.
- A free PostgreSQL database expires after 30 days. Check Render's free-tier page for the current limits.
- Free instances have little CPU. CP-SAT runs under a time limit, so plans can be weaker than on a normal computer.
- The app has no login. Anyone with the link can upload files, so share the link only where you need to.

## Environment variables used by the code

| Variable | Used by | Meaning |
|---|---|---|
| `DATABASE_URL` | API | database address; SQLite file by default |
| `CORS_ORIGINS` | API | comma-separated website addresses allowed to call the API |
| `PORT` | API container | set by Render; the container falls back to 8000 |
| `GEMINI_API_KEY` | API | optional, for the `/ask` answer rewriting |
| `VITE_API_URL` | front end build | API address baked into the site |

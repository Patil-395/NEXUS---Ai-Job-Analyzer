# Ai Job Analyzer

Local SaaS-style job application assistant with pricing plans, resume/JD matching,
optimized resume generation, cover letter generation, and human-confirmed job-board
automation links.

## Features

- **Resume Optimization**: ATS-friendly resume drafts with keyword alignment
- **Cover Letter Generation**: Industry-aligned cover letters
- **Job Board Automation**: LinkedIn and Naukri Easy Apply integration
- **Analytics Dashboard**: Track applications, match scores, and usage trends
- **Export Capabilities**: Excel exports with visual charts
- **Multi-plan Support**: Free, Pro, and Max tiers with different quotas

## Run Locally

`powershell
pip install -r requirements.txt
python main.py web
`

Open http://127.0.0.1:5000.

Production-style local run:

`powershell
waitress-serve --host=0.0.0.0 --port=5000 wsgi:app
`

## Configure AI

Add your key to config/.env:

`	ext
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
`

Without an API key, the app still runs in offline mode and produces keyword-guided
resume and cover letter drafts.

## Plans

- Free: 3 optimizations, 3 automations per month
- Pro: 50 optimizations, 75 automations per month (/mo)
- Max: 200 optimizations, 300 automations per month (/mo)

The local demo stores usage, analyses, and automation runs in data/app.db.

## Tech Stack

- Flask web framework
- SQLite for local storage
- OpenAI for AI generation (optional)
- Playwright for browser automation (optional)

## Publish

This repo includes:

- wsgi.py for WSGI hosting.
- Procfile for Heroku-style hosts.
- 
ender.yaml for Render blueprint deployment.
- .env.example for production environment variables.

Set SECRET_KEY and OPENAI_API_KEY in the hosting provider before going live.

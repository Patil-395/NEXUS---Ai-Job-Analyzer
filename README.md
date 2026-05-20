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



📁 Project Structure
Ai Job Analyzer/
├── 📄 app.py                          # Flask application entry point
├── 📄 main.py                         # Alternative entry point
├── 📄 wsgi.py                         # WSGI configuration for production deployment
├── 📄 requirements.txt                # Python dependencies
├── 📄 Procfile                        # Heroku deployment config
├── 📄 render.yaml                     # Render.com deployment blueprint
├── 📄 README.md                       # Project documentation
├── 📄 PUBLISH_CHECKLIST.md            # Pre-deployment checklist
│
├── 🗂️ automation/                     # Job board automation
│   ├── __init__.py
│   ├── application_assistant.py       # Builds automation drafts with job board URLs
│   ├── autonomous_applier.py          # Applies to jobs programmatically
│   └── job_scraper.py                 # Async job scraper (LinkedIn, Naukri, etc.)
│
├── 🗂️ business/                       # Business logic & plans
│   ├── __init__.py
│   ├── company_profiles.py            # MAANG & target company context
│   └── plans.py                       # Pricing plans (Free, Pro, Max)
│
├── 🗂️ config/                         # Configuration
│   └── .env                           # API keys (NOT committed)
│
├── 🗂️ data/                           # User data & outputs
│   ├── app.db                         # SQLite database (NOT committed)
│   ├── exports/                       # Excel exports
│   ├── job_descriptions/              # Stored JD files (.txt)
│   ├── output/                        # Generated resumes & cover letters (.md)
│   └── resumes/                       # Uploaded resume files
│
├── 🗂️ linkedin_bot/                   # LinkedIn automation
│   ├── __init__.py
│   ├── linkedin_automation.py         # Easy Apply automation logic
│   └── linkedin_login.py              # LinkedIn authentication
│
├── 🗂️ naukri_bot/                     # Naukri job board automation
│   ├── __init__.py
│   ├── naukri_automation.py           # Quick Apply automation logic
│   └── naukri_login.py                # Naukri authentication
│
├── 🗂️ resume_optimizer/               # Resume & JD matching engine
│   ├── __init__.py
│   ├── ats_advisor.py                 # ATS optimization recommendations
│   ├── cover_letter_generator.py      # AI cover letter generation
│   ├── job_matcher.py                 # Resume-to-JD matching algorithm
│   ├── resume_parser.py               # Extract text from PDF/DOCX/TXT
│   └── resume_reconstructor.py        # Regenerate resume with optimization
│
├── 🗂️ storage/                        # Database & export utilities
│   ├── __init__.py
│   ├── database.py                    # SQLite CRUD operations
│   └── export.py                      # Excel & chart generation
│
├── 🗂️ static/                         # Frontend assets
│   ├── app.js                         # JavaScript functionality
│   ├── styles.css                     # CSS styling
│   └── img/                           # Images & icons
│
├── 🗂️ templates/                      # HTML templates
│   ├── base.html                      # Base layout (header, footer, nav)
│   ├── index.html                     # Landing page
│   ├── dashboard.html                 # Main dashboard
│   ├── result.html                    # Analysis results page
│   ├── automation.html                # Automation queue page
│   ├── plans.html                     # Pricing page
│   └── _optimizer_form.html           # Reusable form component
│
├── 🗂️ utils/                          # Utility functions
│   ├── __init__.py
│   ├── helpers.py                     # Common helper functions
│   └── logger.py                      # Logging setup
│
└── 📄 .gitignore                      # Git ignore rules

🔄 Data Flow - 

User Input (Resume + JD)
    ↓
Resume Parser → Extract text
    ↓
Job Matcher → Calculate match score
    ↓
Resume Reconstructor → Optimize resume
Cover Letter Generator → Create letter
    ↓
Save to Database + data/output/
    ↓
Display Results → Download or Automate
    ↓
Job Scraper → Find matching jobs
Application Assistant → Build automation queues
    ↓
LinkedIn/Naukri Bot → Apply to jobs


📂 Key Files
Entry Points
app.py - Flask development server
wsgi.py - Production WSGI server (Heroku, Render)
Core Features
resume_optimizer/ - Resume-to-JD matching & optimization
automation/ - Job board scraping & automation
database.py - User data persistence
plans.py - Plan-based usage limits
Frontend
dashboard.html - Main user interface
styles.css - Styling
app.js - Client-side interactions
Configuration
.env - API keys (OpenAI, LinkedIn creds, etc.)
requirements.txt - Python dependencies

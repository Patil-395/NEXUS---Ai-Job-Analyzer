# Publish Checklist

## Required Environment Variables

- `SECRET_KEY`: strong random string for Flask sessions.
- `OPENAI_API_KEY`: enables AI resume reconstruction and cover letters.
- `OPENAI_MODEL`: default `gpt-4o-mini`.
- `DATABASE_PATH`: SQLite file path or mounted disk path.
- `PORT`: provided by most hosting platforms.

## Render Deployment

1. Push this project to GitHub.
2. In Render, create a new Blueprint and select this repository.
3. Render will read `render.yaml`.
4. Add `OPENAI_API_KEY` in the service environment.
5. Add a persistent disk or migrate to Postgres before handling real user data.

## Production Notes

- Use Waitress or another WSGI server, not Flask debug server.
- Keep `config/.env` private.
- Replace the demo profile system with real authentication before public launch.
- Keep job-board submissions human-confirmed unless each site account and policy explicitly allows automated submissions.
- Add payment processing before treating plan selection as real billing.

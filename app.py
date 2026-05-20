from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from automation.application_assistant import ApplicationAssistant
from business.company_profiles import all_company_profiles, build_company_context, get_company_profile
from business.plans import all_plans, get_plan
from resume_optimizer.cover_letter_generator import CoverLetterGenerator
from resume_optimizer.ats_advisor import build_ats_advice
from resume_optimizer.job_matcher import JobMatcher
from resume_optimizer.resume_parser import ResumeParser
from resume_optimizer.resume_reconstructor import ResumeReconstructor
from storage.database import (
    can_use_automation,
    can_use_optimization,
    decode_keywords,
    get_analysis,
    get_dashboard_analytics,
    get_profile,
    get_recent_analyses,
    get_recent_automation_runs,
    get_usage,
    increment_usage,
    init_db,
    save_analysis,
    save_automation_run,
    set_plan,
)
from storage.export import (
    export_to_excel,
    generate_company_breakdown_chart,
    generate_match_score_chart,
    generate_usage_trend_chart,
)
from utils.helpers import ensure_data_dirs, load_project_env


PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "app.db"
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def create_app() -> Flask:
    global DB_PATH

    load_project_env(PROJECT_ROOT)
    DB_PATH = Path(os.getenv("DATABASE_PATH", str(PROJECT_ROOT / "data" / "app.db")))
    ensure_data_dirs(PROJECT_ROOT)
    init_db(DB_PATH)

    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "ai-job-analyzer-local-dev")
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

    @app.context_processor
    def inject_business_context() -> dict[str, object]:
        profile = get_profile(DB_PATH)
        active_plan = get_plan(profile["plan_id"])
        usage = get_usage(DB_PATH)
        return {
            "plans": all_plans(),
            "company_profiles": all_company_profiles(),
            "active_plan": active_plan,
            "profile": profile,
            "usage": usage,
            "now": datetime.now(),
        }

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            recent_analyses=get_recent_analyses(DB_PATH),
            recent_runs=get_recent_automation_runs(DB_PATH, limit=3),
        )

    @app.get("/plans")
    def plans():
        return render_template("plans.html")

    @app.post("/plans/select/<plan_id>")
    def select_plan(plan_id: str):
        plan = get_plan(plan_id)
        set_plan(DB_PATH, plan.id)
        flash(f"{plan.name} plan selected for this local demo.", "success")
        return redirect(request.referrer or url_for("index"))

    @app.get("/dashboard")
    def dashboard():
        return render_template(
            "dashboard.html",
            recent_analyses=get_recent_analyses(DB_PATH, limit=10),
            analytics=get_dashboard_analytics(DB_PATH),
        )

    @app.post("/analyze")
    def analyze():
        profile = get_profile(DB_PATH)
        plan = get_plan(profile["plan_id"])
        if not can_use_optimization(DB_PATH, plan):
            flash(f"You have reached the {plan.name} monthly optimization limit.", "warning")
            return redirect(url_for("plans"))

        role_title = request.form.get("role_title", "").strip() or "Target Role"
        target_company = request.form.get("target_company", "general").strip() or "general"
        try:
            resume_path = _save_resume_input(request)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        jd_path = _save_job_description(request, role_title)

        if resume_path is None or jd_path is None:
            flash("Add a resume and job description before running the optimizer.", "error")
            return redirect(url_for("dashboard"))

        parser = ResumeParser()
        try:
            resume_text = parser.parse(resume_path)
        except RuntimeError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        job_description = jd_path.read_text(encoding="utf-8")
        company_context = build_company_context(target_company)
        enriched_job_description = job_description + company_context

        matcher = JobMatcher()
        match_result = matcher.match(resume_text, enriched_job_description)

        optimized_resume = ResumeReconstructor().optimize(resume_text, enriched_job_description, match_result)
        cover_letter = CoverLetterGenerator().generate(resume_text, enriched_job_description, match_result)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = PROJECT_ROOT / "data" / "output"
        safe_role = secure_filename(role_title.lower().replace(" ", "_")) or "target_role"
        optimized_path = output_dir / f"{timestamp}_{safe_role}_optimized_resume.md"
        cover_path = output_dir / f"{timestamp}_{safe_role}_cover_letter.md"
        optimized_path.write_text(optimized_resume, encoding="utf-8")
        cover_path.write_text(cover_letter, encoding="utf-8")

        analysis_id = save_analysis(
            DB_PATH,
            {
                "role_title": role_title,
                "target_company": target_company,
                "match_score": match_result.score,
                "resume_path": str(resume_path),
                "jd_path": str(jd_path),
                "optimized_resume_path": str(optimized_path),
                "cover_letter_path": str(cover_path),
                "matched_keywords": match_result.matched_keywords,
                "missing_keywords": match_result.missing_keywords,
                "plan_id": plan.id,
            },
        )
        increment_usage(DB_PATH, "optimizations")
        flash("Resume analysis complete. Your application packet is ready.", "success")
        return redirect(url_for("result", analysis_id=analysis_id))

    @app.get("/result/<int:analysis_id>")
    def result(analysis_id: int):
        analysis = get_analysis(DB_PATH, analysis_id)
        if analysis is None:
            flash("Analysis not found.", "error")
            return redirect(url_for("dashboard"))
        optimized_resume = Path(analysis["optimized_resume_path"]).read_text(encoding="utf-8")
        cover_letter = Path(analysis["cover_letter_path"]).read_text(encoding="utf-8")
        return render_template(
            "result.html",
            analysis=analysis,
            company_profile=get_company_profile(analysis["target_company"]),
            ats_advice=build_ats_advice_from_keywords(analysis),
            matched_keywords=decode_keywords(analysis, "matched_keywords"),
            missing_keywords=decode_keywords(analysis, "missing_keywords"),
            optimized_resume=optimized_resume,
            cover_letter=cover_letter,
        )

    @app.get("/download/<kind>/<int:analysis_id>")
    def download(kind: str, analysis_id: int):
        analysis = get_analysis(DB_PATH, analysis_id)
        if analysis is None:
            flash("Analysis not found.", "error")
            return redirect(url_for("dashboard"))
        field = "optimized_resume_path" if kind == "resume" else "cover_letter_path"
        path = Path(analysis[field])
        return send_file(path, as_attachment=True, download_name=path.name)

    @app.get("/automation")
    def automation():
        return render_template("automation.html", runs=get_recent_automation_runs(DB_PATH))

    @app.post("/automation/run")
    def run_automation():
        profile = get_profile(DB_PATH)
        plan = get_plan(profile["plan_id"])
        if not can_use_automation(DB_PATH, plan):
            flash(f"You have reached the {plan.name} monthly automation limit.", "warning")
            return redirect(url_for("plans"))

        platform = request.form.get("platform", "linkedin")
        keywords = request.form.get("keywords", "").strip()
        location = request.form.get("location", "").strip()
        if not keywords:
            flash("Add target keywords before preparing automation.", "error")
            return redirect(url_for("automation"))

        draft = ApplicationAssistant().build(platform, keywords, location)
        save_automation_run(
            DB_PATH,
            {
                "platform": draft.platform,
                "keywords": draft.keywords,
                "location": draft.location,
                "plan_id": plan.id,
                "search_url": draft.search_url,
                "status": "Ready for review",
                "note": draft.note,
            },
        )
        increment_usage(DB_PATH, "automations")
        flash("Automation run prepared. Open the search link and review each application.", "success")
        return redirect(url_for("automation"))

    @app.get("/health")
    def health():
        return {"status": "ok", "app": "Ai Job Analyzer"}

    @app.get("/export/excel")
    def export_excel():
        try:
            path = export_to_excel(DB_PATH)
            return send_file(path, as_attachment=True)
        except Exception as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))

    @app.get("/export/chart/match-scores")
    def chart_match_scores():
        try:
            path = generate_match_score_chart(DB_PATH)
            return send_file(path, mimetype="image/png")
        except Exception as exc:
            return str(exc), 400

    @app.get("/export/chart/company-breakdown")
    def chart_company_breakdown():
        try:
            path = generate_company_breakdown_chart(DB_PATH)
            return send_file(path, mimetype="image/png")
        except Exception as exc:
            return str(exc), 400

    @app.get("/export/chart/usage-trend")
    def chart_usage_trend():
        try:
            from flask import Response
            data = generate_usage_trend_chart(DB_PATH)
            return Response(data, mimetype="image/png")
        except Exception as exc:
            return str(exc), 400

    return app


def _save_resume_input(request_obj) -> Path | None:
    upload = request_obj.files.get("resume_file")
    resume_text = request_obj.form.get("resume_text", "").strip()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    resume_dir = PROJECT_ROOT / "data" / "resumes"

    if upload and upload.filename:
        filename = secure_filename(upload.filename)
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_RESUME_EXTENSIONS:
            raise ValueError("Unsupported resume file type.")
        path = resume_dir / f"{timestamp}_{filename}"
        upload.save(path)
        return path

    if resume_text:
        path = resume_dir / f"{timestamp}_pasted_resume.txt"
        path.write_text(resume_text, encoding="utf-8")
        return path

    return None


def _save_job_description(request_obj, role_title: str) -> Path | None:
    jd_text = request_obj.form.get("job_description", "").strip()
    if not jd_text:
        return None
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_role = secure_filename(role_title.lower().replace(" ", "_")) or "target_role"
    path = PROJECT_ROOT / "data" / "job_descriptions" / f"{timestamp}_{safe_role}.txt"
    path.write_text(jd_text, encoding="utf-8")
    return path


def build_ats_advice_from_keywords(analysis):
    from resume_optimizer.job_matcher import MatchResult

    return build_ats_advice(
        MatchResult(
            score=analysis["match_score"],
            matched_keywords=decode_keywords(analysis, "matched_keywords"),
            missing_keywords=decode_keywords(analysis, "missing_keywords"),
        )
    )


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    host = os.getenv("HOST", "127.0.0.1")
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", host=host, port=port)

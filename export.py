from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

from storage.database import get_recent_analyses, get_recent_automation_runs, get_usage


def export_to_excel(db_path: Path, output_path: Path | None = None) -> Path:
    analyses = get_recent_analyses(db_path, limit=1000)
    automation_runs = get_recent_automation_runs(db_path, limit=500)

    analyses_data = []
    for a in analyses:
        analyses_data.append({
            'id': a['id'],
            'created_at': a['created_at'],
            'role_title': a['role_title'],
            'target_company': a['target_company'],
            'match_score': a['match_score'],
            'plan_id': a['plan_id'],
        })

    runs_data = []
    for r in automation_runs:
        runs_data.append({
            'id': r['id'],
            'created_at': r['created_at'],
            'platform': r['platform'],
            'keywords': r['keywords'],
            'location': r['location'],
            'status': r['status'],
        })

    usage = get_usage(db_path)
    usage_data = {
        'month': usage.month,
        'optimizations': usage.optimizations,
        'automations': usage.automations,
    }

    output_path = output_path or db_path.parent / 'exports' / 'job_analyzer_data.xlsx'
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        if analyses_data:
            pd.DataFrame(analyses_data).to_excel(writer, sheet_name='Analyses', index=False)
        if runs_data:
            pd.DataFrame(runs_data).to_excel(writer, sheet_name='Automation Runs', index=False)
        pd.DataFrame([usage_data]).to_excel(writer, sheet_name='Usage', index=False)

    return output_path


def generate_match_score_chart(db_path: Path, output_path: Path | None = None) -> Path:
    analyses = get_recent_analyses(db_path, limit=50)
    if not analyses:
        raise ValueError("No analyses data available for chart")

    data = [(a['role_title'], a['match_score'], a['created_at']) for a in analyses]
    df = pd.DataFrame(data, columns=['role_title', 'match_score', 'created_at'])
    df['created_at'] = pd.to_datetime(df['created_at'])
    df = df.sort_values('created_at')

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(df['role_title'], df['match_score'], color='steelblue')
    ax.set_xlabel('Match Score')
    ax.set_ylabel('Role Title')
    ax.set_title('Match Scores by Role')
    plt.tight_layout()

    output_path = output_path or db_path.parent / 'exports' / 'match_scores.png'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, format='png')
    plt.close(fig)

    return output_path


def generate_company_breakdown_chart(db_path: Path, output_path: Path | None = None) -> Path:
    from collections import Counter
    analyses = get_recent_analyses(db_path, limit=100)
    if not analyses:
        raise ValueError("No analyses data available for chart")

    companies = Counter(a['target_company'] or 'general' for a in analyses)
    if not companies:
        raise ValueError("No company data available for chart")

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.pie(companies.values(), labels=list(companies.keys()), autopct='%1.1f%%', startangle=90)
    ax.set_title('Applications by Company')
    plt.tight_layout()

    output_path = output_path or db_path.parent / 'exports' / 'company_breakdown.png'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, format='png')
    plt.close(fig)

    return output_path


def generate_usage_trend_chart(db_path: Path, output_path: Path | None = None) -> bytes:
    from collections import defaultdict
    analyses = get_recent_analyses(db_path, limit=100)

    monthly = defaultdict(lambda: {'optimizations': 0, 'automations': 0})
    for a in analyses:
        month = a['created_at'][:7]
        monthly[month]['optimizations'] += 1

    runs = get_recent_automation_runs(db_path, limit=100)
    for r in runs:
        month = r['created_at'][:7]
        monthly[month]['automations'] += 1

    if not monthly:
        raise ValueError("No data available for usage trend chart")

    months = sorted(monthly.keys())
    opts = [monthly[m]['optimizations'] for m in months]
    autos = [monthly[m]['automations'] for m in months]

    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(months))
    ax.bar(x, opts, label='Optimizations', color='steelblue', width=0.4, align='edge')
    ax.bar([i + 0.4 for i in x], autos, label='Automations', color='coral', width=0.4, align='edge')
    ax.set_xticks([i + 0.2 for i in x])
    ax.set_xticklabels(months, rotation=45)
    ax.set_xlabel('Month')
    ax.set_ylabel('Count')
    ax.set_title('Monthly Usage Trend')
    ax.legend()
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, dpi=150, format='png')
    plt.close(fig)
    buf.seek(0)
    return buf.read()
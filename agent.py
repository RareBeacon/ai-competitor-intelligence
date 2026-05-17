"""
Competitor Intelligence Agent
================================
Monitors competitor websites, social media, and news daily.
Detects pricing changes, new features, job postings (signals of strategy),
and sends a formatted digest to Slack every morning.

Real-world use: Product teams, founders, marketers at any company.
"""

import os, json, hashlib
from datetime import datetime
from openai import OpenAI
import requests

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
SERPER_KEY    = os.getenv("SERPER_API_KEY")
SLACK_WEBHOOK = os.getenv("SLACK_WEBHOOK_URL")


# ── COMPETITOR CONFIG ─────────────────────────────────────────────────────────

COMPETITORS = [
    {
        "name": "Competitor A",
        "website": "https://competitora.com",
        "twitter": "@competitora",
        "monitor": ["pricing page", "product updates", "new features", "partnerships"],
    },
    {
        "name": "Competitor B",
        "website": "https://competitorb.io",
        "twitter": "@competitorb",
        "monitor": ["funding", "hiring", "product launches", "enterprise moves"],
    },
    {
        "name": "Competitor C",
        "website": "https://competitorc.com",
        "twitter": "@competitorc",
        "monitor": ["pricing changes", "churn signals", "customer complaints"],
    },
]

YOUR_COMPANY = {
    "name": "YourProduct",
    "positioning": "AI-powered automation for SMBs",
    "strengths": ["ease of use", "pricing", "customer support"],
    "key_differentiators": ["no-code setup", "24/7 AI support bot", "30-day free trial"],
}


# ── DATA COLLECTOR ────────────────────────────────────────────────────────────

def search_competitor_news(competitor: dict) -> list[dict]:
    """Searches for recent competitor news, product updates, and signals."""
    today = datetime.now().strftime("%Y-%m-%d")
    queries = [
        f'{competitor["name"]} news {datetime.now().strftime("%B %Y")}',
        f'{competitor["name"]} product update feature release',
        f'{competitor["name"]} pricing change',
        f'{competitor["name"]} funding announcement',
        f'{competitor["name"]} hiring site:linkedin.com',
        f'"{competitor["name"]}" review complaint OR praise',
    ]

    all_results = []
    for query in queries[:4]:  # Limit API calls
        r = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
            json={"q": query, "num": 5, "tbs": "qdr:w"},  # Past week
        )
        if r.ok:
            items = r.json().get("organic", [])
            all_results.extend([{
                "title":   i.get("title", ""),
                "snippet": i.get("snippet", ""),
                "url":     i.get("link", ""),
                "date":    i.get("date", ""),
            } for i in items[:3]])

    return all_results


def search_job_postings(competitor: dict) -> list[str]:
    """
    Monitors competitor hiring as a strategy signal.
    (Hiring ML engineers? They're building AI features.)
    """
    r = requests.post(
        "https://google.serper.dev/search",
        headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
        json={"q": f'{competitor["name"]} hiring jobs 2024 site:linkedin.com OR site:greenhouse.io', "num": 5},
    )
    if not r.ok:
        return []

    job_titles = []
    for item in r.json().get("organic", [])[:5]:
        snippet = item.get("snippet", "") + " " + item.get("title", "")
        if any(word in snippet.lower() for word in ["engineer", "designer", "manager", "sales", "marketing"]):
            job_titles.append(item.get("title", ""))
    return job_titles[:5]


# ── ANALYSIS AGENT ────────────────────────────────────────────────────────────

def analyze_competitor_intelligence(competitor: dict, news: list[dict], jobs: list[str]) -> dict:
    """Uses GPT-4o to extract insights and strategic implications."""

    news_text = "\n".join([
        f"- {item['title']}: {item['snippet'][:100]}"
        for item in news[:10]
    ])
    jobs_text = "\n".join(jobs[:5]) if jobs else "No recent job postings found"

    prompt = f"""
You are a competitive intelligence analyst. Analyze this information about {competitor['name']}.

OUR COMPANY:
{json.dumps(YOUR_COMPANY, indent=2)}

COMPETITOR: {competitor['name']}
Things to monitor: {', '.join(competitor['monitor'])}

RECENT NEWS & MENTIONS:
{news_text}

RECENT JOB POSTINGS:
{jobs_text}

Analyze and return JSON:
{{
  "headline": "One-sentence summary of the most important thing happening with this competitor",
  "key_findings": [
    {{"finding": "", "signal_type": "product/pricing/hiring/funding/marketing/customer", "importance": "high/medium/low"}}
  ],
  "strategic_implications": ["implication for us 1", "implication 2"],
  "threats": ["threat to our business", ...],
  "opportunities": ["opportunity we should seize", ...],
  "recommended_actions": ["specific action we should take", ...],
  "overall_threat_level": "low/medium/high/critical",
  "nothing_notable": true/false
}}
"""
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        max_tokens=800,
    )
    return json.loads(response.choices[0].message.content)


# ── DIGEST COMPOSER ───────────────────────────────────────────────────────────

def compose_daily_digest(all_intel: list[dict]) -> str:
    """Synthesizes all competitor intelligence into an executive digest."""
    intel_summary = json.dumps(all_intel, indent=2)

    prompt = f"""
You are writing the daily competitive intelligence briefing for the CEO.
Based on this week's competitor monitoring data, write a concise executive digest.

Data:
{intel_summary[:3000]}

Write in this format:
🎯 COMPETITIVE INTELLIGENCE DIGEST — [DATE]

EXECUTIVE SUMMARY (2-3 sentences of what matters most today)

TOP THREATS THIS WEEK
1. [Threat + which competitor + recommended response]
2. ...

TOP OPPORTUNITIES
1. [Opportunity we should act on]
2. ...

KEY ACTIONS THIS WEEK
□ [Specific, actionable task]
□ ...

COMPETITOR SNAPSHOTS
[Competitor A]: [1-line status]
[Competitor B]: [1-line status]
[Competitor C]: [1-line status]

Keep the whole thing under 350 words. Be specific, not vague.
"""
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=600,
    )
    return response.choices[0].message.content


# ── DELIVERY ──────────────────────────────────────────────────────────────────

def send_digest_to_slack(digest: str, all_intel: list[dict]):
    """Sends the digest to Slack with color-coded threat levels."""
    if not SLACK_WEBHOOK:
        print("⚠️  No Slack webhook configured. Set SLACK_WEBHOOK_URL.")
        return

    # Find highest threat level
    threat_levels = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    max_threat = max(
        [threat_levels.get(c.get("overall_threat_level", "low"), 1) for c in all_intel],
        default=1
    )
    color = {"1": "#36a64f", "2": "#ffa500", "3": "#ff4444", "4": "#8b0000"}.get(str(max_threat), "#36a64f")

    payload = {
        "attachments": [{
            "color": color,
            "title": f"🕵️ Daily Competitor Intel — {datetime.now().strftime('%B %d, %Y')}",
            "text": digest[:2800],
            "footer": "Competitor Intelligence Agent | Runs daily at 7 AM",
        }]
    }

    r = requests.post(SLACK_WEBHOOK, json=payload)
    if r.ok:
        print("✅ Digest sent to Slack")
    else:
        print(f"❌ Slack error: {r.text}")


# ── CACHE (prevent duplicate alerts) ──────────────────────────────────────────

def load_seen_hashes() -> set:
    try:
        with open(".intel_cache.json") as f:
            return set(json.load(f))
    except FileNotFoundError:
        return set()

def save_seen_hashes(hashes: set):
    with open(".intel_cache.json", "w") as f:
        json.dump(list(hashes), f)

def is_new_finding(text: str, seen: set) -> bool:
    h = hashlib.md5(text[:100].encode()).hexdigest()
    return h not in seen


# ── ORCHESTRATOR ──────────────────────────────────────────────────────────────

def run_intelligence_sweep(send_to_slack: bool = False) -> dict:
    """Full daily sweep: collect → analyze → digest → deliver."""
    print(f"\n🕵️  Starting competitor intelligence sweep — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    seen_hashes = load_seen_hashes()
    all_intel = []

    for competitor in COMPETITORS:
        print(f"  Monitoring: {competitor['name']}...")

        news = search_competitor_news(competitor)
        jobs = search_job_postings(competitor)
        intel = analyze_competitor_intelligence(competitor, news, jobs)

        intel["competitor"] = competitor["name"]
        all_intel.append(intel)

        threat = intel.get("overall_threat_level", "low")
        headline = intel.get("headline", "Nothing notable")
        print(f"    Threat: {threat.upper()} | {headline[:70]}")

    print("\n📝 Composing digest...")
    digest = compose_daily_digest(all_intel)

    # Save results
    output = {
        "date":         datetime.now().isoformat(),
        "competitors":  all_intel,
        "digest":       digest,
    }
    filename = f"intel_{datetime.now().strftime('%Y%m%d')}.json"
    with open(filename, "w") as f:
        json.dump(output, f, indent=2)

    print("\n" + "═" * 60)
    print(digest)

    if send_to_slack:
        send_digest_to_slack(digest, all_intel)

    print(f"\n✅ Intelligence sweep complete. Saved to {filename}")
    return output


if __name__ == "__main__":
    run_intelligence_sweep(send_to_slack=False)

# 🕵️ Competitor Intelligence Agent

> Monitors your competitors daily — news, product updates, job postings, pricing changes — and delivers a strategic digest to Slack every morning with actionable recommendations.

## What It Does
Runs every day. Scrapes competitor news, analyzes their hiring patterns (a signal of strategy), detects pricing changes, and generates an executive-level briefing with threat assessment and recommended actions.

**Pipeline:** `Competitor Config → News Scrape → Job Posting Analysis → GPT-4o Intelligence Analysis → Digest Synthesis → Slack Delivery`

## Real-World Impact
- Stay ahead of competitor moves before they reach your customers
- Hiring signals reveal upcoming product launches weeks in advance
- Daily digest replaces hours of manual monitoring

## Tech Stack
| Tool | Role |
|------|------|
| Serper API | Real-time competitor web/news search |
| OpenAI GPT-4o | Strategic intelligence analysis |
| Slack Webhooks | Morning digest delivery |

## Setup
```bash
pip install openai requests
export OPENAI_API_KEY=your_key
export SERPER_API_KEY=your_key
export SLACK_WEBHOOK_URL=your_webhook  # optional

python agent.py
```

## Intelligence Output
- **Threat level**: low / medium / high / critical per competitor
- **Key findings**: product / pricing / hiring / funding signals
- **Strategic implications**: what their moves mean for your business
- **Recommended actions**: specific things you should do this week

## Caching
Seen findings are cached to avoid duplicate alerts. Only new developments trigger notifications.

---
**Built by Philip** | AI Agents & Automation Specialist

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
from bs4 import BeautifulSoup
from google import genai
from google.genai import types

IST = timezone(timedelta(hours=5, minutes=30))
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
NEWS_FILE = DATA_DIR / "news.json"
GLOSSARY_LOG_FILE = DATA_DIR / "recent_glossary.json"

RSS_FEEDS = {
    "Cryptocurrency": [
        "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "https://cointelegraph.com/rss",
        "https://decrypt.co/feed",
    ],
    "Blockchain": [
        "https://www.chainalysis.com/blog/feed/",
        "https://blog.chain.link/rss/",
        "https://news.google.com/rss/search?q=blockchain+OR+stablecoin+OR+on-chain+forensics&hl=en-IN&gl=IN&ceid=IN:en",
    ],
    "Technology": [
        "https://techcrunch.com/feed/",
        "https://arstechnica.com/feed/",
        "https://www.wired.com/feed/rss",
    ],
    "Innovation": [
        "https://www.technologyreview.com/feed/",
        "https://venturebeat.com/category/ai/feed/",
        "https://news.google.com/rss/search?q=AI+innovation+OR+deep+tech+breakthrough&hl=en-IN&gl=IN&ceid=IN:en",
    ],
    "Law Enforcement": [
        "https://news.google.com/rss/search?q=cyber+crime+police+arrest+India+OR+CBI+OR+CERT-In&hl=en-IN&gl=IN&ceid=IN:en",
        "https://news.google.com/rss/search?q=cybercrime+law+enforcement+Europol+OR+FBI+OR+Interpol&hl=en-IN&gl=IN&ceid=IN:en",
    ],
    "Hacking": [
        "https://feeds.feedburner.com/TheHackersNews",
        "https://www.bleepingcomputer.com/feed/",
        "https://krebsonsecurity.com/feed/",
    ],
    "Quantum Computing": [
        "https://thequantuminsider.com/feed/",
        "https://quantumcomputingreport.com/feed/",
        "https://news.google.com/rss/search?q=quantum+computing+OR+post-quantum+cryptography&hl=en-IN&gl=IN&ceid=IN:en",
    ],
    "Tech Launches": [
        "https://www.theverge.com/rss/index.xml",
        "https://www.gadgets360.com/rss/news",
        "https://news.google.com/rss/search?q=new+AI+OR+tech+product+launch+India+global&hl=en-IN&gl=IN&ceid=IN:en",
    ],
}


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text)[:400]


def fetch_candidates(max_per_topic: int = 25) -> dict[str, list[dict]]:
    candidates: dict[str, list[dict]] = {}
    for topic, urls in RSS_FEEDS.items():
        seen_titles: set[str] = set()
        items: list[dict] = []
        for url in urls:
            try:
                parsed = feedparser.parse(url)
                source_title = parsed.feed.get("title", "News")
                for entry in parsed.entries[:15]:
                    title = (entry.get("title") or "").strip()
                    link = (entry.get("link") or "").strip()
                    if not title or not link:
                        continue
                    norm = title.lower()
                    if norm in seen_titles:
                        continue
                    seen_titles.add(norm)
                    summary = clean_html(entry.get("summary") or entry.get("description") or "")
                    pub = entry.get("published") or entry.get("updated") or ""
                    items.append(
                        {
                            "title": title,
                            "url": link,
                            "source": source_title[:40],
                            "published": pub[:30],
                            "snippet": summary,
                        }
                    )
            except Exception as exc:
                print(f"[warn] Failed feed {url}: {exc}")
        candidates[topic] = items[:max_per_topic]
    return candidates


def load_recent_glossary(days: int = 30) -> list[dict]:
    if not GLOSSARY_LOG_FILE.exists():
        return []
    try:
        data = json.loads(GLOSSARY_LOG_FILE.read_text(encoding="utf-8"))
        cutoff = (datetime.now(IST) - timedelta(days=days)).strftime("%Y-%m-%d")
        return [row for row in data if row.get("date", "") >= cutoff]
    except Exception:
        return []


def curate_with_gemini(
    candidates: dict[str, list[dict]],
    recent_terms: list[str],
    today_label: str,
) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are a senior cyber-intelligence analyst preparing a 7:30 AM daily briefing for an Indian Cyber Crime Branch police officer.
Date: {today_label}

Below are raw RSS candidates grouped into 8 topics:
{json.dumps(candidates, ensure_ascii=False)}

RECENTLY EXPLAINED TERMS (DO NOT REPEAT THESE IN THE GLOSSARY):
{json.dumps(recent_terms, ensure_ascii=False)}

TASK:
1. For EACH of the 8 topics, select the TOP 10 most important, distinct stories (80 stories total if enough candidates exist; never invent stories or URLs—use ONLY the provided candidate URLs and titles). Deduplicate across overlapping topics (e.g., Crypto vs Blockchain, Tech vs Innovation vs Launches). Prioritize Indian law enforcement, CERT-In, crypto tracing, active exploits, and high-impact tech/policy shifts.
2. For each selected story, output:
   - id: unique slug (e.g., "crypto-1")
   - topic: exact topic name from the 8 topics
   - headline: crisp, clear headline
   - summary: ~50-65 word plain-English summary grounded in the candidate snippet
   - cyberAngle: 1-2 sentences explaining how this is useful to an Indian Cyber Crime Branch officer (e.g., crypto tracing, mule accounts, CVEs, OSINT, or public awareness talks)
   - jargon: 1 to 2 genuinely technical terms/mechanisms from the article (e.g., "HTTP.sys Out-of-Bounds Read", "UTXO Consolidation", "TRC-20 Rails", "Prompt Injection", "ESXi Hypervisor"). STRICTLY SKIP easy/self-explanatory terms (e.g., "dormant wallet", "brand spoofing", "audit trail") AND SKIP every term in RECENTLY EXPLAINED TERMS. Each item has {{"term": "...", "plain": "1-2 sentence plain-English explanation for a non-tech reader"}}.
   - source: short publisher name
   - date: "{today_label}"
   - url: exact URL from the candidate
3. Create "executiveBrief": an array of 3-4 concise items ({{"label": "...", "text": "..."}}) summarizing today's highest-priority Cyber Crime takeaways across all stories.
4. Create "coreConcepts": an array of 8 plain-English big-picture explainers (one per topic) with {{"topic": "...", "title": "...", "crux": "2-3 sentence simple explanation of how the underlying technology works", "whyItMatters": "1 sentence linking it to today's news"}}.

Return ONLY valid JSON matching this exact top-level schema:
{{
  "generatedAt": "{today_label}",
  "executiveBrief": [...],
  "coreConcepts": [...],
  "items": [...]
}}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    return json.loads(response.text)


def main() -> None:
    now_ist = datetime.now(IST)
    today_label = now_ist.strftime("%d %b %Y")
    today_iso = now_ist.strftime("%Y-%m-%d")

    print(f"Fetching RSS candidates for {today_label}...")
    candidates = fetch_candidates(max_per_topic=25)
    recent_log = load_recent_glossary(days=30)
    recent_terms = sorted({row["term"] for row in recent_log if row.get("term")})

    print(f"Curating with Gemini (skipping {len(recent_terms)} recently explained terms)...")
    curated = curate_with_gemini(candidates, recent_terms, today_label)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    NEWS_FILE.write_text(json.dumps(curated, indent=2, ensure_ascii=False), encoding="utf-8")

    # Update rolling 30-day glossary log
    new_terms = []
    for item in curated.get("items", []):
        for j in item.get("jargon", []):
            term = (j.get("term") or "").strip()
            if term and term not in recent_terms:
                new_terms.append({"term": term, "date": today_iso})
                recent_terms.append(term)

    updated_log = recent_log + new_terms
    GLOSSARY_LOG_FILE.write_text(json.dumps(updated_log, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done! Saved {len(curated.get('items', []))} stories and {len(new_terms)} new glossary terms.")


if __name__ == "__main__":
    main()

import argparse
import csv
import json
import os
import time

from agent.utils import (
    normalize_url,
    fetch_html,
    fetch_html_playwright,
    clean_text,
    select_evidence_urls,
    find_documentation_candidates,
    detect_auth_methods,
    detect_api_surface,
    detect_self_serve,
    detect_buildability,
    is_docs_url,
)

APP_DESCRIPTIONS = {
    "Salesforce": "Cloud CRM and enterprise sales platform",
    "HubSpot": "CRM with marketing automation and customer service tools",
    "Pipedrive": "Sales pipeline management and CRM tool",
    "Attio": "Modern CRM for revenue teams",
    "Twenty": "Open-source CRM built for customization",
    "Podio": "Workflow and project collaboration platform",
    "Zoho CRM": "CRM with sales, marketing, and support modules",
    "Close": "Sales CRM platform for closers",
    "Copper": "CRM for Google Workspace users",
    "DealCloud": "Alternative asset management and deal tracking",
    "Zendesk": "Customer support and engagement platform",
    "Intercom": "Customer communication and support messaging",
    "Freshdesk": "Helpdesk and customer support software",
    "Front": "Email collaboration and team communication",
    "Pylon": "AI-powered customer support platform",
    "LiveAgent": "Live chat and helpdesk software",
    "Plain": "Customer support and messaging platform",
    "Help Scout": "Help desk and customer service platform",
    "Gorgias": "Helpdesk for ecommerce and messaging",
    "Gladly": "AI-powered customer support and CRM",
    "Slack": "Team messaging and communication platform",
    "Twilio": "SMS, voice, and communication APIs",
    "Zoho Cliq": "Team chat and collaboration tool",
    "Lark": "Enterprise chat and collaboration platform",
    "Pumble": "Business messaging and team chat",
    "Discord": "Community and team communication server",
    "Telegram": "Instant messaging and bot API platform",
    "WhatsApp Business": "Business messaging and commerce API",
    "Aircall": "Voice and messaging for business",
    "Vonage": "Communication APIs for voice, SMS, and video",
    "Google Ads": "Google's advertising platform",
    "Meta Ads": "Facebook and Instagram advertising platform",
    "LinkedIn Ads": "LinkedIn sponsored content advertising",
    "GoHighLevel": "All-in-one marketing and sales platform",
    "Mailchimp": "Email marketing and automation platform",
    "Klaviyo": "Email and SMS marketing for ecommerce",
    "systeme.io": "Sales funnel and automation builder",
    "Pinterest": "Visual discovery and shopping platform",
    "Threads": "Text-based social media by Meta",
    "SendGrid": "Email delivery and transactional API",
    "Shopify": "Ecommerce platform and storefront builder",
    "WooCommerce": "Open-source ecommerce plugin for WordPress",
    "BigCommerce": "Enterprise ecommerce platform",
    "Salesforce Commerce Cloud": "Enterprise commerce and CX solution",
    "Magento": "Adobe Commerce platform for ecommerce",
    "Squarespace": "Website and ecommerce builder",
    "Ecwid": "Ecommerce shopping cart builder",
    "Gumroad": "Creator economy and digital product platform",
    "Amazon Selling Partner": "Seller API for Amazon marketplace",
    "fanbasis": "Ecommerce platform for creators",
    "DataForSEO": "SEO and content data platform",
    "SE Ranking": "SEO and keyword research tool",
    "Ahrefs": "SEO and backlink analysis platform",
    "MrScraper": "Web scraping and data extraction tool",
    "Apify": "Web scraping and automation platform",
    "Firecrawl": "Smart web scraping tool",
    "Bright Data": "Web data collection and proxy platform",
    "Sherlock": "Social media username search tool",
    "Waterfall.io": "Contact and company intelligence API",
    "Clay": "Data enrichment and automation platform",
    "GitHub": "Code repository and collaboration platform",
    "Vercel": "Frontend hosting and deployment platform",
    "Netlify": "Frontend hosting and CI/CD platform",
    "Cloudflare": "CDN and web performance platform",
    "Supabase": "Open-source Firebase alternative with PostgreSQL",
    "Neo4j": "Graph database platform",
    "Snowflake": "Cloud data warehouse platform",
    "MongoDB Atlas": "Cloud MongoDB database service",
    "Datadog": "Monitoring and observability platform",
    "Sentry": "Error tracking and performance monitoring",
    "Notion": "All-in-one workspace and note-taking tool",
    "Airtable": "Spreadsheet database and automation tool",
    "Linear": "Issue tracking and project management",
    "Jira": "Issue tracking and agile project management",
    "Asana": "Work management and project planning tool",
    "Monday.com": "Work OS and project management platform",
    "ClickUp": "All-in-one work management platform",
    "Coda": "Docs, spreadsheets and apps combined",
    "Smartsheet": "Work management and collaboration platform",
    "Harvest": "Time tracking and project management software",
    "Stripe": "Payment processing and billing platform",
    "Plaid": "Financial connectivity and banking APIs",
    "Binance": "Cryptocurrency exchange and trading platform",
    "Paygent Connect": "Payment gateway and processing",
    "iPayX": "AI-powered payment and fintech platform",
    "QuickBooks": "Accounting and financial management software",
    "Xero": "Cloud accounting software",
    "Brex": "Business credit card and fintech platform",
    "Ramp": "Corporate spend management platform",
    "PitchBook": "M&A and investment research platform",
    "NotebookLM": "AI research assistant with Gemini",
    "Otter AI": "AI meeting transcription and recording",
    "Fathom": "Video and meeting highlight tool",
    "Consensus": "AI research paper search and insights",
    "Reducto": "AI document parsing and extraction",
    "Devin": "AI software engineer assistant",
    "higgsfield": "Content creation and management suite",
    "Mermaid CLI": "Diagram generation from text",
    "YouTube Transcript": "YouTube video transcript extraction",
    "Grain": "Meeting notes and collaboration tool"
}


def load_apps(csv_path):
    apps = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row.get('app'):
                continue
            apps.append({
                'id': int(row['id']),
                'category': row['category'].strip(),
                'app': row['app'].strip(),
                'website': normalize_url(row['website'].strip())
            })
    return apps


def fetch_doc_page(url):
    html, final_url, status = fetch_html(url)
    return html, final_url or url, status


def research_app(app_record):
    result = {
        'id': app_record['id'],
        'category': app_record['category'],
        'app': app_record['app'],
        'description': APP_DESCRIPTIONS.get(app_record['app'], ''),
        'website': app_record['website'],
        'evidence_urls': [],
        'auth_methods': [],
        'self_serve': 'unknown',
        'api_surface': 'unknown',
        'buildability': 'unclear',
        'notes': '',
        'errors': []
    }

    main_url = app_record['website']
    html, final_url, status = fetch_doc_page(main_url)
    if html is None:
        result['errors'].append(f'Failed to fetch {main_url}')
        return result

    candidates = find_documentation_candidates(html, final_url)
    if not candidates:
        fallback_html, fallback_final, fallback_status = fetch_html_playwright(main_url, timeout=30)
        if fallback_html:
            html = fallback_html
            final_url = fallback_final
            candidates = find_documentation_candidates(html, final_url)

    homepage_text = clean_text(html)
    evidence_urls = select_evidence_urls(final_url, html)
    result['evidence_urls'] = evidence_urls

    docs_text = ''
    all_evidence = evidence_urls.copy()
    for evidence_url in list(all_evidence)[:5]:
        evidence_html, evidence_final, evidence_status = fetch_doc_page(evidence_url)
        if not evidence_html:
            evidence_html, evidence_final, evidence_status = fetch_html_playwright(evidence_url, timeout=20)
        if evidence_html:
            docs_text += ' ' + clean_text(evidence_html)
            if evidence_final and evidence_final not in all_evidence:
                all_evidence.append(evidence_final)
            more_candidates = find_documentation_candidates(evidence_html, evidence_final)
            for candidate in more_candidates[:3]:
                if candidate not in all_evidence:
                    all_evidence.append(candidate)
        if len(all_evidence) >= 10:
            break
    result['evidence_urls'] = all_evidence[:10]
    text = homepage_text + ' ' + docs_text

    auth_methods = detect_auth_methods(docs_text or homepage_text or text)
    api_surface = detect_api_surface(docs_text or homepage_text or text)
    self_serve = detect_self_serve(text)
    buildability = detect_buildability(api_surface, self_serve, text)

    result['auth_methods'] = auth_methods or []
    result['api_surface'] = api_surface
    result['self_serve'] = self_serve
    result['buildability'] = buildability

    if app_record['website'] != final_url:
        result['notes'] = f'Followed redirect from {app_record["website"]} to {final_url}.'
    if not is_docs_url(app_record['website']) and len(evidence_urls) > 1:
        result['notes'] += ' Found a candidate docs URL.'
    return result


def write_output(results, output_path):
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description='Run the Composio App Research Agent')
    parser.add_argument('--csv', default='apps.csv', help='Input apps CSV file')
    parser.add_argument('--output', default='data/research.json', help='Output JSON path')
    args = parser.parse_args()

    apps = load_apps(args.csv)
    results = []
    for app in apps:
        print(f"Researching {app['id']}: {app['app']} ({app['website']})")
        result = research_app(app)
        results.append(result)
        time.sleep(1)

    write_output(results, args.output)
    print(f'Wrote research output to {args.output}')


if __name__ == '__main__':
    main()

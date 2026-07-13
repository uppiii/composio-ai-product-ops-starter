from agent.research_agent import load_apps, research_app
from agent.utils import fetch_html, clean_text, find_documentation_candidates

apps = load_apps('apps.csv')
problem_ids = [41, 65, 66, 83, 77, 80]
for app in apps:
    if app['id'] in problem_ids:
        print('\n===', app['id'], app['app'], app['website'])
        res = research_app(app)
        print('self_serve', res['self_serve'], 'api_surface', res['api_surface'], 'auth', res['auth_methods'])
        print('evidence_urls', res['evidence_urls'])
        for url in res['evidence_urls'][:4]:
            html, final, status = fetch_html(url)
            print('\nURL:', url, 'final:', final, 'status:', status)
            if html:
                txt = clean_text(html)
                print('first 400 chars:', txt[:400])
                print('contains OAuth?', 'oauth' in txt.lower(), 'contains API key?', 'api key' in txt.lower(), 'contains auth?', 'auth' in txt.lower())

from agent.research_agent import load_apps, research_app
import json

apps = load_apps('apps.csv')
target_names = ['shopify', 'supabase', 'neo4j', 'clickup', 'harvest', 'binance']
for app in apps:
    if any(name in app['app'].lower() for name in target_names):
        print('===', app['app'], app['website'])
        res = research_app(app)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        print()

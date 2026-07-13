import argparse
import json
import os
import random
from agent.utils import fetch_html, fetch_html_playwright, clean_text, detect_auth_methods, detect_api_surface, detect_self_serve, detect_buildability


def load_results(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def reclassify(result):
    evidence = result.get('evidence_urls', [])
    combined = ''
    for url in evidence[:2]:
        html, final_url, status = fetch_html(url)
        if not html:
            html, final_url, status = fetch_html_playwright(url)
        if html:
            combined += ' ' + clean_text(html)

    if not combined:
        homepage_url = result.get('website')
        if homepage_url:
            html, final_url, status = fetch_html(homepage_url)
            if not html:
                html, final_url, status = fetch_html_playwright(homepage_url)
            if html:
                combined += ' ' + clean_text(html)

    if not combined:
        return {
            'auth_methods': result.get('auth_methods', []),
            'api_surface': result.get('api_surface', 'unknown'),
            'self_serve': result.get('self_serve', 'unknown'),
            'buildability': result.get('buildability', 'unclear'),
            'verified': False,
            'note': 'Could not refetch evidence pages or homepage.'
        }
    auth = detect_auth_methods(combined) or ['unknown']
    api = detect_api_surface(combined)
    self_serve = detect_self_serve(combined)
    buildable = detect_buildability(api, self_serve, combined)
    verified = (auth == result.get('auth_methods', [])) and (api == result.get('api_surface')) and (self_serve == result.get('self_serve'))
    return {
        'auth_methods': auth,
        'api_surface': api,
        'self_serve': self_serve,
        'buildability': buildable,
        'verified': verified,
        'note': ''
    }


def verify_sample(data, sample_size=10, seed=2026):
    sample = random.Random(seed).sample(data, min(sample_size, len(data)))
    report = []
    correct = 0
    for item in sample:
        check = reclassify(item)
        compare = {
            'id': item['id'],
            'app': item['app'],
            'original': {
                'auth_methods': item.get('auth_methods'),
                'api_surface': item.get('api_surface'),
                'self_serve': item.get('self_serve'),
                'buildability': item.get('buildability')
            },
            'refetched': check,
            'match': check['verified']
        }
        if check['verified']:
            correct += 1
        report.append(compare)
    accuracy = correct / len(sample) if sample else 0
    return {'sample_size': len(sample), 'correct': correct, 'accuracy': accuracy, 'results': report}


def write_report(report, path):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description='Verify the research agent output')
    parser.add_argument('--input', default='data/research.json', help='Research JSON file')
    parser.add_argument('--output', default='data/verification.json', help='Output verification report')
    parser.add_argument('--sample', type=int, default=10, help='Sample size for verification')
    args = parser.parse_args()

    data = load_results(args.input)
    report = verify_sample(data, sample_size=args.sample)
    write_report(report, args.output)
    print(f'Wrote verification report to {args.output}')


if __name__ == '__main__':
    main()

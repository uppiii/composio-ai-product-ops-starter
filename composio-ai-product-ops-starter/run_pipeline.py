#!/usr/bin/env python3
"""
Complete Composio Research Pipeline

Runs:
1. Full research agent on 100 apps with improved accuracy
2. Verification sampling
3. HTML case study generation
4. Prints summary
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from agent.research_agent import load_apps, research_app, write_output
from agent.verifier import verify_sample, write_report
from agent.report_generator import build_html

print("="*70)
print("COMPOSIO APP RESEARCH PIPELINE")
print("="*70)

# Step 1: Load apps
print("\n[1/4] Loading 100 apps from apps.csv...")
apps = load_apps('apps.csv')
print(f"✓ Loaded {len(apps)} apps")

# Step 2: Run research agent
print("\n[2/4] Running research agent on all apps...")
results = []
for i, app in enumerate(apps, 1):
    result = research_app(app)
    results.append(result)
    if i % 10 == 0:
        print(f"  Progress: {i}/100")

print(f"✓ Research complete")

# Save research data
write_output(results, 'data/research.json')
print("✓ Saved to data/research.json")

# Step 3: Verification sampling
print("\n[3/4] Running verification on 10-app sample...")
verification = verify_sample(results, sample_size=10)
write_report(verification, 'data/verification.json')
accuracy = verification['accuracy']
correct = verification['correct']
print(f"✓ Accuracy: {correct}/10 ({accuracy:.0%})")

# Step 4: Generate HTML
print("\n[4/4] Generating HTML case study...")
build_html(results, verification, 'website/index.html')
print("✓ Generated website/index.html")

# Summary statistics
print("\n" + "="*70)
print("SUMMARY")
print("="*70)

auth_unknown = sum(1 for r in results if not r['auth_methods'] or r['auth_methods'] == ['unknown'] or r['auth_methods'] == [])
auth_found = len(results) - auth_unknown
print(f"\nAuth detection: {auth_found}/{len(results)} apps found auth signal")

self_serve_counts = {}
for r in results:
    ss = r.get('self_serve', 'unknown')
    self_serve_counts[ss] = self_serve_counts.get(ss, 0) + 1
print(f"\nAccess patterns:")
for ss, count in sorted(self_serve_counts.items(), key=lambda x: -x[1]):
    print(f"  {ss}: {count}")

api_counts = {}
for r in results:
    api = r.get('api_surface', 'unknown')
    if api and isinstance(api, str):
        for piece in api.split(', '):
            api_counts[piece] = api_counts.get(piece, 0) + 1
print(f"\nAPI surface types:")
for api, count in sorted(api_counts.items(), key=lambda x: -x[1])[:10]:
    print(f"  {api}: {count}")

print(f"\nVerification accuracy: {accuracy:.0%}")

print("\n" + "="*70)
print("✓ PIPELINE COMPLETE")
print("="*70)
print("\nDeliverables:")
print("  • data/research.json - Full research dataset (all 100 apps)")
print("  • data/verification.json - Verification sample results")
print("  • website/index.html - Static case study (open in browser)")
print("\nNext: Open website/index.html to view the case study")

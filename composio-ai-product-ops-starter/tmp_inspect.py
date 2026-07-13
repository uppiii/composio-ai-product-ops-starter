from agent.utils import fetch_html, find_documentation_candidates, fetch_html_playwright
url = 'https://developer.salesforce.com/docs'
html, final, status = fetch_html(url)
print('status', status, 'final', final)
print('candidates:')
for link in find_documentation_candidates(html, final):
    print(link)
print('\ntrying Playwright fallback...')
html2, final2, status2 = fetch_html_playwright(url)
print('status2', status2, 'final2', final2)
for link in find_documentation_candidates(html2, final2):
    print(link)
print('\nPlaywright link count:')
from bs4 import BeautifulSoup
soup = BeautifulSoup(html2 or '', 'lxml')
for a in soup.find_all('a', href=True)[:40]:
    print(a.get('href'), '|', a.get_text(strip=True)[:80])

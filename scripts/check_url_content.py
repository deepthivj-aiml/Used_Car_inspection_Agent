import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.graph import run_vericheck_workflow
import requests


def main():
    state = run_vericheck_workflow({
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000.0,
    })
    listings = state.get("final_report", [])
    for i, item in enumerate(listings, start=1):
        url = item.get("url")
        line = f"{i}. {item.get('source')} ${item.get('asking_price')} -> {url}"
        print(line)
        with open('scripts/url_results.txt','a',encoding='utf-8') as f:
            f.write(line + "\n")
        if not url:
            print("   No URL provided")
            with open('scripts/url_results.txt','a',encoding='utf-8') as f:
                f.write("   No URL provided\n")
            continue
        try:
            r = requests.get(url, timeout=10)
            ct = r.headers.get("content-type", "")
            status_line = f"   STATUS: {r.status_code}, content-type: {ct}, length: {len(r.content)}"
            print(status_line)
            with open('scripts/url_results.txt','a',encoding='utf-8') as f:
                f.write(status_line + "\n")
            snippet = r.text[:400].replace('\n',' ') if r.text else ''
            snippet_line = f"   SNIPPET: {snippet!r}"
            print(snippet_line)
            with open('scripts/url_results.txt','a',encoding='utf-8') as f:
                f.write(snippet_line + "\n")
        except Exception as e:
            err_line = f"   ERROR: {e}"
            print(err_line)
            with open('scripts/url_results.txt','a',encoding='utf-8') as f:
                f.write(err_line + "\n")


if __name__ == '__main__':
    main()

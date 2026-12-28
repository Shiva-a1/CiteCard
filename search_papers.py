import html
import os
import sys

import requests
from dotenv import load_dotenv

API_URL = "https://api.openalex.org/works"


def search_papers(topic, api_key):
    params = {
        "search": topic,
        "per_page": 10,
        "select": "display_name,publication_date,primary_location",
        "api_key": api_key,
    }
    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()["results"]


def get_venue(paper):
    location = paper["primary_location"] or {}
    source = location.get("source")
    if not source:
        return "no data found"
    return f"{source['display_name']} ({source['type']})"


def main():
    if len(sys.argv) != 2:
        sys.exit('Usage: python search_papers.py "your research topic"')

    load_dotenv()
    api_key = os.getenv("OPENALEX_API_KEY")
    if not api_key:
        sys.exit("OPENALEX_API_KEY is empty. Add your key to .env and save it.")

    # The full error text contains the URL, which includes the API key.
    try:
        papers = search_papers(sys.argv[1], api_key)
    except requests.HTTPError as error:
        sys.exit(f"OpenAlex returned error {error.response.status_code}.")
    except requests.RequestException:
        sys.exit("Could not reach OpenAlex. Check your internet connection.")

    if not papers:
        print("No papers found.")

    for number, paper in enumerate(papers, start=1):
        title = html.unescape(paper["display_name"] or "no data found")
        print(f"{number}. {title}")
        print(f"   Date:  {paper['publication_date'] or 'no data found'}")
        print(f"   Venue: {html.unescape(get_venue(paper))}")
        print()


if __name__ == "__main__":
    main()

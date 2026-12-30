import html
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

API_URL = "https://api.openalex.org/works"
OUTPUT_FILE = Path("data/papers.jsonl")

FIRST_YEAR = 2015
LAST_YEAR = 2026
PAPERS_PER_YEAR = 350
CLASSIC_PAPERS = 500
RETRACTED_PAPERS = 300

FILTERS = [
    "primary_topic.subfield.id:1702|1707",
    "language:en",
    "has_abstract:true",
]

FIELDS = [
    "id",
    "doi",
    "display_name",
    "authorships",
    "publication_date",
    "type",
    "primary_location",
    "abstract_inverted_index",
    "cited_by_count",
    "is_retracted",
    "referenced_works",
]


def get_page(group_filter, cursor, api_key):
    params = {
        "filter": ",".join(FILTERS + [group_filter]),
        "sort": "cited_by_count:desc",
        "per_page": 100,
        "cursor": cursor,
        "select": ",".join(FIELDS),
        "include_pulled": "true",
        "api_key": api_key,
    }
    response = requests.get(API_URL, params=params, timeout=60)
    response.raise_for_status()
    return response.json()


def rebuild_abstract(inverted_index):
    if not inverted_index:
        return None
    words = []
    for word, positions in inverted_index.items():
        for position in positions:
            words.append((position, word))
    return " ".join(word for position, word in sorted(words))


def get_authors(work):
    names = [authorship["author"]["display_name"] for authorship in work["authorships"]]
    return [name for name in names if name]


def clean_paper(work):
    location = work["primary_location"] or {}
    source = location.get("source") or {}
    return {
        "id": work["id"],
        "doi": work["doi"],
        "title": html.unescape(work["display_name"] or "") or None,
        "authors": get_authors(work),
        "date": work["publication_date"],
        "type": work["type"],
        "venue_id": source.get("id"),
        "venue": source.get("display_name"),
        "venue_type": source.get("type"),
        "abstract": rebuild_abstract(work["abstract_inverted_index"]),
        "cited_by_count": work["cited_by_count"],
        "is_retracted": work["is_retracted"],
        "referenced_works": work["referenced_works"],
    }


def download_group(name, group_filter, count, api_key):
    papers = []
    cursor = "*"
    while cursor and len(papers) < count:
        page = get_page(group_filter, cursor, api_key)
        if not page["results"]:
            break
        papers.extend(clean_paper(work) for work in page["results"])
        cursor = page["meta"]["next_cursor"]
    papers = papers[:count]
    print(f"{name}: {len(papers)} papers")
    return papers


def download_papers(api_key):
    groups = [
        (str(year), f"publication_year:{year}", PAPERS_PER_YEAR)
        for year in range(FIRST_YEAR, LAST_YEAR + 1)
    ]
    groups.append(("Classics", f"publication_year:<{FIRST_YEAR}", CLASSIC_PAPERS))
    groups.append(("Retracted", "is_retracted:true", RETRACTED_PAPERS))

    # A paper can be in two groups. Using the ID as the key keeps it once.
    papers = {}
    for name, group_filter, count in groups:
        for paper in download_group(name, group_filter, count, api_key):
            papers[paper["id"]] = paper
    return list(papers.values())


def save_papers(papers):
    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for paper in papers:
            file.write(json.dumps(paper, ensure_ascii=False) + "\n")


def print_check(papers):
    print(f"\nSaved {len(papers)} different papers to {OUTPUT_FILE}")
    print(f"Retracted: {sum(1 for paper in papers if paper['is_retracted'])}")
    for field in ["title", "authors", "date", "abstract", "venue", "referenced_works"]:
        missing = sum(1 for paper in papers if not paper[field])
        print(f"Missing {field}: {missing}")


def main():
    load_dotenv()
    api_key = os.getenv("OPENALEX_API_KEY")
    if not api_key:
        sys.exit("OPENALEX_API_KEY is empty. Add your key to .env and save it.")

    # The full error text contains the URL, which includes the API key.
    try:
        papers = download_papers(api_key)
    except requests.HTTPError as error:
        sys.exit(f"OpenAlex returned error {error.response.status_code}.")
    except requests.RequestException:
        sys.exit("Could not reach OpenAlex. Check your internet connection.")

    save_papers(papers)
    print_check(papers)


if __name__ == "__main__":
    main()

import json
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

INPUT_FILE = Path("data/papers.jsonl")

SAVE_VENUE = """
    INSERT INTO venues (id, name, type)
    VALUES (%(venue_id)s, %(venue)s, %(venue_type)s)
    ON CONFLICT (id) DO UPDATE SET
        name = EXCLUDED.name,
        type = EXCLUDED.type
"""

SAVE_PAPER = """
    INSERT INTO papers (
        id, doi, title, authors, publication_date, type, venue_id,
        abstract, cited_by_count, is_retracted, referenced_works
    )
    VALUES (
        %(id)s, %(doi)s, %(title)s, %(authors)s, %(date)s, %(type)s, %(venue_id)s,
        %(abstract)s, %(cited_by_count)s, %(is_retracted)s, %(referenced_works)s
    )
    ON CONFLICT (id) DO UPDATE SET
        doi = EXCLUDED.doi,
        title = EXCLUDED.title,
        authors = EXCLUDED.authors,
        publication_date = EXCLUDED.publication_date,
        type = EXCLUDED.type,
        venue_id = EXCLUDED.venue_id,
        abstract = EXCLUDED.abstract,
        cited_by_count = EXCLUDED.cited_by_count,
        is_retracted = EXCLUDED.is_retracted,
        referenced_works = EXCLUDED.referenced_works,
        embedding = CASE
            WHEN papers.title = EXCLUDED.title
                AND papers.abstract IS NOT DISTINCT FROM EXCLUDED.abstract
            THEN papers.embedding
        END
"""


def read_papers():
    with INPUT_FILE.open(encoding="utf-8") as file:
        papers = [json.loads(line) for line in file]
    return [paper for paper in papers if paper["title"]]


def simplify(text):
    return "".join(letter for letter in text.lower() if letter.isalnum())


def duplicate_key(paper):
    if not paper["authors"]:
        return paper["id"]
    # Surname only, because first names are often shortened to initials.
    surname = paper["authors"][0].split()[-1]
    return simplify(paper["title"]), simplify(surname)


def copy_score(paper):
    # A retracted copy always wins, so a retraction is never hidden.
    return (
        paper["is_retracted"],
        paper["venue_type"] in ("journal", "conference"),
        paper["cited_by_count"],
    )


def remove_duplicates(papers):
    best = {}
    for paper in papers:
        key = duplicate_key(paper)
        if key not in best or copy_score(paper) > copy_score(best[key]):
            best[key] = paper
    return list(best.values())


def save_to_database(papers, password):
    with psycopg.connect(
        host="127.0.0.1", dbname="citecard", user="citecard", password=password
    ) as connection:
        with connection.cursor() as cursor:
            cursor.executemany(SAVE_VENUE, [paper for paper in papers if paper["venue_id"]])
            cursor.executemany(SAVE_PAPER, papers)
            cursor.execute("SELECT count(*) FROM venues")
            venue_count = cursor.fetchone()[0]
            cursor.execute("SELECT count(*) FROM papers")
            paper_count = cursor.fetchone()[0]
    return venue_count, paper_count


def main():
    load_dotenv()
    if not INPUT_FILE.exists():
        sys.exit("No papers file found. Run download_papers.py first.")

    papers = read_papers()
    unique_papers = remove_duplicates(papers)
    print(f"Read {len(papers)} papers")
    print(f"Removed {len(papers) - len(unique_papers)} duplicates")

    try:
        venue_count, paper_count = save_to_database(
            unique_papers, os.getenv("POSTGRES_PASSWORD")
        )
    except psycopg.OperationalError:
        sys.exit("Could not connect to the database. Run: docker compose up -d --wait")

    print(f"Venues in the database: {venue_count}")
    print(f"Papers in the database: {paper_count}")


if __name__ == "__main__":
    main()

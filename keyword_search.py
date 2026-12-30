import os
import sys

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# plainto_tsquery joins the words with "&" (and). We swap it for "|" (or),
# so a paper can match without containing every word.
SEARCH = """
    WITH search AS (
        SELECT
            replace(plainto_tsquery('english', %(topic)s)::text, '&', '|')::tsquery AS words,
            tsvector_to_array(to_tsvector('english', %(topic)s)) AS word_list
    )
    SELECT
        papers.title,
        papers.publication_date,
        papers.cited_by_count,
        papers.is_retracted,
        venues.name AS venue,
        venues.type AS venue_type
    FROM papers
    CROSS JOIN search
    LEFT JOIN venues ON venues.id = papers.venue_id
    WHERE papers.search_words @@ search.words
    ORDER BY
        (
            SELECT count(*)
            FROM unnest(search.word_list) AS word
            WHERE word = ANY (tsvector_to_array(papers.search_words))
        ) DESC,
        ts_rank(papers.search_words, search.words) DESC,
        papers.cited_by_count DESC
    LIMIT 10
"""


def search_papers(topic, password):
    with psycopg.connect(
        host="127.0.0.1",
        dbname="citecard",
        user="citecard",
        password=password,
        row_factory=dict_row,
    ) as connection:
        return connection.execute(SEARCH, {"topic": topic}).fetchall()


def show(value):
    return "no data found" if value is None else value


def print_paper(number, paper):
    venue = f"{paper['venue']} ({paper['venue_type']})" if paper["venue"] else None
    label = "[RETRACTED] " if paper["is_retracted"] else ""
    print(f"{number}. {label}{paper['title']}")
    print(f"   Date:     {show(paper['publication_date'])}")
    print(f"   Venue:    {show(venue)}")
    print(f"   Cited by: {show(paper['cited_by_count'])}")
    print()


def main():
    if len(sys.argv) != 2:
        sys.exit('Usage: python keyword_search.py "your research topic"')

    load_dotenv()
    try:
        papers = search_papers(sys.argv[1], os.getenv("POSTGRES_PASSWORD"))
    except psycopg.OperationalError:
        sys.exit("Could not connect to the database. Run: docker compose up -d --wait")
    except psycopg.errors.UndefinedColumn:
        sys.exit("The search_words column is missing. Add it to the papers table first.")

    if not papers:
        print("No papers found.")

    for number, paper in enumerate(papers, start=1):
        print_paper(number, paper)


if __name__ == "__main__":
    main()

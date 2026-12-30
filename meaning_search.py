import os
import sys

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

from embed_papers import load_model
from keyword_search import print_paper

# <=> is the distance between two meanings. Smaller means more alike.
SEARCH = """
    SELECT
        papers.title,
        papers.publication_date,
        papers.cited_by_count,
        papers.is_retracted,
        venues.name AS venue,
        venues.type AS venue_type
    FROM papers
    LEFT JOIN venues ON venues.id = papers.venue_id
    WHERE papers.embedding IS NOT NULL
    ORDER BY papers.embedding <=> %(embedding)s::vector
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
        embedding = next(iter(load_model().query_embed(topic)))
        return connection.execute(
            SEARCH, {"embedding": str(embedding.tolist())}
        ).fetchall()


def main():
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        sys.exit('Usage: python meaning_search.py "your research topic"')

    load_dotenv()
    try:
        papers = search_papers(sys.argv[1], os.getenv("POSTGRES_PASSWORD"))
    except psycopg.OperationalError:
        sys.exit("Could not connect to the database. Run: docker compose up -d --wait")
    except psycopg.errors.UndefinedColumn:
        sys.exit("The embedding column is missing. Add it to the papers table first.")

    if not papers:
        print("No papers have embeddings yet. Run embed_papers.py first.")

    for number, paper in enumerate(papers, start=1):
        print_paper(number, paper)


if __name__ == "__main__":
    main()

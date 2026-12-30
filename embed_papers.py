import os
import sys

import psycopg
from dotenv import load_dotenv
from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 500


def load_model():
    return TextEmbedding(MODEL_NAME, cache_dir="models")


def paper_text(title, abstract):
    return f"{title}\n{abstract or ''}"


def embed_papers(connection, model):
    papers = connection.execute(
        "SELECT id, title, abstract FROM papers WHERE embedding IS NULL ORDER BY id"
    ).fetchall()
    print(f"Papers to embed: {len(papers)}")

    for start in range(0, len(papers), BATCH_SIZE):
        batch = papers[start : start + BATCH_SIZE]
        texts = [paper_text(title, abstract) for _, title, abstract in batch]
        embeddings = model.embed(texts, batch_size=32)
        rows = [
            (str(embedding.tolist()), paper[0])
            for paper, embedding in zip(batch, embeddings)
        ]
        with connection.cursor() as cursor:
            cursor.executemany("UPDATE papers SET embedding = %s WHERE id = %s", rows)
        # Saving after each batch means a stopped run can carry on where it left off.
        connection.commit()
        print(f"Embedded {start + len(batch)} of {len(papers)}", flush=True)


def main():
    load_dotenv()
    try:
        with psycopg.connect(
            host="127.0.0.1",
            dbname="citecard",
            user="citecard",
            password=os.getenv("POSTGRES_PASSWORD"),
        ) as connection:
            embed_papers(connection, load_model())
    except psycopg.OperationalError:
        sys.exit("Could not connect to the database. Run: docker compose up -d --wait")
    except psycopg.errors.UndefinedColumn:
        sys.exit("The embedding column is missing. Add it to the papers table first.")


if __name__ == "__main__":
    main()

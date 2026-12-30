# CiteCard

You describe the research you're planning. CiteCard finds relevant papers and puts the important facts about each one in front of you, so you can judge for yourself which ones to use.

It works like a nutrition label. It shows what's inside. It never gives a verdict and never calls a paper or journal fake.

Each paper gets an evidence card with two separate parts:

- Journal or conference: name, publication date, scores, whether it is vetted, retraction history.
- Paper: whether it is retracted, how often it is cited, whether it relies on retracted papers.

Users sign in and get a history sidebar, like ChatGPT or Claude. Each saved search keeps the prompt, the results and the papers the user picked.

Version one covers AI and machine learning papers only.

## How to work with me

- I'm learning, so work in small steps, one feature at a time.
- Show me a short plan and wait for my OK before you edit files.
- After each step, tell me the exact command to run and what I should see. I run it and tell you the result.
- Then explain the new code in simple words and ask me one question to check I understood it.
- Write plain code that uses library built-ins. Keep comments to a minimum.
- Suggest a commit message after each working step. I do the commit myself.

## Rules

- API keys go in `.env`, which is never committed or printed.
- Datasets and models go in `data/` and `models/`, which are never committed. Commit the download scripts instead.
- Missing data shows as "no data found". It never counts against a paper.
- Charging authors a fee is not a warning sign by itself.
- Every sentence in a generated summary must link to a paper we retrieved.
- Facts like scores, dates and retractions come from the database, never from the LLM.
- Research ideas are private. A user can only ever see their own searches, and can delete them.
- Sign-in is through Google. We never store passwords.

## Tech stack

Python, FastAPI, React, PostgreSQL with pgvector, LangGraph, MCP, Docker, GitHub Actions, AWS. Use a free local LLM on my Mac (M3 Pro, 36 GB, no Nvidia GPU) during development.

## Data sources

- OpenAlex: papers, dates, journals, citations, DOAJ status. Base URL `https://api.openalex.org`, key passed as `api_key`.
  - Free budget is $1 a day with a free key. Filtered lists cost far less than searches, so bulk downloads should use filters, 100 per page, with cursor paging.
  - Retracted papers are left out by default. Add `include_pulled=true` to get them.
  - Abstracts come as `abstract_inverted_index` and must be rebuilt into text. Some papers have none.
  - Use `primary_location.source` for the journal and `referenced_works` for what a paper cites.
- Retraction Watch: `git clone https://gitlab.com/crossref/retraction-watch-data`. The `RetractionNature` column separates retractions from corrections, expressions of concern and reinstatements.
- SCImago: journal rankings as a CSV download. Free for non-commercial use if we cite it on the site.
- ICORE: conference ranks. Check the reuse terms before launch.

## Scores shown on the card

- Journals: SCImago quartile, Q1 (top) to Q4, plus the SJR score.
- Journals: OpenAlex `2yr_mean_citedness`, labelled "average citations over 2 years". It is similar to the Impact Factor but must not be called that.
- Conferences: ICORE rank A*, A, B or C.
- Each score has a one-line explanation in simple words.

Don't use the Journal Impact Factor. It belongs to Clarivate and needs a paid licence.

## Database

- `users`: Google ID, name, email.
- `searches`: user, prompt, answer, created time.
- `search_results`: search, paper, position in the list.
- `saved_papers`: user, search, paper, optional note.
- `papers`, `venues`, `retractions`: shared by everyone.

Create these tables in stage 1 so accounts slot in later without rework. Until stage 4, use one test user.

## Decisions

- Which papers: the most cited from each year since 2015, plus older classics, plus all retracted AI papers, clearly labelled.
- Duplicates: two entries are the same paper if the title and the first author's surname match. Keep the retracted copy first, then the journal or conference copy, then the most cited.
- Scope: OpenAlex subfields 1702 (Artificial Intelligence) and 1707 (Computer Vision). English papers with abstracts only.
- Search by meaning: a small, free embedding model that runs on my Mac and on a basic server without a GPU.
- LLM for the live site: a paid API with a strict spending limit. Choose it in stage 3.
- Hosting: one small AWS server with a billing alert.
- Venue data can be wrong or name only where a copy is hosted, so cards say where each fact came from.
- Conference names rarely match ICORE exactly. Keep a small hand-made list of matches and show "no data found" for the rest.

## Roadmap

1. Data and search: download AI papers, starting with 5,000 and growing to 50,000. Search them by keyword and by meaning.
   1. Script that prints 10 papers for a topic (done)
   2. Download 200 papers to `data/` (done)
   3. PostgreSQL with pgvector in Docker, and all the tables (done)
   4. Load 5,000 papers (done)
   5. Keyword search
   6. Search by meaning
   7. Label 50 questions and measure search quality
   8. Grow to 50,000 papers
2. Evidence cards: join journal, conference and retraction data to each paper.
   1. Retractions
   2. Journal scores
   3. Conference ranks
   4. Citations of retracted papers
   5. FastAPI endpoints
   6. React page that shows the cards, 10 at first, with a "show more" button for the rest
3. Agents: LangGraph agents that plan the search, read abstracts and write a cited answer to the research question.
   1. Local LLM on my Mac
   2. Cited summary
   3. Check that each sentence is supported by its paper
   4. Search planner, calling our paper search through MCP
4. Accounts and history: Google sign-in, history sidebar, saved papers, delete.
5. Deploy: Docker, AWS, automatic tests on every push, web address with HTTPS.
6. Proof: results, demo video, README, first student testers.

No fixed dates. Finish and test one stage before starting the next. To go faster, simplify stage 3. Never cut stage 6.

Later: a risk model trained only on what was known before 2024, tested on papers retracted after that. Remove "RETRACTED" from titles and use citation counts from before the cutoff, or the model sees the answer.

## Done means

- Search works on 50,000 AI papers.
- Every result has an evidence card.
- The summary cites its papers.
- Google sign-in, search history and saved papers work.
- The site is live on AWS.
- The README has a demo video and real measured results.

Anything not on this list goes under "Later". If I ask for something extra, remind me of this list first.

## What we measure

- Search quality: how often the right papers show up in the top 10, on 50 questions I label.
- Citation accuracy: share of summary sentences their cited paper really supports.
- Card coverage: share of papers where we found a score, and where we found nothing.
- Speed and cost per question.
- Real use: number of students who signed in, searches made and papers saved.

Never make up or estimate these numbers. Report only what we measured.

## Current step

Stage 1, step 5: a script that takes a topic and prints the 10 best matches from our own database. Papers can match on any word, those matching more words rank higher, title words count more than abstract words, and retracted papers are labelled.

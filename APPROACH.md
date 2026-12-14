# Approach note

## Ranking
1. **Tool name**: an exact name (ignoring case and spaces) scores 100; a misspelt name scores 90.
2. **Spelling correction**: other words are corrected against the dataset's vocabulary using Damerau-Levenshtein edit distance
   (1 mistake for words of 4 to 7 letters, 2 for longer words, none for shorter words), with plural-suffix fallback (e.g. `vidoes` -> `video`).
3. **Phrases**: "text to video", "speech to text" and similar only match tools that list that phrase.
4. **Words**: name match 1.0, exact keyword 0.9, part of a keyword or category 0.6. At least half the meaningful
   words must match. Descriptions are not searched, which keeps unrelated tools out.
5. **Two tasks**: the query is split on "and", "then", "plus", ",", "&", "+" and ";". Tools covering every task are picked first,
   then tasks take turns, so both are represented without duplicates.
6. Ties are broken by the order of tools in the dataset (curated, general-purpose tools first).

The score is a relative relevance value from 0 to 100, not a probability.

## Limitations
- Rule-based: it does not understand meaning. A need described in words that are not in the keywords or
  synonym list returns nothing.
- Splitting on "and" can wrongly split a single task.
- A query with one unknown task and one known task returns results for the known one only.
- Stopwords and synonyms are small hand-written lists; English only.
- Tool URLs and descriptions were written with AI assistance and not checked against the live sites.
- Fuzzy matching scans the whole list, which is fine for this size, not for very large datasets.

## Libraries
FastAPI, Pydantic, Uvicorn, pytest, httpx. Matching uses only the Python standard library.

## AI assistance
AI coding assistants (Claude and Antigravity) were used to draft, review, and refine the dataset, search logic, FastAPI endpoint, automated tests, and documentation. All code, edge-case guards, Windows setup scripts, and test cases were reviewed and verified locally.

## Time spent
~3.5 hours total (environment setup & dependency installation: ~25 min; requirements & dataset design: ~30 min; search, API & frontend implementation: ~110 min; testing, debugging & documentation: ~45 min).

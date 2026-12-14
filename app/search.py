"""Search and ranking logic. No web code here, so it can be tested on its own."""
import json
import re
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "tools.json"
MAX_RESULTS = 5

# Words that say nothing about which tool is needed.
STOPWORDS = {
    "a", "an", "the", "to", "into", "from", "for", "of", "on", "in", "with", "my", "me",
    "i", "want", "need", "please", "some", "how", "can", "do", "is", "create", "make",
    "build", "generate", "convert", "turn", "design", "send", "manage", "using", "help", "tool", "tools", "app",
    "software", "online", "free", "best", "new", "business", "company",
}
# Different words that mean the same thing as a word used in the dataset.
SYNONYMS = {
    "videos": "video", "movie": "video", "flyers": "flyer", "leaflet": "flyer",
    "logos": "logo", "posters": "poster", "slideshow": "slides", "picture": "image",
    "photos": "photo", "images": "image", "websites": "website", "emails": "email",
    "summarise": "summarize", "surveys": "survey", "forms": "form", "tasks": "task",
    "edit": "editing", "record": "recording",
}
# "and", "&", ",", "+", "then" separate two tasks in one query.
TASK_SEPARATORS = re.compile(r"\s+(?:and|then|plus)\s+|\s*[,&+;]\s*")


def load_tools(path=DATA_FILE):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


TOOLS = load_tools()


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def squash(text):
    """'OBS Studio' -> 'obsstudio', used to compare tool names."""
    return "".join(words(text))


def edit_distance(a, b):
    """Number of single-letter edits (insert, delete, replace, swap) to turn a into b."""
    rows = [list(range(len(b) + 1))]
    for i in range(1, len(a) + 1):
        row = [i]
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(rows[i - 1][j] + 1, row[j - 1] + 1, rows[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, rows[i - 2][j - 2] + 1)  # swapped letters
            row.append(best)
        rows.append(row)
    return rows[-1][-1]


def is_typo_of(typed, real):
    """Short words must match exactly; longer words may have 1 or 2 mistakes."""
    if typed == real:
        return True
    if min(len(typed), len(real)) < 4:
        return False
    allowed = 2 if len(real) >= 8 else 1
    return edit_distance(typed, real) <= allowed


# Every word the dataset knows, used to correct spelling before matching.
VOCABULARY = sorted({
    word
    for tool in TOOLS
    for text in [tool["name"], tool["category"], *tool["keywords"]]
    for word in words(text)
})


def correct(word):
    word = SYNONYMS.get(word, word)
    if word in VOCABULARY or word in STOPWORDS or len(word) < 4:
        return word
    close = [known for known in VOCABULARY if is_typo_of(word, known)]
    if not close and len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
        singular = SYNONYMS.get(word[:-1], word[:-1])
        if singular in VOCABULARY:
            return singular
        close = [known for known in VOCABULARY if is_typo_of(singular, known)]
        if close:
            return min(close, key=lambda known: edit_distance(singular, known))
    if not close:
        return word
    return min(close, key=lambda known: edit_distance(word, known))


def meaningful(text):
    kept = [w for w in (correct(w) for w in words(text)) if w not in STOPWORDS]
    # "edit video" means the same as "video editing", so put the action last.
    for i in range(len(kept) - 1):
        if kept[i] in ("editing", "recording"):
            kept[i], kept[i + 1] = kept[i + 1], kept[i]
    return kept


def contains_phrase(query_words, phrase_words):
    size = len(phrase_words)
    return any(query_words[i:i + size] == phrase_words for i in range(len(query_words) - size + 1))


def match_name(part):
    """Return {tool index: score} when the text is a tool name, exact or misspelt."""
    typed = squash(part)
    names = [squash(tool["name"]) for tool in TOOLS]
    exact = {i: 100.0 for i, name in enumerate(names) if name == typed}
    if exact:
        return exact
    return {i: 90.0 for i, name in enumerate(names) if is_typo_of(typed, name)}


def match_phrase(query_words):
    """Specific needs such as 'text to video' only match tools that list that phrase."""
    found = {}
    for i, tool in enumerate(TOOLS):
        for position, keyword in enumerate(tool["keywords"]):
            phrase = [w for w in words(keyword) if w not in STOPWORDS]
            if len(phrase) >= 2 and contains_phrase(query_words, phrase):
                # Keywords listed earlier describe the tool's main purpose.
                found[i] = max(found.get(i, 0), 85.0 - position)
    return found


def word_score(word, tool):
    """How strongly one query word matches one tool (0 to 1)."""
    if word in words(tool["name"]):
        return 1.0
    keywords = tool["keywords"]
    if word in keywords:
        return 0.9 - 0.01 * keywords.index(word)
    if any(word in words(text) for text in [tool["category"], *keywords]):
        return 0.6
    return 0.0  # a word that only appears in the description is not enough


def match_words(query_words):
    found = {}
    if not query_words:
        return found
    for i, tool in enumerate(TOOLS):
        scores = [word_score(word, tool) for word in query_words]
        matched = sum(1 for s in scores if s > 0)
        if matched * 2 >= len(query_words):  # at least half the words must match
            found[i] = round(90 * sum(scores) / len(query_words), 1)
    return found


def score_task(part):
    """Score every tool for one task: name first, then phrase, then single words."""
    by_name = match_name(part)
    if by_name:
        return by_name
    query_words = meaningful(part)
    # "design" alone is a real request, even though it is filler in "design a logo".
    if not query_words:
        query_words = [w for w in words(part) if w in VOCABULARY]
    return match_phrase(query_words) or match_words(query_words)


def search(query):
    """Return up to five tools, best first."""
    if not isinstance(query, str) or not query.strip():
        return []
    if match_name(query):
        tasks = [match_name(query)]
    else:
        parts = [p for p in TASK_SEPARATORS.split(query.lower().strip()) if p.strip()]
        tasks = [result for result in map(score_task, parts) if result]

    rankings = [sorted(task, key=lambda i: (-task[i], i)) for task in tasks]
    # Tools that handle every task (e.g. logo AND video) are picked first, at most two.
    picked = []
    if len(tasks) > 1:
        shared = [i for i in range(len(TOOLS)) if all(i in task for task in tasks)]
        picked = sorted(shared, key=lambda i: (-sum(task[i] for task in tasks), i))[:2]
    # Then take turns picking the next best tool of each task, so every task is covered.
    for position in range(len(TOOLS)):
        for ranking in rankings:
            if position < len(ranking) and ranking[position] not in picked and len(picked) < MAX_RESULTS:
                picked.append(ranking[position])

    def final_score(i):
        matches = [task[i] for task in tasks if i in task]
        bonus = 10 * (len(matches) - 1)  # reward tools that cover more than one task
        return min(100.0, round(max(matches) + bonus, 1))

    picked.sort(key=lambda i: (-final_score(i), i))
    return [
        {
            "name": TOOLS[i]["name"],
            "category": TOOLS[i]["category"],
            "url": TOOLS[i]["url"],
            "score": final_score(i),
        }
        for i in picked
    ]

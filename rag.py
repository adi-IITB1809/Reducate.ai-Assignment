"""The assistant: find the right passages, then let a local model answer from them.

  1. load_chunks  splits the document into small labelled pieces
  2. Index        ranks the pieces against a question (BM25 keyword search)
  3. ask          gives the best pieces to the local model and checks its citations

Only the Python standard library is used. Nothing leaves this computer.
"""
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

PAGES = Path(__file__).parent / "data" / "pages.json"
OLLAMA = "http://127.0.0.1:11434"
MODEL = os.environ.get("ASSISTANT_MODEL", "phi4-mini")

CHUNK_WORDS = 120      # size of one piece of the document
CONTEXT_WORDS = 900    # total document text given to the model per question
TIME_LIMIT = 240       # seconds before we give up on an answer
NOT_FOUND = "Not in the document."

SYSTEM = f"""You answer questions about one document using only the passages provided.
Rules:
- Use only facts stated in the passages. Never use outside knowledge.
- If the passages do not contain the answer, reply exactly: {NOT_FOUND}
- Answer in one to three short sentences.
- End with the page you used, written like [page 12]."""


class AssistantError(Exception):
    """A problem the user can fix, with a message they can act on."""


# ---------- 1. Split the document ----------

def load_chunks(chunk_words=CHUNK_WORDS, path=PAGES):
    """Split pages into chunks. A chunk never crosses a page or a course.

    Each chunk carries a label (course, semester), because the text halfway
    through a syllabus does not say which course it belongs to.
    """
    chunks, semester, course = [], "", ""
    for page in json.loads(Path(path).read_text(encoding="utf-8")):
        lines, block = page["text"].split("\n"), []

        def flush():
            words = " \n ".join(block).split(" ")
            words = [w for w in words if w]
            start, count = 0, 0
            for i, word in enumerate(words):
                count += word != "\n"
                # Break at a line end once the chunk is big enough.
                if count >= chunk_words and word == "\n":
                    add(words[start:i])
                    start, count = i + 1, 0
            add(words[start:])
            block.clear()

        def add(words):
            text = re.sub(r" ?\n ?", "\n", " ".join(words)).strip()
            if text:
                label = ", ".join(x for x in (course, semester) if x)
                chunks.append({"page": page["page"], "label": label, "text": text})

        for i, line in enumerate(lines):
            heading = re.fullmatch(r"SEMESTER\W*([IV]+)", line)
            code = re.match(r"Course Code\s*:\s*(\S+.*)", line)
            if heading:
                flush()
                semester, course = f"Semester {heading[1]}", ""
            elif line.startswith("Appendix"):
                flush()
                semester, course = "Appendix", ""
            elif code:
                flush()
                title = lines[i + 1] if i + 1 < len(lines) else ""
                title = re.sub(r"^Course Title\s*:\s*", "", title)
                course = f"{title} ({code[1]})".replace(" (XXNNN)", " (elective)")
            elif re.search(r"\[(HS|BS|ES|PC|PE|OE|EEC|AU)\]$", line):
                flush()
            block.append(line)
        flush()
    return chunks


# ---------- 2. Search ----------

STOP = set("a an and are as at be by can do does for from how i in is it its me of on or "
           "that the this to was what when where which who will with you your tell about "
           "document curriculum according many much".split())


ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii"]
ORDINAL = "first second third fourth fifth sixth seventh eighth".split()


def tokens(text):
    """Lowercase words. Plurals are trimmed so 'credits' matches 'credit', and
    'Semester IV', 'semester 4' and 'fourth semester' become the same word."""
    text = text.lower()
    for n, (roman, ordinal) in enumerate(zip(ROMAN, ORDINAL), 1):
        text = re.sub(rf"\bsemester\W{{0,3}}(?:{roman}|{n})\b|\b{ordinal} semester\b",
                      f"semester{n}", text)
    words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text)
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in words if w not in STOP]


class Index:
    """BM25: rare words count more, repeats count less, long chunks are not favoured."""

    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.counts = [Counter(tokens(c["label"] + " " + c["text"])) for c in chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(chunks)
        found_in = Counter(word for c in self.counts for word in c)
        self.weight = {w: math.log(1 + (len(chunks) - n + 0.5) / (n + 0.5))
                       for w, n in found_in.items()}

    def search(self, question, context_words=CONTEXT_WORDS):
        """Best chunks first, until the context allowance is used up."""
        words, scored = set(tokens(question)), []
        for i, count in enumerate(self.counts):
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
            score = sum(self.weight[w] * count[w] * (self.k1 + 1) / (count[w] + norm)
                        for w in words if w in count)
            if score > 0:
                scored.append((score, i))
        picked, used = [], 0
        for score, i in sorted(scored, key=lambda x: (-x[0], x[1])):
            size = len(self.chunks[i]["text"].split())
            if picked and used + size > context_words:
                break
            picked.append({**self.chunks[i], "score": round(score, 2)})
            used += size
        return picked


# ---------- 3. Ask the local model ----------

def call_ollama(path, body=None, timeout=TIME_LIMIT):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        OLLAMA + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise AssistantError(f"Model missing. Run: ollama pull {MODEL}") from error
        raise AssistantError(f"Ollama error: {error.read().decode()[:200]}") from error
    except TimeoutError as error:
        raise AssistantError(
            f"No answer within {timeout} seconds. Close heavy apps and try again.") from error
    except urllib.error.URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise AssistantError(f"No answer within {timeout} seconds.") from error
        raise AssistantError("Ollama is not running. Start the Ollama app.") from error


def build_prompt(question, passages):
    parts = [f"[page {p['page']}] {p['label']}\n{p['text']}" for p in passages]
    return "Passages:\n\n" + "\n\n---\n\n".join(parts) + f"\n\nQuestion: {question}"


def cited_pages(answer):
    """Every page number inside [page 12] or [page 12, page 14]."""
    found = []
    for group in re.findall(r"\[\s*pages?\s([^\]]*)\]", answer, re.I):
        found += [int(n) for n in re.findall(r"\d+", group)]
    return list(dict.fromkeys(found))


def ask(index, question, context_words=CONTEXT_WORDS):
    """Return the answer, the passages used, checked citations and the time taken."""
    question = question.strip()
    if not question:
        raise AssistantError("Please type a question.")
    started = time.perf_counter()
    passages = index.search(question, context_words)
    if passages:
        reply = call_ollama("/api/chat", {
            "model": MODEL, "stream": False, "keep_alive": "15m",
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": build_prompt(question, passages)}],
            # temperature 0 and a fixed seed make answers steadier, though not identical;
            # num_predict caps the length so the model cannot ramble or hang.
            "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 250},
        })
        answer = reply["message"]["content"].strip()
    else:
        answer = NOT_FOUND
    found = not answer.lower().startswith(NOT_FOUND.lower().rstrip("."))
    if not found:
        answer = NOT_FOUND  # drop any page the model added: there is nothing to cite
    shown = {p["page"] for p in passages}
    cited = cited_pages(answer)
    return {
        "answer": answer,
        "found": found,
        "cited": [p for p in cited if p in shown],
        "bad_citations": [p for p in cited if p not in shown],
        "passages": passages,
        "seconds": round(time.perf_counter() - started, 1),
    }

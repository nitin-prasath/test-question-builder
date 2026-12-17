# Test Question Builder

An open-source skill for Claude Code that researches any topic on the web and writes original, well-built test questions with answer keys, explanations and sources.

> make me a 15-question test on photosynthesis, challenging

You get a printable test, an answer key that explains why every wrong option is wrong, a source list, and optional exports for Moodle (GIFT) and flashcards (CSV).

## Why this exists

Most quiz generators write questions from whatever the model remembers, with no way to check them. This skill works the other way around. It reads real sources first, learns what a topic actually tests and where students go wrong, then writes **new** questions and ties every answer to a page it read.

## Install

Claude Code:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/nitin-prasath/test-question-builder.git ~/.claude/skills/test-question-builder
```

Then ask for what you need in plain language: "write a practice test on the French Revolution", "quiz me on SQL joins", "exam questions on cell respiration, standard difficulty".

Needs: Claude Code with web search, and Python 3 (standard library only, no packages to install).

## What you get

| Output | File |
|--------|------|
| Student test | `<title>_test.md` |
| Answer key with explanations and sources | `<title>_answer_key.md` |
| Moodle import | `<title>.gift` |
| Flashcards (Quizlet / Anki import) | `<title>_flashcards.csv` |

Question types: 4-option multiple choice, true/false, short answer. Difficulty: easy (about 85-95% expected class average), standard (75-85%), challenging (60-75%).

## How it works

```
 topic ──▶ 1 Map ──▶ 2 Research ──▶ 3 Blueprint ──▶ 4 Write ──▶ 5 Audit ──▶ 6 Verify ──▶ 7 Export
```

### 1. Map the topic
Before any searching it lists 5 to 10 sub-topics a good test would cover and weights them by importance. For exam-style subjects (AP, SAT, certifications) it starts with the official outline, because that defines what counts as in scope.

### 2. Research
It searches each sub-topic separately, aiming for 10 to 25 pages for a 15-question test, with at most 3 pages from any one site so no single voice dominates. It looks for four kinds of material:

- **Authoritative content**: official docs, course outlines, open textbooks, university notes. Correct answers come from here.
- **Question style**: released exams, sample questions, scoring guides. Used to calibrate depth and wording, never copied.
- **Misconceptions**: examiner reports, "common mistakes" articles, forum threads. Wrong answers come from here.
- **Currency**: for anything that changes (laws, versions, statistics), it confirms the current state.

Every fact goes into a `research.md` notes file with its URL. Questions are written from those notes.

### 3. Blueprint
A table of sub-topic, number of questions, cognitive level (Remember, Understand, Apply, Analyze) and difficulty. This keeps coverage proportional and prevents a test made only of easy recall.

### 4. Write
Each question is a record with a stem, options, the correct answer, an explanation, a sub-topic and source URLs. The craft rules (see `references/question-craft.md`):

- One correct answer, three plausible distractors built from real misconceptions, near-misses, outdated practices or right-idea-wrong-detail.
- Self-contained stems. No "according to the lecture", no "as shown above". Code or data goes inside the question.
- No "all of the above" or "none of the above".
- Absolute words ("always", "never") and hedge words ("sometimes", "may") must not appear only on the correct or only on the wrong options.
- **15/15/70 length rule.** Students learn to pick the longest answer. The correct option should be the shortest in about 15% of questions, the longest in about 15%, and in the middle in the other 70%.
- Correct answers spread evenly across A to D.
- Inspired, never copied. Stems and options are the skill's own wording.

### 5. Audit
Questions are saved to `questions.json` and checked by a script:

```bash
python3 scripts/qtool.py audit questions.json
```

It reports **errors** (must fix) and **warnings** (fix unless there is a reason):

| Check | Level |
|-------|-------|
| Not exactly 4 options, bad answer index, duplicate options | error |
| Missing explanation or missing source URL | error |
| Banned phrases (lecture references, "all of the above", "both A and B") | error |
| Duplicate stems | error |
| Answer letter used in more than 40% of questions, or 4 in a row | warning |
| Correct option shortest or longest in more than 30% of questions, or never | warning |
| Correct option 2.5x longer than every distractor | warning |
| Absolute or hedge words only on the correct option, or on every wrong option | warning |

Example output:

```
Answer position: {'A': '3 (25%)', 'B': '4 (33%)', 'C': '3 (25%)', 'D': '2 (16%)'}
Correct-option length: {'shortest': '2 (16%)', 'longest': '2 (16%)', 'middle': '8 (66%)'} target ~15/15/70
12 questions, 0 errors, 1 warnings
WARN    Q7: only the correct option uses an absolute word
```

### 6. Verify
It re-reads the cited page for at least a third of the questions and confirms the exact fact. Any answer it cannot re-confirm is rewritten or removed. Code is run, and math answers are computed rather than recalled.

### 7. Export

```bash
python3 scripts/qtool.py export questions.json --format md     # test + answer key
python3 scripts/qtool.py export questions.json --format gift   # Moodle: Question bank > Import > GIFT
python3 scripts/qtool.py export questions.json --format csv    # flashcards
```

## The `questions.json` format

```json
{
  "title": "Python Basics",
  "topic": "Python",
  "level": "Intro programming",
  "questions": [
    {
      "type": "mcq",
      "stem": "Which keyword defines a class in Python?",
      "options": ["def", "class", "object", "struct"],
      "answer": 1,
      "explanation": "class introduces a class definition. def defines functions...",
      "difficulty": "easy",
      "subtopic": "Classes",
      "sources": ["https://docs.python.org/3/tutorial/classes.html"]
    },
    {"type": "tf", "stem": "Lists are mutable in Python.", "answer": true,
     "explanation": "...", "sources": ["..."]},
    {"type": "short", "stem": "Which built-in returns an object's length?", "answer": "len",
     "accept": ["len()"], "explanation": "...", "sources": ["..."]}
  ]
}
```

`answer` for multiple choice is the zero-based index of the correct option. See `examples/sample-questions.json`.

## Repository layout

```
SKILL.md                      the skill: workflow and rules Claude follows
scripts/qtool.py              audit and export tool (standard library only)
references/question-craft.md  stems, distractors, feedback, length and position balance
references/difficulty.md      what easy, standard and challenging mean
examples/sample-questions.json
```

## Special cases it handles

Health, legal and financial topics (tests established facts, notes that application depends on the situation), contested topics (asks about positions, not one "right" opinion), math and science (answers computed in code, distractors from typical error paths), review mode (audit and improve questions you paste in), and large banks of 50+ questions (written and audited in batches).

## Credits

The question-quality rules (answer-length balancing, self-contained stems, distractor strategies, GIFT export) are adapted from [moodle-mcq](https://github.com/danielcregg/moodle-mcq) by Daniel Cregg, MIT licensed. This project replaces its lecture-slide input with web research, adds sourcing and verification, true/false and short-answer types, and a standalone audit script.

## Contributing

Issues and pull requests are welcome. Good first contributions: more export formats (Kahoot, Google Forms, Canvas QTI), more audit checks, better difficulty calibration.

## License

MIT. See `LICENSE`.

---
name: test-question-builder
description: Research a topic on the web and write original, high-quality test questions (multiple choice, true/false, short answer) with answer keys, explanations and sources. Use when someone wants a quiz, practice test, exam questions or study questions on any topic ("make me a test on X", "quiz me on X", "practice questions for X", "write exam questions about X"), with or without course material attached.
---

# Test Question Builder

Turn any topic into a set of good test questions. Research what the topic really covers, study how good questions on it are written, then write your own original questions with plausible wrong answers, explanations and sources.

This is a framework for question quality (adapted from a Moodle MCQ skill) driven by web research instead of lecture slides.

## Non-negotiable principles

1. **Inspired, never copied.** Sources teach you what is tested, what students get wrong and how experts phrase things. Every stem and option is your own wording. Never paste a question from a quiz site, textbook or past exam. Quote at most a short phrase, and only when the exact wording matters.
2. **Every correct answer is verified.** Each answer must be supported by at least one page you actually read (not just a search snippet). If you cannot verify it, drop the question.
3. **Self-contained stems.** No "according to the lecture", "as shown above" or "in the example". Include any code, data or scenario inside the question.
4. **One defensible answer.** Experts should agree unanimously. Avoid contested claims unless the stem says whose view it asks about.

## Inputs to settle (ask only what is missing, max one short question)

- Topic and level (middle school, AP, college intro, professional)
- Number of questions (default 15)
- Difficulty: easy / standard / challenging (default standard)
- Type mix (default: mostly 4-option MCQ, a few true/false and short answer)
- Format wanted (default: a readable test plus answer key; also offer GIFT for Moodle or CSV for flashcards)
- Any course material or syllabus the person attached. Treat it as the scope; the web fills gaps and sharpens distractors.

If the request is clear, start without asking.

## Workflow

### 1. Map the topic (no searching yet)
List 5 to 10 sub-topics that a test on this should cover. Weight them by importance. For exam-style topics (AP, SAT, certifications), the official course or exam outline is the best map, so search for it first.

### 2. Research (use web search, scale to the question count)
Aim for 10 to 25 distinct pages for a 15-question test. Search each sub-topic separately with short queries. Gather:
- **Authoritative content**: official docs, course outlines, textbooks-in-the-open, university notes, standards bodies. This is where correct answers come from.
- **Question style**: published sample questions, released exams, scoring guides and examiner reports. Read them to learn style, depth and cognitive level, not to copy.
- **Misconceptions**: "common mistakes", "students often confuse", examiner commentary, forum threads, myth-busting articles. This is where good distractors come from.
- **Currency**: for anything that changes (laws, versions, statistics, best practices), confirm the current state.

Prefer original sources over aggregators. Cap pages per site at 3 so one voice does not dominate. Skip answer-farm sites for facts.

Keep a running notes file `research.md` in the working folder: one line per fact with its URL. Questions are written from this file, so every question can cite its source.

### 3. Plan the blueprint
Before writing, produce a small table: sub-topic, number of questions, cognitive level (Remember / Understand / Apply / Analyze), difficulty. Check coverage is proportional to importance and that levels fit the chosen difficulty (see references/difficulty.md).

### 4. Write the questions
For each question, create a record with: type, stem, options, correct index, explanation (why the answer is right and why each distractor is wrong), difficulty, sub-topic, source URLs.

Rules (full detail in references/question-craft.md):
- 4 options for MCQ, exactly one correct. Never "all of the above" or "none of the above".
- Stem poses a complete question and works without the options.
- Distractors are real misconceptions, near-misses, outdated practices or right-idea-wrong-detail. No joke options, no unrelated domains.
- Parallel grammar and similar specificity across options. Hedge words ("sometimes", "may") and absolutes ("always", "never") must not appear only on the correct or only on the wrong answers.
- Vary the correct position so A, B, C and D each hold roughly 25%.
- **Length balance (15/15/70):** the correct option should be the shortest in about 15% of questions, the longest in about 15%, and in the middle for the rest. Adjust by editing distractors or trimming the answer, never by moving the answer.
- Avoid pure trivia (exact dates, statistics) unless the topic is trivia. Prefer why/how/apply.
- Use the same terminology a student would meet in the field.
- Do not make questions answer each other.

### 5. Audit with the script
Write the questions to `questions.json` in the schema below and run:

```
python3 scripts/qtool.py audit questions.json
```

It checks option count, answer-position spread, 15/15/70 length balance, banned phrases (lecture references, "all of the above"), duplicate stems, absolutes/hedges skew, and missing sources or explanations. Fix every error, and fix warnings unless there is a reason not to. Re-run until clean.

### 6. Verify
Spot-check at least a third of the questions against their sources by re-reading the cited page for the exact fact. Any question whose answer you cannot re-confirm is rewritten or removed. For code, run it.

### 7. Export and deliver
```
python3 scripts/qtool.py export questions.json --format md     # test + answer key
python3 scripts/qtool.py export questions.json --format gift   # Moodle import
python3 scripts/qtool.py export questions.json --format csv    # flashcards (Quizlet/Anki)
```
Deliver the test (student copy), the answer key with explanations, and a sources list. Send files with SendUserFile. Mention the difficulty you aimed for and anything that was thin on sources.

## questions.json schema

```json
{
  "title": "Photosynthesis Quiz",
  "topic": "Photosynthesis",
  "level": "High school biology",
  "questions": [
    {
      "type": "mcq",
      "stem": "A plant is kept in green light only. Which statement best predicts its rate of photosynthesis?",
      "options": ["...", "...", "...", "..."],
      "answer": 2,
      "explanation": "Why correct, and why each wrong option fails.",
      "difficulty": "standard",
      "subtopic": "Light reactions",
      "sources": ["https://example.org/page"]
    },
    {"type": "tf", "stem": "...", "answer": true, "explanation": "...", "sources": ["..."]},
    {"type": "short", "stem": "...", "answer": "accepted answer", "accept": ["alt 1", "alt 2"], "explanation": "...", "sources": ["..."]}
  ]
}
```
`answer` for MCQ is the zero-based index of the correct option.

## Special cases

- **Quote or paraphrase checks:** if a question tests wording from a specific text, write the passage into the stem yourself or ask the user to provide it. Do not reproduce copyrighted passages.
- **Health, legal, financial topics:** test established facts and principles only, and note that application depends on the situation.
- **Math and science problems:** compute the answer in code and build distractors from typical error paths (sign error, unit slip, forgotten step).
- **Languages:** use authentic examples from sources; check accents and forms against a dictionary page.
- **Contested topics:** frame as "According to X school of thought" or test knowledge of the positions, never of one "right" opinion.
- **Review mode:** if the user pastes existing questions, audit them with the same script, fix weak distractors using research, and show before and after.
- **Question-bank requests (50+):** research and write in batches by sub-topic, auditing each batch, so quality does not drop late in the set.

## Final checklist

- Every question has an explanation and at least one verified source
- No copied wording from any source
- No lecture or slide references, no "all/none of the above"
- Answer positions balanced; 15/15/70 length rule met within one question
- Difficulty matches the request (references/difficulty.md)
- Audit script reports no errors

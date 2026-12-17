#!/usr/bin/env python3
"""Audit and export test questions.

  qtool.py audit questions.json
  qtool.py export questions.json --format md|gift|csv [--out DIR]
"""
import argparse, csv, json, re, sys
from collections import Counter
from pathlib import Path

BANNED = [r"all of the above", r"none of the above", r"both [a-d] and [a-d]",
          r"according to the (lecture|slides?|text|notes|reading)", r"as (shown|seen|discussed) (above|in|on)",
          r"on slide \d+", r"in the (example|demo) (above|earlier)"]
ABSOLUTE = re.compile(r"\b(always|never|only|entirely|completely|all|none|cannot|must)\b", re.I)
HEDGE = re.compile(r"\b(sometimes|may|might|often|usually|can|generally|typically)\b", re.I)
LETTERS = "ABCD"


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data, data.get("questions", [])


def plain_len(s):
    return len(re.sub(r"<[^>]+>", "", s).strip())


def audit(path):
    data, qs = load(path)
    errors, warns = [], []
    mcqs = [q for q in qs if q.get("type", "mcq") == "mcq"]
    for i, q in enumerate(qs, 1):
        t = q.get("type", "mcq")
        tag = f"Q{i}"
        if not q.get("stem", "").strip():
            errors.append(f"{tag}: empty stem")
        if not q.get("explanation", "").strip():
            errors.append(f"{tag}: missing explanation")
        if not q.get("sources"):
            errors.append(f"{tag}: no source URL (every answer must be verified)")
        text = q.get("stem", "") + " " + " ".join(q.get("options", []) if t == "mcq" else [])
        for pat in BANNED:
            if re.search(pat, text, re.I):
                errors.append(f"{tag}: banned phrase /{pat}/")
        if t == "mcq":
            opts = q.get("options", [])
            if len(opts) != 4:
                errors.append(f"{tag}: needs exactly 4 options (has {len(opts)})")
                continue
            if not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < 4:
                errors.append(f"{tag}: answer must be index 0-3")
                continue
            if len({o.strip().lower() for o in opts}) < 4:
                errors.append(f"{tag}: duplicate options")
            if any(plain_len(o) < 2 for o in opts):
                errors.append(f"{tag}: empty or one-character option")
            a = q["answer"]
            wrong = [o for j, o in enumerate(opts) if j != a]
            if ABSOLUTE.search(opts[a]) and not any(ABSOLUTE.search(w) for w in wrong):
                warns.append(f"{tag}: only the correct option uses an absolute word")
            if not ABSOLUTE.search(opts[a]) and all(ABSOLUTE.search(w) for w in wrong):
                warns.append(f"{tag}: every wrong option uses an absolute word (gives answer away)")
            if HEDGE.search(opts[a]) and not any(HEDGE.search(w) for w in wrong):
                warns.append(f"{tag}: only the correct option uses a hedge word")
            lens = [plain_len(o) for o in opts]
            if lens[a] >= 2.5 * max(l for j, l in enumerate(lens) if j != a):
                warns.append(f"{tag}: correct option is 2.5x longer than every distractor")
        elif t == "tf":
            if not isinstance(q.get("answer"), bool):
                errors.append(f"{tag}: tf answer must be true/false")
        elif t == "short":
            if not str(q.get("answer", "")).strip():
                errors.append(f"{tag}: short answer missing")
        else:
            errors.append(f"{tag}: unknown type {t}")

    stems = [re.sub(r"\W+", " ", q.get("stem", "").lower()).strip() for q in qs]
    for s, c in Counter(stems).items():
        if c > 1:
            errors.append(f"duplicate stem: {s[:50]}...")

    if mcqs:
        pos = Counter(LETTERS[q["answer"]] for q in mcqs if isinstance(q.get("answer"), int) and 0 <= q["answer"] < 4)
        n = sum(pos.values())
        print("Answer position:", {k: f"{pos[k]} ({100*pos[k]//max(n,1)}%)" for k in LETTERS})
        if n >= 8:
            for k in LETTERS:
                if pos[k] / n > 0.40:
                    warns.append(f"answer {k} used {pos[k]}/{n} times")
            ans = [LETTERS[q["answer"]] for q in mcqs if isinstance(q.get("answer"), int) and 0 <= q["answer"] < 4]
            for i in range(len(ans) - 3):
                if len(set(ans[i:i + 4])) == 1:
                    warns.append(f"four of the same answer letter in a row near MCQ {i+1}")
                    break
        cls = Counter()
        for q in mcqs:
            opts = q.get("options", [])
            if len(opts) == 4 and isinstance(q.get("answer"), int) and 0 <= q["answer"] < 4:
                lens = [plain_len(o) for o in opts]
                a = lens[q["answer"]]
                if a == max(lens) and lens.count(a) == 1:
                    cls["longest"] += 1
                elif a == min(lens) and lens.count(a) == 1:
                    cls["shortest"] += 1
                else:
                    cls["middle"] += 1
        n = sum(cls.values())
        if n:
            print("Correct-option length:", {k: f"{cls[k]} ({100*cls[k]//n}%)" for k in ("shortest", "longest", "middle")}, "target ~15/15/70")
            if n >= 8:
                for k in ("shortest", "longest"):
                    if cls[k] / n > 0.30:
                        warns.append(f"correct option is {k} in {100*cls[k]//n}% of MCQs (target ~15%)")
                    if cls[k] == 0:
                        warns.append(f"correct option is never {k} (target ~15%)")
    print(f"{len(qs)} questions, {len(errors)} errors, {len(warns)} warnings")
    for e in errors:
        print("ERROR  ", e)
    for w in warns:
        print("WARN   ", w)
    return 1 if errors else 0


def gift_esc(s):
    return re.sub(r"([~=#{}:])", r"\\\1", s).replace("\n", "\\n")


def export(path, fmt, outdir):
    data, qs = load(path)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9]+", "_", data.get("title", "quiz")).strip("_") or "quiz"
    title = data.get("title", "Quiz")
    if fmt == "md":
        test = [f"# {title}", ""]
        if data.get("level"):
            test += [f"*{data['level']}*", ""]
        test += ["Name: ____________________   Date: ____________", ""]
        key = [f"# {title}: Answer Key", ""]
        srcs = []
        for i, q in enumerate(qs, 1):
            t = q.get("type", "mcq")
            test.append(f"**{i}.** {q['stem']}")
            test.append("")
            if t == "mcq":
                for j, o in enumerate(q["options"]):
                    test.append(f"{LETTERS[j]}) {o}  ")
                ans = f"{LETTERS[q['answer']]}) {q['options'][q['answer']]}"
            elif t == "tf":
                test.append("True / False")
                ans = "True" if q["answer"] else "False"
            else:
                test.append("Answer: ______________________________")
                ans = q["answer"]
            test.append("")
            key += [f"**{i}.** {ans}", "", q.get("explanation", ""), ""]
            for u in q.get("sources", []):
                if u not in srcs:
                    srcs.append(u)
        key += ["## Sources", ""] + [f"- {u}" for u in srcs]
        (out / f"{slug}_test.md").write_text("\n".join(test), encoding="utf-8")
        (out / f"{slug}_answer_key.md").write_text("\n".join(key), encoding="utf-8")
        print("wrote", out / f"{slug}_test.md", out / f"{slug}_answer_key.md")
    elif fmt == "gift":
        lines = [f"$CATEGORY: {title}", ""]
        for i, q in enumerate(qs, 1):
            name = f"Q{i:02d}_{re.sub(r'[^A-Za-z0-9]+', '_', q.get('subtopic', 'Question'))[:30]}"
            fb = gift_esc(q.get("explanation", ""))
            t = q.get("type", "mcq")
            if t == "mcq":
                lines.append(f"::{name}::{gift_esc(q['stem'])}{{")
                for j, o in enumerate(q["options"]):
                    lines.append(f"{'=' if j == q['answer'] else '~'}{gift_esc(o)}")
                lines.append(f"####{fb}")
                lines.append("}")
            elif t == "tf":
                lines.append(f"::{name}::{gift_esc(q['stem'])}{{{'TRUE' if q['answer'] else 'FALSE'}####{fb}}}")
            else:
                accepted = [q["answer"]] + q.get("accept", [])
                lines.append(f"::{name}::{gift_esc(q['stem'])}{{" + " ".join("=" + gift_esc(a) for a in accepted) + "}")
            lines.append("")
        (out / f"{slug}.gift").write_text("\n".join(lines), encoding="utf-8")
        print("wrote", out / f"{slug}.gift")
    elif fmt == "csv":
        with open(out / f"{slug}_flashcards.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["front", "back"])
            for q in qs:
                t = q.get("type", "mcq")
                front = q["stem"]
                if t == "mcq":
                    front += "\n" + "\n".join(f"{LETTERS[j]}) {o}" for j, o in enumerate(q["options"]))
                    back = f"{LETTERS[q['answer']]}) {q['options'][q['answer']]}"
                elif t == "tf":
                    back = "True" if q["answer"] else "False"
                else:
                    back = q["answer"]
                w.writerow([front, back + "\n\n" + q.get("explanation", "")])
        print("wrote", out / f"{slug}_flashcards.csv")
    else:
        sys.exit("unknown format")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("audit"); a.add_argument("file")
    e = sp.add_parser("export"); e.add_argument("file"); e.add_argument("--format", required=True, choices=["md", "gift", "csv"]); e.add_argument("--out", default="out")
    args = p.parse_args()
    if args.cmd == "audit":
        sys.exit(audit(args.file))
    export(args.file, args.format, args.out)

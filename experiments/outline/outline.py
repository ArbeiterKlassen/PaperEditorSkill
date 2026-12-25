"""Read-only outline planner and literal TeX heading comparator."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

COMMAND = {"conference": "section", "report": "chapter"}
ROOT = Path(__file__).resolve().parent / "profiles"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key")
    return obj


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "invalid fields")


def token(value):
    return isinstance(value, str) and re.fullmatch("[a-z][a-z0-9-]{0,39}", value)


def plain(value):
    return isinstance(value, str) and 0 < len(value) <= 200 and value.isprintable() and value.strip() == value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def registry(root):
    seen = set()
    for path in sorted(root.glob("*.json")):
        require(path.is_file() and not path.is_symlink(), "invalid profile path")
        raw = path.read_bytes()
        p = json.loads(raw.decode(), object_pairs_hook=unique)
        fields(p, "schema id version kind variants")
        require(p["schema"] == "outline/1" and p["kind"] in tuple(COMMAND), "unsupported profile")
        require(token(p["id"]) and p["id"] not in seen, "invalid or duplicate id")
        seen.add(p["id"])
        require(isinstance(p["version"], str) and re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", p["version"]), "invalid version")
        variants = p["variants"]
        require(type(variants) is list and variants, "variants required")
        ids = set()
        for v in variants:
            fields(v, "id when why titles")
            require(token(v["id"]) and v["id"] not in ids, "invalid or duplicate variant")
            ids.add(v["id"])
            require(v["when"] in ("short", "full") and plain(v["why"]), "invalid rule")
            titles = v["titles"]
            require(type(titles) is list and titles and all(plain(t) and not re.search(r"[{}%\\]", t) for t in titles), "invalid titles")
            require(len(set(titles)) == len(titles), "duplicate titles")
            yield dict(v, key=p["id"] + "/" + v["id"], kind=p["kind"],
                       version=p["version"], profile_sha256=digest(raw))


def compare(raw, command, expected):
    pattern = re.compile(r"^\s*\\" + command + r"\{([^{}%\\]+)\}\s*(?:%.*)?$")
    found, uncertain = [], []
    literal = None
    for line, text in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if literal:
            if text.strip() == "\\end{" + literal + "}":
                literal = None
            continue
        # A percent preceded by an odd run of backslashes is literal.
        for i, char in enumerate(text):
            if char == "%" and (i - len(text[:i].rstrip("\\"))) % 2 == 0:
                text = text[:i]
                break
        begin = re.match(r"^\s*\\begin\{(verbatim\*?|Verbatim|lstlisting|minted|comment)\}", text)
        if begin:
            literal = begin[1]
            continue
        m = pattern.fullmatch(text)
        if m:
            found.append(dict(line=line, title=m[1]))
        elif re.search(r"\\(" + command + r"\b|input\b|include\b)", text):
            uncertain.append(line)
    if literal:
        uncertain.append(line)
    actual = [x["title"] for x in found]
    return dict(rule="literal-headings/1", command=command, headings=found,
                unresolved_lines=uncertain, missing=[t for t in expected if t not in actual],
                extra=[x for x in found if x["title"] not in expected],
                status="UNRESOLVED" if uncertain else "MATCH" if actual == expected else "DIFF")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=COMMAND)
    parser.add_argument("length", choices=["short", "full", "unknown"])
    parser.add_argument("--choose")
    parser.add_argument("--reason")
    parser.add_argument("--tex", type=Path)
    args = parser.parse_args()
    candidates = [dict(v, matches=v["when"] == args.length)
                  for v in registry(ROOT) if v["kind"] == args.kind]
    require(candidates, "no compatible profile")
    out = dict(schema="outline-result/1", kind=args.kind, length=args.length,
               candidates=candidates, selected=None, release="NOT_EVALUATED")
    code = 0
    if args.choose is None:
        require(args.reason is None and args.tex is None, "choose a variant first")
    else:
        selected = next((v for v in candidates if v["key"] == args.choose), None)
        require(selected and plain(args.reason), "valid selection and reason required")
        out.update(selected=args.choose, reason=args.reason)
        if args.tex:
            raw = args.tex.read_bytes()
            audit = compare(raw, COMMAND[args.kind], selected["titles"])
            out["comparison"] = dict(audit, file=str(args.tex), sha256=digest(raw))
            code = 0 if audit["status"] == "MATCH" else 1
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RecursionError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)

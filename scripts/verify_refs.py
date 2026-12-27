#!/usr/bin/env python3
"""Verify references against Crossref and OpenAlex.
Input: JSON list of {title, doi?, year?}.
Output: MATCH / MISMATCH / NOT_FOUND per ref with the record found.
Only reports what the databases return. It never invents metadata."""
import json, sys, urllib.request, urllib.parse, difflib

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "paper-generation-skill/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def norm(s):
    return "".join(ch.lower() for ch in (s or "") if ch.isalnum())

def ratio(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()

def candidates(ref):
    title, doi = ref.get("title", ""), ref.get("doi", "")
    out = []
    try:
        if doi:
            item = get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""))["message"]
            out.append({"title": (item.get("title") or [""])[0],
                        "year": ((item.get("issued") or {}).get("date-parts") or [[None]])[0][0],
                        "venue": (item.get("container-title") or [""])[0],
                        "doi": item.get("DOI", ""), "source": "Crossref"})
        else:
            q = urllib.parse.urlencode({"query.bibliographic": title, "rows": 5})
            for item in get("https://api.crossref.org/works?" + q)["message"]["items"]:
                out.append({"title": (item.get("title") or [""])[0],
                            "year": ((item.get("issued") or {}).get("date-parts") or [[None]])[0][0],
                            "venue": (item.get("container-title") or [""])[0],
                            "doi": item.get("DOI", ""), "source": "Crossref"})
    except Exception:
        pass
    try:
        if doi:
            w = get("https://api.openalex.org/works/https://doi.org/" + doi)
            works = [w]
        else:
            q = urllib.parse.urlencode({"search": title, "per-page": 5, "mailto": "paper-skill@example.com"})
            works = get("https://api.openalex.org/works?" + q)["results"]
        for w in works:
            out.append({"title": w.get("display_name") or "",
                        "year": w.get("publication_year"),
                        "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "",
                        "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
                        "source": "OpenAlex"})
    except Exception:
        pass
    try:
        q = urllib.parse.urlencode({"query": title, "fields": "title,year,venue,externalIds", "limit": 5})
        for w in get("https://api.semanticscholar.org/graph/v1/paper/search?" + q).get("data", []):
            out.append({"title": w.get("title") or "", "year": w.get("year"),
                        "venue": w.get("venue") or "",
                        "doi": (w.get("externalIds") or {}).get("DOI") or "",
                        "source": "Semantic Scholar"})
    except Exception:
        pass
    return out

def check(ref):
    title = ref.get("title", "")
    cands = candidates(ref)
    if not cands:
        return ("NOT_FOUND", title, "no record in Crossref or OpenAlex")
    def score(c):
        v = ratio(title, c["title"])
        if ref.get("year") and c["year"] and int(ref["year"]) != int(c["year"]):
            v -= 0.3
        return v
    best = max(cands, key=score)
    r = ratio(title, best["title"])
    info = f"[{best['source']}] ({best['year']}) {best['title']}. {best['venue']}. DOI:{best['doi']} title_similarity={r:.2f}"
    status = "MATCH" if r >= 0.85 else "MISMATCH"
    if ref.get("year") and best["year"] and int(ref["year"]) != int(best["year"]):
        status = "MISMATCH"
        info += f" [year differs: claimed {ref['year']}]"
    if ref.get("doi") and best["doi"] and ref["doi"].lower() != best["doi"].lower():
        status = "MISMATCH"
        info += " [doi differs]"
    return (status, title, info)

if __name__ == "__main__":
    refs = json.load(open(sys.argv[1], encoding="utf-8"))
    bad = 0
    for ref in refs:
        status, title, info = check(ref)
        bad += status != "MATCH"
        print(f"{status}\t{title}\t{info}")
    print(f"# total={len(refs)} not_matched={bad}")
    sys.exit(1 if bad else 0)

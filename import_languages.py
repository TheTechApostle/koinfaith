"""Load the Igbo and Hausa Bibles that ship with KOIN.

Usage (in the mcw folder):  python import_languages.py
Safe to run again: each language is replaced, others are left alone.
"""
import json, os
import app                      # loads .env, so DATABASE_URL is set
import pgdb as sqlite3

FILES = {"ig": "ig_biuo.json", "ha": "ha_bsrk.json"}

def rows(lang, path):
    books = json.load(open(path, encoding="utf-8-sig"))
    if len(books) != 66: raise SystemExit(f"{path}: expected 66 books, found {len(books)}")
    for (name, _), book in zip(app.BOOKS, books):      # same order; names stay English for lookups
        for c, chapter in enumerate(book["chapters"], 1):
            for v, text in enumerate(chapter, 1):
                if text.strip(): yield (name, c, v, lang, text.strip())

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    con = sqlite3.connect(app.DB)
    for lang, filename in FILES.items():
        data = list(rows(lang, os.path.join(here, filename)))
        print(f"Loading {lang}: {len(data)} verses, please wait…")
        con.execute("delete from verses where lang=?", (lang,))
        con.executemany("insert or replace into verses values(?,?,?,?,?)", data)
        con.commit()
    con.close()
    print("Done. Restart KOIN and open the Bible tab.")

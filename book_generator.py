#!/usr/bin/env python3
"""
Generátor knih pro výuku jazyků.
Vytvoří interaktivní HTML soubor s příběhem v angličtině nebo němčině
a klikatelným překladem slov do češtiny.
"""

import anthropic
import json
import re
import sys
import os
import webbrowser
from pathlib import Path
from datetime import datetime


def get_client():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Pro generování potřebujete Anthropic API klíč.")
        print("Získejte ho zdarma na: https://console.anthropic.com/")
        api_key = input("Zadejte API klíč: ").strip()
        if not api_key:
            print("Chyba: API klíč nebyl zadán.")
            sys.exit(1)
    return anthropic.Anthropic(api_key=api_key)


def collect_inputs():
    print("\n" + "=" * 52)
    print("    GENERÁTOR KNIH PRO VÝUKU JAZYKŮ")
    print("=" * 52 + "\n")

    print("Vyberte jazyk:")
    print("  1. Angličtina (English)")
    print("  2. Němčina (Deutsch)")
    while True:
        c = input("Volba (1/2): ").strip()
        if c in ("1", "2"):
            break
        print("Zadejte 1 nebo 2.")
    language = "English" if c == "1" else "German"
    lang_cs = "Angličtina" if c == "1" else "Němčina"

    levels = ["A1", "A2", "B1", "B2", "C1", "C2"]
    descs = [
        "Začátečník – very basic 500 words",
        "Základní – elementary 1000 words",
        "Mírně pokročilý – intermediate",
        "Pokročilý – upper-intermediate",
        "Výrazně pokročilý – advanced",
        "Téměř rodilý mluvčí – proficient",
    ]
    print("\nVyberte úroveň jazyka:")
    for i, (l, d) in enumerate(zip(levels, descs), 1):
        print(f"  {i}. {l} — {d}")
    while True:
        c = input("Volba (1-6): ").strip()
        if c.isdigit() and 1 <= int(c) <= 6:
            level = levels[int(c) - 1]
            break
        print("Zadejte číslo 1 až 6.")

    genres_en = ["Adventure", "Fantasy", "Science Fiction", "Mystery", "Romance", "Historical", "Comedy", "Thriller"]
    genres_cs = ["Dobrodružství", "Fantasy", "Sci-Fi", "Detektivka", "Romance", "Historický", "Humor", "Thriller"]
    print("\nVyberte žánr:")
    for i, g in enumerate(genres_cs, 1):
        print(f"  {i}. {g}")
    while True:
        c = input("Volba (1-8): ").strip()
        if c.isdigit() and 1 <= int(c) <= 8:
            genre = genres_en[int(c) - 1]
            genre_cs = genres_cs[int(c) - 1]
            break
        print("Zadejte číslo 1 až 8.")

    print("\nZadejte téma nebo hlavní motiv příběhu:")
    print("  (např. 'ztracený poklad', 'přátelství ve škole', 'výlet do Japonska')")
    topic = input("Téma: ").strip() or "adventure and friendship"

    print("\nKolik stran má mít kniha?  (1 strana ≈ 250 slov, doporučeno 3–8)")
    while True:
        c = input("Počet stran (1-15): ").strip()
        if c.isdigit() and 1 <= int(c) <= 15:
            pages = int(c)
            break
        print("Zadejte číslo 1 až 15.")

    return language, lang_cs, level, genre, genre_cs, topic, pages


def generate_story(client, language, level, genre, topic, pages):
    level_guide = {
        "A1": "Only the most basic 500 words. Very short sentences (5-8 words). Present tense mostly.",
        "A2": "Basic 1000-word vocabulary. Short sentences. Past and present tense. Simple connectors.",
        "B1": "Intermediate vocabulary. Varied sentence length. Multiple tenses. Clear narrative.",
        "B2": "Upper-intermediate vocabulary. Complex sentences. Rich descriptions. Idiomatic expressions.",
        "C1": "Advanced vocabulary. Complex structures. Literary devices. Sophisticated style.",
        "C2": "Near-native sophistication. Full vocabulary range. Nuanced, stylistic expression.",
    }

    word_count = pages * 250
    print(f"\nGeneruji příběh v {language} (~{word_count} slov)…")
    print("Může trvat 30–90 sekund, prosím čekejte…")

    message = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=min(4096, word_count * 2 + 200),
        messages=[{
            "role": "user",
            "content": (
                f"Write a {genre.lower()} story in {language} about: \"{topic}\"\n\n"
                f"Language requirements:\n"
                f"- Level: {level} — {level_guide[level]}\n"
                f"- Total length: approximately {word_count} words\n"
                f"- Write ONLY in {language}\n\n"
                "Format:\n"
                "- First line: story title prefixed with # (e.g. # The Lost Key)\n"
                "- Use ## Chapter headings if longer than 3 pages\n"
                "- Natural flowing paragraphs\n\n"
                "Write the complete story now:"
            ),
        }],
    )
    return message.content[0].text


def get_translations(client, story_text, language, level):
    num_words = {"A1": 80, "A2": 120, "B1": 160, "B2": 200, "C1": 250, "C2": 300}.get(level, 150)
    print("Generuji překlady slovíček…")

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{
            "role": "user",
            "content": (
                f"You are a language teacher. Create vocabulary for Czech students learning {language} at {level}.\n\n"
                f"TEXT (excerpt):\n{story_text[:4000]}\n\n"
                f"Select the {num_words} most useful words for a Czech learner at {level}.\n"
                "EXCLUDE: articles, basic prepositions, basic conjunctions, numbers, character names.\n"
                "INCLUDE: nouns, verbs, adjectives, adverbs, useful phrases.\n\n"
                "Return ONLY valid JSON (no other text):\n"
                '{"word": {"cs": "překlad", "pos": "noun/verb/adjective/adverb/phrase", '
                '"example": "Short example sentence."}, ...}\n\n'
                "Lowercase keys only. Return ONLY the JSON object."
            ),
        }],
    )

    raw = message.content[0].text.strip()
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start >= 0 and end > start:
        try:
            return json.loads(raw[start:end])
        except json.JSONDecodeError as exc:
            print(f"Varování: nepodařilo se načíst překlady ({exc})")
    return {}


def story_to_html(text, translations):
    word_re = re.compile(r"[A-Za-zÄÖÜäöüßÀ-öø-ÿ']+(?:-[A-Za-zÄÖÜäöüßÀ-öø-ÿ']+)*")

    def wrap(m):
        word = m.group(0)
        key = word.lower().strip(".,!?;:\"'()[]{}—–-")
        if key in translations:
            return f'<span class="w" data-w="{key}">{word}</span>'
        return word

    parts = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            parts.append("")
        elif s.startswith("####"):
            parts.append(f"<h4>{s[4:].strip()}</h4>")
        elif s.startswith("###"):
            parts.append(f"<h3>{s[3:].strip()}</h3>")
        elif s.startswith("##"):
            parts.append(f"<h2>{s[2:].strip()}</h2>")
        elif s.startswith("#"):
            parts.append(f"<h1>{s[1:].strip()}</h1>")
        else:
            parts.append(f"<p>{word_re.sub(wrap, s)}</p>")
    return "\n".join(parts)


def build_html(story_text, translations, title, lang_cs, level, genre_cs):
    story_html = story_to_html(story_text, translations)
    trans_json = json.dumps(translations, ensure_ascii=False)
    n_words = len(translations)

    return f"""<!DOCTYPE html>
<html lang="cs">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  :root{{--bg:#faf8f2;--text:#2a2218;--acc:#8b4513;--acc2:#c17f3e;
        --mu:#7a6a54;--brd:#e0d6c8;--hl:#fff8e1;
        --tbg:#1a1410;--ttx:#f5f0e8;}}
  *{{box-sizing:border-box;margin:0;padding:0;}}
  body{{background:var(--bg);color:var(--text);
       font-family:Georgia,'Times New Roman',serif;
       font-size:19px;line-height:1.85;}}
  .book{{max-width:700px;margin:0 auto;padding:30px 22px 110px;}}
  .header{{text-align:center;border-bottom:2px solid var(--brd);
           padding-bottom:22px;margin-bottom:32px;}}
  .badges{{display:flex;justify-content:center;gap:7px;flex-wrap:wrap;margin-bottom:10px;}}
  .badge{{background:var(--acc);color:#fff;padding:3px 11px;border-radius:20px;
          font-size:12px;font-family:-apple-system,sans-serif;font-weight:500;}}
  .hint{{color:var(--mu);font-size:13px;font-family:-apple-system,sans-serif;}}
  h1{{font-size:2em;margin-bottom:6px;line-height:1.2;}}
  h2{{font-size:1.45em;margin:38px 0 15px;color:var(--acc);}}
  h3{{font-size:1.2em;margin:26px 0 11px;}}
  h4{{font-size:1.05em;margin:18px 0 8px;font-style:italic;}}
  p{{margin-bottom:1.25em;text-align:justify;hyphens:auto;}}
  .w{{cursor:pointer;border-bottom:1px dashed var(--acc2);
      transition:background .1s;border-radius:2px;padding:0 1px;}}
  .w:hover{{background:var(--hl);}}
  .w.on{{background:var(--hl);border-bottom:2px solid var(--acc);}}
  #tip{{display:none;position:fixed;z-index:9999;max-width:292px;min-width:190px;
        background:var(--tbg);color:var(--ttx);border-radius:12px;
        padding:14px 17px;box-shadow:0 8px 32px rgba(0,0,0,.45);
        font-family:-apple-system,sans-serif;font-size:14px;line-height:1.5;}}
  #tw{{font-size:1.3em;font-weight:700;color:#ffd54f;}}
  #tp{{font-size:10px;color:#999;text-transform:uppercase;letter-spacing:.8px;margin-top:2px;}}
  #tt{{font-size:1.1em;margin-top:8px;}}
  #te{{font-size:12px;color:#aaa;font-style:italic;margin-top:9px;
       padding-top:9px;border-top:1px solid rgba(255,255,255,.15);}}
  #bar{{position:fixed;bottom:0;left:0;right:0;background:var(--tbg);
        color:rgba(255,255,255,.75);display:flex;justify-content:space-around;
        align-items:center;padding:9px 14px;
        font-family:-apple-system,sans-serif;font-size:12px;gap:12px;}}
  #bar button{{background:var(--acc);color:#fff;border:none;padding:6px 14px;
               border-radius:16px;font-size:12px;cursor:pointer;font-family:inherit;}}
  #bar button:hover{{background:var(--acc2);}}
  @media(max-width:480px){{body{{font-size:17px;}}
    .book{{padding:18px 14px 100px;}}h1{{font-size:1.6em;}}}}
  @media print{{#tip,#bar{{display:none!important;}}
    .w{{border-bottom:none;cursor:default;}}
    body{{background:#fff;font-size:12pt;}}
    .book{{padding:0;max-width:100%;}}}}
</style>
</head>
<body>
<div class="book">
  <div class="header">
    <div class="badges">
      <span class="badge">{lang_cs}</span>
      <span class="badge">Úroveň {level}</span>
      <span class="badge">{genre_cs}</span>
      <span class="badge">{n_words} slovíček</span>
    </div>
    <p class="hint">Klikněte / dotkněte se <u>podtrženého slova</u> pro český překlad</p>
  </div>
  {story_html}
</div>

<div id="tip">
  <div id="tw"></div>
  <div id="tp"></div>
  <div id="tt">🇨🇿 <span id="tc"></span></div>
  <div id="te"></div>
</div>

<div id="bar">
  <span id="bc">0 překladů</span>
  <button onclick="window.print()">Tisk / PDF</button>
  <span>{lang_cs} · {level}</span>
</div>

<script>
const TR={trans_json};
let cnt=0,act=null;
const tip=document.getElementById('tip');

function show(el,cx,cy){{
  const d=TR[el.dataset.w];if(!d)return;
  if(act)act.classList.remove('on');
  act=el;el.classList.add('on');
  document.getElementById('tw').textContent=el.textContent;
  document.getElementById('tp').textContent=d.pos||'';
  document.getElementById('tc').textContent=d.cs||'';
  document.getElementById('te').textContent=d.example||'';
  tip.style.display='block';
  const tw=tip.offsetWidth||290,th=tip.offsetHeight||140;
  const vw=window.innerWidth,vh=window.innerHeight;
  let x=cx-10,y=cy+18;
  if(x+tw>vw-8)x=vw-tw-8;if(x<8)x=8;
  if(y+th>vh-60)y=cy-th-10;if(y<8)y=8;
  tip.style.left=x+'px';tip.style.top=y+'px';
  cnt++;document.getElementById('bc').textContent=cnt+' překladů';
}}
function hide(){{
  tip.style.display='none';
  if(act){{act.classList.remove('on');act=null;}}
}}
document.querySelectorAll('.w').forEach(el=>{{
  el.addEventListener('click',e=>{{e.stopPropagation();show(el,e.clientX,e.clientY);}});
  el.addEventListener('touchend',e=>{{
    e.preventDefault();
    const t=e.changedTouches[0];
    show(el,t.clientX,t.clientY);
  }},{{passive:false}});
}});
document.addEventListener('click',hide);
document.addEventListener('touchend',hide);
tip.addEventListener('click',e=>e.stopPropagation());
tip.addEventListener('touchend',e=>e.stopPropagation());
</script>
</body>
</html>"""


def main():
    client = get_client()
    language, lang_cs, level, genre, genre_cs, topic, pages = collect_inputs()

    story_text = generate_story(client, language, level, genre, topic, pages)
    translations = get_translations(client, story_text, language, level)
    print(f"Přeloženo {len(translations)} slovíček.")

    title_m = re.search(r"^#{1,2}\s+(.+)$", story_text, re.MULTILINE)
    title = title_m.group(1) if title_m else f"{genre} Story"

    html = build_html(story_text, translations, title, lang_cs, level, genre_cs)

    safe = re.sub(r"[^\w\s-]", "", title).strip()[:40].replace(" ", "_")
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"kniha_{safe}_{level}_{ts}.html"
    Path(filename).write_text(html, encoding="utf-8")
    abs_path = Path(filename).absolute()

    print(f"\n✓ Hotovo! Soubor uložen:\n  {abs_path}")
    print("\n" + "=" * 52)
    print("JAK ČÍST NA TELEFONU:")
    print("  1. Přeneste soubor na telefon")
    print("     (email, Google Drive, iCloud, AirDrop…)")
    print("  2. Otevřete soubor v Chrome nebo Safari")
    print("  3. Klepněte na podtržené slovo → překlad ✓")
    print("\nJAK VYTVOŘIT PDF:")
    print("  Ctrl+P (nebo Cmd+P) → Uložit jako PDF")
    print("=" * 52)

    try:
        webbrowser.open(abs_path.as_uri())
        print("\nOtevírám v prohlížeči…")
    except Exception:
        pass


if __name__ == "__main__":
    main()

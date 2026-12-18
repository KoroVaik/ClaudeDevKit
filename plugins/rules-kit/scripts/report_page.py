"""The HTML page of the retro report (`rules-kit report`; what it shows: `retro.py` module doc, "Report"): its markup, look
and labels, nothing else. `page` gets plain texts and escapes every one of them. One self-contained file: light and dark,
phone width, no script, nothing loaded."""
import html

STYLE = """:root{color-scheme:light dark;--bg:#faf9f6;--fg:#23211e;--soft:#69655e;--line:#dedad1;--open:#f0ede5}
@media(prefers-color-scheme:dark){:root{--bg:#1e1d1b;--fg:#ece9e2;--soft:#a8a399;--line:#3b3935;--open:#292825}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.5 system-ui,"Segoe UI",Roboto,sans-serif}
main{max-width:680px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:24px;line-height:1.25;margin:0 0 8px}
ol{list-style:none;margin:0;padding:0}
li{padding:20px 0;border-bottom:1px solid var(--line)}
h2{font-size:18px;line-height:1.35;margin:0 0 8px;overflow-wrap:anywhere}
h2 span{font-weight:normal}
p{margin:0 0 8px;overflow-wrap:anywhere}
details{margin-top:4px}
summary{cursor:pointer;color:var(--soft);padding:10px 0;min-height:44px}
details[open]{background:var(--open);border-radius:8px;padding:0 14px 8px}
footer{padding-top:16px;color:var(--soft)}"""
SHOWN = (("why", "Причина"), ("change", "Рішення"), ("saving", "Економія"))
SPOILER = (("case", "Випадок"), ("details", "Що змінилось"), ("what_fixed", "Що поправили"), ("helped", "Чи допомогло"))


def escaped(text):
    return html.escape(text, quote=True).replace("\n", "<br>")


def paragraphs(point, rows):
    """`<b>label:</b> text` per row of `rows` (`(key, label)`) the point has a text for."""
    return [f"<b>{label}:</b> {escaped(point[key])}" for key, label in rows if point.get(key)]


def entry(number, point):
    """One change: the number stands in the title line, with no title before the first label."""
    shown = paragraphs(point, SHOWN) or [""]  # a hand-written item line may hold no text at all
    lines = []
    if point.get("title"):
        where = f" <span>({escaped(point['where'])})</span>" if point.get("where") else ""
        lines.append(f"<h2>{number}. {escaped(point['title'])}{where}</h2>")
    else:
        shown[0] = f"{number}. {shown[0]}"
    lines += [f"<p>{text}</p>" for text in shown]
    if any(point.get(key) for key in ("case", "details", "what_fixed")):
        lines += ["<details><summary>Детальніше</summary>", *(f"<p>{text}</p>" for text in paragraphs(point, SPOILER)),
                  "</details>"]
    return "<li>" + "\n".join(lines) + "</li>"


def page(title, points, foot):
    """The page: `points`, one dict per change with the keys of SHOWN and SPOILER, `title` and `where` (a missing or
    empty text leaves its part out); `foot`: the closing lines."""
    changes = ["<ol>", *(entry(number, point) for number, point in enumerate(points, 1)), "</ol>"] if points else []
    return "\n".join([
        "<!DOCTYPE html>", '<html lang="uk"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{escaped(title)}</title>", "<style>", STYLE, "</style></head><body><main>", f"<h1>{escaped(title)}</h1>",
        *changes, f"<footer>{'<br>'.join(map(escaped, foot))}</footer>", "</main></body></html>"]) + "\n"

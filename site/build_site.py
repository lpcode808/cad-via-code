#!/usr/bin/env python3
"""Build the CAD via code static site into _site/ next to this file.
Two modes, picked by where the file sits:
  site-preview/ (a ../draft folder exists): reads ../draft, adds a noindex tag and a PREVIEW banner.
  site/ in the repository (no ../draft): reads the repository root, no banner.
Shape: one home page, one page per stage (Lessons, then Pitfalls), tool pages, recipes, prompt cards,
diagrams, visuals, appendix, examples, contributing, caution, licence.
Usage: pip install -r requirements.txt && python3 build_site.py"""
import json, re, shutil, html, pathlib, collections
import markdown

HERE = pathlib.Path(__file__).resolve().parent
PREVIEW = (HERE.parent / 'draft').is_dir()
DRAFT = HERE.parent / 'draft' if PREVIEW else HERE.parent
OUT = HERE / '_site'
STAGES = {1:'Plan the part',2:'Pick the tools',3:'Model the solid',4:'Check the mesh',5:'Print rules',6:'Joints and fits',7:'Render and look',8:'Slice, colour, hand off',9:'Verify and report'}
TOOLS = {'workflow':'Agent workflow','build123d':'build123d','cadquery':'CadQuery','scad':'OpenSCAD','blender':'Headless Blender','mesh':'trimesh and Manifold','print':'Print rules','joints':'Print-in-place joints','slicing':'Slicing (Orca, Creality CLI)','3mf':'Multi-colour 3MF and SVG extrude'}
LESSONS = json.load(open(DRAFT / 'lessons.json'))
BYID = {l['id']: l for l in LESSONS}
FIGURES = {f['lesson']: f for f in json.loads((DRAFT / 'assets/figures/figures.json').read_text())}   # drawn by render_figures.py
assert set(FIGURES) <= set(BYID), 'figures.json names a lesson that does not exist'

def strip_ptr(t): return t   # draft/ carries no internal pointers

# ---------- Lessons versus Pitfalls ----------
# A lesson is filed under Pitfalls (a bug that cost time) when it starts with a prohibition or when the
# reason it gives describes something that failed. Contested items always stay under Lessons. Override below.
PIT_START = re.compile(r'^(do not|never|don\'t|avoid)\b', re.I)
PIT_WHY = re.compile(r'\b(error\w*|broke\w*|wrong|silently|misread|crash\w*|mid-air|invisible|hid\b|hidden|bug|typo|pinch\w*|re-?broke|too loose|run out of memory|ran out of memory|leak\w*)', re.I)
FORCE_LESSON, FORCE_PITFALL = {'L04','L15','L21','L26','L31','L33','L52','L55','L74','L80','L91','L92','L102','L121','L130','L135','L159','L173','L193','L196','L201','L213','L215','L218','L226'}, set()
def is_pitfall(l):
    if l['id'] in FORCE_LESSON or l['conf'] == 'contested': return False
    return l['id'] in FORCE_PITFALL or bool(PIT_START.search(l['instruction']) or PIT_WHY.search(l['why']))

def esc(t): return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(t, quote=False))
ROOT_PAGES = {'recipes', 'appendix', 'diagrams', 'visuals', 'under-the-hood', 'EXAMPLES', 'CONTRIBUTING'}
def fix_md_links(body):
    """Turn links to .md files into links to the built .html pages, and links to a folder into links to GitHub, because a site cannot list a folder."""
    def one(m):
        path, frag = m.group(1), m.group(2) or ''
        if path in ('README', '../README'): return f'href="{path[:-6]}index.html{frag}"'
        if '/' not in path and path in ROOT_PAGES: return f'href="{path.lower()}.html{frag}"'
        if path.startswith(('guide/', '../guide/')):
            path = re.sub(r'(guide/)0([1-9]-)', r'\1\2', path)
            return f'href="{path}.html{frag}"'
        if path.startswith(('tools/', '../tools/')):
            return f'href="{path}.html{frag}"'
        return m.group(0)
    body = re.sub(r'href="(?:\.\./)*([^":#]+)/"', r'href="https://github.com/lpcode808/cad-via-code/tree/main/\1"', body)
    return re.sub(r'href="([^":]+)\.md(#[^"]*)?"', one, body)
def figure(body):
    """Wrap every image in a figure with a link to the full size and an optional caption from the title text."""
    def one(m):
        alt, src, title = m.group(1), m.group(2), m.group(3)
        cap = f'<figcaption>{title}</figcaption>' if title else ''
        img = f'<img src="{src}" alt="{alt}" loading="lazy">'
        tall = re.sub(r'\.svg$', '_tall.svg', src)    # wide diagrams have a tall twin that stays readable on a phone
        if tall != src and (DRAFT / 'assets/diagrams' / tall.rsplit('/', 1)[-1]).exists():
            img = f'<picture><source media="(max-width:560px)" srcset="{tall}">{img}</picture>'
        return f'<figure><a href="{src}">{img}</a>{cap}</figure>'
    body = re.sub(r'<p><img alt="([^"]*)" src="([^"]*)"(?: title="([^"]*)")? ?/?></p>', one, body)
    return body
def md(text, linkify=True):
    text = strip_ptr(text)
    body = markdown.markdown(text, extensions=['fenced_code', 'tables', 'toc'])
    body = figure(fix_md_links(body))
    if linkify:
        body = re.sub(r'(?<![\w"/>-])L(\d{2,3})\b(?![^<]*</code>)', lambda m: lesson_link('L'+m.group(1)), body)
    return body
def lesson_link(i, depth=0):
    if i not in BYID: return i
    return f'<a href="{rel(depth)}guide/{stage_file(BYID[i]["stage"])}#{i}">{i}</a>'
def stage_file(n): return f'{n}-' + re.sub(r'[^a-z0-9]+', '-', STAGES[n].lower()).strip('-') + '.html'
def rel(depth): return '../' * depth

CSS = """
:root{color-scheme:dark;--paper:oklch(.2 .025 255);--paper-2:oklch(.245 .028 255);--paper-3:oklch(.31 .03 255);--ink:oklch(.93 .02 85);--ink-2:oklch(.81 .02 85);--ink-3:oklch(.67 .02 85);--rule:oklch(.43 .04 240);--rule-soft:oklch(.31 .03 240);--pencil:oklch(.7 .16 32);--ok:oklch(.75 .13 150);--maybe:oklch(.8 .12 85);--clash:oklch(.7 .16 32);
--display:"Bricolage Grotesque","Arial Narrow",system-ui,sans-serif;--body:"Source Serif 4",Georgia,serif;--mono:"Courier Prime","Courier New",monospace;--gutter:clamp(16px,4vw,56px)}
:root[data-theme=light]{color-scheme:light;--paper:oklch(.965 .018 85);--paper-2:oklch(.93 .025 85);--paper-3:oklch(.89 .03 85);--ink:oklch(.24 .03 255);--ink-2:oklch(.42 .03 255);--ink-3:oklch(.51 .025 255);--rule:oklch(.8 .045 235);--rule-soft:oklch(.88 .03 235);--pencil:oklch(.56 .18 28);--ok:oklch(.45 .13 150);--maybe:oklch(.5 .12 70);--clash:oklch(.5 .18 28)}
img{max-width:100%;height:auto;border-radius:4px}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:400 1.0625rem/1.6 var(--body);overflow-x:clip}
a{color:var(--ink);text-decoration-color:var(--rule);text-decoration-thickness:2px;text-underline-offset:3px}a:hover{text-decoration-color:var(--pencil)}
code{font-family:var(--mono);font-size:.92em;background:var(--paper-2);padding:0 .25em;border-radius:2px}
pre{background:oklch(.145 .02 255);color:oklch(.93 .02 85);padding:var(--s3,16px);border-radius:4px;overflow-x:auto;font:400 .85rem/1.5 var(--mono);border:1px solid var(--rule-soft)}pre code{background:none;padding:0}
p{margin:0 0 16px;max-width:70ch}h1,h2,h3,h4{font-family:var(--display);line-height:1.1;letter-spacing:-.01em;margin:0}
.wrap{max-width:62rem;margin:0 auto;padding:0 var(--gutter)}
.banner{background:var(--pencil);color:oklch(.15 .02 255);font:700 .8rem/1.3 var(--display);padding:6px var(--gutter);text-align:center;letter-spacing:.03em}
header.top{border-bottom:2px solid var(--rule-soft);position:sticky;top:0;background:var(--paper);z-index:5}
header.top .wrap{display:flex;gap:20px;align-items:center;flex-wrap:wrap;padding-top:10px;padding-bottom:10px}
header.top a.brand{font:800 1.15rem var(--display);text-decoration:none;color:var(--pencil)}
header.top nav{display:flex;gap:6px 12px;flex-wrap:wrap;font:600 .78rem var(--display);flex:1}header.top nav a{text-decoration:none;color:var(--ink-2)}header.top nav a:hover{color:var(--ink)}
button.theme{margin-left:auto;white-space:nowrap;background:none;border:1px solid var(--rule);color:var(--ink-2);border-radius:3px;font:600 .75rem var(--display);padding:3px 8px;cursor:pointer}
main{padding:40px 0 80px}h1{font-size:clamp(2.2rem,5vw,3.6rem);font-weight:800;margin-bottom:16px}h2{font-size:1.8rem;font-weight:700;margin:48px 0 14px;padding-top:12px;border-top:2px solid var(--rule-soft)}h3{font-size:1.2rem;font-weight:700;margin:26px 0 8px}
.lede{font-size:1.2rem;color:var(--ink-2);max-width:60ch}.meta{color:var(--ink-3);font-size:.9rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px;margin:16px 0}
.card{border:1px solid var(--rule);background:var(--paper-2);padding:14px 16px;border-radius:4px}.card h3{margin:0 0 6px;font-size:1.05rem}.card a{text-decoration:none}.card p{font-size:.92rem;color:var(--ink-2);margin:0}
.counts{font:600 .75rem var(--mono);display:flex;gap:8px;margin-top:8px;flex-wrap:wrap}
.tag{display:inline-block;font:700 .68rem/1 var(--display);text-transform:uppercase;letter-spacing:.06em;padding:3px 6px;border-radius:2px;border:1px solid currentColor;vertical-align:middle;white-space:nowrap}
.tag.confirmed{color:var(--ok)}.tag.tentative{color:var(--maybe)}.tag.contested{color:var(--clash)}.tag.claimed{color:var(--ink-3);border-style:dashed}
ol.steps{display:flex;flex-wrap:wrap;gap:8px;padding:0;list-style:none;counter-reset:s}ol.steps li{counter-increment:s;border:1px solid var(--rule);padding:8px 12px;border-radius:4px;background:var(--paper-2);font-size:.95rem}ol.steps li:before{content:counter(s) ". ";font-family:var(--mono);color:var(--pencil)}
.lesson{border-left:4px solid var(--rule);padding:6px 0 6px 16px;margin:0 0 20px;max-width:72ch}.lesson.confirmed{border-color:var(--ok)}.lesson.tentative{border-color:var(--maybe)}.lesson.contested{border-color:var(--clash)}
.lesson .ins{font-weight:600;margin:0 0 4px}.lesson .why,.lesson .tested{font-size:.92rem;color:var(--ink-2);margin:0 0 3px}.lesson .tested{color:var(--ink-3)}
.lesson .id{font:400 .72rem var(--mono);color:var(--ink-3);margin-left:6px;text-decoration:none}
table{border-collapse:collapse;margin:12px 0 22px;font-size:.92rem}th,td{border:1px solid var(--rule-soft);padding:6px 10px;text-align:left;vertical-align:top}th{background:var(--paper-2)}
main{overflow-wrap:break-word}@media(max-width:560px){main table{display:block;overflow-x:auto}}
.toc{background:var(--paper-2);border:1px solid var(--rule-soft);padding:10px 18px;border-radius:4px;margin:18px 0}.toc ul{margin:4px 0;padding-left:18px}
footer{border-top:2px solid var(--rule-soft);padding:24px 0 48px;color:var(--ink-3);font-size:.9rem}
.note{border:1px dashed var(--pencil);padding:10px 14px;border-radius:4px;margin:16px 0;max-width:70ch;font-size:.95rem}
figure{margin:20px 0;padding:0}figure a{display:block;line-height:0}figure img{display:block;width:100%;max-width:100%;border:1px solid var(--rule-soft);border-radius:6px;background:#0f1722}figcaption{font-size:.88rem;color:var(--ink-3);margin-top:8px;max-width:70ch}
figcaption a{display:inline;line-height:inherit}.diagram-narrow figure{max-width:30rem}.lesson-fig{max-width:30rem;margin:12px 0 6px}.fig-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,22rem),1fr));gap:18px 22px;align-items:start}.fig-grid .lesson-fig{margin:0}
.codeblock{position:relative;margin:14px 0}.codeblock pre{margin:0;padding-right:84px;white-space:pre-wrap;word-break:break-word}
.codeblock button.copy{position:absolute;top:8px;right:8px;background:var(--paper-3);color:var(--ink);border:1px solid var(--rule);border-radius:3px;font:600 .72rem var(--display);padding:4px 10px;cursor:pointer}
.codeblock button.copy:hover{border-color:var(--pencil)}.codeblock button.copy.done{color:var(--ok);border-color:var(--ok)}
.humans{border:1px solid var(--rule);background:var(--paper-2);border-radius:8px;padding:6px 22px 18px;margin:28px 0}.humans h2{border-top:0;margin-top:14px}.humans h3{margin-top:30px}
.agents{border-top:2px solid var(--rule-soft);margin-top:56px}
details.hood-sec{border:1px solid var(--rule);background:var(--paper-2);border-radius:6px;margin:10px 0;padding:0 18px}details.hood-sec>summary{cursor:pointer;font:700 1.1rem var(--display);padding:12px 0;list-style:none}details.hood-sec>summary::-webkit-details-marker{display:none}details.hood-sec>summary:before{content:"+";display:inline-block;width:1.2em;color:var(--pencil);font-family:var(--mono)}details.hood-sec[open]>summary:before{content:"−"}details.hood-sec[open]>summary{border-bottom:1px solid var(--rule-soft);margin-bottom:12px}
.hood-body{padding-bottom:6px}.hood-body figure{max-width:34rem}.hood-more{font:600 .9rem var(--display);margin:6px 0 14px}
.thumbs{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px;margin:16px 0}.thumbs figure{margin:0}
"""
JS = "<script>try{if(localStorage.getItem('cvc-theme')==='light')document.documentElement.dataset.theme='light'}catch(e){}</script>"
COPY = """<script>document.querySelectorAll('main pre').forEach(function(pre){var w=document.createElement('div');w.className='codeblock';pre.parentNode.insertBefore(w,pre);w.appendChild(pre);var b=document.createElement('button');b.type='button';b.className='copy';b.textContent='Copy';b.setAttribute('aria-label','Copy this code block');b.onclick=function(){var tx=pre.innerText;var done=function(){b.textContent='Copied';b.classList.add('done');setTimeout(function(){b.textContent='Copy';b.classList.remove('done')},1600)};if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(tx).then(done)}else{var a=document.createElement('textarea');a.value=tx;document.body.appendChild(a);a.select();try{document.execCommand('copy')}catch(e){}a.remove();done()}};w.appendChild(b)})</script>"""
TOGGLE = "<script>document.getElementById('theme').onclick=function(){var r=document.documentElement,l=r.dataset.theme==='light';if(l)delete r.dataset.theme;else r.dataset.theme='light';try{localStorage.setItem('cvc-theme',l?'dark':'light')}catch(e){}}</script>"

ROBOTS = '<meta name="robots" content="noindex">' if PREVIEW else ''
TITLE_SUFFIX = ' (preview)' if PREVIEW else ''
BANNER = '<div class="banner">PREVIEW ONLY. Not published. The repository has not been created yet.</div>' if PREVIEW else ''
FOOTER = ('CAD via code, preview build. Code MIT, text CC BY 4.0, see <a href="{r}license.html">Licence</a>.' if PREVIEW else 'CAD via code. Code MIT, text CC BY 4.0: see <a href="{r}license.html">Licence</a>.')
PIP_NOTE = '<div class="note"><strong>One printer.</strong> The print-in-place and clearance numbers in these notes come from one printer (PLA, 0.4 mm nozzle). All of them are tentative or contested. Use them as a starting point for your own test plate, not as a rule.</div>'
PAGE_ENTRIES = {}
SHORTCUT_DIALOGS = """<dialog id="cvc-palette" class="cvc-dialog" aria-labelledby="cvc-palette-title">
<div class="cvc-dialog-head"><h2 id="cvc-palette-title">Find a page or lesson</h2><button class="cvc-button" type="button" data-close>Close <kbd>Esc</kbd></button></div>
<input id="cvc-search" type="search" role="combobox" aria-label="Search pages and lessons" aria-controls="cvc-results" aria-expanded="false" aria-autocomplete="list" autocomplete="off" placeholder="Search titles, lesson IDs, tools, keywords…">
<p id="cvc-status" role="status" aria-live="polite"></p><div id="cvc-results" role="listbox" aria-label="Search results"></div>
<p class="cvc-hint"><kbd>↑</kbd> <kbd>↓</kbd> select · <kbd>Enter</kbd> open · <kbd>Esc</kbd> close</p></dialog>
<dialog id="cvc-help" class="cvc-dialog" aria-labelledby="cvc-help-title">
<div class="cvc-dialog-head"><h2 id="cvc-help-title">Keyboard shortcuts</h2><button class="cvc-button" type="button" data-close>Close <kbd>Esc</kbd></button></div>
<dl><dt><kbd>Ctrl/⌘ K</kbd> or <kbd>/</kbd></dt><dd>Find a page or lesson</dd>
<dt><kbd>↑</kbd> <kbd>↓</kbd></dt><dd>Select a search result</dd><dt><kbd>Enter</kbd></dt><dd>Open the selected result</dd>
<dt><kbd>Esc</kbd></dt><dd>Close the active dialog</dd><dt><kbd>J</kbd> or <kbd>→</kbd></dt><dd>Next page in guide order</dd>
<dt><kbd>K</kbd> or <kbd>←</kbd></dt><dd>Previous page in guide order</dd>
<dt><kbd>?</kbd> or <kbd>Ctrl/⌘ /</kbd></dt><dd>Show this help</dd></dl>
<p class="cvc-hint">Search and Shortcuts also work by touch. Page keys leave editable fields, links, and buttons alone.</p></dialog>"""

def page(path, title, body, depth=0, desc='Notes on getting AI agents to design real, printable parts by writing code.'):
    r = rel(depth)
    headings = []
    for anchor, heading in re.findall(r'<h[23] id="([^"]+)">(.*?)</h[23]>', body, re.S):
        label = html.unescape(re.sub(r'<[^>]+>', '', heading)).strip()
        if label:
            headings.append({'path': path + '#' + anchor, 'title': label, 'context': title + ' · section'})
    lede = re.search(r'<p class="lede">(.*?)</p>', body, re.S)
    detail = html.unescape(re.sub(r'<[^>]+>', '', lede.group(1))) if lede else ''
    PAGE_ENTRIES[path] = ({'path': path, 'title': title, 'context': 'Page', 'detail': detail}, headings)
    footer_html = FOOTER.replace('{r}', r)
    nav = ''.join(f'<a href="{r}{h}">{t}</a>' for h, t in [('index.html#for-humans','For humans'),('index.html#under-the-hood','Under the hood'),('index.html#guide','Guide'),('index.html#tools','Tools'),('recipes.html','Recipes'),('diagrams.html','Diagrams'),('visuals.html','Visuals'),('guide/run-this-with-an-agent.html','Run with an agent'),('prompts.html','Prompts'),('appendix.html','Appendix'),('examples.html','Examples'),('contributing.html','Contributing'),('caution.html','Caution'),('license.html','Licence')])
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{ROBOTS}<title>{html.escape(title)} | CAD via code{TITLE_SUFFIX}</title><meta name="description" content="{html.escape(desc)}">{JS}<link rel="preload" href="{r}fonts/source-serif-4-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="{r}fonts/bricolage-grotesque-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{r}fonts/fonts.css"><style>{CSS}</style><link rel="stylesheet" href="{r}shortcuts.css"></head><body data-page="{path}">
{BANNER}
<header class="top"><div class="wrap"><a class="brand" href="{r}index.html">CAD via code</a><nav>{nav}</nav><div id="cvc-controls" hidden><button class="cvc-button" id="cvc-open-search" type="button">Search <kbd>/</kbd></button><button class="cvc-button" id="cvc-open-help" type="button">Shortcuts <kbd>?</kbd></button></div><button class="theme" id="theme" type="button">Light / dark</button></div></header>
<main><div class="wrap">{body}</div></main>
<footer><div class="wrap"><nav id="cvc-pager" aria-label="Adjacent pages" hidden><a id="cvc-prev" hidden></a><a id="cvc-next" hidden></a></nav>{footer_html}</div></footer>{SHORTCUT_DIALOGS}{COPY}{TOGGLE}<script src="{r}navigation-index.js"></script><script src="{r}shortcuts.js"></script></body></html>"""
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(doc)

def counts(ls):
    c = collections.Counter(l['conf'] for l in ls)
    return f'<div class="counts"><span class="tag confirmed">{c["confirmed"]} confirmed</span><span class="tag tentative">{c["tentative"]} tentative</span><span class="tag contested">{c["contested"]} contested</span></div>'

def lesson_figure(i, depth, link=False):
    if i not in FIGURES: return ''
    g = FIGURES[i]; src = f'{rel(depth)}assets/figures/{g["file"]}.svg'
    where = f' {lesson_link(i, depth)}.' if link else ''
    return (f'<figure class="lesson-fig"><a href="{src}"><img src="{src}" alt="{html.escape(g["alt"])}" loading="lazy"></a>'
            f'<figcaption>Illustration. {html.escape(g["caption"], quote=False)}{where}</figcaption></figure>')
def figure_gallery():
    out = ['<h2 id="lesson-figures">Lesson figures</h2><p>These sit next to the notes they explain. They are drawings, not photos or renders, and none shows a printed part. Follow the number to read the note and how sure it is.</p>']
    for n, name in STAGES.items():
        ids = [l['id'] for l in LESSONS if l['stage'] == n and l['id'] in FIGURES]
        if ids: out.append(f'<h3 id="figures-stage-{n}">{n}. {html.escape(name)}</h3><div class="fig-grid">' + ''.join(lesson_figure(i, 0, True) for i in ids) + '</div>')
    return ''.join(out)

def lesson_html(l, depth, show_stage=False):
    claimed = '<span class="tag claimed" title="a number in this lesson comes from the assistant\'s text, not from output that was seen">claimed</span> ' if 'claimed' in l['tested_on'].lower() else ''
    where = f' <span class="meta">(Stage {l["stage"]})</span>' if show_stage else ''
    return (f'<div class="lesson {l["conf"]}" id="{l["id"]}"><p class="ins">{esc(strip_ptr(l["instruction"]))} <span class="tag {l["conf"]}">{l["conf"]}</span> {claimed}'
            f'<a class="id" href="#{l["id"]}">{l["id"]}</a>{where}</p><p class="why">{esc(strip_ptr(l["why"]))}</p><p class="tested">Tested on: {esc(strip_ptr(l["tested_on"]))}.</p>{lesson_figure(l["id"], depth)}</div>')

def hood_sections(src):
    """Split under-the-hood.md into [(title, teaser_md, full_md)] at its '## ' headings."""
    body = re.sub(r'^# .*\n', '', src, count=1)
    parts = re.split(r'^## ', body, flags=re.M)
    out = []
    for p in parts[1:]:
        title, _, rest = p.partition('\n')
        teaser = rest.split('<!--more-->')[0]
        out.append((title.strip(), teaser, rest.replace('<!--more-->', '')))
    return parts[0], out
def details_html(title, inner, open_=False):
    return f'<details class="hood-sec"{" open" if open_ else ""}><summary>{html.escape(title)}</summary><div class="hood-body">{inner}</div></details>'
def hood_full_page(h):
    """Wrap each h2 section of a rendered page in an open details block."""
    pre, *secs = re.split(r'(?=<h2 id=)', h)
    out = [pre]
    for sec in secs:
        m = re.match(r'<h2 id="[^"]*">(.*?)</h2>', sec, re.S)
        out.append(details_html(re.sub('<[^>]+>', '', m.group(1)), sec[m.end():], True))
    return ''.join(out)

def build():
    PAGE_ENTRIES.clear()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    pit = sum(is_pitfall(l) for l in LESSONS)
    c = collections.Counter(l['conf'] for l in LESSONS)
    shutil.copytree(DRAFT/'assets', OUT/'assets'); shutil.copy(DRAFT/'lessons.json', OUT/'lessons.json')
    # ---- stage pages ----
    for n, name in STAGES.items():
        ls = [l for l in LESSONS if l['stage'] == n]
        good = [l for l in ls if not is_pitfall(l)]; bad = [l for l in ls if is_pitfall(l)]
        b = [f'<p class="meta"><a href="../index.html#guide">Guide</a> / Stage {n} of {len(STAGES)}</p><h1>{n}. {html.escape(name)}</h1><p class="lede">{len(ls)} notes: {len(good)} lessons and {len(bad)} pitfalls.</p>{counts(ls)}{PIP_NOTE if n == 6 else ""}',
             '<h2 id="lessons">Lessons</h2>']
        for tool, tn in TOOLS.items():
            sub = [l for l in good if l['tool'] == tool]
            if sub: b.append(f'<h3>{html.escape(tn)}</h3>'); b += [lesson_html(l, 1) for l in sub]
        b.append('<h2 id="pitfalls">Pitfalls <span class="meta">bugs that cost time</span></h2>')
        for tool, tn in TOOLS.items():
            sub = [l for l in bad if l['tool'] == tool]
            if sub: b.append(f'<h3>{html.escape(tn)}</h3>'); b += [lesson_html(l, 1) for l in sub]
        if not bad: b.append('<p class="meta">None filed for this stage yet.</p>')
        nav = ''.join(f'<a href="{stage_file(k)}">{k}. {html.escape(v)}</a> ' for k, v in STAGES.items() if k != n)
        b.append(f'<h2>Other stages</h2><p>{nav}</p>')
        page(f'guide/{stage_file(n)}', f'Stage {n}: {name}', '\n'.join(b), 1)
    # ---- tool pages ----
    for tool, tn in TOOLS.items():
        ls = [l for l in LESSONS if l['tool'] == tool]
        b = [f'<p class="meta"><a href="../index.html#tools">Tools</a></p><h1>{html.escape(tn)}</h1><p class="lede">{len(ls)} notes, grouped by stage. Pitfalls are marked.</p>{counts(ls)}{PIP_NOTE if tool == "joints" else ""}']
        for n, sn in STAGES.items():
            sub = [l for l in ls if l['stage'] == n]
            if sub:
                b.append(f'<h2>Stage {n}: <a href="../guide/{stage_file(n)}">{html.escape(sn)}</a></h2>')
                b += [lesson_html(l, 1).replace('<p class="ins">', '<p class="ins">' + ('<span class="tag claimed">pitfall</span> ' if is_pitfall(l) else ''), 1) for l in sub]
        page(f'tools/{tool}.html', tn, '\n'.join(b), 1)
    # ---- home ----
    sc = ''.join(f'<div class="card"><h3><a href="guide/{stage_file(n)}">{n}. {html.escape(s)}</a></h3><p>{len([l for l in LESSONS if l["stage"]==n])} notes</p>{counts([l for l in LESSONS if l["stage"]==n])}</div>' for n, s in STAGES.items())
    tc = ''.join(f'<div class="card"><h3><a href="tools/{t}.html">{html.escape(s)}</a></h3><p>{len([l for l in LESSONS if l["tool"]==t])} notes</p></div>' for t, s in TOOLS.items())
    _, hood_secs = hood_sections((DRAFT / 'under-the-hood.md').read_text())
    hood_html = ''.join(details_html(t, md(teaser)) for t, teaser, _ in hood_secs)
    humans = md((DRAFT / 'for-humans.md').read_text()).replace('<h2 id="for-humans">', '<h2 id="for-humans">', 1)
    thumbs = ''.join(f'<figure><a href="visuals.html"><img src="assets/{f}" alt="{a}" loading="lazy"></a></figure>' for f, a in [
        ('glass_scene.png', 'A tumbler of amber liquid with droplets, rendered in headless Blender'),
        ('spinner_family.png', 'An exploded bearing spinner: a three-lobed body and a round cap'),
        ('clearance_plate.png', 'A plate with four pins in holes of four different gaps'),
        ('mesh_check.png', 'A bad mesh failing the checks next to the fixed mesh passing them')])
    home = f"""<h1>CAD via code</h1><p class="lede">Notes on getting an AI assistant to design printable parts by writing code. The tools covered are build123d, CadQuery, OpenSCAD, headless Blender and trimesh.</p>
<p>The notes come from working sessions on a small number of printers. They are not a standard. There are {len(LESSONS)} notes: {c['confirmed']} confirmed, {c['tentative']} tentative and {c['contested']} contested.</p>
<section class="humans" id="humans">{humans}</section>
<section class="hood" id="under-the-hood"><h2>Under the hood</h2><p>Open a heading to see what is actually happening: how code becomes a shape, what headless Blender is, where the code runs and how a model checks its own work. The code and output are from a real run. None of the parts was printed.</p>{hood_html}<p class="hood-more"><a href="under-the-hood.html">Open the full page, with code samples and the three-round example</a></p></section>
<h2 id="read">How to read a note</h2><div class="grid"><div class="card"><h3><span class="tag confirmed">confirmed</span></h3><p>Two or more independent sources, or reproduced or measured when the note was re-run.</p></div><div class="card"><h3><span class="tag tentative">tentative</span></h3><p>One source or one project. Worth trying, not safe to rely on.</p></div><div class="card"><h3><span class="tag contested">contested</span></h3><p>The sources behind the note disagree. The <a href="appendix.html">appendix</a> shows both sides.</p></div><div class="card"><h3><span class="tag claimed">claimed</span></h3><p>A number from an assistant's written reply, not from output that was seen. Never presented as printed.</p></div></div>
<figure><a href="assets/diagrams/confidence_tags.svg"><img src="assets/diagrams/confidence_tags.svg" alt="How a note moves between confidence tags: tentative becomes confirmed or contested, and a claimed number loses its flag once it is seen or measured" loading="lazy" style="max-width:30rem"></a><figcaption>Confidence tags and how a note moves between them.</figcaption></figure>
<h2 id="guide">The guide, by stage</h2><p>The stages follow the pipeline. Each stage page lists lessons first, then pitfalls.</p><div class="grid">{sc}</div>
<h2 id="tools">By tool</h2><div class="grid">{tc}</div>
<h2 id="run">Recipes and visuals</h2><p>The <a href="recipes.html">Recipes</a> page has working sections: a headless Blender two-phase lab, an error and fix table, a CadQuery pipeline, trimesh checks, an SVG to 3MF route, a glass scene, a voxel solid, and the spinner family with a clearance plate. Each says whether it was run. The renders below were made from the scripts in <code>code/</code>. See <a href="visuals.html">Visuals</a> and <a href="diagrams.html">Diagrams</a>.</p>
<div class="thumbs">{thumbs}</div>
<h2 id="caution">A caution on using these notes</h2><p>Test each note in ten minutes before you rely on it. <a href="caution.html">Read more.</a></p>
<section class="agents" id="for-agents"><h2 id="agents">For agents</h2>
<p>These files are written for an assistant to read. A person can use them too.</p>
<ul><li><a href="lessons.json"><code>lessons.json</code></a> is the single source for the notes: id, stage, tool, confidence, instruction, why, tested on.</li>
<li><a href="prompts.html">Prompt cards</a> hold a short prompt to build a part and a prompt to review one.</li>
<li><a href="guide/run-this-with-an-agent.html">Run this with an AI agent</a> says what a cloud sandbox and a local machine can run, and what to check before printing.</li></ul>
<p>Do not paste the whole guide into an agent's standing instructions. Give it a prompt card and let it look up a note when something breaks.</p></section>
<h2 id="credits">Credits and licence</h2><p>Code is MIT and text is CC BY 4.0. See <a href="license.html">Licence</a>. Repository: <a href="https://github.com/lpcode808/cad-via-code">github.com/lpcode808/cad-via-code</a>. Site: <a href="https://lpcode808.github.io/cad-via-code/">lpcode808.github.io/cad-via-code</a>.</p>"""
    page('index.html', 'Home', home)
    # ---- markdown pages ----
    def mdpage(src, path, title, intro='', drop_source_col=False, note='', hood=False, extra=''):
        t = (DRAFT / src).read_text()
        t = re.sub(r'^# .*\n', '', t, count=1)
        t = re.sub(r'^_?\(?[Dd]raft[^\n]*\n', '', t, flags=re.M) if src.endswith('appendix.md') else t
        if drop_source_col:
            t = '\n'.join(re.sub(r'\|[^|]*\|\s*$', '|', ln) if (ln.startswith('|') and ln.rstrip().endswith('|')) and ln.count('|') > 4 and 'Source' in t else ln for ln in t.split('\n'))
            t = re.sub(r'\| Source \|', '|', t)
        t = t.replace('<!--more-->', '')
        h = md(t)
        if hood: h = hood_full_page(h)
        h += extra
        d = path.count('/')
        h = re.sub(r'href="(?:\.\./)*#', 'href="#', h)
        if d == 1: h = h.replace('href="guide/', 'href="')
        toc = ''
        heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', h)
        if len(heads) > 2: toc = '<div class="toc"><strong>On this page</strong><ul>' + ''.join(f'<li><a href="#{i}">{t_}</a></li>' for i, t_ in heads) + '</ul></div>'
        page(path, title, f'<h1>{title}</h1>{intro}{note}{toc}{h}', d)
    mdpage('recipes.md', 'recipes.html', 'Recipes', '<p class="lede">Commands that ran, and the error next to its fix.</p>')
    mdpage('appendix.md', 'appendix.html', 'Appendix', '<p class="lede">Cost and time data points, and where the notes disagree.</p>')
    mdpage('diagrams.md', 'diagrams.html', 'Diagrams', '<p class="lede">The pipeline, cloud or local, the clearance loop, the confidence tags and a figure for each lesson that needs one.</p>', extra=figure_gallery())
    mdpage('visuals.md', 'visuals.html', 'Visuals', '<p class="lede">Renders and a mesh check, all made on one box from the scripts in code/.</p>')
    mdpage('under-the-hood.md', 'under-the-hood.html', 'Under the hood', '<p class="lede">What happens between a prompt and a printable file, with real code and real output.</p>', hood=True)
    mdpage('EXAMPLES.md', 'examples.html', 'Examples')
    mdpage('guide/run-this-with-an-agent.md', 'guide/run-this-with-an-agent.html', 'Run this with an AI agent', '<p class="lede">Cloud or local, and what to check before anything is printed.</p>', note='<p>Prompt cards for this page are on the <a href="../prompts.html">prompt cards</a> page.</p>')
    mdpage('CONTRIBUTING.md', 'contributing.html', 'Contributing')
    # prompts page
    pb = ''.join(md((DRAFT / 'prompts' / f).read_text()) .replace('<h1', '<h2', 1).replace('</h1>', '</h2>', 1) for f in sorted(p.name for p in (DRAFT / 'prompts').glob('*.md')))
    page('prompts.html', 'Prompt cards', f'<h1>Prompt cards</h1><p class="lede">Short prompts to start with. The build prompt card has been tested end to end (mesh-checked and rendered, not physically printed); the review pass prompt is not yet tested end to end.</p>{pb}')
    page('caution.html', 'A caution on using these notes', """<h1>A caution on using these notes</h1><p class="lede">Treat each note as a hypothesis you can test in ten minutes.</p>
<p>These notes were written by people and agents working in one set of sandboxes, on a small number of printers. Do not paste the whole guide into an agent's standing instructions. Give it the short prompt and look up a lesson when something breaks.</p>
<p>Many numbers here are software checks, or were taken from an assistant's reply without seeing the tool output. Those are marked <span class="tag claimed">claimed</span>. In these notes a person always pressed Start on a printer; an agent never did.</p>""")
    page('license.html', 'Licence', """<h1>Licence</h1><h2>Code</h2><p>MIT, copyright 2026 cad-via-code contributors. See <code>LICENSE</code> in the repository.</p><h2>Text</h2><p>CC BY 4.0, copyright 2026 cad-via-code contributors. This covers the guide, tools, recipes, appendix, examples, prompts and <code>lessons.json</code>. See <code>LICENSE-content</code> in the repository.</p>
<h2>Fonts</h2><p>Source Serif 4 (copyright Adobe), Bricolage Grotesque and Courier Prime (copyright their project authors) are used under the <a href="fonts/OFL.txt">SIL Open Font License 1.1</a>.</p>
<h2>Credits</h2><p>No third-party designs or models are redistributed. Tool names (build123d, CadQuery, OpenSCAD, Blender, trimesh, Manifold, Orca) belong to their projects.</p>""")
    # Search index is generated from the same source as the static pages.
    order = ['index.html', 'under-the-hood.html'] + [f'guide/{stage_file(n)}' for n in STAGES] + [f'tools/{t}.html' for t in TOOLS] + ['recipes.html', 'diagrams.html', 'visuals.html', 'guide/run-this-with-an-agent.html', 'prompts.html', 'appendix.html', 'examples.html', 'contributing.html', 'caution.html', 'license.html']
    assert set(order) == set(PAGE_ENTRIES), 'Update navigation order when adding a page'
    pages = [PAGE_ENTRIES[path][0] for path in order]
    entries = pages + [h for path in order for h in PAGE_ENTRIES[path][1]]
    for lesson in LESSONS:
        stage = lesson['stage']
        entries.append({'path': f'guide/{stage_file(stage)}#{lesson["id"]}',
                        'id': lesson['id'], 'title': lesson['id'] + ' · ' + lesson['instruction'],
                        'context': f'Stage {stage}: {STAGES[stage]} · {TOOLS[lesson["tool"]]} · {lesson["conf"]}',
                        'detail': lesson['why'] + ' ' + lesson['tested_on']})
    (OUT / 'navigation-index.js').write_text('window.cvcNavigation = ' + json.dumps({'pages': pages, 'entries': entries}, ensure_ascii=True) + ';\n')
    shutil.copytree(HERE / 'fonts', OUT / 'fonts')
    for name in ('shortcuts.js', 'shortcuts.css'):
        shutil.copy(HERE / name, OUT / name)
    print(f'built {len(list(OUT.rglob("*.html")))} pages; {len(LESSONS)} lessons; {pit} pitfalls, {len(LESSONS)-pit} lessons')

if __name__ == '__main__': build()


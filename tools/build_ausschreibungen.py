#!/usr/bin/env python3
"""Baut aus der Liste AUSSCHREIBUNGEN in index.html:
1) die Seite ausschreibungen-handwerk-koeln-bonn-nrw.html (fertiges HTML fuer Google)
2) die zwei vorgerenderten Karten auf der Startseite
3) lastmod in sitemap.xml
Aufruf im Repo-Ordner: python3 tools/build_ausschreibungen.py
Optionale Felder je Eintrag: umfang (Satz), fragen (JJJJ-MM-TT), verlangt (Liste von Saetzen).
Nur amtlich bestaetigte Angaben eintragen. Fehlt etwas, Feld weglassen."""
import json, re, subprocess, os, datetime, html, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FN = 'ausschreibungen-handwerk-koeln-bonn-nrw.html'
URL = 'https://lukostudio.com/' + FN
idx = open('index.html', encoding='utf-8').read()
arr = re.search(r'var AUSSCHREIBUNGEN=(\[.*?\n\]);', idx, re.S).group(1)
stand = re.search(r'var STAND="([^"]+)"', idx).group(1)
data = json.loads(subprocess.run(['node', '-e', 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>console.log(JSON.stringify(eval(s))))'],
                                 input=arr, capture_output=True, text=True, check=True).stdout)
today = datetime.date.today()
offen = [a for a in data if datetime.date.fromisoformat(a['frist']) >= today]
if not offen: sys.exit('Keine offene Ausschreibung in der Liste, nichts gebaut.')
e = lambda t: html.escape(t, quote=False)
de = lambda iso: '.'.join(reversed(iso.split('-')))
tage = lambda iso: (datetime.date.fromisoformat(iso) - today).days

# ---------- eigene Seite ----------
tpl = open('ratgeber-oeffentliche-auftraege-maler-nrw.html', encoding='utf-8').read()
cut = lambda a, b: tpl[tpl.index(a):tpl.index(b) + len(b)]
header, footer = cut('<header', '</header>'), cut('<footer', '</footer>')
css = 'h1,h2,h3,.tender dd,.tender li{overflow-wrap:break-word}@media(max-width:520px){h1,h2,h3,.tender dd,.tender li{hyphens:auto;-webkit-hyphens:auto}}.answer p{margin:0}.jump{margin-top:20px}.top .nav{min-width:0}.tender{border:1px solid var(--line);border-radius:16px;padding:22px 24px;margin:0 0 16px}.tender .where{color:var(--soft);font-size:16px;margin-bottom:12px}.tender dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:6px 16px;font-size:16px;margin-bottom:12px}.tender dt{color:var(--soft)}.tender dd{min-width:0;color:var(--ink)}.tender ul{padding-left:20px;font-size:16px;margin:0 0 12px}.tender p{font-size:16px}.jump a{display:inline-block;margin:0 16px 8px 0}\n'
style = cut('<style>', '</style>')
if '.crumbs{' not in style: style = style.replace('</style>', '.crumbs{font-size:14px;color:var(--soft);margin-top:28px}.crumbs a{color:var(--soft)}\n</style>')
style = style.replace('</style>', css + '</style>')
NAMEN = {'Maler': ('maler', 'Malerarbeiten'), 'Tischler': ('tischler', 'Tischler- und Schreinerarbeiten'), 'Trockenbau': ('trockenbau', 'Trockenbau')}
RAT = {'Maler': 'ratgeber-oeffentliche-auftraege-maler-nrw.html', 'Tischler': 'ratgeber-oeffentliche-auftraege-tischler-nrw.html', 'Trockenbau': 'ratgeber-oeffentliche-auftraege-trockenbau-nrw.html'}
def karte(a):
    rows = f'<dt>Abgabe</dt><dd><time datetime="{a["frist"]}">{de(a["frist"])}</time></dd>'
    if a.get('fragen'): rows += f'<dt>Fragen bis</dt><dd><time datetime="{a["fragen"]}">{de(a["fragen"])}</time></dd>'
    if a.get('umfang'): rows += f'<dt>Umfang</dt><dd>{e(a["umfang"])}</dd>'
    verl = ('<p><b>Das wird verlangt:</b></p><ul>' + ''.join(f'<li>{e(v)}</li>' for v in a['verlangt']) + '</ul>') if a.get('verlangt') else ''
    return f'<article class="tender"><h3>{e(a["titel"])}</h3><p class="where">{e(a["ort"])}</p><dl>{rows}</dl>{verl}<p>{e(a["einschaetzung"])}</p></article>'
gruppen = [(g, sorted([a for a in offen if a['gewerk'] == g], key=lambda a: a['frist'])) for g in NAMEN]
body = ''.join(f'<h2 id="{NAMEN[g][0]}">{NAMEN[g][1]}: {len(l)} offene {"Ausschreibung" if len(l)==1 else "Ausschreibungen"}</h2>' + ''.join(map(karte, l)) +
               f'<p>Mehr dazu: <a href="/{RAT[g]}">So bewerben Sie sich als {"Trockenbaubetrieb" if g=="Trockenbau" else g + "betrieb" if g=="Maler" else "Tischlerei"}</a></p>' for g, l in gruppen if l)
jump = ''.join(f'<a href="#{NAMEN[g][0]}">{NAMEN[g][1]} ({len(l)})</a>' for g, l in gruppen if l)
n = len(offen); iso_stand = '-'.join(reversed(stand.split('.')))
title = 'Ausschreibungen Handwerk Köln, Bonn, NRW | Luko Studio'
desc = f'{n} offene öffentliche Ausschreibungen für Maler, Tischler und Trockenbauer im Raum Köln, Bonn und NRW, mit Frist, Umfang und Bedingungen.'
h1 = 'Aktuelle Ausschreibungen für Maler, Tischler und Trockenbauer in Köln, Bonn und NRW'
ld = {"@context": "https://schema.org", "@graph": [
 {"@type": "CollectionPage", "@id": URL, "url": URL, "name": h1, "description": desc, "inLanguage": "de", "dateModified": iso_stand,
  "publisher": {"@id": "https://lukostudio.com/#business"}, "author": {"@id": "https://lukostudio.com/#maxim"},
  "mainEntity": {"@type": "ItemList", "numberOfItems": n, "itemListElement": [
    {"@type": "ListItem", "position": i + 1, "name": f'{a["titel"]}, {a["ort"]} (Abgabe {de(a["frist"])})'} for i, a in enumerate(x for _, l in gruppen for x in l)]}},
 {"@type": "BreadcrumbList", "itemListElement": [
  {"@type": "ListItem", "position": 1, "name": "Startseite", "item": "https://lukostudio.com/"},
  {"@type": "ListItem", "position": 2, "name": "Ausschreibungen", "item": URL}]}]}
csp = re.search(r'<meta http-equiv="Content-Security-Policy"[^>]*>', tpl).group(0)
icon = re.search(r'<link rel="icon"[^>]*>', tpl).group(0)
page = f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{csp}
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{URL}">
<meta name="robots" content="index, follow">
<meta name="author" content="Maxim Lukojanov">
<meta name="theme-color" content="#0b3540">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Luko Studio">
<meta property="og:url" content="{URL}">
<meta property="og:title" content="{h1}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://lukostudio.com/og.png">
{icon}
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{style}
</head>
<body>
{header}
<main class="wrap">
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Startseite</a> / Ausschreibungen</nav>
<h1>{h1}</h1>
<p class="meta">Zusammengestellt von Maxim Lukojanov, Luko Studio Köln. Stand: {stand}</p>
<div class="answer"><p><b>Gerade offen:</b> {n} öffentliche Aufträge, die für kleine und mittlere Handwerksbetriebe interessant sein können. Abgelaufene nehme ich heraus. Steht eine Bedingung nicht dabei, habe ich sie noch nicht in den amtlichen Angaben bestätigt.</p></div>
<p class="jump">{jump}</p>
{body}
<section class="cta">
<h2>Passt einer davon zu Ihrem Betrieb?</h2>
<p>Ich fasse Ihnen die Ausschreibung kostenlos auf einer Seite zusammen. Wenn Sie mitmachen wollen, bereite ich das Angebot vor, Sie tragen nur Ihre Preise ein und unterschreiben. Das erste Angebot ist kostenlos, für 3 neue Betriebe pro Monat.</p>
<a class="btn" href="/#kontakt">Zusammenfassung anfragen</a>
</section>
<p class="note">Alle Angaben ohne Gewähr. Verbindlich sind immer die Bekanntmachung und die Vergabeunterlagen der Vergabestelle. Luko Studio leistet keine Rechtsberatung.</p>
</main>
{footer}
</body>
</html>
'''
open(FN, 'w', encoding='utf-8').write(page)

# ---------- Startseite: zwei Karten fest im HTML, das Script ersetzt sie im Browser ----------
def home(a):
    f = ''.join(f'<li><span>{e(x[0])}</span><span{" class=" + chr(34) + "ok" + chr(34) if x[2] else ""}>{e(x[1])}</span></li>' for x in a['fakten'])
    return f'<article class="card"><span class="tag">{e(a["gewerk"])}</span><h3>{e(a["titel"])}</h3><p class="where">{e(a["ort"])}</p><ul class="facts"><li><span>Frist</span><span>{de(a["frist"])}</span></li>{f}</ul><p class="verdict">{e(a["einschaetzung"])}</p></article>'
neu = re.sub(r'(<div class="cards" id="tender-list">).*?(</div><!--/tender-list-->)', lambda m: m.group(1) + ''.join(map(home, offen[:2])) + m.group(2), idx, flags=re.S)
neu = re.sub(r'Alle \d+ offenen Ausschreibungen ansehen', f'Alle {n} offenen Ausschreibungen ansehen', neu)
if neu != idx: open('index.html', 'w', encoding='utf-8').write(neu)
sm = open('sitemap.xml', encoding='utf-8').read()
for u in ('https://lukostudio.com/', URL):
    sm = re.sub(r'(<loc>' + re.escape(u) + r'</loc><lastmod>)[^<]+', lambda m: m.group(1) + iso_stand, sm)
open('sitemap.xml', 'w', encoding='utf-8').write(sm)
print(f'OK: {FN} mit {n} Ausschreibungen, Stand {stand}')

"""Apply the campaign reading layout to exported articles without serializing manuscripts.

Run from the public site after exporting new catalog pages, then run check_matrix.py.
Uses the current landing pages for navigation. Existing editions are left alone.
"""
from pathlib import Path
import re

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
BLOG = ROOT / 'blog'
NAME = 'Fuck Number Go Up'
LEVELS = {
    '1': ('Short essay', '../hams.html'),
    '2': ('Long essay', 'index.html'),
    '3': ('Working paper', 'enlightenment-2-0.html'),
    '4': ('Source trail', 'enlightenment-2-0.html#tier-4'),
}


def find(pattern, source):
    hit = re.search(pattern, source, re.S)
    if not hit:
        raise ValueError('Unrecognized layout at ' + pattern)
    return hit


def frame(guide, depth):
    head = find('<header class="front-head">.*?</header>', guide)[0]
    head = head.replace(' aria-current="page"', '')
    if depth in ('1', '2', '3'):
        nav = find('<nav .*?</nav>', head)[0]
        active = 'href="' + LEVELS[depth][1] + '"'
        head = head.replace(nav, nav.replace(active, active + ' aria-current="location"'))
    head = head.replace('<header class="front-head">', '<header class="mast"><div class="front-head">')
    foot = find('<footer class="front-foot">.*?</footer>', guide)[0]
    return head.replace('</header>', '</div></header>'), foot


def with_tools(src):
    # The printed edition, application links, and approval counts are version specific.
    # Preserve the original fragments verbatim, including the approval script's sibling.
    start = src.index('<div class="page-id-strip')
    title = src.index('<h1', start)
    tags = src[start:title].strip()
    depth = find(r'R\d+·T([1-4])', tags)[1]
    label, href = LEVELS[depth]
    info = html.fromstring(tags).text_content()
    duration = find(r'~?([\d.]+ (?:min|hr))', info)[1]
    warning = ''
    if 'AI draft' in info:
        warning = '<span class="draft">AI draft · Provisional text</span>'
    elif re.search('unchecked|LLM.drafted|LLM.only', info, re.I):
        warning = '<span class="draft">AI draft · Unchecked by Colin</span>'
    elif 're-check pending' in info.lower():
        warning = '<span class="draft">Revised · Review pending</span>'
    elif 'pre-audit' in info.lower():
        warning = '<span class="draft">Draft · Awaiting review</span>'
    intro = ('<div class="reading-line"><a href="' + href + '">' + label +
             '</a><span>·&nbsp; ' + duration + ' read</span>' + warning + '</div>')
    viz = re.search(r'<div class="viz-bar">.*?</div>', tags, re.S)
    if viz:
        tags = tags.replace(viz[0], '')
    start_tools = src.index('<div class="article-nav-matrix">', title)
    heading = src[title:start_tools]
    drawers = find(r'<div class="article-nav-matrix">\s*<div class="mobile-only-nav">'
                   r'<details[^>]*>\s*<summary>.*?</summary>(.*?)</details></div>\s*'
                   r'(<details .*?</details>\s*)?</div>', src[start_tools:])
    notes = drawers[2] or ''
    if notes:
        notes = re.sub('<summary>.*?</summary>', '<summary>About this edition</summary>', notes, count=1)
    tools = ('<div class="reading-tools">\n'
             '<details><summary>Contents</summary>' + drawers[1] + '</details>\n'
             '<details id="editions"><summary>Versions &amp; review</summary>' + tags +
             '\n<p class="release-policy">Published as work in progress. '
             '<a href="participants.html">Check approvals</a> · '
             '<a href="../genai-disclosure.html">AI disclosure</a></p>' + notes +
             '</details>\n' + (viz[0] if viz else '') + '</div>')
    # The desktop sidebar duplicates the chapter list. Use the same outline at every width.
    layout = src.index('<div class="layout">')
    prefix = src[:layout] + '<div class="layout">\n  <main id="reading">\n    '
    article = src[start_tools + drawers.end():]
    if '<section class="approve-box"' in article:
        a = article.index('<section class="approve-box"')
        b = article.index('</script>', a) + len('</script>')
        article = (article[:a] + '<details class="read-reviews" id="reviews">'
                   '<summary>Reader approvals and feedback</summary>\n' + article[a:b] +
                   '\n</details>' + article[b:])
    return prefix + intro + '\n    ' + heading + tools + article, depth


def render(src, guide):
    if '<header class="mast"><div class="wrap bar">' not in src:
        return src
    depth = None
    if '<body class="reader">' in src:
        src, depth = with_tools(src)
        src = src.replace('<body class="reader">', '<body class="reader front plain">')
    else:
        src = re.sub('<body class="([^"]*)">', r'<body class="\1 front">', src, count=1)
        src = src.replace('<body>', '<body class="front">', 1)
    head, foot = frame(guide, depth)
    src = src.replace(find('<header class="mast">.*?</header>', src)[0], head, 1)
    src = src.replace(find('<footer class="end">.*?</footer>', src)[0], foot, 1)
    src = src.replace('</head>', '<link rel="stylesheet" href="edition/entrances.css">\n'
                      '<link rel="stylesheet" href="edition/campaign.css">\n</head>', 1)
    meta, body = src.split('</head>', 1)
    meta = meta.replace('Welcome to the Singularity · Colin N. Kupitz', NAME + ' · Colin N. Kupitz')
    meta = meta.replace(' — Welcome to the Singularity', ' — Colin N. Kupitz')
    meta = meta.replace('Welcome to the Singularity', NAME)
    meta = re.sub(r'og/singularity.png(?:\?v=\d+)?','og/campaign.png',meta)
    meta = meta.replace('edition/orbit.svg', 'edition/score.svg')
    return meta + '</head>' + body


if __name__ == '__main__':
    guide = (BLOG / 'start-here.html').read_text('utf8')
    changes = {}
    for path in sorted(BLOG.glob('*.html')):
        original = path.read_text('utf8')
        updated = render(original, guide)
        if updated != original:
            changes[path] = updated
    for path, updated in changes.items():
        path.write_bytes(updated.encode('utf8'))
    print('Reading layouts updated:', len(changes))

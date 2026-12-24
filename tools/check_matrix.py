"""Check the published reading routes. Run python tools/check_matrix.py in the repo root.
Requires lxml. Run on a staged export before replacing an existing edition.
"""
import json
from pathlib import Path
from lxml import html
from urllib.parse import urlsplit
from social_companions import research_links_by_row
root=Path(__file__).resolve().parents[1]/'blog'
def page(name):
    return html.fromstring((root/name).read_bytes(),parser=html.HTMLParser(encoding='utf-8',huge_tree=True))
def expect(value,name):
    if not value:raise ValueError(name)
data=json.loads((root/'edition/catalog.json').read_text(encoding='utf8'))
home=page('index.html')
expect(home.xpath('string(//h1)').strip() == 'Long essays', 'Long essay masthead regressed')
landing = page('../index.html')
expect(landing.xpath('string(//h1)').strip() == 'Number Go Up is a societal suicide pact.', 'Campaign masthead regressed')
manifesto = page('../manifesto.html')
long_take = 'blog/' + next(row for row in data if row['id'] == 'r18')['items'][1]['url']
expect(landing.xpath('//h1/parent::a/@href') == [long_take], 'Homepage headline must open the R18 Long Take')
expect(manifesto.xpath('string(//article/header//p[@class="thesis"])') == landing.xpath('string(//h1)'), 'Manifesto and homepage disagree')
expect(manifesto.xpath('//article/header/a[p[@class="thesis"]]/@href') == [long_take], 'Manifesto headline must open the R18 Long Take')
expect(landing.xpath('//a[@class="lead-link" and @href="manifesto.html"]'), 'Missing manifesto link')
expect(manifesto.xpath('//article//a[@href="blog/enlightenment-2-0.html"]'), 'Missing research path')
expect(len(data)>=33 and len(home.xpath('//tr[@class="topic"]'))==len(data),'Incomplete Matrix')
research_links = research_links_by_row(root, home, data)
links={}
for row in data:
    rid=row['id']
    dests=[a['url'] for a in row['items']]
    expect(len(dests) in (3,4),rid)
    expect([a.get('href') for a in research_links[rid]]==dests,rid)
    for tier,f in enumerate(dests,1):
        links.setdefault(f,{})[rid]=(tier,set(dests[:3 if tier<=2 else 4])-{f})
expect(len(links)>=126,'Missing editions')
for f,rows in links.items():
    pg=page(f)
    expect(pg.xpath('//header[@class="mast"]'),f)
    expect(pg.xpath('//div[@class="reading-tools"]/details[@id="editions"]//div[contains(@class,"page-id-strip")]'), f+' reading tools')
    expect(pg.xpath('//div[@class="reading-tools"]/details//div[@class="toc"]'), f+' outline')
    expect(pg.xpath('//header//a[@href="../manifesto.html"]'), f+' manifesto')
    lines=pg.xpath('//div[@class="route-line"]')
    expect(len(lines)==len(rows),f)
    for line in lines:
        coord,=line.xpath('a[@class="coord-chip"]')
        anchor=urlsplit(coord.get('href')).fragment
        tier,targets=rows[anchor]
        expect(coord.text==anchor.upper()+'·T'+str(tier),f+' coordinate')
        expect(set(line.xpath('a[contains(@class,"tier-chip")]/@href'))==targets,f+' siblings')
        expect(line.xpath('span[@aria-current="page"]'),f+' current level')
    for p in pg.xpath('//p[strong[starts-with(.,"Companion Tiers")]]'):
        expect(set(p.xpath('a/@href'))==set().union(*(x[1] for x in rows.values())) & {a['url'] for r in data for a in r['items'][:2]},f+' companion links')
expect(len(page('participants.html').xpath('//tbody/tr[td//code]'))>=97,'Incomplete approval register')
print(len(data),'topics,',len(links),'distinct reading pages, all tier routes verified')

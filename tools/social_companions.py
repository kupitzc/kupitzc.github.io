"""Validate links to companion pages and archival editions alongside the research tiers."""
from collections import Counter
import json
import re
from lxml import html


def archived_records(blog, rows):
    register = blog / "doi-register.html"
    if not register.exists():
        return {}
    document = html.fromstring(register.read_text("utf-8"))
    records = {}
    seen = set()
    for tr in document.xpath("//tbody/tr"):
        rid = tr.get("id")
        manuscripts = tr.xpath('.//a[@class="manuscript"]/@href')
        dois = tr.xpath('.//a[@class="doi"]')
        if rid not in rows or manuscripts != [rows[rid]["items"][2]["url"]] or len(dois) != 1:
            raise ValueError(f"DOI register does not identify one Column 3 paper for {rid}")
        doi = dois[0].text_content().strip()
        match = re.fullmatch(r"10\.5281/zenodo\.([1-9][0-9]*)", doi)
        if not match or dois[0].get("href") != "https://doi.org/" + doi or doi in seen or rid in records:
            raise ValueError(f"Invalid or repeated archival DOI for {rid}")
        records[rid] = "https://zenodo.org/records/" + match[1]
        seen.add(doi)
    return records


def research_links_by_row(blog, home, catalog):
    """Return ordered tier anchors and check each auxiliary link in its own cell."""
    route_file = blog / "after-hours" / "routes.json"
    editions = json.loads(route_file.read_text("utf-8"))["editions"] if route_file.exists() else []
    rows = {row["id"]: row for row in catalog}
    companions = {}
    archives = archived_records(blog, rows)
    linked_archives = set()
    for edition in editions:
        rid = f'r{edition["row"]}'
        slug = edition["slug"]
        if rid not in rows or not re.fullmatch(rf"{rid}-[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Invalid social companion route for {rid}: {slug}")
        source = rows[rid]["items"][1]["url"]
        if edition["source"] != f"https://kupitzc.github.io/blog/{source}":
            raise ValueError(f"Social companion {slug} must point to its own Long Take")
        if not (route_file.parent / slug / "index.html").is_file():
            raise ValueError(f"Missing social companion page for {slug}")
        href = f"after-hours/{slug}/"
        if href in companions:
            raise ValueError(f"Duplicate social companion route {href}")
        companions[href] = rid

    # The three R34 proof notes accompany the Quick Take, outside the reading tiers.
    proof_urls = [
        "../proofs/ladder-cover.html",
        "../proofs/ladder-family.html",
        "../proofs/ladder-doubling.html",
    ]
    found = Counter()
    research = {}
    for row in home.xpath('//tr[@class="topic"]'):
        rid = row.get("id")
        research[rid] = []
        proofs = row.xpath('./td[1]/div[@class="ladder-proofs"]/a[@class="ladder-proof-link"]')
        expected = proof_urls if rid == "r34" else []
        if [a.get("href") for a in proofs] != expected or any(not (blog / p).is_file() for p in expected):
            raise ValueError(f"Missing, misplaced or incorrect ladder proof links for {rid}")
        for link in row.xpath("./td//a"):
            if link in proofs:
                continue
            href = link.get("href", "")
            if "archive-record" in link.get("class", "").split():
                if href != archives.get(rid) or rid in linked_archives or link not in row.xpath("./td[3]//a"):
                    raise ValueError(f"Wrong, misplaced or repeated Zenodo record for {rid}")
                linked_archives.add(rid)
            elif href in companions:
                if companions[href] != rid or link not in row.xpath("./td[2]//a"):
                    raise ValueError(f"Social companion {href} linked from the wrong row or cell")
                found[href] += 1
            else:
                research[rid].append(link)
    if found != Counter(companions.keys()):
        raise ValueError("Missing or repeated After Hours link on the Matrix")
    if linked_archives != archives.keys():
        raise ValueError("A registered paper is missing its Zenodo link on the Matrix")
    return research

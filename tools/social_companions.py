"""Validate optional After Hours links without assigning them research coordinates."""
from collections import Counter
import json
import re


def research_links_by_row(blog, home, catalog):
    """Return ordered research anchors and check each registered social companion."""
    route_file = blog / "after-hours" / "routes.json"
    editions = json.loads(route_file.read_text("utf-8"))["editions"] if route_file.exists() else []
    rows = {row["id"]: row for row in catalog}
    companions = {}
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

    found = Counter()
    research = {}
    for row in home.xpath('//tr[@class="topic"]'):
        rid = row.get("id")
        research[rid] = []
        for link in row.xpath("./td//a"):
            href = link.get("href", "")
            if href in companions:
                if companions[href] != rid or link not in row.xpath("./td[2]//a"):
                    raise ValueError(f"Social companion {href} linked from the wrong row or cell")
                found[href] += 1
            else:
                research[rid].append(link)
    if found != Counter(companions.keys()):
        raise ValueError("Missing or repeated After Hours link on the Matrix")
    return research

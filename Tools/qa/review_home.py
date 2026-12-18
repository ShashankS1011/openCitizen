#!/usr/bin/env python3
"""Build an offline home page from the local, verified review galleries."""
import argparse
import html
import json
from pathlib import Path
from urllib.parse import quote

TEMPLATE = """<!doctype html>
<html lang="en">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SpaceGame · Review</title>
<style>
*{box-sizing:border-box}html{color-scheme:dark;background:#0b1015;color:#f5f4ee;font:16px/1.48 -apple-system,BlinkMacSystemFont,system-ui,sans-serif}
body{max-width:1536px;margin:auto;padding:0 clamp(18px,5vw,76px) 42px}
header,footer{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}
header{padding:23px 0 20px}header strong{letter-spacing:-.02em;font-size:20px}header strong:before{content:"";display:inline-block;background:#d3f2cf;width:13px;aspect-ratio:1;border-radius:50%;margin:0 10px 0 0;box-shadow:4px -2px 0 #0b1015,5px -3px #b9d9d7}
small,footer{color:#a4b5c1;font-size:14px}a{color:inherit;text-decoration:none;border-radius:6px}
a:focus-visible{outline:3px solid #d3f2cf;outline-offset:5px}
.hero{position:relative;display:flex;isolation:isolate;align-items:end;min-height:clamp(360px,36vw,530px);border-radius:11px;overflow:hidden;background:#1f303b}
img{width:100%;object-fit:cover;display:block;aspect-ratio:16/9;transition:filter .24s}
.hero img,.hero:after{position:absolute;inset:0;height:100%;z-index:-2;object-position:52% 45%}
.hero:after{content:"";background:linear-gradient(12deg,#07121bf5,#07121b94 28%,transparent 63%);z-index:-1}
.hero div{padding:clamp(22px,4vw,56px)}h1,h2,p{margin:0}h1{font-size:clamp(34px,4.8vw,68px);line-height:1.07;letter-spacing:-.055em;margin-bottom:.38em;max-width:22ch;font-weight:580}
.hero span,footer a{color:#d3f2cf;font-weight:570}.hero span{display:inline-flex;gap:20px;align-items:center;padding:9px 15px;background:#d3f2cf;color:#112618;border-radius:6px}
.hero span:after{content:"→";font-size:20px}a:hover img{filter:brightness(1.14)}
h2{margin:30px 0 15px;font-weight:540;letter-spacing:-.025em;font-size:23px}
section{display:grid;grid-template-columns:repeat(3, minmax(0,1fr));column-gap:clamp(15px,2vw,28px);row-gap:25px}
article a{display:block}article img{border-radius:8px;margin-bottom:10px;background:#25333b}
article strong{font-weight:560;font-size:18px;letter-spacing:-.02em;display:flex;justify-content:space-between;align-items:baseline;gap:10px}
article strong:after{content:"↗";font-weight:400;color:#9db5b6}article p{color:#a9b8c4;font-size:14px;margin-top:3px}
footer{border-top:1px solid #344149;margin-top:34px;padding-top:20px}footer a:hover{text-decoration:underline}
@media(max-width:850px){section{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:530px){section{grid-template-columns:1fr}header{gap:1px}header small{width:100%;margin-top:6px}.hero{min-height:320px}}
@media(prefers-reduced-motion:reduce){*{transition:none}}
</style>
<header><strong>SpaceGame</strong><small>Review library &nbsp; / &nbsp; Linux gameplay captures</small></header>
<main><a class="hero" href="@@HREF@@"><img src="@@IMAGE@@" alt=""><div><h1>@@TITLE@@</h1><span>Open comparison</span></div></a>
<h2>Galleries and films</h2><section>@@TILES@@</section></main>
<footer>Use the arrow keys in a gallery. Drag the divider to compare shots.
<a href="@@MOVIE@@">Play the walking reel directly ↗</a></footer></html>
"""


def build(root, feature):
    def gallery(source):
        rows = json.loads((root / (source+"-shots.json")).read_text())["shots"]
        return {r["id"]: r for r in rows}

    planets, flights = gallery("planet"), gallery("field")
    full = gallery("full") if (root / "full-grass.html").is_file() else {}
    field_books = (
        ("passages38", "A walk through the block", "Compare the Meridian plan from above and follow eight narrow passages into the city."),
        ("galleries38", "Above and beside the lane", "Explore upper floors, shaded public gardens and open kitchens in twelve matched views."),
        ("landing37", "Along the waterline", "Visit the new landing, shopfronts, garden and station in Meridian NEXT."),
        ("kilns37", "From the tea stall to the salt flats", "Twelve matched views through the streets, rooftops and outskirts of Mos Karris."),
        ("hearth36", "Rooms after rain", "Compare the lighting in six rooms in Meridian NEXT."),
        ("harbour35", "Under the line, above the bay", "Eight matched views of Meridian’s viaduct and landing pads."),
        ("trades35", "Along the market lane", "Four matched views of shop fronts and workshop fittings on Mos Karris."),
        ("chamber35", "Inside the Capitol", "Separate the effects of the lamps and exposure as you look through the chamber."),
        ("outposts34", "Three working settlements", "Hale, Tidewatch and Pale, from the approach and on foot."),
        ("spires34", "Above the medina", "Mos Karris through five cameras, with and without the new skyline and distant roofs."),
        ("watercourt34", "The Capitol and the bay", "Four comparisons from the terraced pools to the new towers on the horizon"),
        ("archive33", "A visit to the library", "Ten stops on foot, from the front door to a conversation at the desk and a reading chair"),
        ("meridian-light33", "Under the glass roof", "Twelve Meridian lighting comparisons, including four close views of the library"),
        ("mos-karris33", "Above the bazaar", "Five views of the new arches, shade and wind scoops in Mos Karris"),
        ("meridian-streets33", "Meridian at street level", "Eight matched city views from the library to the harbour, with GPU timings"),
        ("arden-flight31", "Grass from eye level to 1 km", "Eight full-grass comparisons with a new filter for grazing views"),
        ("arden-flight30", "From 1 km to the meadow", "Eight full-grass comparisons, including the 100 m approach and walking height"),
        ("arden-low30", "Two views at 100 m", "Isolate the meadow material at the same grass density"),
        ("arden-close30", "Walking through the field", "Three views of near terrain shading and the cost of the ground underfoot"),
        ("arden-flight29", "Arden flight · build 29", "Full grass against the combined flight changes at eight heights and angles"),
        ("arden-shader29", "Terrain in flight", "Eight views isolating the cost and appearance of terrain shading"),
        ("arden-cards29", "Do grass billboards help?", "Compare the grass blend with and without upright clumps on the horizon"),
        ("arden-height28", "Arden from 1 km to eye level", "Eight views against the full grass reference"),
        ("arden-shader28", "Ground shading at 345 m", "Matched view with the faster terrain shader"),
        ("arden-flight27", "Arden in flight", "Full geometry against a distance blend at seven heights and angles"),
        ("arden-air27", "Shading the ground from the air", "Three views with identical plant and tree counts"),
        ("arden-cards27", "Billboard trial", "How camera-facing grass changes the view near the horizon"),
        ("arden-full26", "Full grass over Arden", "Five views from eye level to 345 m with native 1080p timing"),
        ("arden-rows", "Meadow patterns", "The same plants spread across the old grid and the revised field"),
        ("arden-shade26", "Terrain shading", "How the cost of the ground changes with a full field"),
        ("arden-walk26", "Walking through Arden", "Look closely at the ground and the grass near your feet"),
    )
    fields = {}
    for name, title, caption in field_books:
        if (root / (name + ".html")).is_file() and (root / (name + ".json")).is_file():
            book = json.loads((root / (name + ".json")).read_text())
            fields[name] = book["shots"][0], title, caption
    if feature in fields:
        selected, feature_title, _ = fields[feature]
        feature_link = feature + ".html#" + selected["id"]
    elif feature == "full-grass":
        selected = next(iter(full.values()))
        feature_link = "full-grass.html#" + selected["id"]
        feature_title = "Arden in full grass"
    else:
        selected = planets[feature]
        feature_link = "planet-review.html#" + feature
        feature_title = selected["title"]
    entries = []
    def link(book, gallery_name, slug, title, description):
        if slug in book:
            entries.append((title, description, f"{gallery_name}-review.html#{slug}", book[slug]["now"]))

    def world(slug, title, description):
        link(planets, "planet", slug, title, description)

    def field(slug, title, description):
        link(flights, "field", slug, title, description)

    if (root / "arden-orbit.html").is_file() and (root / "orbitphotosx32/05_18000m.png").is_file():
        entries.append(("From orbit to the meadow", "Twelve cockpit views and two timed descents from 150 km",
                        "arden-orbit.html", "orbitphotosx32/05_18000m.png"))

    for edition in ("04", "01"):
        atlas = f"quarters-{edition}.html"
        cover = f"gallery-levels-{edition}.jpg"
        if (root/atlas).is_file() and (root/cover).is_file():
            entries.append(("Plan of Meridian NEXT", "Zoom into the new blocks, passages, workshops and upper walks",
                            atlas, cover))
            break

    for name, title, caption in (
        ("cliff-walk32", "Cliffs at ground level and in flight", "Ten pairs on Arden and Karris with GPU timings"),
        ("pelagos-light32", "Lagoon light and distant palms", "Inspect the repaired ocean lighting and three approaches to Pelagos"),
        ("pelagos-islands30", "The outer islands of Pelagos", "Track the canopy from 400 m to 2.3 km above the sea"),
        ("meridian-capitol30", "The Capitol", "Inspect both elevations from the pool walk in Meridian NEXT"),
    ):
        if (root / (name + ".html")).is_file() and (root / (name + ".json")).is_file():
            first = json.loads((root / (name + ".json")).read_text())["shots"][0]
            entries.append((title, caption, name + ".html#" + first["id"], first["now"]))

    for item, capture, heading, description in (
            ("arden-cockpit", "raiderscreen31", "The Wyvern over Arden", "The revised flight deck with six stills and a 36-second descent"),
            ("arden-cockpit30", "raidermeadow30", "Earlier Wyvern flight", "The prior instruments and canopy in build 30")):
        image = capture + "/03_100m.png"
        if (root / (item + ".html")).is_file() and (root / image).is_file():
            entries.append((heading, description, item + ".html", image))

    if (root / "arden-descent.html").is_file() and "arden-flight27" in fields:
        entries.append(("Into the valley", "Follow the flight from a kilometre up to a low hover with frame controls",
                        "arden-descent.html", fields["arden-flight27"][0]["now"]))

    if (root / "street-light29.html").is_file() and (root / "street-light29.json").is_file():
        rooms = json.loads((root / "street-light29.json").read_text())["shots"]
        entries.append(("Light at street level", "Twelve visits to Mos Karris and Meridian NEXT with crowds",
                        "street-light29.html#" + rooms[0]["id"], rooms[0]["now"]))

    world("valley", "On foot", "Forest paths, highlands and mountain ranges")
    world("ripple", "Ground detail", "Sand, ice, shorelines and rock")
    world("arden", "From space", "Orbit and the planetary horizon")
    world("wall", "Below the clouds", "Storms, open water and the upper cirque")
    world("tidewatch", "Landing sites", "Settlements seen from the approach")
    world("vale-wide", "Outposts", "The gates, markets and landing pads")
    field("say-again", "Conversations", "Voiced replies, expressions and gestures")
    field("market", "People", "Crew, clothing and movement")
    entries.append(("Walking and running", "Side, chase and slow-motion views",
                    "pilot-motion.html#86-pair", flights["walk"]["now"]))
    field("pasture", "Residents on foot", "Market steps, open pasture and passing conversations")
    field("mara", "At the table", "Three conversations with audio and hand gestures")
    field("panorama", "The Wyvern", "Cockpit, instruments and flight footage")
    for name, (still, title, caption) in fields.items():
        if name != feature:
            entries.append((title, caption, name + ".html#" + still["id"], still["now"]))
    if full:
        still = full.get("low", next(iter(full.values())))
        entries.append(("Full grass", "Compare the original field edge with full coverage and measured frame times",
                        "full-grass.html#" + still["id"], still["now"]))
    if (root / "arden-ground.html").is_file():
        ground = json.loads((root / "arden-ground.json").read_text())
        still = ground["shots"][0]
        entries.append(("Arden terrain cost", "Compare terrain shading at full grass density",
                        "arden-ground.html#" + still["id"], still["now"]))
    world("field-above", "Arden flight tests", "Grass coverage, grouped plants and frame rates")
    if (root / "grass-review.html").is_file():
        grass = json.loads((root / "grass-shots.json").read_text())
        entries.append(("Earlier grass experiment", "Archived comparison with the first grass texture",
                        "grass-review.html#low", grass["shots"][0]["now"]))
    if (root / "terrain-cost.html").is_file():
        entries.append(("Grass and terrain", "Four matched views showing where frame time goes",
                        "terrain-cost.html", planets["margin"]["now"]))
    if (root / "performance-review.html").is_file():
        entries.append(("Frame times", "Compare cameras, frame rates and graphics costs",
                        "performance-review.html", planets["field-above"]["now"]))
    world("margin", "Arden", "River stones, reeds and the pine forest")
    if (root / "city_stills.json").is_file():
        pictures = json.loads((root / "city_stills.json").read_text())["sha256"]
        poster = next((p for p in pictures if p.endswith("streets_298_lane.jpg")), next(iter(pictures)))
        entries.insert(0, ("Meridian and Mos Karris", "Street and interior views with measured frame rates",
                           "meridian-to-orbit.html#city-walk", poster))
    else:
        entries.append(("Meridian and Mos Karris", "City walks, interiors and stations",
                        "meridian-to-orbit.html#latest", "arcades04_15/raw/preview/arcade_256_post.jpg"))

    def local(name):
        path = (root / name.split("#")[0]).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
            raise ValueError("Unavailable review media " + name)
        return quote(name, safe="/#-_.")
    active_walk = flights["walk"].get("nowName", "Build 18").split()[-1]
    reel = f"Pilot-movement-{active_walk}.mp4"
    if not (root / reel).is_file():
        reel = "Pilot-movement-18.mp4"
    tiles = []
    for title, note, href, src in entries:
        tiles.append(f'<article><a href="{local(href)}"><img src="{local(src)}" alt=""><strong>{html.escape(title)}</strong>'
                     f'<p>{html.escape(note)}</p></a></article>')
    data = (TEMPLATE.replace("@@MOVIE@@", local(reel)).replace("@@HREF@@", local(feature_link))
            .replace("@@IMAGE@@", local(selected["now"])).replace("@@TITLE@@", html.escape(feature_title))
            .replace("@@TILES@@", "\n".join(tiles)))
    temp = root / "index.tmp.html"
    temp.write_text(data)
    temp.replace(root / "index.html")
    print("Saved",root / "index.html",len(entries)+1,"links to galleries")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2]/"Saved/Review")
    cli.add_argument("--feature",default="ripple")
    args = cli.parse_args()
    build(args.root, args.feature)

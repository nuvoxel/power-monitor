"""Flatten an SVG logo into filled polygons (mm, origin at the logo centre) for build_v1.py.
Usage: python3 svg2poly.py in.svg out.json   (needs svgelements + shapely; run with normal python3)"""
import sys, json
from svgelements import SVG, Path, Shape
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.geometry.base import BaseGeometry

svg = SVG.parse(sys.argv[1], ppi=25.4)          # 1 user unit = 1 mm
shapes = []
for el in svg.elements():
    if not isinstance(el, Shape): continue
    if el.fill is None or el.fill.value is None: continue
    p = Path(el); p.reify()
    geom = None
    for sub in p.as_subpaths():
        sp = Path(sub)
        pts = []
        n = max(8, int(sp.length(error=1e-3) / 0.05))
        for i in range(n + 1):
            q = sp.point(i / n); pts.append((q.x, q.y))
        if len(pts) < 4: continue
        poly = Polygon(pts).buffer(0)
        if poly.is_empty: continue
        geom = poly if geom is None else geom.symmetric_difference(poly).buffer(0)   # even-odd within a path
    if isinstance(geom, BaseGeometry) and not geom.is_empty: shapes.append(geom.buffer(0))
print(len(shapes), 'filled paths')
logo = shapes[0]
for g in shapes[1:]: logo = logo.union(g)
logo = logo.simplify(0.01)
minx, miny, maxx, maxy = logo.bounds
cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
polys = list(logo.geoms) if isinstance(logo, MultiPolygon) else [logo]
out = {"width": maxx - minx, "height": maxy - miny, "polys": [
    {"outer": [(x - cx, y - cy) for x, y in pg.exterior.coords],
     "holes": [[(x - cx, y - cy) for x, y in h.coords] for h in pg.interiors]} for pg in polys]}
json.dump(out, open(sys.argv[2], "w"))
print("logo %.2f x %.2f mm, %d polygons, %d holes" % (out["width"], out["height"], len(polys), sum(len(p["holes"]) for p in out["polys"])))

#!/usr/bin/env python3
"""
make_world.py - build lib/world.js, the country outlines for the dashboard map.

    python3 tools/make_world.py path/to/world.json

world.json is the world map that ships with Apache ECharts 4.9.0
(echarts-4.9.0.tgz from registry.npmjs.org, file package/map/json/world.json,
Apache License 2.0). This script rounds the coordinates to 0.05 degrees,
drops repeated points, works out a centre point for each country (the centroid
of its largest polygon), and writes lib/world.js as
    window.WORLD = { features: [...], centers: { name: [lon, lat] } }
so the map works offline with no tile server.
"""
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = 0.05


def simplify(ring):
    out = []
    for x, y in ring:
        p = [round(round(x / STEP) * STEP, 2), round(round(y / STEP) * STEP, 2)]
        if not out or p != out[-1]:
            out.append(p)
    if len(out) >= 4 and out[0] != out[-1]:
        out.append(out[0])
    return out if len(out) >= 4 else None


def area_centroid(ring):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
        c = x0 * y1 - x1 * y0
        a += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c
    if abs(a) < 1e-12:
        xs, ys = zip(*ring)
        return abs(a), [sum(xs) / len(xs), sum(ys) / len(ys)]
    return abs(a) / 2, [cx / (3 * a), cy / (3 * a)]


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'world.json')
    with open(src, encoding='utf-8') as f:
        world = json.load(f)
    feats, centers = [], {}
    for ft in world['features']:
        name = ft['properties'].get('name') or ''
        if not name:
            continue
        g = ft['geometry']
        polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        new, best = [], (-1, None)
        for poly in polys:
            rings = [r for r in (simplify(r) for r in poly) if r]
            if not rings:
                continue
            new.append(rings)
            a, c = area_centroid(poly[0])
            if a > best[0]:
                best = (a, c)
        if not new:
            continue
        feats.append({'type': 'Feature', 'properties': {'name': name},
                      'geometry': {'type': 'MultiPolygon', 'coordinates': new}})
        centers[name] = [round(best[1][0], 2), round(best[1][1], 2)]
    out = os.path.join(HERE, 'lib', 'world.js')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('/* Country outlines from Apache ECharts 4.9.0 map/json/world.json (Apache License 2.0), simplified by tools/make_world.py */\n')
        f.write('window.WORLD = ')
        json.dump({'type': 'FeatureCollection', 'features': feats, 'centers': centers}, f, separators=(',', ':'), ensure_ascii=False)
        f.write(';\n')
    print('== Wrote %s (%d countries, %.0f KB)' % (out, len(feats), os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()

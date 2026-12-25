"""Turns the CAD floor plans into src/dashboard/map/plans.json for the 3D map.

    python tools/plans.py            (from dashboards/; needs AutoCAD, ezdxf and shapely)
    python tools/plans.py <folder>   (reuses .dxf files that are already in that folder)

Copies the .dwg files to a temporary folder, saves them as .dxf with AutoCAD's console,
then keeps only what the map draws: walls, windows and doors, columns, the floor, room names,
stairs and the aircon units. Upper floors are moved so that their columns stand on those of the first floor. A unit is a rectangle of four lines on layer 0 with its ID written inside.
Lengths are metres, as in the drawings; y points up the page.
"""
import json
import math
import shutil
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import ezdxf
from shapely import set_precision
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'documents' / 'floorplan'
OUT = Path(__file__).resolve().parents[1] / 'src' / 'dashboard' / 'map' / 'plans.json'
CONSOLE = Path(r'C:\Program Files\Autodesk\AutoCAD 2027\accoreconsole.exe')

# Outlines traced from the plans, without the title block. Engineering leaves out the covered walk along the west side
# of the first floor and the outside steps of the main entrance, which is on the second.
SBM_1 = [(1, 30), (5, 30), (5, 29.3), (16.5, 29.3), (19, 33.4), (62.1, 33.4), (62.1, 30.8), (65.3, 30.8), (65.3, 19.9), (1, 19.9)]
SBM_2 = [(2.3, 32.2), (8.5, 32.2), (8.5, 29.6), (63, 29.6), (63, 31.1), (66.5, 31.1), (66.5, 20.6), (2.3, 20.6)]
ENGG_1 = [(8.1, 41.8), (19.5, 41.8), (19.5, 28.8), (23.2, 28.8), (23.2, 27.5), (62.8, 27.5), (62.8, 19.5), (64.1, 19.5), (64.1, 15.9), (58.7, 15.9),
          (58.7, 18.1), (23.1, 18.1), (23.1, 16.1), (19.5, 16.1), (19.5, 12.6), (11.8, 12.6), (11.8, 16.1), (8.1, 16.1), (8.1, 22.3), (7.4, 23.3), (7.4, 30.9), (8.1, 30.9)]
ENGG_2 = [(7.8, 44.1), (19.3, 44.1), (19.3, 41.5), (20.2, 41.5), (20.2, 30.4), (62.6, 30.4), (62.6, 21.9), (63.8, 21.9), (63.8, 18.4), (58.5, 18.4),
          (58.5, 20.5), (22.9, 20.5), (22.9, 15), (8, 15), (8, 22.2), (7.2, 22.2), (7.2, 36.9), (7.8, 36.9)]
# Per floor: file, outline, room names in the drawing, layer of the columns.
PLANS = {
    'sbm': [('SBMFirstFloor', SBM_1, [f'SS 10{n}' for n in range(1, 8)], 'COLUMN'), ('SBMSecondtFloor', SBM_2, [f'SS 20{n}' for n in range(6)], '0')],
    'engg': [('ENGGFirstFloor', ENGG_1, [f'E 10{n}' for n in (1, 2, 3, 5, 6, 7, 8)], 'column'), ('ENGGSecondtFloor', ENGG_2, [f'E 20{n}' for n in range(4, 10)], 'column')],
}
# Stairs, traced from the second floor: x0, y0, x1, y1, the way up from below, whether they turn back halfway, and the floors they start from.
# The place and size are from the drawing; the steps themselves are simplified.
STAIRS = {
    'sbm': [(2.6, 22.2, 4.1, 26.2, 'n', False, [1]), (63.4, 22.4, 66.3, 30.2, 'n', True, [1])],
    'engg': [(19, 18.8, 22.6, 21.6, 'e', True, [1, 2, 3, 4]), (59.9, 18.6, 63.6, 21.6, 'e', True, [1, 2, 3, 4]), (19.3, 37.6, 20.1, 40.8, 's', False, [1])],
}
MOVED = {'E 103': (11.4, 39.4), 'E 204': (13, 38.5)}  # their names stand in a hallway or lobby on the drawing
WALLS = {'walls', 'WALLS'}
GLASS = {'window', 'windows', 'door', 'doors', 'WINDOW&DOOR', 'CUBICLES', 'cubicle'}  # and low partitions


def to_dxf(name: str, folder: Path) -> Path:
    dwg, dxf, script = (folder / f'{name}{end}' for end in ('.dwg', '.dxf', '.scr'))
    shutil.copy(SOURCE / dwg.name, dwg)
    script.write_text(f'FILEDIA\n0\n_DXFOUT\n{dxf}\n16\n_QUIT\n_Y\n')
    subprocess.run([CONSOLE, '/i', dwg, '/s', script], check=True, capture_output=True, timeout=180, cwd=folder)
    return dxf


def path_of(e) -> LineString | None:
    if e.dxftype() == 'LINE':
        points = [(v.x, v.y) for v in (e.dxf.start, e.dxf.end)]
    elif e.dxftype() == 'ARC':
        points = [(v.x, v.y) for v in e.flattening(0.03)]
    elif e.dxftype() == 'LWPOLYLINE':
        points = list(e.get_points('xy'))
        if e.closed:
            points.append(points[0])
    else:
        return None
    return LineString(points) if len(points) > 1 else None


def solid(paths, width: float, area) -> list:
    """The two faces of a wall are drawn as two lines; thickening both joins them into one solid."""
    shape = unary_union([p.buffer(width, cap_style='flat', join_style='mitre') for p in paths]).intersection(area)
    shape = set_precision(shape.buffer(0.02, join_style='mitre').buffer(-0.02, join_style='mitre').simplify(0.03), 0.01)
    return [p for p in getattr(shape, 'geoms', [shape]) if isinstance(p, Polygon) and p.area > 0.02]


def rings(polygons) -> list:
    """Each polygon is its outline followed by its holes; each ring is x, y, x, y, ..."""
    def flat(ring):
        return [round(v, 2) for point in list(ring.coords)[:-1] for v in point[:2]]
    return [[flat(p.exterior), *(flat(h) for h in p.interiors if Polygon(h).area > 0.05)] for p in polygons]


def read(dxf: Path, outline: list, rooms: list[str], column_layer: str) -> dict:
    area = Polygon(outline).buffer(0.2, join_style='mitre')
    space = ezdxf.readfile(dxf).modelspace()
    groups = {'walls': [], 'glass': [], 'columns': []}
    frames, names, found = [], [], {}
    for e in space:
        layer = e.dxf.layer.removeprefix('PDF_')
        ours = e.dxf.layer == '0'  # drawn by the team on top of the plan: the units
        if e.dxftype() == 'MTEXT':
            text, at = ' '.join(e.plain_text().split()), (e.dxf.insert.x, e.dxf.insert.y)
            if ours:
                names.append((text, at))
            elif text in rooms:
                found[text] = MOVED.get(text, (at[0] + 1.2, at[1] - 0.3))
            continue
        path = path_of(e)
        if path is None or not area.buffer(0.5).contains(path):
            continue
        if ours:
            frames.append(path)
            continue
        for key, layers in (('walls', WALLS), ('glass', GLASS), ('columns', {column_layer})):
            # Arcs on the door layers are door swings, not doors.
            if layer in layers and not (key == 'glass' and e.dxftype() == 'ARC'):
                groups[key].append(path)

    walls = solid(groups['walls'], 0.06, area)
    columns = solid(groups['columns'], 0.03, area)
    glass = [p for g in solid(groups['glass'], 0.05, area) for p in [g.difference(unary_union(walls + columns))]
             for p in getattr(p, 'geoms', [p]) if p.area > 0.03]
    columns = [Polygon(c.exterior) for c in columns]

    boxes = unary_union([f.buffer(0.02) for f in frames])
    boxes = list(getattr(boxes, 'geoms', [boxes]))
    assert len(boxes) == len(names), f'{dxf.name}: {len(names)} names, {len(boxes)} rectangles'
    units = []
    for text, at in names:
        part = min(boxes, key=lambda b: b.distance(Point(at)))
        assert part.distance(Point(at)) < 0.6, f'{text} is not at a rectangle'
        boxes.remove(part)
        x0, y0, x1, y1 = part.bounds
        units.append((text, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0))
    return {'walls': walls, 'glass': glass, 'columns': columns, 'outline': Polygon(outline), 'rooms': found, 'units': sorted(units)}


def offset(below: list, above: list) -> tuple[float, float]:
    """How far to move the upper floor so that most of its columns stand on a column below."""
    a, b = ([(c.centroid.x, c.centroid.y) for c in cs] for cs in (below, above))
    def hits(dx, dy):
        near = [min(a, key=lambda p: math.dist(p, (x + dx, y + dy))) for x, y in b]
        return [(p[0] - x, p[1] - y) for p, (x, y) in zip(near, b) if math.dist(p, (x + dx, y + dy)) < 0.45]
    best = max(((p[0] - q[0], p[1] - q[1]) for p in a for q in b if math.dist(p, q) < 4), key=lambda d: len(hits(*d)))
    found = hits(*best)
    move = tuple(statistics.median(v) for v in zip(*found))
    print(f'  moved by {move[0]:.2f}, {move[1]:.2f} m: {len(found)} of {len(b)} columns match')
    return move


def written(f: dict, dx: float, dy: float) -> dict:
    moved = {k: rings([translate(p, dx, dy) for p in f[k]]) for k in ('walls', 'glass', 'columns')}
    return moved | {
        'floor': rings([translate(f['outline'], dx, dy)])[0][0],
        'rooms': [{'name': name, 'x': round(x + dx, 2), 'y': round(y + dy, 2)} for name, (x, y) in f['rooms'].items()],
        'units': [{'id': name, 'x': round(x + dx, 2), 'y': round(y + dy, 2), 'w': round(w, 2), 'd': round(d, 2)} for name, x, y, w, d in f['units']],
    }


if __name__ == '__main__':
    floors = [f for fs in PLANS.values() for f in fs]
    with tempfile.TemporaryDirectory() as folder:
        if len(sys.argv) > 1:
            files = [Path(sys.argv[1]) / f'{f[0]}.dxf' for f in floors]
        else:
            with ThreadPoolExecutor(2) as pool:
                files = list(pool.map(lambda f: to_dxf(f[0], Path(folder)), floors))
        with ProcessPoolExecutor(4) as pool:
            done = iter(list(pool.map(read, files, *zip(*(f[1:] for f in floors)))))
    out = {}
    for key, fs in PLANS.items():
        print(key)
        read_floors = [next(done) for _ in fs]
        moves = [(0, 0)] + [offset(read_floors[0]['columns'], f['columns']) for f in read_floors[1:]]
        dx, dy = moves[1]
        out[key] = {
            'floors': [written(f, *m) for f, m in zip(read_floors, moves)],
            'stairs': [{'x': round((x0 + x1) / 2 + dx, 2), 'y': round((y0 + y1) / 2 + dy, 2), 'w': round(x1 - x0, 2), 'd': round(y1 - y0, 2), 'up': up, 'turns': turns, 'from': start}
                       for x0, y0, x1, y1, up, turns, start in STAIRS[key]],
        }
        for f in out[key]['floors']:
            print(' ', [u['id'] for u in f['units']], sorted(r['name'] for r in f['rooms']))
    OUT.write_text(json.dumps(out, separators=(',', ':')) + '\n')
    print(OUT.stat().st_size, 'bytes')

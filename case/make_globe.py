# GeoCoro: 右側パネル用の「線だけの地球儀」を作る → globe_data.scad
#   日本(東経140°)を中心に、少し北から見た正射図。外周・緯線経線・大陸の輪郭のみ
import math, numpy as np
from global_land_mask import globe
from skimage import measure
from shapely.geometry import LineString, Point, Polygon, MultiPolygon
from shapely.ops import unary_union

LON0, LAT0 = 140.0, 25.0     # 中心
R = 11.0                     # 半径(mm)
W_OUT, W_COAST, W_GRID = 0.8, 0.75, 0.5

def proj(lat, lon):
    p, l = math.radians(lat), math.radians(lon - LON0); p0 = math.radians(LAT0)
    cosc = math.sin(p0)*math.sin(p) + math.cos(p0)*math.cos(p)*math.cos(l)
    x = R * math.cos(p) * math.sin(l)
    y = R * (math.cos(p0)*math.sin(p) - math.sin(p0)*math.cos(p)*math.cos(l))
    return x, y, cosc > 0.02

def visible_runs(pts):
    runs, cur = [], []
    for lat, lon in pts:
        x, y, v = proj(lat, lon)
        if v: cur.append((x, y))
        elif cur:
            if len(cur) > 1: runs.append(cur)
            cur = []
    if len(cur) > 1: runs.append(cur)
    return runs

# 大陸の輪郭(0.5°格子の陸地判定から等高線)。継ぎ目は裏側(西経40°)に置く
st = 0.5
lats = np.arange(-90, 90 + st, st); lons = np.arange(LON0 - 180, LON0 + 180 + st, st)
LO, LA = np.meshgrid(((lons + 180) % 360) - 180, lats)
land = globe.is_land(LA, LO).astype(float)
lines = []
for c in measure.find_contours(land, 0.5):
    c = measure.approximate_polygon(c, tolerance=1.5)        # 0.75° 程度で簡略化
    la = lats[0] + c[:, 0] * st; lo = lons[0] + c[:, 1] * st
    if (la.max() - la.min()) + (lo.max() - lo.min()) < 9: continue   # 小さな島は省く
    lines += [LineString(r).buffer(W_COAST/2, cap_style=1, join_style=1) for r in visible_runs(list(zip(la, lo)))]

# 緯線・経線(30°ごと。極付近は線が集まるので75°まで)
grid = []
for lon in range(0, 360, 30):
    grid += [LineString(r).buffer(W_GRID/2) for r in visible_runs([(la, lon) for la in np.arange(-75, 75.1, 2)])]
for lat in (-60, -30, 0, 30, 60):
    grid += [LineString(r).buffer(W_GRID/2) for r in visible_runs([(lat, lo) for lo in np.arange(0, 361, 2)])]

ring = Point(0, 0).buffer(R + W_OUT/2, 128).difference(Point(0, 0).buffer(R - W_OUT/2, 128))
shape = unary_union(lines + grid + [ring]).intersection(Point(0, 0).buffer(R + W_OUT/2, 128))
shape = shape.simplify(0.03)
polys = list(shape.geoms) if isinstance(shape, MultiPolygon) else [shape]

def fmt(coords): return "[" + ",".join(f"[{x:.3f},{y:.3f}]" for x, y in coords) + "]"
out = [f"// 線だけの地球儀(中心 東経{LON0:.0f}° 北緯{LAT0:.0f}°、半径{R}mm)。make_globe.py で生成", "module globe2d() {"]
for p in polys:
    rings = [list(p.exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in p.interiors]
    pts, paths, k = [], [], 0
    for r in rings:
        pts += r; paths.append(list(range(k, k + len(r)))); k += len(r)
    out.append(f"  polygon(points={fmt(pts)}, paths={paths});")
out.append("}")
open("globe_data.scad", "w").write("\n".join(out) + "\n")
print("polygons:", len(polys), "points:", sum(len(p.exterior.coords) for p in polys))

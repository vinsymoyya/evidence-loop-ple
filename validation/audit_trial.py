from pathlib import Path
import sys, json
import ifcopenshell, ifcopenshell.geom, ifcopenshell.validate
from ifcopenshell.util.element import get_psets
from shapely.geometry import MultiPoint,LineString
from itertools import combinations

def check(path):
    model=ifcopenshell.open(str(path))
    logger=ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(model,logger)
    settings=ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS,True)
    hulls={}
    for b in model.by_type("IfcBuilding"):
        shape=ifcopenshell.geom.create_shape(settings,b)
        coords=shape.geometry.verts
        h=MultiPoint(list(zip(coords[::3],coords[1::3]))).convex_hull
        assert b.Name not in hulls and h.equals(h.envelope)
        hulls[b.Name]=h
    graph=json.loads(get_psets(model.by_type("IfcSite")[0])["DCD_Networks"]["json"])
    lines={r["id"]:LineString(r["geom"]) for r in graph["networks"]}
    gaps={}
    for e in graph["graph"]["edges"]:
        if e["type"]!="power_feed":continue
        for node in (e["u"],e["v"]):
            gaps[e["via"]+" / "+node]=round(hulls[node].distance(lines[e["via"]]),5)
    return dict(schema_findings=len(logger.statements),buildings=len(hulls),
                storeys=len(model.by_type("IfcBuildingStorey")),
                overlaps=sum(a.intersection(b).area>1e-6 for a,b in combinations(hulls.values(),2)),
                distances_m=gaps)
if __name__=="__main__":
    for path in sys.argv[1:]:
        print(json.dumps(check(path)))

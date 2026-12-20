"""Independent checks against Shapely on synthetic parcels and obstacles."""
import copy,random,json
from shapely.geometry import LineString,Polygon,box
from termination import repair_ends
from network_check import gaps

def run():
    randomizer=random.Random(20261220)
    parcel=[[0,0],[100,0],[100,100],[0,100]]
    results={}
    for kind in ('clear','detour','blocked','concave'):
        improved=0
        boundary=parcel if kind!='concave' else [[0,0],[100,0],[100,100],[65,100],[65,45],[52,45],[52,100],[0,100]]
        for _ in range(100):
            x=randomizer.randint(24,40)
            y=randomizer.randint(13,36)
            target=box(75,70,85,82)
            original=[[9,10],[x,y]]
            path={'id':'power','geom':copy.deepcopy(original),'width_m':.3}
            graph={'edges':[{'u':'S','v':'T','via':'power','type':'power_feed'}]}
            design={'site':['site','net',{'networks':[path],'graph':graph}],
                    'buildings':[['T','','',75,70,10,12],['S','','',5,5,10,10]]}
            obs={'clear':[],'detour':[(56,12,60,45)],'blocked':[(50,0,60,100)],'concave':[]}[kind]
            assert len(gaps(design))==1
            repair_ends(design,boundary,obs)
            after=copy.deepcopy(path['geom'])
            repair_ends(design,boundary,obs)
            assert after==path['geom'] and after[:2]==original
            route=LineString(after)
            assert Polygon(boundary).covers(route.buffer(.15))
            assert not any(route.buffer(.15).intersects(box(*b)) for b in obs)
            touched=route.intersects(target)
            assert touched==(kind!='blocked') and touched==(not gaps(design))
            if not touched:assert after==original
            improved+=touched
        results[kind]=improved
    print(json.dumps(results))
if __name__=='__main__':run()

"""Synthetic design-contract tests. No benchmark materials required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from corridor import route
from design import correct
from site_search import limits, program_rows, projections, gap, spine, sightlines

class Checks(unittest.TestCase):
    def test_surveyed_terminal(self):
        border=[(0,0),(15,0),(15,12),(0,12)]
        p=route((15,5,15,5),(2,3,4,7),[(8,3,9,7)],0,border)
        self.assertEqual(p[0],(15,5))
        self.assertIn(p[-1],[(3,3),(3,7),(4,5),(2,5)])
        self.assertTrue(all(a[0]==b[0] or a[1]==b[1] for a,b in zip(p,p[1:])))
        self.assertIsNone(route((15,5,15,5),(2,3,4,7),[],1,border))

    def test_geometry_contract(self):
        data=dict(properties=['old','ID'],site=['net','other',{}])
        result=correct(data,'Identity pset (per building): "Blocks"\nNetworks pset (on site): "Links"\nproperty "edges" (IfcText)')
        self.assertEqual(result['properties'][0],'Blocks')
        self.assertEqual(result['site'][:2],['Links','edges'])

    def test_unique_role_and_type(self):
        data=dict(properties=['Set','alias','usage','timing','H','area'],site=['S','json',{}])
        evidence='"AssetID" (IfcText) "ServiceType" (IfcLabel) "WorkPhase" (IfcInteger) "Gross_Floor_Area_m2" (IfcReal) "Height" (IfcText)'
        self.assertEqual(correct(data,evidence)['properties'],['Set','AssetID','ServiceType','WorkPhase','H','Gross_Floor_Area_m2'])
        data['properties'][1]='unresolved'
        self.assertEqual(correct(data,evidence+' "OtherId" (IfcText)')['properties'][1],'unresolved')

    def test_storeys(self):
        clauses=limits('No structure shall exceed 12 m. Floor-to-floor height shall be between 3 m and 4.5 m.')
        spec=dict(type='office',min_gfa_m2=780,aspect_max=1.8)
        options=list(projections(spec,['b','office',1,0,0,30,10,20,1],clauses,300))
        self.assertTrue(options)
        for w,d,h,n in options:
            self.assertLessEqual(h,12)
            self.assertLessEqual(h/n,4.5)
            self.assertGreaterEqual(w*d*n,780)
            self.assertLessEqual(max(w/d,d/w),1.8)

    def test_cumulative_when_incremental_is_impossible(self):
        specs=[dict(type='tower',phase=i,id=str(i),count=i,min_area_m2=100) for i in [1,2]]
        self.assertEqual(len(program_rows(specs,[],250)),2)
        self.assertEqual(len(program_rows(specs,[],350)),3)
        self.assertFalse(program_rows(specs,[],190))

    def test_spine_does_not_cross_reserved_land(self):
        poly=[[0,0],[70,0],[70,50],[0,50]]
        blocks=[(0,3,30,18),(45,24,70,50)]
        site=dict(parcel=poly,frontage_edge=[0])
        candidates=list(spine(site,6,blocks))
        self.assertTrue(candidates)
        self.assertTrue(all(gap(lane,b)>0 for lane,_ in candidates for b in blocks))
        self.assertFalse(list(spine(site,16,blocks)))

    def test_cannot_count_a_future_barrier(self):
        boxes=[(dict(type='generator_yard',phase=1),[],((10,1,12,3),4,1)),
               (dict(type='berm',phase=2),[],((5,1,7,3),5,0))]
        self.assertEqual(sightlines(boxes,dict(noise=50),dict(receptors=[dict(point=(0,2))]))[0],1)


if __name__=='__main__':
    unittest.main()

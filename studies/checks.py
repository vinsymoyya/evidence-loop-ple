"""Small failure cases omitted from the aggregate study counts."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from corridor import connect,route,connection_review,segment_gap
from handoff import audit,prefer,evaluate
from balance import residuals


class TestBoundaries(unittest.TestCase):
    def setUp(self):
        self.data=dict(buildings=[['a','unit',1,1,3,1,1,1,1],['b','unit',1,7,3,1,1,1,1],
                                  ['c','unit',1,15,3,1,1,1,1]],
                       site=['P','json',dict(networks=[dict(id='wire',type='power',width_m=1,
                       geom=[[1,3],[2,3]])],graph=dict(edges=[dict(u='a',v=x,via='wire') for x in 'bc']))])

    def test_blocked_branch_preserves_whole_group(self):
        d=deepcopy(self.data)
        result=connect(d,[(10,0,11,8)],[(0,0),(18,0),(18,8),(0,8)])
        self.assertEqual(result,self.data)

    def test_no_overwrite_of_existing_name(self):
        self.data['site'][2]['networks'].append(dict(id='wire_2',type='road'))
        self.assertEqual(connect(deepcopy(self.data),[],None),self.data)

    def test_missing_identity(self):
        self.data['site'][2]['graph']['edges'][1]['v']='unresolved'
        self.assertEqual(connect(deepcopy(self.data),[],None),self.data)

    def test_unknown_width_and_nonbuilding_edges(self):
        from layout import evidence
        payload=self.data['site'][2]
        del payload['networks'][0]['width_m']
        payload['graph']['edges'].append(dict(u='gate',v='junction',via='other'))
        result=evidence(self.data)
        self.assertEqual((result['skipped_edges'],result['lines_without_width']),(1,1))
        self.assertEqual((result['incidences'],result['reached']),(4,2))
        self.assertIsNone(result['other_building_hits'])
        report=connection_review(self.data)
        self.assertEqual((report['contacts'],report['checked'],report['unknown_cable_widths'],
                          report['unmeasured_edges'],report['max_gap_m']),(2,4,1,1,result['worst_m']))

    def test_segment_gap_matches_polygon_distance(self):
        from random import Random
        from shapely.geometry import LineString,box
        rng=Random(197)
        for i in range(1000):
            a,b=[(rng.uniform(-9,9),rng.uniform(-9,9)) for _ in range(2)]
            if i%5==0:
                b=(a[0],b[1])
            if i%7==0:
                b=(b[0],a[1])
            bounds=(-1.5,-2,2.7,1.9)
            self.assertAlmostEqual(segment_gap(a,b,bounds),
                                   LineString([a,b]).distance(box(*bounds)),places=10)

    def test_zero_length_and_touch(self):
        box=(0,0,1,1)
        self.assertEqual(segment_gap((4,5),(4,5),box),5)
        self.assertEqual(segment_gap((0,-2),(0,3),box),0)
        self.assertEqual(segment_gap((-1,1),(1,-1),box),0)
        self.assertAlmostEqual(segment_gap((-1,0),(0,-1),box),2**-0.5)

    def test_no_resolved_connections(self):
        from layout import evidence
        self.data['site'][2]['networks']=[]
        result=evidence(self.data)
        self.assertEqual(result['skipped_edges'],2)
        self.assertIsNone(result['worst_m'])

    def test_bad_dimensions(self):
        with self.assertRaises(ValueError):
            route((0,0,0,1),(1,1,2,2),[],1)

    def test_square_buffer_on_side_and_corner(self):
        from layout import width_limit
        self.assertEqual(width_limit([(0,0),(0,10)],[(3,3,4,7)]),6)
        self.assertEqual(width_limit([(0,0),(0,10)],[(3,14,4,16)]),8)
        with self.assertRaises(ValueError):
            width_limit([(0,0),(1,1)],[])

    def test_independent_cable_tie_break(self):
        from layout import choose_at_equal_cost
        x=dict(verified=True,width_m=1,length_m=10,turns=2,limit_m=2)
        y=dict(x,width_m=2,limit_m=4)
        self.assertEqual(choose_at_equal_cost([x,y]),y)
        self.assertEqual(choose_at_equal_cost([x,dict(y,turns=3)]),x)
        self.assertEqual(choose_at_equal_cost([x,dict(y,length_m=12)]),x)
        self.assertIsNone(choose_at_equal_cost([dict(verified=False)]))

    def test_sensitivity_never_fills_unknown_width_in_source(self):
        from layout import sensitivity
        del self.data['site'][2]['networks'][0]['width_m']
        before=deepcopy(self.data)
        results=sensitivity(self.data,[0.25,1])
        self.assertTrue(all(r['verified'] and r['reached']==4 for r in results))
        self.assertEqual(self.data,before)

    def test_inconsistent_headers(self):
        self.assertTrue(audit('sheet',[['Circuit','length ft','length ft'],['R','12','13']],{}))

    def test_zero_is_a_value(self):
        self.assertFalse(audit('sheet',[['item','cost_usd'],['spare','0']],{}))

    def test_duplicate_ids(self):
        self.assertTrue(audit('sheet',[['circuit','length_m'],['R','12'],['R','12']],{'R':1}))

    def test_metres(self):
        self.assertFalse(audit('sheet',[['circuit','length_m'],['R','3.048']],{'R':10}))

    def test_equilibrium_counterexample(self):
        f,m,e=residuals([0,5,10],[10,10,10],30,5,[11,8,11])
        self.assertEqual((f,m),(0,0))
        self.assertAlmostEqual(e,0.3)

    def test_first_complete_beats_failed(self):
        prior=dict(files=['a'],failed=True,count=1)
        self.assertTrue(prefer(prior,dict(prior,failed=False)))

    def test_detect_empty_dxf_and_ignore_block_definitions(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            drawing=root/'plan.DXF'
            for content in ('0\nSECTION\n2\nENDSEC\n0\nEOF\n',
                            '0\nSECTION\n2\nBLOCKS\n0\nLINE\n0\nENDSEC\n0\nEOF\n',
                            '0\nSECTION\n2\nENTITIES\n999\nLINE\n0\nENDSEC\n0\nEOF\n'):
                drawing.write_text(content)
                check=evaluate(root,{})
                self.assertIn('no recognized entity',check['issues'][0])
                self.assertFalse(check['populated'])

    def test_protect_content_even_if_filenames_and_warning_count_improve(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            path=root/'plan.dxf'
            path.write_text('  0\nSECTION\n  2\nENTITIES\n  0\nLINE\n 10\n0\n 20\n1\n 11\n0\n 21\n2\n  0\nENDSEC\n  0\nEOF\n')
            table=root/'data.csv'
            table.write_text('id,cost_usd,load_a\np,,\n')
            prior=json.loads(json.dumps(evaluate(root,{})))
            self.assertEqual(len(prior['populated']),2)
            prior.update(failed=False)
            table.write_text('id,cost_usd,load_a\np,20,3\n')
            better=dict(evaluate(root,{}),failed=False)
            self.assertTrue(prefer(prior,better))
            path.write_text('0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n')
            blank=dict(evaluate(root,{}),failed=False)
            self.assertLess(blank['count'],prior['count'])
            self.assertFalse(prefer(prior,blank))
            table.write_text('id,cost_usd,load_a\n, ,\n')
            self.assertFalse(evaluate(root,{})['populated'])

    def test_reject_lost_sheet_after_json_round_trip(self):
        first=dict(files=['loads.xlsx'],populated=[['loads.xlsx','A'],['loads.xlsx','B']],
                   failed=False,count=2)
        self.assertFalse(prefer(first,dict(first,populated=first['populated'][:1],count=0)))


if __name__=='__main__':
    unittest.main()

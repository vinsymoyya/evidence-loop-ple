"""Small failure cases omitted from the aggregate study counts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from corridor import connect,route
from handoff import audit,prefer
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

    def test_bad_dimensions(self):
        with self.assertRaises(ValueError):
            route((0,0,0,1),(1,1,2,2),[],1)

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


if __name__=='__main__':
    unittest.main()

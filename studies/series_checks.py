"""Independent synthetic thresholds, non-monotone traces and report boundaries."""
import sys
import unittest
from pathlib import Path
import math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from series import candidates,findings,trace,table

LOG="""# Ramp
elapsed_min,wall_avg_C,wall_max_C
0,20,20
10,40,60
20,90,100
30,70,80
40,100,120"""
def measured(rule,data=LOG):
    return trace(data,next(candidates('limits',rule)))


class Thermal(unittest.TestCase):
    def test_fahrenheit_difference(self):
        c=measured('Maximum temperature rise limit 108 F')
        self.assertAlmostEqual(c['target'],80)
        self.assertAlmostEqual(c['crossing'],15)
        self.assertAlmostEqual(c['simultaneous']['wall_avg_C'],65)

    def test_absolute(self):
        c=measured('Mean absolute temperature shall not exceed 194 F')
        self.assertAlmostEqual(c['target'],90)
        self.assertAlmostEqual(c['crossing'],20)

    def test_strict_time(self):
        self.assertIsNone(table(LOG.replace('20,90','10,90')))
        self.assertIsNone(table(LOG.replace('40,60','nan,60')))
        self.assertIsNone(measured('Maximum rise limit 60 C',LOG.replace('\n0,','\n1,')))

    def test_ambiguous(self):
        for line in ['Mean or maximum rise limit 60 C','Superseded maximum rise limit 60 C',
                     'Mean rise above the initial ambient of 14 C is the reported criterion',
                     'Maximum recorded rise 32 C before the acceptance threshold',
                     'time 60 min','Maximum rise limit 60 C or 80 C','Mean temperature limit 82 C']:
            self.assertFalse(list(candidates('limits',line)))
        self.assertFalse(findings([('sample.csv',LOG)]))
        self.assertIsNone(measured('Maximum rise limit 200 C'))

    def test_simultaneous_and_units(self):
        reports=findings([('a.csv',LOG),('t.pdf','Mean temperature rise limit 45 C')])
        self.assertIn('wall_max_C=80.0000',reports)
        self.assertIn('elapsed_min=15.00000',reports)

    def test_random_linear_ramps(self):
        for x in range(1,99):
            log='time_s,mean_C\n0,10\n100,110'
            self.assertAlmostEqual(measured('Mean rise limit %d C'%x,log)['crossing'],x)


if __name__=='__main__':unittest.main()

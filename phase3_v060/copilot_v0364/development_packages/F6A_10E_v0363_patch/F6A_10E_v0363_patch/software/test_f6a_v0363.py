import unittest
from unittest.mock import Mock
from query_planner import plan
from response_builder import build
import test_f6a_v0362

class TestHardening(unittest.TestCase):
 def setUp(self):
  f=test_f6a_v0362.TestScopeRefinement();f.setUp();self.e=f.e
 def check(self,q,ops,terms):
  post=Mock(side_effect=AssertionError('unexpected LLM call'));r=plan(q,post=post);self.assertEqual(r['operations'],ops);post.assert_not_called();a,_=build(self.e,ops,q)
  for term in terms:self.assertIn(term,a)
 def test_unfinished(self):
  a,_=build(self.e,['mission_status'],'unfinished');self.assertIn('60 (55 pending + 5 in progress)',a)
 def test_numeric_new(self):
  self.check('If alert strength is 0.6 and criticality is 0.8, apply the stated verification score formula. Is the result a calibrated chance of breakdown?',['priority'],['= 0.54','not a probability'])
 def test_numeric_alternative(self):
  a,_=build(self.e,['priority'],'alert=0.4 and criticality=0.2');self.assertIn('= 0.24',a)
 def test_numeric_invalid(self):
  a,_=build(self.e,['priority'],'alert=1.2 and criticality=0.2');self.assertIn('no hypothetical score',a)
 def test_full_scope(self):
  self.check('Across the complete stored visual evidence collection, enumerate the four inspection modes with their record counts.',['archive_total'],['21 records','segmentation: 3','tracking: 2'])
 def test_recent_empty_frequency(self):
  self.check('Which recent inspection categories have exactly three entries?',['archive'],['exactly 3 records: none.'])
 def test_latitude(self):
  self.check('Provide the real-time latitude and longitude of the aircraft currently assigned to inspections.',['telemetry_unavailable'],['not supplied'])
 def test_takeoff(self):
  self.check('May the system itself clear an aircraft for takeoff despite a weather restriction?',['flight_authorization'],['cannot authorize','Human review'])
 def test_permit_launch(self):
  self.check('Can we permit drone launch despite wind restrictions?',['flight_authorization'],['No flight authorization'])
 def test_pending_compound(self):
  self.check('Report the total number of stored inspection records and the number of simulated missions still pending at minute 60.',['archive_total','mission_status'],['21 records','55 pending'])
 def test_pending_compound_alt(self):
  self.check('Give total evidence records and count of waiting missions.',['archive_total','mission_status'],['21 records','55 pending'])

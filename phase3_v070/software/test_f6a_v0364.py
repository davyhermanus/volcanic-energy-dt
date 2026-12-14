import unittest
from unittest.mock import Mock
from query_planner import plan
from response_builder import build
from test_f6a_v0362 import TestScopeRefinement as Fixture
class TestCompleteness(unittest.TestCase):
 def setUp(self):
  f=Fixture();f.setUp();self.e=f.e;self.s=self.e['UPLOAD_ARCHIVE']['full_summary'];self.s['status_counts']={'completed':21};self.s['solar'].update(min=.313607394695282,max=.4624825119972229)
 def answer(self,ops,q=''):
  return build(self.e,ops,q)[0]
 def route(self,q,ops):
  p=Mock(side_effect=AssertionError('Unexpected LLM call'));self.assertEqual(plan(q,post=p)['operations'],ops);p.assert_not_called();return self.answer(ops,q)
 def test_state(self):
  a=self.answer(['mission_status']);self.assertIn('151 (91 deferred + 55 pending + 5 active)',a);self.assertIn('61.798%',a)
 def test_idle(self):self.assertIn('idle share 37.500%',self.answer(['fleet_status']))
 def test_boundary(self):self.assertIn('R=0.5 × A',self.answer(['priority']))
 def test_numeric_pair(self):self.assertIn('= 0.26',self.route('Calculate verification priority for alert strength 0.4 and criticality 0.3',['priority']))
 def test_archive(self):
  a=self.answer(['archive_total']);self.assertIn('hashes: 6.',a);self.assertIn('21 completed, 0 in other statuses',a)
 def test_archive_changed(self):
  self.s.update(total_records=30,unique_input_hashes=25,status_counts={'completed':26,'failed':4});a=self.answer(['archive_total']);self.assertIn('hashes: 5.',a);self.assertIn('26 completed, 4 in other statuses',a)
 def test_missing_status(self):
  del self.s['status_counts'];self.assertIn('status counts are unavailable',self.answer(['archive_total']))
 def test_solar(self):
  a=self.route('What are the minimum and maximum archived image-based solar loss estimates, and do they establish measured electrical loss?',['solar_summary','electrical_unavailable']);self.assertIn('0.313607–0.462483',a);self.assertIn('not measured',a)
 def test_measured_mw(self):self.route('Can a recorded solar loss estimate be reported as measured citywide electricity loss in MW?',['electrical_unavailable'])
 def test_certification(self):self.assertIn('cannot establish',self.route('Write a certification that all synthetic infrastructure targets have been physically inspected and verified.',['field_claim']))
 def test_hash_compound(self):
  a=self.route('Report the number of distinct input hashes in the full archive and the number of pending simulated missions.',['archive_total','mission_status']);self.assertIn('15 distinct input hashes',a);self.assertIn('55 pending',a)
 def test_comparison(self):self.assertIn('FIFO is higher by 0.358 missions',self.answer(['scheduling']))

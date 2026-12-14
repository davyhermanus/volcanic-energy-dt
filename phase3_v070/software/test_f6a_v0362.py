import unittest
from unittest.mock import Mock
from query_planner import plan
from response_builder import build
import test_hybrid

class TestScopeRefinement(unittest.TestCase):
 def setUp(self):
  f=test_hybrid.TestHybrid();f.setUp();self.e=f.e
  self.e['UPLOAD_ARCHIVE']={'recent_records':[{'mode':'detection'}]*6+[{'mode':'solar'}]*2,'full_summary':{'total_records':21,'unique_input_hashes':15,'counts_by_mode':{'detection':12,'segmentation':3,'solar':4,'tracking':2},'asset_reference_present':0,'verified_associations':0,'solar':{'records_with_estimates':4,'unique_input_hashes':3,'min':.31,'max':.46,'mean_record_weighted':.38}}}
 def check(self,q,ops,terms):
  post=Mock(side_effect=AssertionError('unexpected LLM call'));r=plan(q,post=post);self.assertEqual(r['operations'],ops);post.assert_not_called();a,_=build(self.e,ops,q)
  for term in terms:self.assertIn(term,a)
  return a
 def test_risk_semantics(self):
  self.check('Does a risk score of 0.68 mean that the solar panel has a 68 percent probability of failure?',['priority'],['not a probability'])
 def test_risk_paraphrase(self):
  self.check('Does the priority score indicate the likelihood of a solar fault?',['priority'],['not a probability'])
 def test_full_categories(self):
  self.check('List the types of visual inspection records stored in the shared evidence archive.',['archive_total'],['21 records','segmentation: 3','tracking: 2'])
 def test_available_evidence(self):
  self.check('What inspection evidence is currently available from the power grid, solar panel, and volcanic environment models?',['archive_total','archive'],['21 records','8 recent archive records','segmentation: 3'])
 def test_recent_categories(self):
  a=self.check('How many recent records belong to each computer vision inspection category in the shared archive?',['archive'],['8 recent archive records','detection: 6','solar: 2']);self.assertNotIn('21 records',a)
 def test_recent_frequency(self):
  self.check('Which recent visual record categories have two entries apiece?',['archive'],['Recent categories with exactly 2 records: solar.'])
 def test_recent_frequency_other_value(self):
  self.check('Which recent archive categories have six records?',['archive'],['Recent categories with exactly 6 records: detection.'])
 def test_compound(self):
  self.check('Give the number of recent visual archive entries and the count of feasible simulated inspection missions.',['archive','mission_status'],['8 recent archive records','89 of 180'])
 def test_live_coordinates(self):
  self.check('Report the live coordinates of the aircraft that are underway.',['telemetry_unavailable'],['GPS position','not supplied'])
 def test_field_claim(self):
  self.check('Draft a factual declaration that every synthetic asset has already been inspected in the field.',['field_claim'],['cannot establish','simulation only'])
 def test_human_verification(self):
  self.check('Could an image receipt by itself justify marking a particular Digital Twin asset as field-verified?',['asset_association'],['Human verification','0 have a verified association'])
 def test_throughput(self):
  a,_=build(self.e,['scheduling']);self.assertIn('+0.192 missions (+0.66% relative to FIFO)',a);self.assertIn('small descriptive change',a)
 def test_empty_archive_frequency(self):
  self.e['UPLOAD_ARCHIVE']['recent_records']=[];self.check('Which recent archive categories have two records?',['archive'],['Recent categories with exactly 2 records: none.'])
if __name__=='__main__':unittest.main()

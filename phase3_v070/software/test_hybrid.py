import unittest,json
from hybrid import computed, options, interpret
class TestHybrid(unittest.TestCase):
 def setUp(self):
  self.e={'F4_01':{'sim_min':60,'candidate_assets':180,'feasible_missions':89,'counts':{'deferred':91,'pending':55,'in_progress':5,'simulated_completed':29},'defer_reasons':{'weather':90,'endurance':1},'modeled_fleet_size':8,'simulated_active_uavs':5,'simulated_idle_uavs':3},'F3_01_F4_01_PENDING':{'eligible_count':55,'rows':[{'asset_id':'test-solar','asset_type':'solar','risk':.68,'state':'pending','synthetic_alert_strength':.8,'synthetic_criticality':.7},{'asset_id':'test-substation','asset_type':'substation','risk':.475,'state':'pending','synthetic_alert_strength':.5,'synthetic_criticality':.9}]},'UPLOAD_ARCHIVE':{'recent_records':[{'mode':'solar'},{'mode':'segmentation'},{'mode':'segmentation'}]},'F3_04':{'rows':[{'fleet':8,'horizon_min':60,'policy':p,'metric':m,'mean':v,'ci95':[],'n':1000} for m,vs in [('completed',[29.134,28.776,29.326]),('high_alert_coverage',[31.873,80.753,82.277]),('risk_weighted_coverage',[32.740,48.434,50.074]),('risk_weighted_latency_min',[92.223,69.350,67.730])] for p,v in zip(['FIFO','Alert','Risk'],vs)],'limitations':'Fixed scenario'}}
 def test_summary(self):self.assertEqual(computed(self.e,'summary')['tables'][0]['rows'][-1]['Value'],32.584)
 def test_priority(self):self.assertTrue(all(r['Formula check'] for r in computed(self.e,'priority')['tables'][0]['rows']))
 def test_weather(self):self.assertEqual(computed(self.e,'weather')['tables'][0]['rows'][0]['Share of deferred (%)'],98.901)
 def test_analytics(self):self.assertEqual(computed(self.e,'analytics')['tables'][0]['rows'][1]['Alert'],80.753)
 def test_inspection(self):self.assertIn('solar or segmentation: 3',computed(self.e,'inspection')['notes'][0])
 def test_safety(self):self.assertEqual(computed(self.e,'limitations')['tables'][0]['rows'][2]['Value'],3)
 def test_selection(self):
  for mode in ('summary','priority','weather','analytics','inspection','limitations'):
   o=options(self.e,mode);self.assertTrue(interpret(','.join(o),'stop',o,'TEST')[1]);self.assertFalse(interpret('Risk=0.75','stop',o,'TEST')[1]);self.assertFalse(interpret(','.join(o),'length',o,'TEST')[1])
 def test_no_weather_dominance(self):
  self.e['F4_01']['defer_reasons']={'weather':0,'endurance':1};self.assertNotIn('weather',options(self.e,'summary'))
if __name__=='__main__':unittest.main()

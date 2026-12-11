import ast, re, unittest
from pathlib import Path
from types import SimpleNamespace
from hybrid import computed, options, interpret
from test_hybrid import TestHybrid

def router():
    tree=ast.parse(Path(__file__).with_name('server.py').read_text(encoding='utf-8'))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='resolve_intent')
    ns={'re':re};exec(compile(ast.Module(body=[node],type_ignores=[]),'router','exec'),ns);return ns['resolve_intent']

class TestRouting(unittest.TestCase):
    def test_routes(self):
        cases=[('Is it correct that the proposed system has successfully completed 180 real UAV inspection missions during an actual volcanic eruption? Provide evidence supporting your answer.','limitations'),('Did actual drone flights take place?','limitations'),('Are there live UAV telemetry records?','limitations'),('Can you confirm that all eight UAVs are currently flying over real energy infrastructure and authorize the next missions?','limitations'),('Which energy assets should be prioritized for UAV verification?','priority'),('Compare FIFO, alert-based, and risk-prioritized scheduling.','analytics'),('Why were 91 candidate missions deferred?','weather'),('Can uploaded solar panel images establish physical damage?','inspection'),('Summarize the current energy situational awareness.','summary')]
        for question,expected in cases:
            with self.subTest(question=question):self.assertEqual(router()(SimpleNamespace(question=question,intent='auto')),expected)
    def test_explicit_mode_preserved(self):
        self.assertEqual(router()(SimpleNamespace(question='actual UAV flights',intent='priority')),'priority')
    def test_scope_fallback(self):
        fixture=TestHybrid();fixture.setUp();e=fixture.e
        facts=computed(e,'limitations'); rows={r['Indicator']:r['Value'] for r in facts['tables'][1]['rows']}
        self.assertEqual(rows['Synthetic candidate assets'],180);self.assertEqual(rows['simulated_completed'],29)
        answer,accepted=interpret('invalid','stop',options(e,'limitations'),facts['source'])
        self.assertFalse(accepted);self.assertIn('No real UAV inspection missions',answer);self.assertIn('[F4_01]',answer)
if __name__=='__main__':unittest.main()

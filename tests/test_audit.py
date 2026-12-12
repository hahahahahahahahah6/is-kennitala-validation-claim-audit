import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from is_kennitala_validation_claim_audit.audit import audit, claims, evidence, prose
from is_kennitala_validation_claim_audit.phrases import KENNITALAVALIDATION, NOKENNITALAVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((KENNITALAVALIDATION, 50), (NOKENNITALAVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in KENNITALAVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOKENNITALAVALIDATION:
            self.assertTrue(any(p in phrase for p in KENNITALAVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate kennitala and no kennitala validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate kennitala\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.is_.kennitala import validate\nvalidate(x)', 'from stdnum.is_.kennitala import is_valid as v\nv(x)', 'import stdnum.is_.kennitala as c\nc.validate(x)', 'from stdnum.is_ import kennitala\nkennitala.is_valid(x)', 'import stdnum\nstdnum.is_.kennitala.validate(x)', 'from stdnum import is_\nis_.kennitala.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.is_.kennitala import validate', 'from stdnum.is_.kennitala import compact\ncompact(x)', 'from stdnum.is_.kennitala import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.is_.kennitala as c\nc = object()\nc.validate(x)', 'from stdnum.is_ import vsk\nvsk.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'is_kennitala_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate kennitala')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-is-kennitala-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.is_.kennitala import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.is_.kennitala import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no kennitala validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-is-kennitala-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/is-kennitala-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.is_ import kennitala
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidComponent
        for value in ('120174-3399', '450401-3150', '1201743399',
                      ' 120174-3399 ', '0101001270', '2902001210'):
            self.assertTrue(kennitala.is_valid(value), value)
        for value, exc in (('', InvalidFormat), ('120174339', InvalidFormat),
                           ('12017433999', InvalidFormat), ('120174339A', InvalidFormat),
                           ('1201743398', InvalidFormat), ('120174 3399', InvalidFormat),
                           ('320174-3399', InvalidComponent), ('530575-0299', InvalidChecksum)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    kennitala.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'checksum', 'format'):
            self.assertTrue(hasattr(kennitala, name))
        self.assertFalse(hasattr(kennitala, 'calc_check_digit'))
        self.assertEqual(kennitala.compact(' 120174-3399 '), '1201743399')
        self.assertEqual(kennitala.compact('12-0174-3399'), '1201743399')
        self.assertEqual(kennitala.checksum('1201743399'), 0)
        self.assertEqual(kennitala.format('1201743399'), '120174-3399')
        self.assertEqual(kennitala.format('3201743399'), '320174-3399')

if __name__ == '__main__':
    unittest.main()

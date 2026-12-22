import json
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/port-audit.py'


@unittest.skipUnless(shutil.which("dtc") and shutil.which("fdtget"), "requires dtc and fdtget")
class PortAudit(unittest.TestCase):
    def test_lookup_and_sibling(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'drivers').mkdir()
            (root / 'drivers/demo.c').write_text('.compatible = "test,old"')
            for name, status in [('a', 'disabled'), ('b', 'okay')]:
                source = f'''/dts-v1/;
                / {{
                    compatible = "test,{name}";
                    bus {{
                        status = "{status}";
                        usb {{
                            compatible = "test,new", "test,old";
                            firmware-name = "a.mbn", "b.mbn";
                        }};
                    }};
                    exact {{ compatible = "test,old"; }};
                }};'''
                subprocess.run(['dtc', '-I', 'dts', '-O', 'dtb', '-o', root / name],
                               input=source, text=True, check=True)
            data = json.loads(subprocess.check_output(
                ['python3', SCRIPT, root, root / 'a', '--compare', root / 'b']))
            board, usb, exact = data['nodes']
            self.assertEqual(board['match'], 'unresolved')
            self.assertFalse(usb['enabled'])
            self.assertEqual(usb['match'], 'fallback')
            self.assertEqual(usb['firmware'], ['a.mbn', 'b.mbn'])
            self.assertEqual(exact['match'], 'first')
            self.assertEqual(exact['sources'], ['drivers/demo.c'])
            self.assertEqual(data['target_only'], ['test,a'])
            self.assertEqual(data['sibling_only'], ['test,b'])
            self.assertEqual(data['changed_status'], ['/bus/usb'])

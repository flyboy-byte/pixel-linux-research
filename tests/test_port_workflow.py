import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import port_workflow as ports


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, code=0):
        result = subprocess.run([ROOT / 'scripts/phone', 'port', *args], text=True,
                                capture_output=True, cwd=self.root,
                                env=dict(os.environ, PHONE_DEVICE='no-such-phone'))
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout

    def test_profiles_before_device_setup(self):
        self.assertIn('infiniti', self.cli('list'))

    def test_catalog_is_data(self):
        d = self.root / 'device/example'
        d.mkdir(parents=True)
        (d / 'device.conf').write_text('SOC=sdm845\nNAME="$(touch bad)"\nBOOT_METHOD=ram-only\n')
        self.assertIn('ram-only', self.cli('catalog', self.root, '--soc', 'sdm845'))
        self.assertFalse((self.root / 'bad').exists())
        self.assertEqual('', self.cli('catalog', self.root, '--soc', 'gs201'))

    def test_projection_requires_right_instance(self):
        check = dict(id='usb', compatible='test,usb', expect='enabled', label='primary')
        node = dict(compatible=['test,usb'], match='first', sources=[])
        nodes = [dict(node, path='/wrong', enabled=True), dict(node, path='/right', enabled=False)]
        self.assertEqual('gap', ports.evaluate(check, nodes, {}, {'primary': '/right'})['state'])
        self.assertEqual('gap', ports.evaluate(check, nodes, {})['state'])
        check['expect'] = 'disabled'
        self.assertEqual('gap', ports.evaluate(check, nodes, {}, {'primary': '/wrong'})['state'])

    def test_missing_config_never_means_disabled(self):
        node = dict(path='/ufs', enabled=False, match='first', compatible=['test,ufs'], sources=[])
        check = dict(id='ufs', compatible='test,ufs', expect='disabled', config={'CONFIG_UFS': 'n'})
        self.assertEqual('review', ports.evaluate(check, [node], {})['state'])
        self.assertEqual('gap', ports.evaluate(check, [node], {'CONFIG_UFS': 'm'})['state'])
        self.assertEqual('consistent', ports.evaluate(check, [node], {'CONFIG_UFS': 'n'})['state'])

    def test_conflicting_fragment(self):
        cfg = self.root / 'config'
        cfg.write_text('CONFIG_ARM64=y\nCONFIG_A=m\nCONFIG_A=y\n')
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            ports.read_config(cfg)

    def test_duplicate_checks(self):
        profile = json.loads((ROOT / 'ports/lynx.json').read_text())
        profile['checks'].append(profile['checks'][0])
        path = self.root / 'duplicate.json'
        path.write_text(json.dumps(profile))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            ports.load_profile(path)

    @unittest.skipUnless(all(shutil.which(t) for t in ('git', 'dtc', 'cpp', 'fdtget')), 'needs DT tools')
    def test_reproduce_regression(self):
        kernel = self.root / 'kernel'
        source = kernel / 'arch/arm64/boot/dts/test.dts'
        source.parent.mkdir(parents=True)
        (kernel / 'drivers').mkdir()
        (kernel / 'drivers/demo.c').write_text('.compatible = "demo,usb"')
        source.write_text('/dts-v1/; / { compatible = "demo,board"; ctrl: usb { compatible = "demo,usb"; }; };')
        def git(*args):
            return subprocess.check_output(['git', '-C', kernel, *args], text=True).strip()
        git('init', '-q')
        git('add', '.')
        git('-c', 'user.email=test@example.invalid', '-c', 'user.name=Test', 'commit', '-qm', 'fixture')
        blob = self.root / 'test.dtb'
        ports.compile_board(kernel, 'test.dts', blob)
        plan = json.loads(self.cli('new', 'demo', kernel, blob, '--variant', 'demo',
                                   '--soc', 'demo', '--reference', 'synthetic'))
        self.assertEqual(plan['checks'][0]['expect'], 'inspect')
        plan['checks'][0].update(expect='enabled', config={'CONFIG_PHY': 'y'}, label='ctrl')
        plan['dts'] = 'test.dts'
        profile = self.root / 'demo.json'
        profile.write_text(json.dumps(plan))
        args = ['study', profile, kernel, '--strict']
        self.cli(*args, code=2)
        cfg = self.root / '.config'
        cfg.write_text('CONFIG_ARM64=y\nCONFIG_PHY=m\n')
        self.cli(*args, '--config', cfg, '--save', 'before', code=2)
        cfg.write_text('CONFIG_ARM64=y\nCONFIG_PHY=y\n')
        self.cli(*args, '--config', cfg, '--save', 'after')
        self.assertIn('gap -> consistent', self.cli('compare', 'before', 'after'))
        self.cli(*args, '--config', cfg, '--save', 'after', code=2)
        plan['root'] = ['demo,other']
        profile.write_text(json.dumps(plan))
        self.cli(*args, '--config', cfg, code=2)
        plan['revision'] = '0' * 40
        profile.write_text(json.dumps(plan))
        self.cli(*args, code=2)

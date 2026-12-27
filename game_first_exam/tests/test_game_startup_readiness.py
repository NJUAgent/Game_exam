"""Native warm-up must precede the unchanged monitor's agent clock."""
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'images/monitor'))
from rcb_monitor import inject
sys.path.insert(0,str(ROOT/'scripts'))
import task_conventions as conventions

COMPOSE='''services:
  main:
    image: fixture
    depends_on:
      sim: {condition: service_healthy}
  sim:
    image: fixture
    healthcheck:
      test: [CMD, true]
'''
CAPS={'main':{'cpus':1,'memory_gb':1,'pids':256,'disk_gb':2},'sim':{'cpus':1,'memory_gb':1,'pids':128}}


class Startup(unittest.TestCase):
    def test_network_policy_uses_declared_services_not_dockerfiles(self):
        import game_network
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp)
            env = task / 'environment'
            env.mkdir()
            compose = env / 'docker-compose.yaml'
            compose.write_text(COMPOSE)
            self.assertEqual(game_network.policy(task), {'network_mode': 'allowlist', 'allowed_hosts': ['sim']})
            (env / 'sim').mkdir()
            (env / 'sim/Dockerfile').touch()
            compose.write_text('services:\n  main:\n    image: fixture\n')
            self.assertEqual(game_network.policy(task), {'network_mode': 'no-network', 'allowed_hosts': None})

    def test_budget_text_follows_benchmark_and_native_readiness(self):
        from unittest.mock import patch
        from benchmark_tools import collected_files
        with patch('game_schemas.load_contract', return_value=collected_files):
            submission = conventions.render_cutoff(3600, 'standard', 'MiniHack')
        self.assertIn('independently evaluated',submission)
        self.assertNotIn('live episode',submission)
        self.assertNotIn("client's",submission)
        ready=conventions.render_cutoff(600,'standard',monitor_after='sim')
        self.assertIn('initialization finishes before the session monitor starts',ready)
        self.assertNotIn('budget includes service startup',ready)
        original=conventions.render_cutoff(600,'standard')
        self.assertIn(conventions.CUTOFF_NOTE['standard'],original)

    def test_monitor_follows_one_pinned_gpu_without_copying_untrusted_yaml(self):
        gpu = COMPOSE + """    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ["${TEST_SIM_GPU:-0}"]
              capabilities: [gpu]
"""
        for device in ('0', '3', '${TEST_SIM_GPU:-0}'):
            text = inject.render_compose(gpu.replace('${TEST_SIM_GPU:-0}', device), 'standard', CAPS)
            self.assertEqual(inject.monitor_device(text), device)
            self.assertEqual(text.count(f'device_ids: ["{device}"]'), 2)
            self.assertEqual(inject.render_compose(text, 'standard', CAPS), text)
        for invalid in ('1", "2', '${TEST_SIM_GPU:-all}', '3"] #', 'other'):
            self.assertIsNone(inject.monitor_device(gpu.replace('${TEST_SIM_GPU:-0}', invalid)))
        count = gpu.replace('device_ids: ["${TEST_SIM_GPU:-0}"]', 'count: 1')
        self.assertEqual(inject.render_compose(count, 'standard', CAPS).count('count: 1'), 2)
        self.assertIsNone(inject.monitor_device(COMPOSE))

    def test_only_opted_in_monitor_waits_for_existing_native_readiness(self):
        text=inject.render_compose(COMPOSE,'standard',CAPS,monitor_after='sim')
        block=text[text.index(inject.BEGIN):text.index(inject.END)]
        self.assertIn('    depends_on:\n      sim:\n        condition: service_healthy',block)
        self.assertIn('    network_mode: none',block)
        self.assertIn('command: ["python3", "/opt/rcb_monitor/monitor.py", "run"]',block)
        self.assertEqual(inject.render_compose(text,'standard',CAPS,monitor_after='sim'),text)
        old=inject.render_compose(COMPOSE,'standard',CAPS)
        self.assertNotIn('depends_on:',old[old.index(inject.BEGIN):old.index(inject.END)])

    def test_missing_or_wrong_readiness_dependency_is_rejected(self):
        for compose,service in [(COMPOSE,'missing'),(COMPOSE.replace('    healthcheck:\n      test: [CMD, true]\n',''),'sim'),(COMPOSE.replace('      sim: {condition: service_healthy}','      sim: {condition: service_started}'),'sim')]:
            with self.subTest(service=service),self.assertRaises(ValueError):inject.render_compose(compose,'standard',CAPS,monitor_after=service)
        with tempfile.TemporaryDirectory() as folder:
            task=Path(folder)
            for value in ['false','"main"','"rcb_monitor"','"../bad"']:
                (task/'task.toml').write_text('[metadata]\nmonitor_start_after = '+value+'\n')
                with self.assertRaises(ValueError):inject.monitor_start_after(task)


if __name__=='__main__':unittest.main()

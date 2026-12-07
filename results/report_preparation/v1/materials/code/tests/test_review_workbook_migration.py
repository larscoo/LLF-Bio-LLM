"""Approved template migrations preserve raw observations and existing reviews."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import review_workbooks as workbooks
from llm_experiments import review_workbook_migration as migration

ROOT = Path(__file__).resolve().parents[1]


class ReviewWorkbookMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT / 'results/runs/gpt-oss-120b/smoke'
        tasks = json.loads((source / 'selected_tasks.json').read_text())['tasks']
        responses = {r['task_id']: r for r in workbooks.records(source / 'responses.jsonl')}
        cls.pairs = [(deepcopy(t), deepcopy(responses[t['id']])) for t in tasks]

    def fixture(self, root):
        directory = root / 'results/runs/fixture/full'
        directory.mkdir(parents=True)
        (directory / 'selected_tasks.json').write_text(json.dumps({'tasks': [t for t, r in self.pairs]}))
        (directory / 'responses.jsonl').write_text(''.join(json.dumps(r) + '\n' for t, r in self.pairs))
        for name in ('config.json', 'summary.json'):
            (directory / name).write_text('{}')
        experiment = {'experiment_id': 'fixture/full', 'directory': 'results/runs/fixture/full',
                      'source_runs': ['results/runs/fixture/full'], 'selected': 7, 'recorded': 7}
        result = workbooks.generate(experiment, root)
        output = root / result['path']
        manifest = output.with_suffix('.manifest.json')
        sidecar = root / result['candidate_sidecar']
        # Simulate a trusted older template generation. The workbook and its
        # registered hash are consistent; only the prior template identity differs.
        record = json.loads(manifest.read_text())
        record['template_sha256'] = '0' * 64
        manifest.write_text(json.dumps(record, indent=2) + '\n')
        return experiment, output, manifest, sidecar

    def call(self, root, experiment, **kwargs):
        return migration.migrate(experiment, root=root,
                                 approved_template_sha256=kwargs.pop('approved_template_sha256', workbooks.sha(rubric.TEMPLATE)),
                                 backup_directory=root / 'backups', **kwargs)

    def snapshot(self, *paths):
        return {path: path.read_bytes() for path in paths}

    def expect_preserved(self, before):
        for path, raw in before.items():
            self.assertEqual(path.read_bytes(), raw, str(path))

    def expect_blocked(self, root, experiment, **kwargs):
        try:
            result = self.call(root, experiment, **kwargs)
        except ValueError:
            return
        self.assertTrue(result['status'].startswith('blocked') or 'preserved' in result['status'], result)

    def change_cell(self, path, sheetno, address, text):
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            parts = {info.filename: archive.read(info.filename) for info in infos}
        name = f'xl/worksheets/sheet{sheetno}.xml'
        sheet = ET.fromstring(parts[name])
        data = sheet.find(workbooks.tag('sheetData'))
        row_number = ''.join(c for c in address if c.isdigit())
        row = next(r for r in data if r.get('r') == row_number)
        cell = next((c for c in row if c.get('r') == address), None)
        if cell is None:
            cell = ET.SubElement(row, workbooks.tag('c'), {'r': address})
        workbooks.set_text(cell, text)
        parts[name] = ET.tostring(sheet)
        with zipfile.ZipFile(path, 'w') as archive:
            for info in infos:
                archive.writestr(info, parts[info.filename])

    def trust_current_hash(self, output, manifest):
        record = json.loads(manifest.read_text())
        record['workbook_sha256'] = workbooks.sha(output)
        manifest.write_text(json.dumps(record, indent=2) + '\n')

    def test_approved_migration_backs_up_and_second_execution_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            experiment, output, manifest, sidecar = self.fixture(root)
            old = self.snapshot(output, manifest, sidecar)
            raw = self.snapshot(*(root / p for p in json.loads(manifest.read_text())['input_sha256']))
            result = self.call(root, experiment)
            self.assertEqual(result['status'], 'migrated')
            self.assertEqual(sidecar.read_bytes(), old[sidecar])
            self.expect_preserved(raw)
            backups = [p for p in (root / 'backups').rglob('*') if p.is_file()]
            self.assertTrue(any(p.read_bytes() == old[output] for p in backups), 'Original workbook backup missing')
            self.assertTrue(any(p.read_bytes() == old[manifest] for p in backups), 'Original manifest backup missing')
            current = json.loads(manifest.read_text())
            self.assertEqual(current['template_sha256'], workbooks.sha(rubric.TEMPLATE))
            self.assertEqual(current['workbook_sha256'], workbooks.sha(output))
            self.assertEqual(current['candidate_sidecar_sha256'], workbooks.sha(sidecar))
            workbooks.validate_workbook(output, rubric.TEMPLATE, self.pairs)
            after = self.snapshot(output, manifest, sidecar)
            self.assertEqual(self.call(root, experiment)['status'], 'verified_existing')
            self.expect_preserved(after)

    def test_wrong_template_approval_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            experiment, output, manifest, sidecar = self.fixture(root)
            before = self.snapshot(output, manifest, sidecar)
            self.expect_blocked(root, experiment, approved_template_sha256='f' * 64)
            self.expect_preserved(before)

    def test_registered_reviewer_ratings_notes_confirmations_and_identity_block(self):
        for sheetno, address in [(2, 'G2'), (2, 'H2'), (2, 'I2'), (2, 'J2'), (2, 'K2'),
                                 (3, 'G2'), (4, 'N2'), (4, 'H2'), (4, 'I2'), (4, 'K2'), (4, 'L2')]:
            with self.subTest(sheetno=sheetno, address=address), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                experiment, output, manifest, sidecar = self.fixture(root)
                self.change_cell(output, sheetno, address, 'Independent reviewer work')
                # Even an otherwise trusted hash does not license migrating
                # scientifically changed criteria by matching criterion IDs.
                self.trust_current_hash(output, manifest)
                before = self.snapshot(output, manifest, sidecar)
                self.expect_blocked(root, experiment)
                self.expect_preserved(before)

    def test_unregistered_workbook_modification_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            experiment, output, manifest, sidecar = self.fixture(root)
            self.change_cell(output, 4, 'D2', 'Modified source question')
            before = self.snapshot(output, manifest, sidecar)
            self.expect_blocked(root, experiment)
            self.expect_preserved(before)

    def test_changed_or_missing_candidate_sidecar_is_preserved(self):
        for missing in (False, True):
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                experiment, output, manifest, sidecar = self.fixture(root)
                if missing:
                    sidecar.unlink()
                else:
                    sidecar.write_text(sidecar.read_text() + '\n')
                paths = [output, manifest] + ([] if missing else [sidecar])
                before = self.snapshot(*paths)
                self.expect_blocked(root, experiment)
                self.expect_preserved(before)
                self.assertEqual(sidecar.exists(), not missing)

    def test_changed_source_metadata_or_missing_pair_blocks(self):
        for kind in ('config', 'pair'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                experiment, output, manifest, sidecar = self.fixture(root)
                directory = root / experiment['directory']
                if kind == 'config':
                    (directory / 'config.json').write_text('{"changed":true}')
                else:
                    rows = workbooks.records(directory / 'responses.jsonl')
                    (directory / 'responses.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows[:-1]))
                before = self.snapshot(output, manifest, sidecar)
                self.expect_blocked(root, experiment)
                self.expect_preserved(before)

    def test_registered_missing_or_duplicate_task_id_blocks(self):
        for address, value in [('B2', ''), ('B3', self.pairs[0][0]['id'])]:
            with self.subTest(address=address), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                experiment, output, manifest, sidecar = self.fixture(root)
                self.change_cell(output, 4, address, value)
                self.trust_current_hash(output, manifest)
                before = self.snapshot(output, manifest, sidecar)
                self.expect_blocked(root, experiment)
                self.expect_preserved(before)


if __name__ == '__main__':
    unittest.main()

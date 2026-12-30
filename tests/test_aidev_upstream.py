"""Owned inert fixtures only; run in Docker, never publish these as research data."""
from contextlib import ExitStack
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo import aidev_upstream, dataset, input_protocol_v5, multicase, upstream_tests
from ci_demo.aidev_pytest_intake import bind_local_references
from ci_demo.common import ROOT as REPO, read_json, sha256, write_json


def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


class AIDevUpstreamTests(unittest.TestCase):
    def fixture(self, root, role='test'):
        cache = root / '.cache'
        cache.mkdir()
        source = {'id': 123, 'number': 4, 'repo_url': 'https://api.github.com/repos/example/owned-fixture',
                  'merged_at': '2026-01-01T00:00:00Z'}
        pr = {'number': 4, 'merged_at': source['merged_at'], 'changed_files': 2,
              'base': {'sha': 'a' * 40, 'repo': {'full_name': 'example/owned-fixture', 'fork': False}},
              'head': {'sha': 'b' * 40, 'repo': {'full_name': 'example/owned-fixture', 'fork': False}}}
        files = [{'filename': 'product.py', 'status': 'modified'},
                 {'filename': 'tests/test_product.py', 'status': 'added'}]
        test_bytes = b'def test_regression():\n    assert True\n'
        conftest = b'# Owned inert harness fixture\n'
        for name, content in (('source.json', source), ('pr.json', pr), ('files.json', files)):
            write_json(cache / name, content)
        patches = {'repair_patch': '--- a/product.py\n+++ b/product.py\n@@ -1,2 +1,2 @@\n def cause():\n-    return 1\n+    return 2\n',
                   'test_patch': '--- /dev/null\n+++ b/tests/test_product.py\n@@ -0,0 +1,2 @@\n+def test_regression():\n+    assert True\n'}
        for name, text in patches.items():
            (cache / (name + '.patch')).write_text(text, encoding='utf-8')
        context = root / 'context'
        for tree_role, value in (('base', 1), ('head', 2)):
            tree = context / tree_role
            (tree / 'tests').mkdir(parents=True)
            (tree / 'product.py').write_text('def cause():\n    return ' + str(value) + '\n')
            (tree / 'tests/test_product.py').write_bytes(test_bytes)
            (tree / 'tests/conftest.py').write_bytes(conftest)
        head = {p: {'mode': '100644', 'blob': blob((context / 'head' / p).read_bytes())}
                for p in ('product.py', 'tests/test_product.py', 'tests/conftest.py')}
        write_json(cache / 'head-tree.json', head)
        inspection = {'source_case_id': 'aidev-123', 'repo': 'example/owned-fixture', 'role': role,
                      'base': 'a' * 40, 'head': 'b' * 40, 'changed_files': files,
                      'pinned_license': {'family': 'MIT'},
                      'trees': {'head': {'path': '.cache/head-tree.json', 'sha256': sha256(cache / 'head-tree.json')}}}
        write_json(cache / 'inspection.json', inspection)
        proof = {'policy': aidev_upstream.POLICY,
                 'inspection': {'path': '.cache/inspection.json', 'sha256': sha256(cache / 'inspection.json')},
                 'source_record': '.cache/source.json', 'source_record_sha256': sha256(cache / 'source.json'),
                 'pr_metadata': '.cache/pr.json', 'pr_metadata_sha256': sha256(cache / 'pr.json'),
                 'pr_files': '.cache/files.json', 'pr_files_sha256': sha256(cache / 'files.json'),
                 'product_blobs': [{'path': 'product.py', 'upstream_blob': head['product.py']['blob']}],
                 'original_frozen_test_blobs': {p: head[p]['blob'] for p in ('tests/test_product.py', 'tests/conftest.py')},
                 'local_expected_failures': ['tests/test_product.py::test_regression'], 'local_expected_passes': []}
        case = {'case_id': 'owned-fixture', 'source_case_id': 'aidev-123', 'record_id': 123,
                'source_kind': 'aidev', 'dataset_protocol': 'dataset-v2', 'split': 'development',
                'experiment_role': role, 'dataset_revision': 'b8dc67df93e7c11f6f20c84129db7232eb1ec253',
                'repo_url': 'https://github.com/example/owned-fixture', 'base': 'a' * 40, 'head': 'b' * 40,
                'license': 'MIT', 'source_record_sha256': proof['source_record_sha256'],
                'allowed_file': 'product.py', 'frozen_test_files': list(proof['original_frozen_test_blobs']),
                'test_targets': proof['local_expected_failures'], 'fail_to_pass': [], 'pass_to_pass': []}
        for name in patches:
            case[name] = '.cache/' + name + '.patch'
            case[name + '_sha256'] = proof[name + '_sha256'] = sha256(root / case[name])
        write_json(cache / 'provenance.json', proof)
        bind_local_references(case, proof, '.cache/provenance.json', sha256(cache / 'provenance.json'))
        return case, context

    def scope(self, root):
        stack = ExitStack()
        stack.enter_context(patch.object(upstream_tests, 'ROOT', root))
        stack.enter_context(patch.object(upstream_tests, 'CACHE', root / '.cache'))
        return stack

    def test_heldout_roles_keep_original_local_expectations_and_exact_harness(self):
        for role in ('train', 'validation', 'test'):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                case, context = self.fixture(root, role)
                with self.scope(root):
                    failures, passes, origin = upstream_tests.references(case)
                    self.assertEqual((failures, passes, origin),
                                     (case['local_expected_failures'], [], 'upstream_recovered_local'))
                    self.assertEqual(case['fail_to_pass'], [])
                    upstream_tests.verify_products(case, context / 'head')
                    aidev_upstream.verify_harness(case, context / 'base')
                    (context / 'base/tests/conftest.py').write_text('# Changed owned harness\n')
                    with self.assertRaisesRegex(ValueError, 'harness changed'):
                        aidev_upstream.verify_harness(case, context / 'base')

    def test_bad_identity_refs_scope_and_original_bytes_rejected(self):
        for field, value in (('experiment_role', 'validation'), ('base', 'c' * 40),
                             ('fail_to_pass', ['invented']), ('source_kind', 'swebench'),
                             ('local_expected_failures', []), ('test_targets', ['other.py::test_x']),
                             ('frozen_test_files', ['tests/conftest.py'])):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                case, _ = self.fixture(root)
                case[field] = copy.deepcopy(value)
                with self.scope(root), self.assertRaises(ValueError):
                    upstream_tests.references(case)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case, _ = self.fixture(root)
            (root / '.cache/test_patch.patch').write_text('changed original fixture patch')
            with self.scope(root), self.assertRaisesRegex(ValueError, 'hash mismatch'):
                upstream_tests.references(case)

    def test_recording_to_frozen_v5_export_and_missing_origin_rejected(self):
        """Exercise real recording/reference/verifier/retriever/export; stub runtime only."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case, context = self.fixture(root)
            run = root / 'runs/owned-fixture-run'
            run.mkdir(parents=True)
            gate = {'context': str(context), 'case_hash': 'owned-fixture', 'image_id': 'owned-software-fixture',
                    'inventories': {r: multicase.inventory(context / r) for r in ('base', 'head')}}
            write_json(run / 'license-evidence.json', {'qualification': 'Owned fixture only'})

            def execute(_case, _gate, evidence, name, role='head', **kwargs):
                failed = role == 'base'
                (evidence / (name + '.stdout.txt')).write_text('product.py:2: AssertionError: owned fixture\n' if failed else '1 passed\n')
                (evidence / (name + '.stderr.txt')).write_text('')
                failure = '<failure message="owned fixture assertion" />' if failed else ''
                (evidence / (name + '.junit.xml')).write_text('<testsuite tests="1"><testcase classname="tests.test_product" name="test_regression" file="tests/test_product.py">' + failure + '</testcase></testsuite>')
                return {'exit_code': 1 if failed else 0, 'timed_out': False, 'container_removed': True,
                        'stdout': name + '.stdout.txt', 'stderr': name + '.stderr.txt', 'junit': name + '.junit.xml'}

            with self.scope(root), patch.object(multicase, 'ROOT', root), patch.object(multicase, 'CACHE', root / '.cache'), \
                    patch.object(dataset, 'ROOT', root), patch.object(dataset, 'run_path', lambda _: run), \
                    patch.object(multicase, 'prepare_case', return_value=gate), patch.object(multicase, 'execute', side_effect=execute):
                recorded = multicase.reproduce_case(case, run)
                self.assertTrue(recorded['historical_supported'], recorded)
                self.assertEqual(recorded['test_reference_origin'], 'upstream_recovered_local')
                self.assertEqual(recorded['source']['fail_to_pass'], [])
                raw, evidence = dataset.real_evidence(run.name)
                assessment = {'run_id': run.name, 'evidence_hashes': evidence, 'quality': 'silver',
                              'disposition': 'include', 'cause_type': 'logic/value', 'confidence': 'high',
                              'locations': [{'file': 'product.py', 'function': 'cause'}],
                              'mechanism': 'Owned value fixture', 'evidence_reason': 'Owned software fixture',
                              'limitations': 'Mock runtime; not research data', 'label_source': 'owned_fixture'}
                write_json(root / 'assessment.json', assessment)
                protocol = REPO / 'data-manifests/dataset-v2-input-protocol-v5.json'
                binding = {'path': protocol.relative_to(REPO).as_posix(), 'sha256': sha256(protocol)}
                before = {name: sha256(REPO / name) for name in read_json(protocol)['source_sha256']}
                meta = input_protocol_v5.export_real_bound(run.name, root / 'assessment.json', root / 'export', binding)
                self.assertEqual(meta['source_test_reference_policy'], aidev_upstream.POLICY)
                self.assertEqual(set(read_json(root / 'export/input.json')), {'execution_log', 'code'})
                self.assertEqual(read_json(root / 'export/reference.json')['human_gold'], 'pending')
                self.assertEqual(before, {name: sha256(REPO / name) for name in before})
                del recorded['test_reference_origin']
                write_json(run / 'manifest.json', recorded)
                with self.assertRaisesRegex(ValueError, 'Local-test origin missing'):
                    dataset.real_evidence(run.name)


if __name__ == '__main__':
    unittest.main()

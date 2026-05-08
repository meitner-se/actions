import tempfile
import textwrap
import unittest
import pathlib
import yaml

from audit import local_params, find_referenced


def write(dir_path, name, content):
    path = pathlib.Path(dir_path) / name
    path.write_text(textwrap.dedent(content).lstrip("\n"))
    return path


class LocalParamsTest(unittest.TestCase):
    def test_reusable_workflow_with_secrets(self):
        doc = yaml.safe_load("""
            on:
              workflow_call:
                secrets:
                  AWS_KEY: {required: true}
                  DB_PASSWORD: {required: false}
        """)
        self.assertEqual(local_params(doc), {"AWS_KEY", "DB_PASSWORD"})

    def test_reusable_workflow_without_secrets_block(self):
        doc = yaml.safe_load("""
            on:
              workflow_call:
                inputs:
                  FOO: {type: string}
        """)
        self.assertEqual(local_params(doc), set())

    def test_non_reusable_workflow(self):
        doc = yaml.safe_load("""
            on:
              push:
                branches: [main]
        """)
        self.assertEqual(local_params(doc), set())

    def test_list_form_on_keyword(self):
        # `on: [push, pull_request]` — list form, no workflow_call
        doc = yaml.safe_load("on: [push, pull_request]")
        self.assertEqual(local_params(doc), set())

    def test_empty_doc(self):
        self.assertEqual(local_params({}), set())


class FindReferencedTest(unittest.TestCase):
    def test_finds_simple_reference(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "wf.yaml", """
                on: push
                jobs:
                  a:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ${{ secrets.MY_TOKEN }}
            """)
            refs = find_referenced(d)
            self.assertIn("MY_TOKEN", refs)
            self.assertEqual(len(refs["MY_TOKEN"]), 1)

    def test_skips_github_token(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "wf.yaml", """
                on: push
                jobs:
                  a:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ${{ secrets.GITHUB_TOKEN }}
            """)
            self.assertEqual(find_referenced(d), {})

    def test_skips_locally_declared_secret_params_in_reusable_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "reusable.yaml", """
                on:
                  workflow_call:
                    secrets:
                      AWS_KEY: {required: true}
                jobs:
                  a:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ${{ secrets.AWS_KEY }}
            """)
            self.assertEqual(find_referenced(d), {})

    def test_caller_secret_not_skipped_even_if_reusable_caller(self):
        # In a caller workflow that is itself reusable, a `secrets:` block
        # under `on.workflow_call` declares LOCAL parameters. References to
        # OTHER names (RHS of caller-side mappings) are real GitHub secrets
        # and must be flagged.
        with tempfile.TemporaryDirectory() as d:
            write(d, "caller.yaml", """
                on:
                  workflow_call:
                    secrets:
                      LOCAL_PARAM: {required: true}
                jobs:
                  a:
                    uses: ./.github/workflows/sub.yaml
                    secrets:
                      LOCAL_PARAM: ${{ secrets.REAL_ORG_SECRET }}
            """)
            refs = find_referenced(d)
            self.assertIn("REAL_ORG_SECRET", refs)
            self.assertNotIn("LOCAL_PARAM", refs)

    def test_tracks_line_numbers(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "wf.yaml", """
                on: push
                jobs:
                  a:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo first
                      - run: echo ${{ secrets.LATE_SECRET }}
            """)
            refs = find_referenced(d)
            (file, line) = refs["LATE_SECRET"][0]
            # Reference is on line 7 of the dedented file.
            self.assertEqual(line, 7)

    def test_multiple_references_to_same_secret(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "wf.yaml", """
                on: push
                jobs:
                  a:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ${{ secrets.SHARED }}
                      - run: echo ${{ secrets.SHARED }}
            """)
            refs = find_referenced(d)
            self.assertEqual(len(refs["SHARED"]), 2)
            lines = [line for _, line in refs["SHARED"]]
            self.assertEqual(sorted(lines), [6, 7])

    def test_scans_multiple_files(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "a.yaml", """
                on: push
                jobs:
                  j: {runs-on: ubuntu-latest, steps: [{run: 'echo ${{ secrets.A }}'}]}
            """)
            write(d, "b.yml", """
                on: push
                jobs:
                  j: {runs-on: ubuntu-latest, steps: [{run: 'echo ${{ secrets.B }}'}]}
            """)
            refs = find_referenced(d)
            self.assertEqual(set(refs.keys()), {"A", "B"})

    def test_ignores_non_yaml_files(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "notes.md", "# ${{ secrets.NOT_A_REF }}")
            self.assertEqual(find_referenced(d), {})

    def test_lowercase_secret_name_is_matched(self):
        # GitHub treats secret names case-insensitively, so references with any
        # case must be picked up and normalized to upper for comparison.
        with tempfile.TemporaryDirectory() as d:
            write(d, "wf.yaml", """
                on: push
                jobs:
                  j:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ${{ secrets.some_RANDOM }}
            """)
            refs = find_referenced(d)
            self.assertIn("SOME_RANDOM", refs)

    def test_mixed_case_local_param_is_skipped(self):
        # Reusable-workflow params should be skipped regardless of case.
        with tempfile.TemporaryDirectory() as d:
            write(d, "wf.yaml", """
                on:
                  workflow_call:
                    secrets:
                      My_Param: {required: true}
                jobs:
                  j:
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ${{ secrets.MY_PARAM }}
            """)
            self.assertEqual(find_referenced(d), {})


if __name__ == "__main__":
    unittest.main()

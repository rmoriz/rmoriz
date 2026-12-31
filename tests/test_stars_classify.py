import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import stars_classify as sc  # noqa: E402

NOW = "2026-12-31T00:00:00Z"
TAXONOMY = [
    {"slug": "systems", "name": "Systems", "description": "Low level"},
    {"slug": "web", "name": "Web", "description": "Web things"},
]


def rec(name, stars=0, **extra):
    base = {
        "full_name": name,
        "html_url": f"https://github.com/{name}",
        "description": f"desc {name}",
        "language": "Rust",
        "topics": ["cli"],
        "stars": stars,
        "archived": False,
        "starred_at": "2026-01-01T00:00:00Z",
        "pushed_at": "2026-01-01T00:00:00Z",
    }
    base.update(extra)
    return base


class ParseJsonTest(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(sc.parse_json('{"a": 1}'), {"a": 1})

    def test_code_fenced_json(self):
        self.assertEqual(sc.parse_json('```json\n{"a": 1}\n```'), {"a": 1})

    def test_json_inside_prose(self):
        self.assertEqual(sc.parse_json('Here you go: {"a": [1, 2]} thanks'), {"a": [1, 2]})

    def test_invalid_json_raises(self):
        with self.assertRaises(ValueError):
            sc.parse_json("not json")


class TaxonomyTest(unittest.TestCase):
    def test_validates_and_normalizes(self):
        result = sc.validate_taxonomy(
            {"categories": [{"slug": "Rust & Systems", "name": " Rust ", "description": " x "}, TAXONOMY[1]]}
        )
        self.assertEqual(result[0], {"slug": "rust-systems", "name": "Rust", "description": "x"})
        self.assertEqual(len(result), 2)

    def test_dedupes_slugs(self):
        result = sc.validate_taxonomy(
            {"categories": [dict(TAXONOMY[0]), dict(TAXONOMY[0], name="Other"), TAXONOMY[1]]}
        )
        self.assertEqual([c["slug"] for c in result], ["systems", "web"])

    def test_rejects_too_few_categories(self):
        with self.assertRaises(ValueError):
            sc.validate_taxonomy({"categories": [TAXONOMY[0]]})

    def test_rejects_too_many_categories(self):
        cats = [{"slug": f"c{i}", "name": f"C{i}", "description": ""} for i in range(25)]
        with self.assertRaises(ValueError):
            sc.validate_taxonomy({"categories": cats})

    def test_rejects_non_object_entries(self):
        with self.assertRaises(ValueError):
            sc.validate_taxonomy({"categories": ["oops", TAXONOMY[1]]})


class SampleTest(unittest.TestCase):
    def test_deterministic_and_evenly_spaced(self):
        records = [rec(f"o/r{i:02d}") for i in reversed(range(10))]
        sample = sc.sample_records(records, limit=4)
        self.assertEqual([r["full_name"] for r in sample], ["o/r00", "o/r02", "o/r05", "o/r07"])
        self.assertEqual(sample, sc.sample_records(records, limit=4))

    def test_returns_all_when_small(self):
        records = [rec("a/b")]
        self.assertEqual(sc.sample_records(records, limit=500), records)


class AssignmentValidationTest(unittest.TestCase):
    def test_valid_assignments_normalize_tags(self):
        obj = {
            "assignments": [
                {"full_name": "a/b", "category": "systems", "tags": ["Rust", "rust", "CLI", "x", "y", "z"]},
            ]
        }
        got = sc.validate_assignments(obj, ["a/b"], {"systems", "web"})
        self.assertEqual(got["a/b"]["category"], "systems")
        self.assertEqual(got["a/b"]["tags"], ["rust", "cli", "x", "y"])

    def test_missing_name_raises(self):
        with self.assertRaises(ValueError):
            sc.validate_assignments({"assignments": []}, ["a/b"], {"systems"})

    def test_unknown_category_raises(self):
        obj = {"assignments": [{"full_name": "a/b", "category": "unknown", "tags": []}]}
        with self.assertRaises(ValueError):
            sc.validate_assignments(obj, ["a/b"], {"systems"})


class MessagesTest(unittest.TestCase):
    def test_taxonomy_prompt_includes_previous_and_sample(self):
        messages = sc.build_taxonomy_messages([rec("a/b", description="d")], TAXONOMY)
        joined = "\n".join(m["content"] for m in messages)
        self.assertIn("a/b", joined)
        self.assertIn("systems", joined)

    def test_assignment_prompt_includes_slugs_and_names(self):
        messages = sc.build_assignment_messages(TAXONOMY, [rec("a/b", description="d")])
        joined = "\n".join(m["content"] for m in messages)
        self.assertIn("systems", joined)
        self.assertIn("a/b", joined)


class FakeCall:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def __call__(self, messages):
        self.calls += 1
        value = self.responses[min(self.calls - 1, len(self.responses) - 1)]
        if isinstance(value, Exception):
            raise value
        return value


def taxonomy_json():
    return json.dumps({"categories": TAXONOMY})


def assignments(names):
    rows = [
        {"full_name": n, "category": "systems" if n.endswith("0") else "web", "tags": ["t"]}
        for n in names
    ]
    return json.dumps({"assignments": rows})


class ClassifyTest(unittest.TestCase):
    def test_batches_and_assigns(self):
        records = [rec(f"o/r{i}") for i in range(5)]
        fake = FakeCall([taxonomy_json(), assignments([r["full_name"] for r in records])])
        result = sc.classify(records, fake, batch_size=2)
        self.assertEqual(fake.calls, 4)
        self.assertEqual([c["slug"] for c in result["taxonomy"]], ["systems", "web"])
        by_name = {r["full_name"]: r for r in result["repos"]}
        self.assertEqual(by_name["o/r1"]["category"], "web")
        self.assertEqual(by_name["o/r0"]["tags"], ["t"])

    def test_retries_bad_batch_once(self):
        records = [rec("o/r1")]
        fake = FakeCall([taxonomy_json(), "broken", assignments(["o/r1"])])
        result = sc.classify(records, fake, batch_size=2)
        self.assertEqual(fake.calls, 3)
        self.assertEqual(result["repos"][0]["category"], "web")

    def test_aborts_after_second_bad_batch(self):
        records = [rec("o/r1")]
        fake = FakeCall([taxonomy_json(), "broken", "still broken", "broken"])
        with self.assertRaises(ValueError):
            sc.classify(records, fake, batch_size=2)

    def test_parallel_workers_keep_all_records_and_order(self):
        records = [rec(f"o/r{i}") for i in range(6)]

        def call(messages):
            content = messages[1]["content"]
            if "Categories:" not in content:
                return taxonomy_json()
            repo_lines = content.split("Repositories:\n", 1)[1].splitlines()
            names = [line[2:].split(" | ")[0] for line in repo_lines if line.startswith("- ")]
            return assignments(names)

        result = sc.classify(records, call, batch_size=2, workers=3)
        self.assertEqual([r["full_name"] for r in result["repos"]], [r["full_name"] for r in records])

    def test_splits_batch_when_model_keeps_omitting_repo(self):
        records = [rec(f"o/r{i}") for i in range(4)]

        def call(messages):
            content = messages[1]["content"]
            if "Categories:" not in content:
                return taxonomy_json()
            repo_lines = content.split("Repositories:\n", 1)[1].splitlines()
            names = [line[2:].split(" | ")[0] for line in repo_lines if line.startswith("- ")]
            if len(names) > 1 and "o/r3" in names:
                names = [name for name in names if name != "o/r3"]
            return assignments(names)

        result = sc.classify(records, call, batch_size=4)
        self.assertEqual(len(result["repos"]), 4)
        self.assertEqual({r["full_name"] for r in result["repos"]}, {r["full_name"] for r in records})


class AssembleTest(unittest.TestCase):
    def test_sorts_by_category_stars_name(self):
        records = [rec("o/b", stars=5), rec("o/a", stars=5), rec("o/c", stars=9)]
        classification = {
            "taxonomy": TAXONOMY,
            "repos": [
                {**records[0], "category": "web", "tags": []},
                {**records[1], "category": "web", "tags": []},
                {**records[2], "category": "systems", "tags": []},
            ],
        }
        result = sc.assemble(records, classification, NOW)
        self.assertEqual(
            [r["full_name"] for r in result["repos"]], ["o/c", "o/a", "o/b"]
        )
        self.assertEqual(result["generated_at"], NOW)
        self.assertEqual(result["taxonomy"], TAXONOMY)

    def test_unknown_category_defaults_to_unsorted(self):
        records = [rec("o/a")]
        classification = {"taxonomy": TAXONOMY, "repos": [{**records[0], "category": "", "tags": []}]}
        result = sc.assemble(records, classification, NOW)
        self.assertEqual(result["repos"][0]["category"], "unsorted")


class RenderOnlyTest(unittest.TestCase):
    def setUp(self):
        self.previous = {
            "generated_at": "2026-11-01T00:00:00Z",
            "taxonomy": TAXONOMY,
            "repos": [{**rec("o/old", stars=1), "category": "systems", "tags": ["keep"]}],
        }

    def test_preserves_classification_and_drops_unstarred(self):
        records = [rec("o/old", stars=99)]
        result = sc.render_only(records, self.previous, NOW)
        self.assertEqual(result["repos"][0]["category"], "systems")
        self.assertEqual(result["repos"][0]["tags"], ["keep"])
        self.assertEqual(result["repos"][0]["stars"], 99)
        self.assertEqual(result["taxonomy"], TAXONOMY)
        self.assertEqual(result["generated_at"], NOW)

    def test_new_repo_goes_to_unsorted(self):
        records = [rec("o/old", stars=1), rec("o/new", stars=2)]
        result = sc.render_only(records, self.previous, NOW)
        new = next(r for r in result["repos"] if r["full_name"] == "o/new")
        self.assertEqual(new["category"], "unsorted")
        self.assertIn("unsorted", [c["slug"] for c in result["taxonomy"]])
        self.assertEqual(result["repos"][0]["full_name"], "o/old")
        self.assertEqual(result["repos"][1]["full_name"], "o/new")

    def test_does_not_duplicate_unsorted_category(self):
        prev = dict(self.previous, taxonomy=TAXONOMY + [{"slug": "unsorted", "name": "Unsorted", "description": ""}])
        result = sc.render_only([rec("o/new")], prev, NOW)
        self.assertEqual([c["slug"] for c in result["taxonomy"]].count("unsorted"), 1)


class CallLlmTest(unittest.TestCase):
    def test_builds_request_and_returns_content(self):
        captured = {}

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, *args):
                return json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode()

        def fake_opener(request, timeout=0):
            captured["url"] = request.full_url
            captured["auth"] = request.get_header("Authorization")
            captured["body"] = json.loads(request.data)
            return Response()

        env = {
            "STARS_LLM_API_KEY": "key",
            "STARS_LLM_BASE_URL": "https://example.test/api/",
            "STARS_LLM_MODEL": "my-model",
        }
        content = sc.call_llm([{"role": "user", "content": "hi"}], env=env, opener=fake_opener)
        self.assertEqual(content, "{}")
        self.assertEqual(captured["url"], "https://example.test/api/chat/completions")
        self.assertEqual(captured["auth"], "Bearer key")
        self.assertEqual(captured["body"]["model"], "my-model")

    def test_missing_key_raises(self):
        with self.assertRaises(RuntimeError):
            sc.call_llm([], env={})


if __name__ == "__main__":
    unittest.main()

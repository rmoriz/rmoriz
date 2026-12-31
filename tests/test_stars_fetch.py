import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import stars_fetch  # noqa: E402


def api_item(name, **repo):
    data = {
        "full_name": name,
        "html_url": f"https://github.com/{name}",
        "description": None,
        "language": None,
        "topics": [],
        "stargazers_count": 0,
        "archived": False,
        "pushed_at": "2026-01-01T00:00:00Z",
    }
    data.update(repo)
    return {"starred_at": "2026-01-02T00:00:00Z", "repo": data}


class NormalizeTest(unittest.TestCase):
    def test_normalizes_starred_item(self):
        record = stars_fetch.normalize(
            api_item(
                "a/b",
                description="  hello  ",
                language="Rust",
                topics=["b", "a"],
                stargazers_count=12,
                archived=True,
            )
        )
        self.assertEqual(
            record,
            {
                "full_name": "a/b",
                "html_url": "https://github.com/a/b",
                "description": "hello",
                "language": "Rust",
                "topics": ["a", "b"],
                "stars": 12,
                "archived": True,
                "starred_at": "2026-01-02T00:00:00Z",
                "pushed_at": "2026-01-01T00:00:00Z",
            },
        )

    def test_handles_missing_optional_fields(self):
        record = stars_fetch.normalize({"starred_at": "2026-01-02T00:00:00Z", "repo": {"full_name": "x/y"}})
        self.assertEqual(record["description"], "")
        self.assertEqual(record["language"], "")
        self.assertEqual(record["topics"], [])
        self.assertEqual(record["stars"], 0)
        self.assertEqual(record["html_url"], "https://github.com/x/y")

    def test_accepts_repo_without_star_wrapper(self):
        record = stars_fetch.normalize({"full_name": "c/d", "stargazers_count": 1})
        self.assertEqual(record["full_name"], "c/d")
        self.assertEqual(record["starred_at"], "")


class FetchAllTest(unittest.TestCase):
    def test_walks_pages_until_no_next(self):
        pages = {
            1: ([api_item("a/one"), api_item("a/two")], True),
            2: ([api_item("a/three")], False),
        }
        calls = []

        def fake_fetch(token, page, per_page, user=None):
            calls.append((token, page, per_page, user))
            return pages[page]

        records = stars_fetch.fetch_all("tok", fetch=fake_fetch)
        self.assertEqual([r["full_name"] for r in records], ["a/one", "a/two", "a/three"])
        self.assertEqual([c[1] for c in calls], [1, 2])
        self.assertEqual(calls[0][0], "tok")
        self.assertEqual(calls[0][3], "rmoriz")

    def test_fetch_page_reads_link_header_and_auth(self):
        captured = {}

        class Response:
            headers = {"Link": '<https://api.github.com/user/starred?page=2>; rel="next"'}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, *args):
                return json.dumps([api_item("a/b")]).encode()

        def fake_opener(request, timeout=0):
            captured["url"] = request.full_url
            captured["auth"] = request.get_header("Authorization")
            captured["accept"] = request.get_header("Accept")
            captured["agent"] = request.get_header("User-agent")
            return Response()

        items, has_next = stars_fetch.fetch_page("secret", 1, 100, opener=fake_opener)
        self.assertTrue(has_next)
        self.assertEqual(items[0]["repo"]["full_name"], "a/b")
        self.assertIn("/users/rmoriz/starred", captured["url"])
        self.assertIn("page=1", captured["url"])
        self.assertEqual(captured["auth"], "Bearer secret")
        self.assertIn("star+json", captured["accept"])
        self.assertTrue(captured["agent"])


if __name__ == "__main__":
    unittest.main()

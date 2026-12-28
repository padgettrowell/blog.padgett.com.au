"""Checks on the finished site, read the way a visitor's browser reads it.

Run with:  python3 -m unittest discover tests

The site is built into public/, which is exactly what gets published.
Only Python's standard library is used, so there is nothing to keep up to date.
"""

import re
import shutil
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PUBLIC = REPO / "public"
ADDRESS = "https://blog.padgett.com.au"


def setUpModule():
    """Every machine must build with the same Hugo, the one in .hugo-version."""
    wanted = (REPO / ".hugo-version").read_text().strip()
    found = subprocess.run(["hugo", "version"], capture_output=True, text=True, check=True).stdout
    if not re.match(rf"hugo v{re.escape(wanted)}\b", found):
        raise AssertionError(f"This site needs Hugo {wanted}, but found: {found}")


def build(destination, *options):
    result = subprocess.run(
        ["hugo", "--cleanDestinationDir", "--destination", str(destination), *options],
        cwd=REPO, capture_output=True, text=True,
    )
    if result.returncode or "WARN" in result.stdout + result.stderr:
        raise AssertionError(f"Hugo could not build the site:\n{result.stdout}{result.stderr}")


class Page(HTMLParser):
    """A built page: its visible text and its links."""

    def __init__(self, site, address):
        super().__init__()
        self.text = ""
        self.links = {}  # link text -> where it goes
        self._link = None
        self._hidden = 0
        file = site / address.strip("/") / "index.html"
        if not file.is_file():
            raise AssertionError(f"There is no page at {address}")
        self.feed(file.read_text(encoding="utf-8"))
        self.text = " ".join(self.text.split())

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "script", "style"):
            self._hidden += 1
        if tag == "a":
            self._link = [dict(attrs).get("href", ""), ""]

    def handle_endtag(self, tag):
        if tag in ("head", "script", "style"):
            self._hidden -= 1
        if tag == "a" and self._link:
            href, text = self._link
            self.links[" ".join(text.split())] = href.removeprefix(ADDRESS)
            self._link = None

    def handle_data(self, data):
        if self._hidden:
            return
        self.text += data
        if self._link:
            self._link[1] += data


class PublishedSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build(PUBLIC)

    def test_home_page_links_to_the_post_at_its_address(self):
        home = Page(PUBLIC, "/")
        self.assertEqual(home.links.get("Opinionated Software"), "/2016/opinionated-software/")

        post = Page(PUBLIC, "/2016/opinionated-software/")
        self.assertIn("Opinionated Software", post.text)
        self.assertIn("5 July 2016", post.text)
        self.assertIn("is it more economical to change my processes, or change the software?", post.text)

    def test_imported_post_says_where_it_was_first_published(self):
        post = Page(PUBLIC, "/2016/opinionated-software/")
        self.assertIn("Originally published on WordPress", post.text)
        self.assertRegex(
            post.links.get("WordPress", ""),
            r"^https://web\.archive\.org/web/\d{14}/"
            r"https?://padgettrowell\.wordpress\.com/2016/07/05/opinionated-software/$",
        )


class NewPost(unittest.TestCase):
    """A post written the quick way, added to a copy of the site's content."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        content = Path(folder.name) / "content"
        cls.site = Path(folder.name) / "public"
        shutil.copytree(REPO / "content", content)
        (content / "posts" / "2001-01-01-written-the-quick-way.md").write_text(
            "---\ntitle: A title that differs from the file name\ndate: 2001-01-01\n---\n\nHello.\n",
            encoding="utf-8",
        )
        build(cls.site, "--contentDir", str(content))

    def test_takes_its_address_from_its_file_name(self):
        address = "/2001/written-the-quick-way/"
        self.assertEqual(
            Page(self.site, "/").links.get("A title that differs from the file name"), address)
        post = Page(self.site, address)
        self.assertIn("1 January 2001", post.text)
        self.assertIn("Hello.", post.text)

    def test_has_no_source_line(self):
        self.assertNotIn(
            "Originally published", Page(self.site, "/2001/written-the-quick-way/").text)


if __name__ == "__main__":
    unittest.main()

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
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parent.parent
PUBLIC = REPO / "public"
ADDRESS = "https://blog.padgett.com.au"

ARCHIVED = r"^https://web\.archive\.org/web/\d{14}/https://"

# Every post brought over from somewhere else:
# title, address, date, source, and where "Originally published on" goes
ARCHIVE = [
    ("Opinionated Software", "/2016/opinionated-software/", "5 July 2016", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2016/07/05/opinionated-software/$"),
    ("Software is Defining Business", "/2017/software-is-defining-business/", "30 January 2017",
     "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2017/01/30/software-is-defining-businesess/$"),
    ("Many to One relationships with PetaPoco", "/2011/many-to-one-relationships-with-petapoco/",
     "30 June 2011", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2011/06/30/many-to-one-relationships-with-petapoco/$"),
    ("Organisational Transformation is an infinite game",
     "/2021/organisational-transformation-is-an-infinite-game/", "27 January 2021", "Two Percent Shift",
     ARCHIVED + "twopercentshift.coach/2021/01/27/organisational-transformation-is-an-infinite-game/$"),
    ("The New Agile Leader: Paths to fulfilment for Agile Practitioners in a post agile world",
     "/2024/the-new-agile-leader/", "11 August 2024", "LinkedIn",
     r"^https://www\.linkedin\.com/pulse/new-agile-leader-paths-fulfilment-practitioners-post-world-rowell-btxuc$"),
    ("How to engage a software development company – Part 1 – Introduction",
     "/2012/how-to-engage-a-software-development-company-part-1-introduction/",
     "5 October 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/10/05/how-to-engage-a-software-development-company-part-1-introduction/$"),
    ("How to engage a software development company – Part 2 – Be ready to go to market",
     "/2012/how-to-engage-a-software-development-company-part-2-be-ready-to-go-to-market/",
     "5 October 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/10/05/how-to-engage-a-software-development-company-part-2-be-ready-to-go-to-market/$"),
    ("How to engage a software development company – Part 3 – Select suppliers that play in your ball park",
     "/2012/how-to-engage-a-software-development-company-part-3-select-suppliers-that-play-in-your-ball-park/",
     "8 October 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/10/08/how-to-engage-a-software-development-company-part-3-select-suppliers-that-play-in-your-ball-park/$"),
    ("How to engage a software development company – Part 4 – Understanding the software supplier’s process",
     "/2012/how-to-engage-a-software-development-company-part-4-understanding-the-software-suppliers-process/",
     "11 October 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/10/11/how-to-engage-a-software-development-company-part-4-understanding-the-software-suppliers-process/$"),
    ("How to engage a software development company – Part 5 – How to specify requirements",
     "/2012/how-to-engage-a-software-development-company-part-5-how-to-specify-requirements/",
     "16 October 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/10/16/how-to-engage-a-software-development-company-part-5-how-to-specify-requirements/$"),
]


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
        self.destinations = []  # where every link goes, in order
        self.images = []  # (file, alternative text)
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
            self.destinations.append(self._link[0])
        if tag == "img":
            self.images.append((dict(attrs).get("src", ""), dict(attrs).get("alt", "")))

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


def addresses(site):
    """The address of every page on a built site."""
    return ["/" + str(file.parent.relative_to(site)).strip(".") for file in site.rglob("index.html")]


class PublishedSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build(PUBLIC)

    def test_each_archive_post_is_at_its_address_with_its_date_and_source(self):
        home = Page(PUBLIC, "/")
        for title, address, date, source, original in ARCHIVE:
            with self.subTest(title):
                self.assertEqual(home.links.get(title), address)
                post = Page(PUBLIC, address)
                self.assertIn(f"{title} {date}", post.text)
                self.assertIn(f"Originally published on {source}", post.text)
                self.assertRegex(post.links.get(source, ""), original)

    def test_home_page_lists_the_series_as_ordinary_posts_newest_first(self):
        series = [title for title in Page(PUBLIC, "/").links if title.startswith("How to engage")]
        self.assertEqual([re.search(r"Part \d", title)[0] for title in series],
                         ["Part 5", "Part 4", "Part 3", "Part 2", "Part 1"])

    def test_series_post_says_which_part_it_is_and_links_to_the_others(self):
        base = "/2012/how-to-engage-a-software-development-company-part-"
        parts = {
            "Introduction": base + "1-introduction/",
            "Be ready to go to market": base + "2-be-ready-to-go-to-market/",
            "Select suppliers that play in your ball park":
                base + "3-select-suppliers-that-play-in-your-ball-park/",
            "Understanding the software supplier’s process":
                base + "4-understanding-the-software-suppliers-process/",
            "How to specify requirements": base + "5-how-to-specify-requirements/",
        }
        for number, (name, address) in enumerate(parts.items(), start=1):
            with self.subTest(name):
                post = Page(PUBLIC, address)
                self.assertIn(f"Part {number} of 5 " + " ".join(parts), post.text)
                for other, where in parts.items():
                    self.assertEqual(post.links.get(other), None if other == name else where)

    def test_posts_outside_a_series_show_no_series_details(self):
        for title, address, *_ in ARCHIVE:
            if not title.startswith("How to engage"):
                with self.subTest(title):
                    self.assertNotRegex(Page(PUBLIC, address).text, r"Part \d+ of")

    def test_byline_shows_only_on_posts_not_credited_to_padgett(self):
        bylined = {address: re.findall(r"By Two Percent Shift|By Padgett Rowell", Page(PUBLIC, address).text)
                   for _, address, *_ in ARCHIVE}
        self.assertEqual({a: b for a, b in bylined.items() if b}, {
            "/2021/organisational-transformation-is-an-infinite-game/": ["By Two Percent Shift"],
        })

    def test_nothing_links_to_the_closed_sites_except_through_the_internet_archive(self):
        for address in addresses(PUBLIC):
            for link in Page(PUBLIC, address).destinations:
                with self.subTest(page=address, link=link):
                    self.assertNotRegex(
                        link, r"^(https?:)?//([\w-]+\.)*(padgettrowell\.wordpress\.com|twopercentshift\.coach)")

    def test_links_and_images_within_the_site_all_exist(self):
        for address in addresses(PUBLIC):
            page = Page(PUBLIC, address)
            for target in page.destinations + [file for file, _ in page.images]:
                path = urljoin(address.rstrip("/") + "/", target.removeprefix(ADDRESS)).split("#")[0]
                if path.startswith("/"):
                    with self.subTest(page=address, target=target):
                        file = PUBLIC / path.strip("/")
                        self.assertTrue(file.is_file() or (file / "index.html").is_file())

    def test_every_image_has_alternative_text(self):
        for address in addresses(PUBLIC):
            for file, alternative in Page(PUBLIC, address).images:
                with self.subTest(page=address, image=file):
                    self.assertTrue(alternative.strip())

    def test_no_page_shows_half_decoded_symbols(self):
        for address in addresses(PUBLIC):
            with self.subTest(address):
                self.assertNotRegex(Page(PUBLIC, address).text, r"&(#?\w+);")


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


class PostsOverTime(unittest.TestCase):
    """A small made-up blog, so the time between posts is known."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        posts = Path(folder.name) / "content" / "posts"
        posts.mkdir(parents=True)
        cls.site = Path(folder.name) / "public"
        for title, date in [
            ("First", "2001-01-01"),
            ("Second", "2001-02-20"),  # 50 days later: under three months
            ("Third", "2001-05-21"),  # 90 days: just rounds up to three months
            ("Fourth", "2002-06-20"),  # 395 days
            ("Fifth", "2004-06-20"),  # 731 days
        ]:
            (posts / f"{date}-{title.lower()}.md").write_text(
                f"---\ntitle: {title}\ndate: {date}\n---\n\nWords.\n", encoding="utf-8")
        build(cls.site, "--contentDir", str(posts.parent))

    def post(self, year, name):
        return Page(self.site, f"/{year}/{name}/")

    def test_post_says_how_long_it_came_after_the_last_one(self):
        self.assertIn("21 May 2001 3 months after the last one", self.post(2001, "third").text)
        self.assertIn("20 June 2002 1 year, 1 month after the last one", self.post(2002, "fourth").text)
        self.assertIn("20 June 2004 2 years after the last one", self.post(2004, "fifth").text)

    def test_post_says_nothing_about_time_when_there_was_no_long_gap(self):
        self.assertNotIn("after the last one", self.post(2001, "first").text)
        self.assertNotIn("after the last one", self.post(2001, "second").text)

    def test_post_ends_with_links_to_the_posts_after_and_before_it(self):
        post = self.post(2001, "second")
        self.assertTrue(post.text.endswith("Words. After this: Third Before this: First"), post.text)
        self.assertEqual(post.links["Third"], "/2001/third/")
        self.assertEqual(post.links["First"], "/2001/first/")

    def test_newest_and_oldest_posts_link_only_one_way(self):
        self.assertTrue(self.post(2004, "fifth").text.endswith("Words. Before this: Fourth"))
        self.assertTrue(self.post(2001, "first").text.endswith("Words. After this: Second"))


if __name__ == "__main__":
    unittest.main()

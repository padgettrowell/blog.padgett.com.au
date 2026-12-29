"""Checks on the finished site, read the way a visitor's browser reads it.

Run with:  python3 -m unittest discover tests

The site is built into checked-site/, which is exactly what gets published.
It isn't public/, because a running "hugo server" keeps writing its preview there.
Only Python's standard library is used, so there is nothing to keep up to date.
"""

import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parent.parent
PUBLIC = REPO / "checked-site"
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
    ("Wrapping up",
     "/2010/wrapping-up/", "23 October 2010", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2010/10/23/4/$"),
    ("My name is Padgett, and I’m an Apple addict",
     "/2011/my-name-is-padgett-and-im-an-apple-addict/", "7 February 2011", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2011/02/07/my-name-is-padgett-and-im-an-apple-addict/$"),
    ("Hello world",
     "/2011/hello-world/", "7 February 2011", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2011/02/07/hello-world-2/$"),
    ("I cracked",
     "/2011/i-cracked/", "23 February 2011", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2011/02/23/i-cracked/$"),
    ("Returning a DTO from a one to many relationship",
     "/2011/returning-a-dto-from-a-one-to-many-relationship/", "27 February 2011", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2011/02/27/returning-a-dto-from-a-one-to-many-relationship/$"),
    ("MCPD Certifications",
     "/2011/mcpd-certifications/", "27 June 2011", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2011/06/27/mcpd-certifications/$"),
    ("On switching from Apple to Android",
     "/2012/on-switching-from-apple-to-android/", "4 August 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/08/04/on-switching-from-apple-to-android/$"),
    ("Creating object hierarchies with LINQ",
     "/2012/creating-object-hierarchies-with-linq/", "10 August 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/08/10/creating-object-hierarchies-with-linq/$"),
    ("How “Just another PC” is about to change your landscape",
     "/2012/how-just-another-pc-is-about-to-change-your-landscape/", "13 September 2012", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2012/09/13/how-just-another-pc-is-about-to-change-your-landscape/$"),
    ("Scoping for readability and automatic clean-up with IDisposable()",
     "/2013/scoping-for-readability-and-automatic-clean-up-with-idisposable/", "12 September 2013", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2013/09/12/scoping-for-readability-and-automatic-clean-up-with-idisposable/$"),
    ("So how much will that cost?",
     "/2013/so-how-much-will-that-cost/", "4 December 2013", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2013/12/04/so-how-much-will-that-cost/$"),
    ("Calculated Columns using IF and IN operators in Zoho Reports",
     "/2015/calculated-columns-using-if-and-in-operators-in-zoho-reports/", "19 May 2015", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2015/05/19/calculated-columns-using-if-and-in-operators-in-zoho-reports/$"),
    ("Single or multitenant for your SaaS?",
     "/2016/single-or-multitenant-for-your-saas/", "20 June 2016", "WordPress",
     ARCHIVED + "padgettrowell.wordpress.com/2016/06/20/single-or-multitenant-for-your-saas/$"),
    ("Remote working: how we do it at Two Percent Shift",
     "/2020/remote-working-how-we-do-it-at-two-percent-shift/", "22 March 2020", "Two Percent Shift",
     ARCHIVED + "twopercentshift.coach/2020/03/22/remote-working-how-we-do-it-at-two-percent-shift/$"),
    ("Definition of Ready for working in an Agile way",
     "/2020/definition-of-ready-for-working-in-an-agile-way/", "17 April 2020", "Two Percent Shift",
     ARCHIVED + "twopercentshift.coach/2020/04/17/definition-of-ready-for-working-in-an-agile-way/$"),
    ("The value of having a Single Pipeline of work",
     "/2020/the-value-of-having-a-single-pipeline-of-work/", "28 August 2020", "Two Percent Shift",
     ARCHIVED + "twopercentshift.coach/2020/08/28/the-value-of-having-a-single-pipeline-of-work/$"),
    ("Are you renting your organisational transformation?",
     "/2021/are-you-renting-your-organisational-transformation/", "26 March 2021", "Two Percent Shift",
     ARCHIVED + "twopercentshift.coach/2021/03/26/are-you-renting-your-organisational-transformation/$"),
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


class Html(HTMLParser):
    """Some HTML: its visible text, links, images and list items."""

    def __init__(self, markup):
        super().__init__()
        self.text = ""
        self.links = {}  # link text -> where it goes
        self.destinations = []  # where every link goes, in order
        self.images = []  # (file, alternative text)
        self.feeds = []  # feeds a browser or feed reader can find from here
        self.items = []  # text of each list item
        self._in_item = False
        self._link = None
        self._hidden = 0
        self.feed(markup)
        self.text = " ".join(self.text.split())

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "script", "style"):
            self._hidden += 1
        if tag == "a":
            self._link = [dict(attrs).get("href", ""), ""]
            self.destinations.append(self._link[0])
        if tag == "link" and dict(attrs).get("type") == "application/rss+xml":
            self.feeds.append((dict(attrs).get("rel"), dict(attrs).get("title"), dict(attrs).get("href")))
        if tag == "li":
            self.items.append("")
            self._in_item = True
        if tag == "img":
            self.images.append((dict(attrs).get("src", ""), dict(attrs).get("alt", "")))

    def handle_endtag(self, tag):
        if tag in ("head", "script", "style"):
            self._hidden -= 1
        if tag == "li":
            self._in_item = False
        if tag == "a" and self._link:
            href, text = self._link
            self.links[" ".join(text.split())] = href.removeprefix(ADDRESS)
            self._link = None

    def handle_data(self, data):
        if self._hidden:
            return
        self.text += data
        if self._in_item:
            self.items[-1] += data
        if self._link:
            self._link[1] += data


class Page(Html):
    """A built page."""

    def __init__(self, site, address):
        file = site / address.strip("/") / "index.html"
        if not file.is_file():
            raise AssertionError(f"There is no page at {address}")
        super().__init__(file.read_text(encoding="utf-8"))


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

    def test_all_27_archive_posts_are_here_and_no_others(self):
        found = [address for address in addresses(PUBLIC)
                 if "Originally published on" in Page(PUBLIC, address).text]
        self.assertEqual(len(found), 27)
        self.assertEqual(sorted(found), sorted(address.rstrip("/") for _, address, *_ in ARCHIVE))

    def test_home_page_lists_the_archive_newest_first_with_its_gaps(self):
        archive = [
            "11 Aug 2024 The New Agile Leader: Paths to fulfilment for Agile Practitioners in a post agile world",
            "Nothing for 3 years, 5 months",
            "26 Mar 2021 Are you renting your organisational transformation?",
            "27 Jan 2021 Organisational Transformation is an infinite game",
            "Nothing for 5 months",
            "28 Aug 2020 The value of having a Single Pipeline of work",
            "Nothing for 4 months",
            "17 Apr 2020 Definition of Ready for working in an Agile way",
            "22 Mar 2020 Remote working: how we do it at Two Percent Shift",
            "Nothing for 3 years, 2 months",
            "30 Jan 2017 Software is Defining Business",
            "Nothing for 7 months",
            "5 July 2016 Opinionated Software",
            "20 June 2016 Single or multitenant for your SaaS?",
            "Nothing for 1 year, 1 month",
            "19 May 2015 Calculated Columns using IF and IN operators in Zoho Reports",
            "Nothing for 1 year, 5 months",
            "4 Dec 2013 So how much will that cost?",
            "Nothing for 3 months",
            "12 Sept 2013 Scoping for readability and automatic clean-up with IDisposable()",
            "Nothing for 11 months",
            "16 Oct 2012 How to engage a software development company – Part 5 – How to specify requirements",
            "11 Oct 2012 How to engage a software development company – Part 4 – Understanding the software supplier’s process",
            "8 Oct 2012 How to engage a software development company – Part 3 – Select suppliers that play in your ball park",
            "5 Oct 2012 How to engage a software development company – Part 2 – Be ready to go to market",
            "5 Oct 2012 How to engage a software development company – Part 1 – Introduction",
            "13 Sept 2012 How “Just another PC” is about to change your landscape",
            "10 Aug 2012 Creating object hierarchies with LINQ",
            "4 Aug 2012 On switching from Apple to Android",
            "Nothing for 1 year, 1 month",
            "30 June 2011 Many to One relationships with PetaPoco",
            "27 June 2011 MCPD Certifications",
            "Nothing for 4 months",
            "27 Feb 2011 Returning a DTO from a one to many relationship",
            "23 Feb 2011 I cracked",
            "7 Feb 2011 Hello world",
            "7 Feb 2011 My name is Padgett, and I’m an Apple addict",
            "Nothing for 4 months",
            "23 Oct 2010 Wrapping up",
        ]
        items = Page(PUBLIC, "/").items
        self.assertEqual(items[-len(archive):], archive)  # newer posts go above these
        self.assertNotIn("Nothing for", items[0])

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
            "/2020/the-value-of-having-a-single-pipeline-of-work/": ["By Two Percent Shift"],
            "/2021/organisational-transformation-is-an-infinite-game/": ["By Two Percent Shift"],
            "/2021/are-you-renting-your-organisational-transformation/": ["By Two Percent Shift"],
        })

    def test_about_page_says_the_agreed_words(self):
        about = Page(PUBLIC, "/about/")
        self.assertTrue(about.text.endswith(
            "About I'm Padgett Rowell. I live in Perth, Western Australia, and this is where I put things I "
            "want to remember, along with the occasional opinion. "
            "I started out writing software, then writing about writing software. Later I got more interested "
            "in the people doing it, and co-founded Two Percent Shift, where I coached teams and leaders. "
            "These days I look after technology for a not-for-profit, and I still build the odd app. "
            "This blog began in 2010 and lives up to its name. The posts were first published in a few "
            "different places, and I've brought them together here as I wrote them. Some of the technology is "
            "long gone, and I've changed my mind about a few things since. "
            "You can find me on LinkedIn and GitHub, and my apps are at padgett.com.au."), about.text)
        self.assertEqual(about.links.get("LinkedIn"), "https://au.linkedin.com/in/padgettrowell")
        self.assertEqual(about.links.get("GitHub"), "https://github.com/padgettrowell")
        self.assertEqual(about.links.get("padgett.com.au"), "https://padgett.com.au")

    def test_every_page_links_to_the_about_page_and_the_feed(self):
        for address in addresses(PUBLIC):
            with self.subTest(address):
                page = Page(PUBLIC, address)
                self.assertEqual(page.links.get("About"), "/about/")
                self.assertEqual(page.links.get("RSS"), "/feed.xml")
                self.assertEqual(page.feeds, [("alternate", "Infrequently Updated", ADDRESS + "/feed.xml")])

    def test_about_page_is_not_on_the_timeline(self):
        self.assertFalse([item for item in Page(PUBLIC, "/").items if "About" in item])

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


class Feed(unittest.TestCase):
    """The RSS feed, read the way a feed reader reads it."""

    @classmethod
    def setUpClass(cls):
        build(PUBLIC)
        cls.channel = ElementTree.parse(PUBLIC / "feed.xml").getroot().find("channel")
        cls.posts = {item.findtext("link"): item for item in cls.channel.findall("item")}

    def test_has_every_post_on_the_timeline_in_the_same_order_and_nothing_else(self):
        timeline = [ADDRESS + link for link in Page(PUBLIC, "/").destinations if re.match(r"/\d{4}/", link)]
        self.assertGreaterEqual(len(timeline), 27)
        self.assertEqual([item.findtext("link") for item in self.channel.findall("item")], timeline)

    def test_describes_the_blog_and_each_post(self):
        self.assertEqual(self.channel.findtext("title"), "Infrequently Updated")
        self.assertEqual(self.channel.findtext("link"), "https://blog.padgett.com.au/")
        self.assertEqual(self.channel.findtext("description"), "External memory dump and occasional opinion")
        post = self.posts["https://blog.padgett.com.au/2012/how-just-another-pc-is-about-to-change-your-landscape/"]
        self.assertEqual(post.findtext("title"), "How “Just another PC” is about to change your landscape")
        self.assertEqual(post.findtext("pubDate"), "Thu, 13 Sep 2012 08:22:29 +0800")
        for address, item in self.posts.items():
            with self.subTest(address):
                self.assertEqual(item.findtext("guid"), address)
                self.assertTrue(item.findtext("title"))
                parsedate_to_datetime(item.findtext("pubDate"))

    def test_writes_dates_without_character_codes(self):
        # XML allows &#43; for a plus sign, but not every feed reader copes with it.
        self.assertIn("<pubDate>Sun, 11 Aug 2024 07:58:00 +0800</pubDate>",
                      (PUBLIC / "feed.xml").read_text(encoding="utf-8"))

    def test_credits_each_post_to_its_byline_or_to_padgett(self):
        creator = "{http://purl.org/dc/elements/1.1/}creator"
        self.assertEqual(
            {address: item.findtext(creator) for address, item in self.posts.items()
             if item.findtext(creator) != "Padgett Rowell"},
            {ADDRESS + address: "Two Percent Shift" for address in [
                "/2020/the-value-of-having-a-single-pipeline-of-work/",
                "/2021/organisational-transformation-is-an-infinite-game/",
                "/2021/are-you-renting-your-organisational-transformation/",
            ]})

    def test_has_the_whole_of_each_post(self):
        for address, item in self.posts.items():
            with self.subTest(address):
                words = Html(item.findtext("description")).text
                self.assertTrue(words)
                page = Page(PUBLIC, address.removeprefix(ADDRESS)).text
                before, found, after = page.partition(words)
                self.assertTrue(found, words[:200])
                self.assertRegex(after, r"^ (After|Before) this: ")  # nothing cut off the end

    def test_links_and_images_use_full_addresses_that_exist(self):
        for address, item in self.posts.items():
            body = Html(item.findtext("description"))
            for target in body.destinations + [file for file, _ in body.images]:
                with self.subTest(post=address, target=target):
                    self.assertRegex(target, r"^https?://")
                    if target.startswith(ADDRESS):
                        file = PUBLIC / target.removeprefix(ADDRESS).split("#")[0].strip("/")
                        self.assertTrue(file.is_file() or (file / "index.html").is_file())
        pipeline = ADDRESS + "/2020/the-value-of-having-a-single-pipeline-of-work/"
        self.assertEqual(Html(self.posts[pipeline].findtext("description")).images, [
            (pipeline + "busy-freeway.jpg",
             "A wide freeway beside a bay, with every lane packed with cars as far as the eye can see")])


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

    def test_home_page_shows_each_long_gap_between_the_posts_on_either_side(self):
        self.assertTrue(Page(self.site, "/").text.endswith(
            "20 June 2004 Fifth "
            "Nothing for 2 years "
            "20 June 2002 Fourth "
            "Nothing for 1 year, 1 month "
            "21 May 2001 Third "
            "Nothing for 3 months "
            "20 Feb 2001 Second "
            "1 Jan 2001 First"), Page(self.site, "/").text)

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

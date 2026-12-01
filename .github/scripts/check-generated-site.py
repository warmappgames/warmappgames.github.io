"""Check required files in a generated Jekyll site."""

import sys
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urljoin, urlsplit


class HomepageImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.sources.append(dict(attrs).get("src") or "")


def check_site(site, site_url):
    def require_file(relative):
        path = (site / relative).resolve()
        if not path.is_relative_to(site) or not path.is_file() or not path.stat().st_size:
            sys.exit(f"Missing or empty generated file: {relative}")
        return path

    homepage = require_file("index.html")
    require_file("content/pages/privacy-policy/index.html")
    require_file("content/pages/terms-of-use/index.html")
    require_file("assets/css/studio.css")

    images = HomepageImages()
    images.feed(homepage.read_text(encoding="utf-8"))
    images.close()
    home_url = site_url.rstrip("/") + "/"
    home = urlsplit(home_url)
    base_path = PurePosixPath(unquote(home.path))
    for src in images.sources:
        image = urlsplit(urljoin(home_url, src))
        if image.scheme not in ("http", "https") or image.netloc.lower() != home.netloc.lower():
            continue
        image_path = PurePosixPath(unquote(image.path))
        if not image_path.is_relative_to(base_path):
            sys.exit(f"Homepage image outside the published site: {src}")
        require_file(image_path.relative_to(base_path))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: check-generated-site.py SITE_DIRECTORY SITE_URL")
    check_site(Path(sys.argv[1]).resolve(), sys.argv[2])
    print("Verified generated homepage, legal pages, studio CSS, and homepage images.")

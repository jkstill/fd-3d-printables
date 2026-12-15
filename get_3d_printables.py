#!/usr/bin/env python3
"""Scrape the RX7Club "Official FD 3d printing/scanning thread" for links to
3D-printable files and write them to CSV (summary) and JSON (detailed).

Usage: python3 get_3d_printables.py [--out-prefix fd_3d_printables]
Requires: beautifulsoup4
"""
import argparse
import csv
import json
import re
import time
import urllib.request
from urllib.parse import urlparse

from bs4 import BeautifulSoup

THREAD_URL = ("https://www.rx7club.com/3rd-generation-specific-1993-2002-16/"
              "official-fd-3d-printing-scanning-thread-1168076/")
USER_AGENT = "Mozilla/5.0 (compatible; fd-3d-printables-scraper)"

# File-hosting sites -> (regex for a model page, regex for the model id)
SITES = {
    "printables.com": r"/model/(\d+)",
    "thingiverse.com": r"/thing:(\d+)",
    "grabcad.com": r"/library/([^/?#]+)",
    "makerworld.com": r"/models/(\d+)",
    "cults3d.com": r"/3d-model/[^/]+/([^/?#]+)",
    "thangs.com": r"/3d-model/([^/?#]+)",
    "myminifactory.com": r"/object/([^/?#]+)",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def page_count(soup):
    nums = [int(m.group(1)) for a in soup.find_all("a", href=True)
            if (m := re.search(r"1168076/page(\d+)/?$", a["href"]))]
    return max(nums, default=1)


def classify(url):
    """Return (site, link_type, model_id) or None if not a file-hosting site."""
    p = urlparse(url)
    host = p.netloc.lower().removeprefix("www.")
    if host not in SITES:
        return None
    m = re.search(SITES[host], p.path)
    if m:
        return host, "model", m.group(1)
    if "search" in p.path:
        return host, "search", ""
    return host, "profile/other", ""


def model_name(url, link_text):
    """Readable name from the URL slug; fall back to the link text."""
    path = urlparse(url).path.rstrip("/").removesuffix("/files")
    slug = re.sub(r"^\d+-", "", path.rsplit("/", 1)[-1])
    if re.search(r"[a-z]{3,}-[a-z]", slug, re.I):
        return re.sub(r"-\d+$", "", slug).replace("-", " ")
    return "" if link_text.startswith("http") else link_text


def parse_posts(html):
    soup = BeautifulSoup(html, "html.parser")
    for msg in soup.find_all("div", id=re.compile(r"^post_message_\d+$")):
        post_id = msg["id"].removeprefix("post_message_")
        # Drop quoted text so links are attributed to the post that made them.
        for label in msg.find_all("label", string="Quote:"):
            label.parent.parent.decompose()

        td = soup.find("div", id=f"td_post_{post_id}")
        row = td.find_parent("div", class_="trow") if td else None
        author_tag = row.find("a", class_="bigusername") if row else None
        num_tag = soup.find("a", id=f"postcount{post_id}")
        date = ""
        anchor = soup.find("a", attrs={"name": f"post{post_id}"})
        if anchor and anchor.next_sibling:
            date = " ".join(str(anchor.next_sibling).split()).replace(" |", "")

        yield {
            "post_number": int(num_tag["name"]) if num_tag else None,
            "post_id": post_id,
            "post_url": f"{THREAD_URL}#post{post_id}",
            "author": author_tag.get_text(strip=True) if author_tag else "",
            "date": date,
            "msg": msg,
        }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-prefix", default="fd_3d_printables",
                    help="output file prefix (default: fd_3d_printables)")
    ap.add_argument("--delay", type=float, default=1.0,
                    help="seconds between page requests (default: 1.0)")
    args = ap.parse_args()

    first = fetch(THREAD_URL)
    pages = page_count(BeautifulSoup(first, "html.parser"))
    print(f"Thread has {pages} pages")

    items = {}  # normalized url -> record
    for n in range(1, pages + 1):
        html = first if n == 1 else fetch(f"{THREAD_URL}page{n}/")
        print(f"  page {n}/{pages}")
        for post in parse_posts(html):
            msg = post.pop("msg")
            text = " ".join(msg.get_text(" ").split())
            images = [img["src"] for img in msg.find_all("img", src=True)
                      if "/images/smilies/" not in img["src"]]
            for a in msg.find_all("a", href=True):
                url = a["href"].strip()
                info = classify(url)
                if not info:
                    continue
                site, link_type, model_id = info
                # The forum's word filter mangles some URLs ("rotor-*****");
                # Printables resolves a model by its numeric id alone.
                if "*" in url and site == "printables.com" and model_id:
                    url = f"https://www.printables.com/model/{model_id}"
                key = url.split("#")[0].rstrip("/").removesuffix("/files").lower()
                if key in items:
                    items[key]["mentions"].append(post["post_url"])
                    continue
                link_text = a.get_text(" ", strip=True)
                items[key] = {
                    "name": model_name(url, link_text),
                    "link_text": link_text,
                    "url": url,
                    "site": site,
                    "link_type": link_type,
                    "model_id": model_id,
                    **post,
                    "page": n,
                    "post_text": text,
                    "post_images": images,
                    "mentions": [post["post_url"]],
                }
        if n < pages:
            time.sleep(args.delay)

    records = list(items.values())
    csv_cols = ["name", "site", "link_type", "url", "author", "date",
                "post_number", "post_url"]
    with open(f"{args.out_prefix}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)
    with open(f"{args.out_prefix}.json", "w", encoding="utf-8") as f:
        json.dump({"thread": THREAD_URL, "pages": pages, "count": len(records),
                   "items": records}, f, indent=2, ensure_ascii=False)

    print(f"Wrote {len(records)} links to {args.out_prefix}.csv and "
          f"{args.out_prefix}.json")


if __name__ == "__main__":
    main()

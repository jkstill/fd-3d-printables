# FD RX-7 3D Printables

[![Refresh printables list](https://github.com/jkstill/fd-3d-printables/actions/workflows/refresh.yml/badge.svg)](https://github.com/jkstill/fd-3d-printables/actions/workflows/refresh.yml)

A list of the 3D-printable parts shared in the RX7Club thread
[Official FD 3d printing/scanning thread](https://www.rx7club.com/3rd-generation-specific-1993-2002-16/official-fd-3d-printing-scanning-thread-1168076/),
plus the Python script that builds it.

## Just want the list?

Download **[`fd_3d_printables.csv`](fd_3d_printables.csv)**: on GitHub, open the
file and click the download button (or "Raw", then save the page).

- **Excel:** File > Open, pick the CSV.
- **Google Sheets:** File > Import > Upload, pick the CSV.

Each row is one link from the thread:

| Column | Meaning |
|---|---|
| `name` | Part name, taken from the link's URL (blank for some; see Limitations) |
| `site` | Where the file is hosted (printables.com, thingiverse.com, ...) |
| `link_type` | `model` for a part; `search` or `profile/other` for search pages and user pages |
| `url` | Link to the file's page |
| `author` | Forum member who posted it |
| `date` | When it was posted |
| `post_number` | Post number in the thread |
| `post_url` | Link to the forum post, for pictures and discussion |

Tip: filter `link_type` to `model` to see only parts.

A GitHub Action reruns the script every Monday and commits the CSV and JSON
if anything changed, so the list is at most about a week old.

## Using the script

Requires Python 3.9+ and BeautifulSoup:

```sh
pip install beautifulsoup4
python3 get_3d_printables.py
```

It reads every page of the thread (the page count is found automatically),
waits 1 second between pages, and writes:

- `fd_3d_printables.csv`: the summary above.
- `fd_3d_printables.json`: the same fields, plus `link_text` (the text of the
  link in the post), `model_id`, `page`, `post_id`, `post_text` (the full post),
  `post_images` (image URLs in the post), and `mentions` (every post that
  linked to it).

Options:

```
--out-prefix NAME   output file prefix (default: fd_3d_printables)
--delay SECONDS     pause between page requests (default: 1.0)
```

## How links are chosen

- Only links to model-hosting sites count: Printables, Thingiverse, GrabCAD,
  MakerWorld, Cults3D, Thangs and MyMiniFactory.
- Links inside quoted text are ignored, so a reply quoting an earlier post
  doesn't take credit for its link.
- Each URL appears once, credited to the first post that shared it. Later
  posts that share it again are listed under `mentions` in the JSON.

## Limitations

- **Some parts have no name.** Thingiverse and MakerWorld URLs are just numbers
  (e.g. `thingiverse.com/thing:5880274`), and the forum shortens long URLs in
  link text, so there is nothing readable to use. Check `post_text` in the JSON
  or open the post: it usually says what the part is. Getting names would mean
  scraping those sites too, which the script doesn't do.
- **Names come from the URL**, so they are lowercase and may carry the
  author's spelling (e.g. "mouting").
- **The forum's word filter breaks some URLs**, replacing words with asterisks
  (e.g. `rotor-*****`). For Printables the script rewrites these to
  `printables.com/model/<id>`, which works on its own, but the name keeps the
  asterisks. A censored link on any other site would stay broken.
- **Other ways of sharing files are missed**: files attached directly to forum
  posts, Google Drive, Dropbox, and so on. None were found when this was
  written.
- **Not every link is an FD part.** The script takes every model link in the
  thread; for example the Cults3D third brake light is for an FC.
- **The script depends on the forum's page layout.** If RX7Club changes its
  HTML, the script may find nothing or miss fields and will need updating.

## Files

- `get_3d_printables.py`: the scraper.
- `fd_3d_printables.csv`, `fd_3d_printables.json`: its output.
- `Get-3d-Printables.md`: the prompt this project was built from.

Files are shared by members of the RX7Club community; check each site for the
file's license.

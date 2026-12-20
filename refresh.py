"""Build a public catalog. The TMDB key stays on the Actions runner."""
import concurrent.futures
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path
from urllib.error import HTTPError

FILE = Path("tmdb-catalog.json")


def fetch(path, **params):
    params["api_key"] = os.environ["TMDB_API_KEY"]
    url = "https://api.themoviedb.org/3/" + path + "?" + urllib.parse.urlencode(params)
    for delay in (1, 3, 6):
        try:
            with urllib.request.urlopen(url, timeout=12) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code in (401, 403):
                raise SystemExit("Check the TMDB secret and API permissions") from None
            if error.code != 429 and error.code < 500:
                break
        except (OSError, ValueError):
            pass
        time.sleep(delay)
    return {}


def page_data(request):
    kind, page, language = request
    filters = {"with_original_language": language} if language else {}
    page = fetch("discover/" + kind, page=page, sort_by="popularity.desc",
                 include_adult="false", **filters)
    return [(kind, x) for x in page.get("results", []) if not x.get("adult")]


def enrich(item):
    path = f"{item['type']}/{item['id']}"
    info = fetch(path, append_to_response="watch/providers,videos,images,credits",
                 include_image_language="en,te,null", include_video_language="en,te,null")
    if not info:
        return
    videos = info.get("videos", {}).get("results", [])
    item["trailer"] = next((v.get("key") for v in videos if v.get("type") == "Trailer"
                            and v.get("site") == "YouTube" and v.get("official")), None)
    logos = info.get("images", {}).get("logos", [])
    item["logo"] = next((v.get("file_path") for lang in ("en", "te") for v in logos
                         if v.get("iso_639_1") == lang and v.get("aspect_ratio", 0) > 1.1), None)
    item["cast"] = [c["name"] for c in info.get("credits", {}).get("cast", [])[:6] if c.get("name")]
    india = info.get("watch/providers", {}).get("results", {}).get("IN", {})
    item["providers"] = {
        group: [p["provider_name"] for p in india[group] if p.get("provider_name")]
        for group in ("flatrate", "free", "ads", "rent", "buy") if india.get(group)
    }
    item["genres"] = [g["name"] for g in info.get("genres", [])]
    if item["type"] == "movie":
        item["runtime"] = info.get("runtime")
        return
    old = {s["number"]: s for s in item.get("seasons", [])}
    seasons = []
    for s in info.get("seasons", []):
        n = s.get("season_number")
        if not n:
            continue
        cached = old.get(n, {})
        season = dict(number=n, name=s.get("name") or f"Season {n}",
                      count=s.get("episode_count"), episodes=cached.get("episodes", []))
        seasons.append(season)
    if seasons:
        item["seasons"] = seasons


def episodes(request):
    show, season = request
    data = fetch(f"tv/{show['id']}/season/{season['number']}")
    if data.get("episodes"):
        season["episodes"] = [
            {"number": e["episode_number"], "name": e.get("name"), "date": e.get("air_date")}
            for e in data["episodes"] if e.get("episode_number")
        ]


def build():
    if not os.environ.get("TMDB_API_KEY"):
        raise SystemExit("Missing TMDB_API_KEY")
    previous = json.loads(FILE.read_text()) if FILE.exists() else []
    old = {(x["type"], x["id"]): x for x in previous}
    items = {}
    pages = [(kind, i, lang) for lang, limit in (("", 30), ("te", 10))
             for kind in ("movie", "tv") for i in range(1, limit + 1)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        for page in pool.map(page_data, pages):
            for kind, x in page:
                key = kind, x["id"]
                title = x.get("title") or x.get("name")
                if key in items or not title:
                    continue
                item = dict(id=x["id"], type=kind, title=title, poster=x.get("poster_path"),
                            backdrop=x.get("backdrop_path"), overview=x.get("overview"),
                            rating=x.get("vote_average"), language=x.get("original_language"),
                            date=x.get("release_date") or x.get("first_air_date"),
                            original=x.get("original_title") or x.get("original_name"),
                            genreIds=x.get("genre_ids", []))
                for field in ("seasons", "genres", "runtime", "trailer", "logo", "cast"):
                    if field in old.get(key, {}):
                        item[field] = old[key][field]
                items[key] = item
        if len(items) < max(1000, len(old) * .9) or sum(x["language"] == "te" for x in items.values()) < 150:
            raise SystemExit("Incomplete refresh. Preserving the existing catalog.")
        shows = [x for x in items.values() if x["type"] == "tv"]
        movies = [x for x in items.values() if x["type"] == "movie"]
        # Fetch all season counts, then a bounded selection of episode names.
        list(pool.map(enrich, shows + movies[:100] + [x for x in movies[100:] if x["language"] == "te"]))
        requests = []
        for show in sorted(shows, key=lambda x: x["language"] != "te"):
            seasons = show.get("seasons", [])
            for s in seasons[-1:] + seasons[:-1][:1]:
                if (s.get("count") or 0) <= 150:
                    requests.append((show, s))
        list(pool.map(episodes, requests[:280]))
    output = json.dumps(list(items.values()), ensure_ascii=False, separators=(",", ":"))
    if os.environ["TMDB_API_KEY"] in output:
        raise SystemExit("Unsafe catalog output")
    FILE.write_text(output)
    print(len(items), "titles,", sum(bool(x.get("seasons")) for x in shows), "series indexed")


if __name__ == "__main__":
    build()

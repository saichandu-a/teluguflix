# TeluguFlix V4

[Open TeluguFlix](https://saichandu-a.github.io/teluguflix/)

A Telugu-first movie and series guide on GitHub Pages. Search in English or by a title's original spelling. Use the bookmark to save titles on the current device. Open a series for its seasons and episode links.

## Sources and availability

* The Watch page brings together 23 Telugu films matched by TMDB movie ID and 11 Telugu-dubbed uploads. Use Watch now for the embedded player or open the official YouTube link. The original YouTube entries retain their distributor-listed Telugu audio and official video IDs. Playback and regional availability are controlled by YouTube and the uploader.
* TMDB original language describes the production. It does not confirm any particular provider's audio tracks. Provider listings for India come from JustWatch via TMDB. The link on each title opens the official availability guide. Season counts come from TMDB. For seasons without episode names, numbered links lead to individual TMDB records.
* This product uses the TMDB API but is not endorsed or certified by TMDB.

## Free viewing in India

The [free provider guide](https://saichandu-a.github.io/teluguflix/#providers) includes India listings tagged free or ad-supported by JustWatch via TMDB. Filter by service and format. Some providers offer only selected episodes, editions or languages for free. Direct Prime Video and ZEE5 links open the provider's own player. Check the offer there. The Pushpa link is for the Hindi edition.

## Playback sources

Open [Watch](https://saichandu-a.github.io/teluguflix/#watch), select Watch now, then choose Sources. The speaker control switches between available Telugu and Hindi uploads. Use Discover to filter for Telugu + Hindi. The check mark shows the current upload. The YouTube IFrame API supplies elapsed time for Continue watching and version changes. Timings may differ between uploads. If the API is unavailable, playback can start from the beginning. The external link follows the selected upload. The default language is Telugu. Each quality badge describes the published upload. The embedded YouTube player determines playback resolution. Use Retry to reload the current source. If YouTube reports an unavailable or non-embeddable upload (100, 101, 150), the player tries another upload of the same film in the selected language, at most once per source. Choose another language manually when available.

The otherUploads mapping uses the primary YouTube ID as the key. Only add authorized full-length uploads for the same film. Each entry lists a YouTube ID, publisher and audio language. Verify editions and language before adding a source.

## Maintenance

Serve the repository with `python -m http.server 8000`. For local browser checks install Playwright for Python and Chrome, then run `python smoke.py`. The smoke test blocks external media requests and simulates the YouTube time API for resume checks.

The Pages workflow checks interface changes in Chrome before deployment. It publishes only index.html and tmdb-catalog.json. A scheduled refresh runs at 01:30 UTC (07:00 IST). Run the workflow manually or include `[refresh]` in a deployment commit to rebuild the catalog. Keep TMDB_API_KEY in GitHub Actions secrets. Never include credentials in public files. An incomplete catalog refresh fails before replacement.

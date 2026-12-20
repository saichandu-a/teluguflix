"""Run against the static site with Chrome on the GitHub-hosted runner."""
import json
import shutil
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

data = json.loads(Path('tmdb-catalog.json').read_text())
show = next(x for x in data if x['type'] == 'tv' and len(x.get('seasons', [])) >= 2
            and x['seasons'][1].get('count'))
movie = next(x for x in data if x.get('language') == 'te' and x['type'] == 'movie'
             and x.get('original') and x.get('providers'))
server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}/'


def smoke(browser, w, h):
    t = browser.new_page(viewport={'width': w, 'height': h})
    errors = []
    t.on('pageerror', lambda e: errors.append(str(e)))
    t.set_default_timeout(6000)
    # Test UI and URL wiring without requesting third-party ads or playing media.
    t.route('https://**/*', lambda r: r.abort())
    # Exercise the documented player time interface without using a remote stream.
    t.route('https://www.youtube.com/iframe_api',lambda r:r.fulfill(content_type='text/javascript',body='''
    window.YT={Player:class{
        constructor(frame,config){window.simulateError=code=>config.events.onError({data:code});this.time=0;setTimeout(()=>config.events.onReady({target:this}),0)}
        seekTo(seconds){this.time=seconds}
        getCurrentTime(){return this.time}
        getDuration(){return 9000}
        destroy(){}
    }};
    window.onYouTubeIframeAPIReady();
    '''))
    t.goto(base)
    t.wait_for_selector('.hero')
    def check_width():
        assert t.evaluate('document.documentElement.scrollWidth <= innerWidth'), t.url
    check_width()
    t.locator('.hero [data-play]').click()
    assert '/embed/1DIrsAOkx1c?' in t.locator('#player iframe').get_attribute('src')
    t.wait_for_selector('#seekButtons')
    t.locator('[data-seek="10"]').click()
    t.select_option('#audioPicker','Hindi')
    assert '/embed/n9UxHQ1unn8?' in t.locator('#player iframe').get_attribute('src')
    assert 'start=10' in t.locator('#player iframe').get_attribute('src')
    assert t.locator('#audioLabel').inner_text() == 'HI'
    t.select_option('#audioPicker','Telugu')
    assert t.locator('#audioLabel').inner_text() == 'TE'
    t.locator('#sourceToggle').click()
    assert t.locator('#sourceList button').count() == 3
    assert t.locator('.upload[aria-pressed=true]').count() == 1
    assert t.locator('#sourceMenu').evaluate('(el)=>el.getBoundingClientRect().right<=innerWidth && el.getBoundingClientRect().bottom<=innerHeight && el.scrollWidth<=el.clientWidth')
    t.locator('[data-upload="1"]').click()
    assert '/embed/G7haVu5g-Qw?' in t.locator('#player iframe').get_attribute('src')
    assert t.locator('#openVideo').get_attribute('href').endswith('G7haVu5g-Qw')
    assert t.locator('#sourceMenu').is_hidden()
    t.wait_for_selector('#seekButtons')
    t.locator('#sourceToggle').click()
    t.locator('[data-upload="2"]').click()
    assert 'Hindi' in t.locator('#channel').inner_text(), t.locator('#player').inner_text()
    t.locator('#retryMovie').click()
    assert '/embed/n9UxHQ1unn8?' in t.locator('#player iframe').get_attribute('src')
    t.locator('#sourceToggle').click()
    t.keyboard.press('Escape')
    assert t.locator('#sourceMenu').is_hidden() and t.locator('#player').is_visible()
    t.locator('#closeMovie').click()
    t.wait_for_function("!document.querySelector('iframe').hasAttribute('src')")
    t.locator('nav a[href="#discover"]').click()
    t.wait_for_selector('#sourceFilter')
    t.select_option('#sourceFilter','multi')
    assert t.locator('.grid .card').count()==11
    check_width()
    t.locator('nav a[href="#anime"]').click()
    t.wait_for_selector('.grid .card')
    t.locator('nav a[href="#home"]').click()
    t.wait_for_selector('.hero')
    t.locator('.shelf a[href="#watch"]').first.click()
    t.wait_for_selector('.grid .quick')
    assert t.locator('.grid .quick').count() == 34
    assert t.locator('.grid [data-play]').count() == 33
    check_width()
    t.locator('.grid [data-play="movie-148265"]').click()
    assert t.locator('#player a').get_attribute('href').endswith('qIYziJAhgP0')
    t.locator('#closeMovie').click()
    t.locator('nav a[href="#home"]').click()
    t.wait_for_selector('.hero')
    t.locator('.dot').nth(1).click()
    title = t.locator('h1').text_content()
    t.locator('.copy [data-save]').click()
    t.reload()
    t.locator('nav a[href="#saved"]').click()
    t.wait_for_selector('.grid .card')
    assert title in t.locator('.card').first.inner_text()
    t.locator('.card .save').first.click()
    t.wait_for_selector('.empty')
    t.locator('nav a[href="#home"]').click()
    t.wait_for_selector('.hero')
    t.locator('#find').click()
    t.fill('#search', movie['original'])
    t.locator(f'.grid a[href="#title/movie-{movie["id"]}"]').click()
    t.wait_for_selector('.info')
    check_width()
    if not t.locator('.info [data-play]').count():
        assert t.locator('.box a[href*="themoviedb.org"]').get_attribute('href').endswith(f'/movie/{movie["id"]}/watch?locale=IN')
    t.locator('.back').click()
    t.wait_for_selector('.grid')
    assert t.input_value('#search') == movie['original']
    t.locator('nav a[href="#series"]').click()
    t.wait_for_function("document.querySelector('h1').innerText==='TV shows'")
    t.select_option('#language', 'te')
    n = sum(x['type']=='tv' and x.get('language')=='te' for x in data)
    assert t.locator('.count').inner_text().startswith(str(n)+' ')
    t.select_option('#language', '')
    t.locator('#find').click()
    t.fill('#search', show['title'])
    t.locator(f'.card a[href="#title/tv-{show["id"]}"]').click()
    t.wait_for_selector('#season')
    check_width()
    t.select_option('#season', index=1)
    assert f'/season/{show["seasons"][1]["number"]}/' in t.locator('.episode').first.get_attribute('href')
    t.locator('nav a[href="#movies"]').click()
    t.wait_for_function("document.querySelector('h1').innerText==='Movies'")
    t.select_option('#language', 'dub')
    assert t.locator('.card').count() == 11
    t.locator('.card a').first.click()
    assert t.locator('.info .primary').get_attribute('href') == 'https://www.youtube.com/watch?v=cl_CMV2MvF4'
    t.locator('.back').click()
    t.locator('.card > a').nth(1).click()
    t.locator('.info [data-play]').click()
    assert t.locator('#player iframe').get_attribute('src').startswith('https://www.youtube-nocookie.com/embed/F-qVFqj1lq0?')
    assert t.locator('#player a').get_attribute('href').endswith('F-qVFqj1lq0')
    t.locator('#sourceToggle').click()
    assert t.locator('#sourceList button').count() == 1
    assert t.locator('#audioControl').is_hidden()
    t.locator('#closeMovie').click()
    t.wait_for_function("!document.querySelector('iframe').hasAttribute('src')")
    t.goto(base+'#title/movie-94987')
    t.wait_for_selector('.info [data-play="movie-94987"]')
    assert t.get_by_role('link',name='Watch on ZEE5').get_attribute('href').endswith('0-0-sriramarajyam')
    check_width()
    t.locator('.info [data-play]').click()
    t.wait_for_selector('#seekButtons')
    t.locator('[data-seek="10"]').click()
    t.evaluate('window.simulateError(101)')
    assert '/embed/Seg-m3uUqnk?' in t.locator('#player iframe').get_attribute('src')
    assert 'start=10' in t.locator('#player iframe').get_attribute('src')
    t.evaluate('window.simulateError(150)')
    assert t.locator('#openVideo').get_attribute('href').endswith('Seg-m3uUqnk')
    assert 'YouTube' in t.locator('#channel').text_content()
    t.select_option('#audioPicker','Hindi')
    t.evaluate('window.simulateError(100)')
    assert t.locator('#openVideo').get_attribute('href').endswith('Kj-F4wVyL8s')
    assert t.locator('#audioLabel').inner_text()=='HI'
    t.locator('#closeMovie').click()
    t.goto(base+'#watch')
    t.locator('.watchLinks [href="#providers"]').click()
    t.wait_for_selector('#service')
    assert t.locator('.providerPicks a[href^="https://www.zee5.com/movies/details/"]').count()==5
    check_width()
    def services(x):
        p=x.get('providers') or {}
        return set(p.get('ads',[])+p.get('free',[]))
    listings=[x for x in data if services(x)]
    assert t.locator('.count').inner_text().startswith(str(len(listings))+' ')
    if listings:
        service=sorted(services(listings[0]))[0]
        t.select_option('#service',service)
        t.select_option('#kind','movie')
        count=sum(x['type']=='movie' and service in services(x) for x in listings)
        assert t.locator('.count').inner_text().startswith(str(count)+' ')
    if any(x['type']=='movie' and x['id']==690957 for x in data):
        t.goto(base+'#title/movie-690957')
        prime=t.get_by_role('link',name='Watch on Prime Video · Hindi',exact=True)
        assert '0PCNR8B8EB3051VAMKZ4JOKOM9' in prime.get_attribute('href')
        check_width()
    if any(x['type']=='movie' and x['id']==1505644 for x in data):
        t.goto(base+'#title/movie-1505644')
        t.wait_for_function("document.querySelector('.info h1')?.textContent==='ENE Repeat'")
        netflix = t.get_by_role('link', name='Watch on Netflix', exact=True)
        assert netflix.get_attribute('href') == 'https://www.netflix.com/in/title/83303747'
        assert t.locator('.info [data-play]').count() == 0
        assert 'Telugu, Hindi' in t.locator('.info .box').inner_text()
        check_width()
    assert not errors, errors
    t.close()
    print('Passed', w, h, flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'))
    for size in [(1366, 850), (390, 844), (320, 640), (768, 1024), (844, 390)]:
        smoke(browser, *size)
    browser.close()
server.shutdown()

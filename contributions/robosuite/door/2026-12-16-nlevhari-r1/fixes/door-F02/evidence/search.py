"""Read-only issue and pull request search across all states."""
from urllib.parse import urlencode
from urllib.request import urlopen
import json, time
for repo, terms in [('ARISE-Initiative/robosuite',['door','latch','inertia','drag']),
                    ('google-deepmind/mujoco',['door inertia','latch','fluid inertia','fullinertia'])]:
    for term in terms:
        q = f'repo:{repo} is:pr {term} in:title,body'
        url = 'https://api.github.com/search/issues?' + urlencode(dict(q=q, per_page=100))
        try:
            r = json.load(urlopen(url, timeout=20))
            print(json.dumps([q, url, r['total_count'], [[i['html_url'], i['title']] for i in r['items']]]),flush=True)
        except Exception as e:
            print(q, e, flush=True)
        time.sleep(2)

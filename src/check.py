"""Check static output with python3 -B src/check.py."""
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from xml.etree import ElementTree as ET
from build import BASE, PAGES, ROOT, alternates, route

class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags=[]
        self.text=(ROOT/path.strip('/')/'index.html').read_text(encoding='utf8')
        self.feed(self.text)
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
    def values(self,tag,key,**filters):
        return [a[key] for t,a in self.tags if t==tag and key in a and filters.items()<=a.items()]

sitemap=ET.parse(ROOT/'sitemap.xml')
locations=sitemap.findall('.//{*}loc')
pages={route(k,i):k for k,data in PAGES.items() for i in range(2) if data[i]}
expected={BASE+p for p,k in pages.items() if k!='blog'}
assert len(locations)==len(expected) and {e.text for e in locations}==expected
for entry in sitemap.getroot():
    assert {e.get('hreflang'):e.get('href') for e in entry[1:]}==alternates(pages[urlsplit(entry[0].text).path])

titles=set()
links={}
for path,key in pages.items():
    doc=Document(path)
    url=BASE+path
    assert doc.values('link','href',rel='canonical')==[url],path
    assert doc.values('meta','content',property='og:url')==[url],path
    assert ('noindex' in doc.values('meta','content',name='robots')[0])==(key=='blog'),path
    assert len([t for t,a in doc.tags if t=='h1'])==1,path
    assert {a['hreflang']:a['href'] for t,a in doc.tags if t=='link' and a.get('rel')=='alternate'}==alternates(key),path
    title=doc.values('meta','content',property='og:title')[0]
    assert title not in titles
    titles.add(title)
    graph=json.loads(doc.text.split('application/ld+json">')[1].split('</script>')[0])['@graph']
    assert graph[1]['url']==url and graph[1]['name']==title,path
    if key=='faq':
        assert len(graph[1]['mainEntity'])==doc.text.count('<summary>')
        for q in graph[1]['mainEntity']:
            assert q['name'] in doc.text and q['acceptedAnswer']['text'] in doc.text
    assert ('id="contactForm"' in doc.text)==(key=='contact')
    links[path]=set()
    for tag,a in doc.tags:
        dest=a.get('href') or a.get('src')
        if not dest:
            continue
        target=urlsplit(urljoin(url,dest))
        if target.hostname!='esnayiibrahimli.com':
            continue
        if target.path in pages:
            if tag=='a':
                links[path].add(target.path)
        else:
            assert (ROOT/target.path.lstrip('/')).is_file(),(path,dest)
seen=set()
todo={'/'}
while todo:
    p=todo.pop()
    seen.add(p)
    todo.update(links[p]-seen)
assert seen==set(pages),set(pages)-seen
print(len(seen),'reachable pages,',len(locations),'sitemap URLs, metadata and local links OK')

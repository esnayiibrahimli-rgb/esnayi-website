"""Generate static pages from src/templates. Run python3 src/build.py before committing."""
from pathlib import Path
from html import escape, unescape
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://esnayiibrahimli.com'
# Slugs, page titles and summaries follow the same language order.
PAGES = {
 'home': ('ana-sayfa','home','Berlin’de Türkçe Online Terapi','Online Therapy in Turkish | Berlin','',''),
 'about': ('hakkimda','about','Hakkımda','About me',
           'Klinik psikolog Esnayi İbrahimli Şüküroğlu’nun eğitimi, klinik deneyimi, psikoterapi yaklaşımı ve gönüllü çalışmaları.',
           'Learn about Esnayi İbrahimli Şüküroğlu’s clinical experience, psychology training, therapeutic approach and volunteer work.'),
 'online': ('online-terapi','online-therapy','Türkçe online terapi nasıl işliyor?','How online therapy in Turkish works',
            'Online terapi görüşmelerinin nasıl yapıldığını, ilk görüşmede nelerin ele alındığını ve farklı saat dilimlerinde seansların nasıl planlandığını öğrenin.',
            'Find out how online video sessions work, what to expect at the first meeting and how appointments are scheduled across time zones.'),
 'areas': ('calisma-alanlarim','areas','Çalışma alanlarım','Areas of practice',
           'Kaygı, duygudurum, ilişki örüntüleri, göç, kayıp ve kimlik gibi bireysel terapi görüşmelerinde ele aldığım konular.',
           'Explore the themes I work with in individual therapy, including anxiety, mood, relationships, migration, loss and identity.'),
 'services': ('hizmetler','services','Terapi, süpervizyon ve kurumsal danışmanlık','Therapy, supervision and consulting',
              'Yetişkinler için Türkçe online bireysel terapi, meslektaşlar için süpervizyon ve kurumlara yönelik danışmanlık ve atölyeler.',
              'Explore online individual therapy in Turkish for adults, supervision for clinicians and workshops and consulting for organizations.'),
 'contact': ('iletisim','contact','İletişim ve randevu talebi','Contact and session requests',
             'Online terapi randevusu talep etmek veya hizmetlerle ilgili soru sormak için başvuru formu, e-posta ve WhatsApp iletişim seçenekleri.',
             'Request an online appointment or ask about services using the contact form, email or WhatsApp.'),
 'blog': ('blog','blog','Yazılar','Articles','Ruh sağlığı ve terapi süreci üzerine yazılar.','Articles on mental health and therapy.'),
 'privacy': ('kvkk',None,'KVKK Aydınlatma Metni',None,'Kişisel verilerin işlenmesi, saklanması ve haklarınız hakkında bilgiler.',None),
 'legal': ('impressum',None,'Impressum',None,'Site sahibi, mesleki unvan ve iletişim bilgileri.',None),
 'faq': ('sik-sorulan-sorular','faq','Sık sorulan sorular','Frequently asked questions',
         'Türkçe online terapi, ilk görüşme, seans sıklığı, saat farkı ve randevu talebi hakkında sık sorulan sorular.',
         'Answers about online therapy in Turkish, the first meeting, scheduling across time zones and requesting a session.'),
 'supervision': ('supervizyon','supervision','Süpervizyon desteği','Clinical supervision',
                 'Meslektaşlara yönelik vaka değerlendirmesi ve mesleki gelişim odaklı süpervizyon görüşmeleri hakkında bilgi alın.',
                 'Find out about supervision for clinicians focused on case review and professional development.'),
 'individual': ('bireysel-terapi','individual-therapy','Yetişkinler için bireysel terapi','Individual therapy for adults',
                'Berlin merkezli klinik psikolog Esnayi İbrahimli Şüküroğlu ile Türkçe online bireysel terapi ve ilk görüşme hakkında bilgi alın.',
                'Learn about individual online therapy in Turkish for adults and the first appointment with Berlin-based clinical psychologist Esnayi İbrahimli Şüküroğlu.'),
 'corporate': ('kurumsal-danismanlik','corporate-consulting','Kurumsal danışmanlık ve atölyeler','Corporate consulting and workshops',
               'Kurumlar için ruh sağlığı farkındalığı, stres yönetimi ve iletişim konularında danışmanlık ve atölye talepleri.',
               'Request consulting or a workshop for your organization on mental health awareness, stress management or communication.')
}
SERVICES = ['supervision','individual','corporate']
LANG = ['tr','en']
def route(key, lang):
    slug = PAGES[key][lang]
    if not slug:
        return route(key, 0)
    return ('/en/' if lang else '/') + (slug+'/' if key!='home' else '')

def alternates(key):
    if not PAGES[key][1]:
        return {}
    return {'tr':BASE+route(key,0),'en':BASE+route(key,1),'x-default':BASE+route(key,0)}

def write(path, content):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(content, encoding='utf8')

def render(lang):
    def t(tr,en):
        return en if lang else tr
    source = (ROOT/'src/templates'/f'{LANG[lang]}.html').read_text(encoding='utf8')
    source = re.sub(r'((?:href|src)=")(?:\.\./)?(assets/|favicon.ico)',r'\1/\2',source)
    source = source.replace('?v=20261220','?v=studio2')
    header, rest = source.split('<main id="content">')
    body, footer = rest.split('</main>')
    sections = {m[1]:m[0] for m in re.finditer(r'<section [^>]*id="([^"]+)".*?</section>',body,re.S)}
    graph = json.loads(header.split('application/ld+json">')[1].split('</script>')[0])['@graph']
    website, profile, person = graph
    ref = {'@id':person['@id']}
    routes = {slug:route(k,lang) for k,v in PAGES.items() if (slug:=v[lang]) in sections}
    if not lang:
        routes['etkinlikler']='/hizmetler/#etkinlikler'
    assert set(sections) <= set(routes)
    def section(k):
        return sections[PAGES[k][lang]]

    cards = re.findall(r'<div class="service-card">.*?<img [^>]*src="([^"]+)".*?<h2>(.*?)</h2>\s*<p>(.*?)</p>\s*(<a .*?</a>)',section('services'),re.S)
    assert len(cards)==3
    points = re.findall(r'<h2>.*?</h2>\s*<p>(.*?)</p>',section('online').split('class="online-points"',1)[1])
    assert len(points)==4
    faq = [
        (t('Online terapi hangi dilde ve kimler için?','Who is online therapy for and what language is used?'),re.search(r'<p class="lead">(.*?)</p>',section('home'))[1]),
        (t('Görüşmeler nasıl gerçekleşiyor?','How do sessions take place?'),points[0]),
        (t('İlk görüşmede ne konuşulur ve seans sıklığı nasıl belirlenir?','What happens in the first meeting and how often will we meet?'),points[2]),
        (t('Başka bir saat diliminde yaşıyorsam nasıl randevu alabilirim?','What if I live in another time zone?'),points[1]),
        (t('Görüşmeler gizli mi?','Are the sessions confidential?'),points[3]),
        (t('Nasıl randevu talep edebilirim?','How can I request an appointment?'),
         t('İletişim sayfasındaki formu kullanabilir, e-posta gönderebilir veya WhatsApp üzerinden yazabilirsiniz.',
           'Use the form on the contact page, send an email or write on WhatsApp.'))
    ]
    def link(k):
        return f'<a class="btn-ghost" href="{route(k,lang)}">{PAGES[k][2+lang]} →</a>'
    for i,k in enumerate(SERVICES):
        person['makesOffer'][[1,0,2][i]]['itemOffered'].update({'url':BASE+route(k,lang),'@id':BASE+route(k,lang)+'#service'})
    for k,data in PAGES.items():
        slug=data[lang]
        if not slug:
            continue
        path=route(k,lang)
        url=BASE+path
        label=data[2+lang]
        title=label+' | '+person['name']
        desc=data[4+lang] or profile['description']
        page={'@id':url+'#page','@type':{'home':'ProfilePage','about':'ProfilePage','contact':'ContactPage','faq':'FAQPage','services':'CollectionPage'}.get(k,'WebPage'),
              'url':url,'name':title,'description':desc,'inLanguage':LANG[lang],'isPartOf':{'@id':website['@id']},'about':ref}
        nodes=[website,page,person]
        if k in ('home','about'):
            page['mainEntity']=ref
        if k!='home':
            page['breadcrumb']={'@type':'BreadcrumbList','itemListElement':[
                {'@type':'ListItem','position':1,'name':t('Ana Sayfa','Home'),'item':BASE+route('home',lang)},
                {'@type':'ListItem','position':2,'name':label,'item':url}]}
        if slug in sections:
            content=section(k)
            if k!='home':
                content=content.replace('page-section"', 'page-section active"',1)
                if k in ('legal','privacy'):
                    content=content.replace('<span class="eyebrow">','<h1 class="eyebrow">',1).replace('</span>','</h1>',1)
                else:
                    content=content.replace('<h2','<h1',1).replace('</h2>','</h1>',1)
            if k=='services':
                for service,(_,name,_,_) in zip(SERVICES,cards):
                    content=content.replace(f'<h2>{name}</h2>',f'<h2><a href="{route(service,lang)}">{name}</a></h2>')
                page['mainEntity']={'@type':'ItemList','itemListElement':[
                    {'@type':'ListItem','position':i+1,'url':BASE+route(service,lang),'name':unescape(cards[i][1])}
                    for i,service in enumerate(SERVICES)]}
            if k=='online':
                content=content.replace('</section>',f'<div class="wrap shortcuts">{link("faq")}</div></section>')
        else:
            content=f'<section class="page-section active answer-page" id="{slug}"><div class="wrap"><h1>{label}</h1>'
            if k=='faq':
                page['mainEntity']=[]
                for q,a in faq:
                    content+=f'\n<details><summary>{q}</summary><p>{a}</p></details>'
                    page['mainEntity'].append({'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':unescape(a)}})
                content+=f'<div class="shortcuts">{link("online")}{link("contact")}</div>'
            else:
                img,name,summary,cta=cards[SERVICES.index(k)]
                service={'@id':url+'#service','@type':'Service','name':unescape(name),'description':unescape(summary),'provider':ref,'url':url,'image':BASE+img}
                page['mainEntity']={'@id':service['@id']}
                nodes.append(service)
                content+=f'<p>{summary}</p><img src="{img}" alt="" fetchpriority="high">'
                if k=='individual':
                    content+=f'<p>{faq[0][1]}</p><h2>{faq[2][0]}</h2><p>{points[2]}</p>{link("areas")}'
                elif k=='supervision':
                    content+=t('<h2>Süpervizyon talebinde neler paylaşabilirim?</h2><p>Mesleki deneyiminizi, üzerinde çalışmak istediğiniz konuyu ve görüşmeden beklentinizi kısaca yazabilirsiniz. Danışanların adlarını, dosyalarını veya kişilerin tanınmasına yol açabilecek ayrıntıları e-postaya eklemeyin.</p>',
                               '<h2>What should I include in a supervision request?</h2><p>Briefly describe your professional background, the topic you want to explore and what you hope to gain from supervision. Leave out client names, records and identifying details.</p>')
                else:
                    content+=t('<h2>Atölye için nasıl teklif isteyebilirim?</h2><p>Ekibiniz için öncelikli konuyu, yaklaşık katılımcı sayısını ve düşündüğünüz tarih aralığını yazabilirsiniz. Örneğin, ekip içi iletişime odaklanan bir atölye için kimlerin katılacağını ve hangi konuların ele alınmasını istediğinizi belirtebilirsiniz.</p>',
                               '<h2>How can I request a workshop proposal?</h2><p>Share the topic your team wants to explore, the approximate group size and a preferred date range. For a workshop on team communication, for example, describe who will attend and what you would like the session to cover.</p>')
                content+='<div>'+cta.replace('btn-ghost','btn-primary')+'</div><div class="shortcuts">'+link('services')+link('contact')+'</div>'
            content+='</div></section>'
        head=header
        head=re.sub(r'<title>.*?</title>',f'<title>{escape(title)}</title>',head)
        for tag,value in [('description',desc),('og:title',title),('twitter:title',title),('twitter:description',desc),('og:description',desc),('og:url',url)]:
            head=re.sub(r'((?:name|property)="'+tag+r'" content=")[^"]*"',lambda m:m[1]+escape(value)+'"',head)
        head=re.sub(r'<link rel="canonical".*?>',f'<link rel="canonical" href="{url}">',head)
        alt='\n'.join(f'<link rel="alternate" hreflang="{code}" href="{href}">' for code,href in alternates(k).items())
        head=re.sub(r'(<link rel="alternate"[^>]+>\s*)+',alt+'\n',head)
        head=re.sub(r'(<script type="application/ld\+json">).*?</script>',
                    lambda m:m[1]+json.dumps({'@context':'https://schema.org','@graph':nodes},ensure_ascii=False,indent=2)+'</script>',head,flags=re.S)
        head=re.sub(r'href="[^"]+" class="topbar-item language"',f'href="{route(k,1-lang) if data[1] else "/en/"}" class="topbar-item language"',head)
        if k=='home':
            head=head.replace('</head>',f'<script type="application/json" id="legacy-routes">{json.dumps(routes)}</script>\n</head>')
        if k=='blog':
            head=head.replace('index, follow,','noindex, follow,')
        tail=footer.replace('<a href="#blog">',f'<a href="{route("faq",lang)}">{PAGES["faq"][2+lang]}</a>\n      <a href="#blog">')
        if k!='contact':
            head=re.sub(r'<script src="https://challenges.cloudflare.com/.*?</script>','',head)
            tail=tail.split('  /* ---------- contact form')[0]+'</script>\n</body>\n</html>\n'
        doc=head+'<main id="content" tabindex="-1">\n'+content+'\n</main>'+tail
        for anchor,destination in routes.items():
            doc=doc.replace(f'href="#{anchor}"',f'href="{destination}"')
        doc=doc.replace('/#kvkk','/kvkk/').replace('/#impressum','/impressum/')
        doc=doc.replace(f'<a href="{path}"',f'<a aria-current="page" href="{path}"')
        assert doc.count('<h1')==1 and doc.count('rel="canonical"')==1 and doc.count('page-section active')==1, path
        write(ROOT/path.strip('/')/'index.html',doc)

def sitemap():
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'
    html='http://www.w3.org/1999/xhtml'
    ET.register_namespace('xhtml',html)
    root=ET.Element('urlset',xmlns=ns)
    for k,data in PAGES.items():
        if k=='blog':
            continue
        for lang in range(2):
            if not data[lang]:
                continue
            node=ET.SubElement(root,'url')
            ET.SubElement(node,'loc').text=BASE+route(k,lang)
            for code,url in alternates(k).items():
                ET.SubElement(node,'{'+html+'}link',rel='alternate',hreflang=code,href=url)
    ET.indent(root)
    write(ROOT/'sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(root,encoding='unicode')+'\n')

if __name__=='__main__':
    render(0)
    render(1)
    sitemap()

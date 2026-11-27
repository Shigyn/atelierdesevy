# L'atelier de Sevy : genere les pages SEO a partir de index.html (en-tete, pied et sections reutilises),
# plus sitemap.xml, robots.txt et 404.html.
# Usage : python -I pages-seo.py   (relancer apres toute modification de index.html)
import io, json, os, re

ICI = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://shigyn.github.io/atelierdesevy/'
DOSSIER = '/atelierdesevy/'     # chemin du site sur GitHub Pages (pour la page 404)
APERCU = True                   # False a la mise en ligne : robots.txt ouvert

# Ancres de l'accueil qui deviennent des pages dediees
MENU = {'#creations': 'creations/', '#boutique': 'boutique/', '#sur-commande': 'sur-commande/'}
# Ancres qui restent sur l'accueil (depuis une sous-page : ../#ancre)
ANCRES_ACCUEIL = ('#atelier', '#contact')
ETIQUETTE = 'sur-titre'
CTA = '<a class="bouton bouton-plein" href="tel:+33667681048">Appeler : 06 67 68 10 48</a>'
BOUTON_404 = 'bouton bouton-plein'

FAQ_CREATIONS = [
    ('Que crée L’atelier de Sevy ?', 'Des suspensions murales en bois flotté et coquillages, des luminaires en bois brut, des attrape-rêves en macramé, des porte-bijoux et porte-manteaux, des petits cadres avec des personnages en galets, et des kits créatifs à faire soi-même.'),
    ('Combien coûtent les créations ?', 'Les petits cadres commencent à 10 €, les suspensions murales vont de 30 à 60 €, et les luminaires commencent à 120 €. Chaque pièce étant unique, le prix dépend de sa taille et de son travail.'),
    ('D’où viennent les matériaux ?', 'Le bois flotté, les coquillages et les galets sont ramassés par Séverine au fil de ses balades sur les plages de la région, puis assemblés à la main avec de la corde naturelle.'),
]
FAQ_BOUTIQUE = [
    ('Où se trouve la boutique L’Âme des Mains ?', 'Au 6 rue Émile Zola, à Coursan (11110), à quelques minutes de Narbonne.'),
    ('Quels sont les horaires ?', 'La boutique est ouverte de 10 h à 18 h. En cas de doute, appelez le 06 67 68 10 48 avant de passer.'),
    ('Que trouve-t-on à la boutique ?', 'Les créations de Séverine et celles d’autres artisans de la région : uniquement du fait main, rien de fabriqué en série. Idéal pour un cadeau unique.'),
]
FAQ_COMMANDE = [
    ('Peut-on commander une création personnalisée ?', 'Oui. Il suffit d’un message ou d’un appel au 06 67 68 10 48 : dites ce que vous imaginez, pour quelle pièce, avec une taille ou des couleurs si besoin. Séverine vous propose une création et son prix.'),
    ('Peut-on commander des kits créatifs pour un anniversaire ?', 'Oui, des kits à faire soi-même sont proposés pour les enfants ou pour un événement : anniversaire, atelier, fête de famille.'),
    ('Deux pièces peuvent-elles être identiques ?', 'Non : le bois flotté et les coquillages ont chacun leur forme. Une commande s’inspire d’un modèle, mais le résultat est toujours une pièce unique.'),
]

PAGES = [
    dict(chemin='creations/', titre='Décoration en bois flotté et coquillages faite main | L’atelier de Sevy, Coursan',
         description='Suspensions murales en coquillages, luminaires en bois flotté, macramé, cadres en galets : créations uniques faites main à Coursan, près de Narbonne. Dès 10 €.',
         sur='Les créations', h1='Décoration en bois flotté et coquillages, faite main',
         intro='Suspensions, luminaires, macramé, cadres : des pièces uniques, façonnées à la main avec des trésors ramassés sur les plages de la région.',
         blocs=[('section', 'creations', None)], faq=FAQ_CREATIONS, fil='Créations'),
    dict(chemin='boutique/', titre='L’Âme des Mains, boutique de créateurs à Coursan | L’atelier de Sevy',
         description='Boutique de créateurs à Coursan, 6 rue Émile Zola : les créations en bois flotté et coquillages de L’atelier de Sevy et d’autres artisans de la région. Ouverte de 10 h à 18 h.',
         sur='La boutique', h1='L’Âme des Mains, boutique de créateurs à Coursan',
         intro='Du fait main, rien que du fait main : les créations de Séverine et d’artisans de la région, au 6 rue Émile Zola.',
         blocs=[('section', 'boutique', None), ('section', 'contact', None)], faq=FAQ_BOUTIQUE, fil='La boutique'),
    dict(chemin='sur-commande/', titre='Création en bois flotté sur commande : suspension, luminaire, cadre | L’atelier de Sevy',
         description='Suspension murale, luminaire en bois flotté, cadre aux prénoms de la famille ou kits créatifs : Séverine crée sur commande à Coursan (Aude). Un message suffit.',
         sur='Sur commande', h1='Votre création en bois flotté, sur commande',
         intro='Une idée, une pièce de la maison, des couleurs : Séverine imagine la création avec vous.',
         blocs=[('section', 'sur-commande', None), ('section', 'creations', None), ('section', 'contact', None)], faq=FAQ_COMMANDE, fil='Sur commande'),
]

NL = '\n'

# ------------------------------------------------------------------ outils
def element(html, tag, ident):
    m = re.search(r'<%s\b[^>]*\bid="%s"[^>]*>' % (tag, re.escape(ident)), html)
    if not m:
        raise SystemExit('introuvable : %s#%s' % (tag, ident))
    pos, prof = m.end(), 1
    motif = re.compile(r'<(/?)%s\b' % tag)
    while prof:
        n = motif.search(html, pos)
        prof += -1 if n.group(1) else 1
        pos = n.end()
    return html[m.start():html.index('>', pos) + 1]

def pages_cibles():
    return set(v.split('#')[0] for v in MENU.values())

def reecrire_liens(bloc, prefixe):
    """Ancres devenues pages -> prefixe + page ; pages deja relatives -> prefixe + page ; ancres de l'accueil -> prefixe + ancre."""
    for ancre, page in MENU.items():
        bloc = bloc.replace('href="%s"' % ancre, 'href="%s%s"' % (prefixe, page))
    if prefixe:
        for page in pages_cibles():
            bloc = re.sub(r'href="(?!\.\./|https?:)%s' % re.escape(page), 'href="%s%s' % (prefixe, page), bloc)
        for ancre in ANCRES_ACCUEIL:
            bloc = bloc.replace('href="%s"' % ancre, 'href="%s%s"' % (prefixe, ancre))
        bloc = bloc.replace('href="#haut"', 'href="%s"' % prefixe)
    return bloc

def faq_html(faq):
    items = (NL + '      ').join('<details class="revele"><summary>%s</summary><p>%s</p></details>' % (q, a) for q, a in faq)
    return ('  <section class="faq">' + NL + '    <h2 class="faq-titre revele">Questions fréquentes</h2>' + NL
            + '    <div class="faq-liste">' + NL + '      ' + items + NL + '    </div>' + NL + '  </section>')

def jsonld(o):
    return '<script type="application/ld+json">%s</script>' % json.dumps(o, ensure_ascii=False)

def ecrire(chemin, texte):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    io.open(chemin, 'w', encoding='utf-8', newline='').write(texte)

# ------------------------------------------------------------------ accueil
src = io.open(os.path.join(ICI, 'index.html'), encoding='utf-8').read()
tete = src[src.index('<header class="tete"'):src.index('</header>') + 9]
accueil = src.replace(tete, reecrire_liens(tete, ''))
if 'rel="canonical"' not in accueil:
    accueil = accueil.replace('<meta name="description"', '<link rel="canonical" href="%s">' % SITE + NL + '<meta name="description"', 1)
ecrire(os.path.join(ICI, 'index.html'), accueil)
src = accueil

head = src[:src.index('</head>')]
head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', head, flags=re.S)
head = re.sub(r'<link rel="canonical" href="[^"]*">\n?', '', head)
corps_debut = src[src.index('<body>'):src.index('<main id="haut">')]
corps_fin = src[src.index('</main>'):]

def entete_page(titre, description, canonical, prefixe_css):
    h = head
    h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % titre, h)
    h = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % description, h)
    h = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % titre, h)
    h = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % description, h)
    if canonical:
        h = h.replace('<meta name="description"', '<link rel="canonical" href="%s">' % canonical + NL + '<meta name="description"', 1)
    return re.sub(r'href="style\.css', 'href="%sstyle.css' % prefixe_css, h)

# ------------------------------------------------------------------ sous-pages
for p in PAGES:
    r = '../'
    h = entete_page(p['titre'], p['description'], SITE + p['chemin'], r)
    ld = [
        {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Accueil', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': p['fil'], 'item': SITE + p['chemin']}]},
        {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in p['faq']]},
    ]
    h += NL.join(jsonld(o) for o in ld) + NL

    debut = reecrire_liens(corps_debut, r)
    actuelle = 'href="%s%s"' % (r, p['chemin'])
    debut = debut.replace(actuelle, actuelle + ' aria-current="page"', 1)

    blocs = []
    for tag, ident, enveloppe in p['blocs']:
        b = element(src, tag, ident)
        b = ('  <section class="%s">' % enveloppe + NL + '    ' + b + NL + '  </section>') if enveloppe else '  ' + b
        blocs.append(reecrire_liens(b, r))

    entete = ('  <nav class="ariane" aria-label="Fil d’Ariane"><a href="%s">Accueil</a><span aria-current="page">%s</span></nav>' % (r, p['fil']) + NL
              + '  <header class="page-entete">' + NL
              + '    <p class="%s">%s</p>' % (ETIQUETTE, p['sur']) + NL
              + '    <h1>%s</h1>' % p['h1'] + NL
              + '    <p>%s</p>' % p['intro'] + NL
              + '    ' + CTA + NL + '  </header>')
    fin = corps_fin.replace('src="app.js', 'src="%sapp.js' % r)
    blocs = [b.replace('src="photos/', 'src="%sphotos/' % r) for b in blocs]
    html = (h + '</head>' + NL + debut + '<main id="haut">' + NL + entete + NL + NL
            + (NL + NL).join(blocs) + NL + NL + faq_html(p['faq']) + NL + fin)
    ecrire(os.path.join(ICI, p['chemin'], 'index.html'), html)

# ------------------------------------------------------------------ sitemap, robots, 404
urls = [SITE] + [SITE + p['chemin'] for p in PAGES]
ecrire(os.path.join(ICI, 'sitemap.xml'),
       '<?xml version="1.0" encoding="UTF-8"?>' + NL + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + NL
       + NL.join('  <url><loc>%s</loc></url>' % u for u in urls) + NL + '</urlset>' + NL)

robots = ('# Apercu : site cache aux moteurs. A la mise en ligne, mettre APERCU = False dans pages-seo.py.' + NL
          + 'User-agent: *' + NL + 'Disallow: /' + NL) if APERCU else ('User-agent: *' + NL + 'Allow: /' + NL)
ecrire(os.path.join(ICI, 'robots.txt'), robots + NL + 'Sitemap: %ssitemap.xml' % SITE + NL)

h404 = entete_page('Page introuvable | ' + re.search(r'<title>(.*?)</title>', head).group(1).split(' : ')[0],
                   'Cette page n’existe pas ou a changé d’adresse.', None, DOSSIER)
if '<meta name="robots"' not in h404:
    h404 = h404.replace('<title>', '<meta name="robots" content="noindex">' + NL + '<title>', 1)
debut404 = reecrire_liens(corps_debut, DOSSIER)
html404 = (h404 + '</head>' + NL + debut404 + '<main id="haut">' + NL
           + '  <header class="page-entete page-404">' + NL
           + '    <p class="%s">Erreur 404</p>' % ETIQUETTE + NL
           + '    <h1>Cette page n’existe pas</h1>' + NL
           + '    <p>Le lien est peut-être ancien, ou la page a changé d’adresse.</p>' + NL
           + '    <a class="%s" href="%s">Revenir à l’accueil</a>' % (BOUTON_404, DOSSIER) + NL
           + '  </header>' + NL + corps_fin.replace('src="app.js', 'src="%sapp.js' % DOSSIER))
ecrire(os.path.join(ICI, '404.html'), html404)
print('%d pages + accueil, sitemap.xml, robots.txt, 404.html' % len(PAGES))

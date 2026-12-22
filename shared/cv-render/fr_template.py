"""Strict French CV source-to-HTML adapter for the approved single-column design."""
import base64
import html
from pathlib import Path
import re

HEADINGS = ('Nom et titre', 'Résumé professionnel', 'Coordonnées', 'Éducation',
            'Expérience', 'Compétences', 'Langues', 'Intérêts')


def clean(text):
    return re.sub(r'\*\*(.*?)\*\*', r'\1', text).strip()


def lines(text):
    return [clean(x) for x in text.splitlines() if x.strip()]


def paragraph(text, cls=''):
    return f'<p class="{cls}">{html.escape(clean(text))}</p>'


def section(title, body):
    return f'<section><h2>{title}</h2>{body}</section>'


def build(source, stylesheet, pages=1):
    source = re.sub(r'<!--.*?-->', '', source, flags=re.S).strip()
    if '\u2014' in source:
        raise ValueError('French CV source contains an em dash')
    matches = re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', source, re.M | re.S)
    if [heading for heading, _ in matches] != list(HEADINGS):
        raise ValueError('Expected exactly these French CV sections in order: ' + ', '.join(HEADINGS))
    if not re.fullmatch(r'# [^\n]+\s*', source.split('## ', 1)[0]):
        raise ValueError('Expected one document title before the sections')
    sections = dict(matches)
    if any(not value.strip() for value in sections.values()):
        raise ValueError('French CV sections must not be empty')
    identity = lines(sections['Nom et titre'])
    contacts = lines(sections['Coordonnées'])
    education = [lines(x) for x in re.split(r'\n\s*\n', sections['Éducation'].strip())]
    if len(identity) != 2 or any(len(x) != 3 for x in education):
        raise ValueError('Identity needs name/title; each education block needs degree/institution/dates')
    entries = []
    experience = sections['Expérience'].strip()
    if not experience.startswith('### '):
        raise ValueError('Each experience must start with ### dates')
    for date, body in re.findall(r'^### ([^\n]+)\n(.*?)(?=^### |\Z)', experience, re.M | re.S):
        fields = lines(body)
        if len(fields) != 4:
            raise ValueError('Each experience needs organisation, role, one description line and one skills line')
        entries.append((date, *fields))
    if not entries:
        raise ValueError('At least one experience is required')
    skills = lines(sections['Compétences'])
    units = identity + contacts + [clean(sections['Résumé professionnel'])]
    units += [field for block in education for field in block] + skills
    units += [clean(sections['Langues']), clean(sections['Intérêts'])]
    units += [field for entry in entries for field in entry]
    # The portrait is optional: a French CV customarily carries one, but the
    # header renders without it when assets/portrait.png is absent.
    portrait = Path(__file__).with_name('assets') / 'portrait.png'
    image = ''
    if portrait.is_file():
        encoded = base64.b64encode(portrait.read_bytes()).decode('ascii')
        image = f'<img src="data:image/png;base64,{encoded}" alt="">'
    header = f'<header>{image}<div><h1>{html.escape(identity[0])}</h1>{paragraph(identity[1], "subtitle")}</div></header>'
    contact = '<div class="contacts">' + section('Coordonnées', ''.join(paragraph(x) for x in contacts)) + '</div>'
    exp = section('Expérience professionnelle', ''.join(
        '<article>' + paragraph(role, 'role') + paragraph(org + ' | ' + date, 'meta')
        + paragraph(description) + paragraph(skill, 'skills') + '</article>'
        for date, org, role, description, skill in entries))
    edu = '<div class="education">' + section('Formation', ''.join(
        '<article>' + paragraph(degree, 'degree') + paragraph(institution) + paragraph(date, 'date') + '</article>'
        for degree, institution, date in education)) + '</div>'
    body = header + contact + section('Profil', paragraph(sections['Résumé professionnel'])) + exp + edu
    body += section('Compétences', ''.join(paragraph(x) for x in skills))
    body += section('Langues', paragraph(sections['Langues'])) + section('Intérêts', paragraph(sections['Intérêts']))
    document = '<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>CV</title><style>' + stylesheet + '</style></head><body class="single' + (' multi' if pages > 1 else '') + '"><div class="page">' + body + '</div></body></html>'
    return document, units


def validate_pdf(path, units, pages=1):
    from pypdf import PdfReader
    reader = PdfReader(path)
    if len(reader.pages) != pages:
        raise ValueError(f'French CV must fit {pages} page(s); got {len(reader.pages)}. Adjust the source.')
    text = '\n'.join(p.extract_text() or '' for p in reader.pages)
    normalize = lambda s: ' '.join(s.split()).casefold()
    missing = [unit for unit in units if normalize(unit) not in normalize(text)]
    if '\ufffd' in text or missing:
        raise ValueError(f'French PDF text check failed: {len(missing)} source units missing; broken Unicode={chr(0xfffd) in text}')

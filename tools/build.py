#!/usr/bin/env python3
"""Сайтты құрастыру: src/ + data/ -> site/

Іске қосу:  python3 tools/build.py
Нәтиже:     site/index.html және site/files/<trip>/ ішіндегі GPX, KML, CSV файлдары.
GitHub Actions бұл скриптті әр push кезінде өзі іске қосады.
"""
import csv, html, io, json, os, shutil, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, DATA, OUT = (os.path.join(ROOT, p) for p in ("src", "data", "site"))

CATS = {'city': 'Қала, ауыл', 'arch': 'Археология', 'hist': 'Тарихи нысан', 'rel': 'Діни нысан',
        'cult': 'Мәдени нысан', 'nat': 'Табиғат', 'event': 'Оқиға, іс-шара', 'border': 'Шекара',
        'incident': 'Қауіпті сәт', 'ford': 'Өткел', 'bridge': 'Көпір'}
MODE = {'car': 'Көлікпен', 'walk': 'Трекинг', '4x4': 'Жалдамалы көлік'}
e = lambda s: html.escape(str(s or ''), quote=True)


def gpx(days, name, creator):
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<gpx version="1.1" creator="{e(creator)}" xmlns="http://www.topografix.com/GPX/1/1">',
         f'<metadata><name>{e(name)}</name><desc>Маршрут ықшамдалған: жолды шамамен көрсететін бағдар.</desc></metadata>']
    for d in days:
        for p in d['places']:
            if p.get('lat') is None:
                continue
            o.append(f'<wpt lat="{p["lat"]:.6f}" lon="{p["lon"]:.6f}"><name>{e(p["name"])}</name>'
                     f'<desc>{e(p.get("summ"))}</desc><type>{e(CATS.get(p["cat"], p["cat"]))}</type></wpt>')
    for d in days:
        for s in d['segs']:
            o.append(f'<trk><name>{d["n"]}-күн · {d["date"]} · {e(s.get("label") or MODE[s["mode"]])}</name>'
                     f'<type>{MODE[s["mode"]]}</type><trkseg>'
                     + ''.join(f'<trkpt lat="{c[1]:.6f}" lon="{c[0]:.6f}"/>' for c in s['coords'])
                     + '</trkseg></trk>')
    o.append('</gpx>')
    return '\n'.join(o)


def kml(days, name):
    col = {'car': 'ff3badff', 'walk': 'ffb6e05a', '4x4': 'ff6bd3ff'}
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>{e(name)}</name>']
    for m, c in col.items():
        o.append(f'<Style id="{m.replace("4x4", "x4")}"><LineStyle><color>{c}</color>'
                 f'<width>{4 if m == "car" else 3}</width></LineStyle></Style>')
    for d in days:
        o.append(f'<Folder><name>{d["n"]}-күн · {d["date"]}</name>')
        for s in d['segs']:
            o.append(f'<Placemark><name>{e(s.get("label") or MODE[s["mode"]])}</name>'
                     f'<styleUrl>#{s["mode"].replace("4x4", "x4")}</styleUrl><LineString><tessellate>1</tessellate><coordinates>'
                     + ' '.join(f'{c[0]:.6f},{c[1]:.6f}' for c in s['coords'])
                     + '</coordinates></LineString></Placemark>')
        for p in d['places']:
            if p.get('lat') is None:
                continue
            o.append(f'<Placemark><name>{e(p["name"])}</name><description>{e(CATS.get(p["cat"]))}. {e(p.get("summ"))}'
                     f'</description><Point><coordinates>{p["lon"]:.6f},{p["lat"]:.6f}</coordinates></Point></Placemark>')
        o.append('</Folder>')
    o.append('</Document></kml>')
    return '\n'.join(o)


def places_csv(days):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['Күн', 'Дата', 'Атауы', 'Түрі', 'Ендік', 'Бойлық', 'Қысқаша'])
    for d in days:
        for p in d['places']:
            has = p.get('lat') is not None
            w.writerow([d['n'], d['date'], p['name'], CATS.get(p['cat'], p['cat']),
                        f'{p["lat"]:.6f}' if has else '', f'{p["lon"]:.6f}' if has else '', p.get('summ') or ''])
    return '﻿' + buf.getvalue()


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    tpl = open(os.path.join(SRC, 'template.html'), encoding='utf-8').read()
    d3 = open(os.path.join(SRC, 'd3.min.js'), encoding='utf-8').read()
    data = json.load(open(os.path.join(DATA, 'kz2026.json'), encoding='utf-8'))
    trp = os.path.join(DATA, 'kz2026.i18n.json')
    if os.path.exists(trp):
        data['tr'] = json.load(open(trp, encoding='utf-8'))
    php = os.path.join(DATA, 'kz2026.photos.json')
    if os.path.exists(php):
        data['photos'] = json.load(open(php, encoding='utf-8'))
    page = tpl.replace('__D3__', d3).replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page)

    fdir = os.path.join(OUT, 'files', 'kz2026')
    os.makedirs(fdir)
    name = 'Steppe Odyssey 2026'
    open(os.path.join(fdir, 'steppe-odyssey-2026.gpx'), 'w', encoding='utf-8').write(gpx(data['days'], name, name))
    open(os.path.join(fdir, 'steppe-odyssey-2026.kml'), 'w', encoding='utf-8').write(kml(data['days'], name))
    open(os.path.join(fdir, 'steppe-odyssey-2026-nysandar.csv'), 'w', encoding='utf-8').write(places_csv(data['days']))
    for d in data['days']:
        open(os.path.join(fdir, f'day-{d["n"]:02d}.gpx'), 'w', encoding='utf-8').write(
            gpx([d], f'{name} · {d["n"]}-күн', name))
    if os.path.isdir(os.path.join(ROOT, 'assets')):
        shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(OUT, 'assets'))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    print('site/ дайын:', len(os.listdir(fdir)), 'файл')


if __name__ == '__main__':
    main()

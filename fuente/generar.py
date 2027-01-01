"""Dibuja las imágenes del perfil y escribe el README.

Se edita perfil.json y luego:
    pip install fonttools brotli
    python fuente/generar.py
"""
import json
import sys
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
IMG = RAIZ / 'img'
TEMAS = {
    'light': dict(fondo='#f5f3ec', tinta='#141414', suave='#5c5f66', linea='#dedad1'),
    'dark': dict(fondo='#1a1918', tinta='#f5f3ec', suave='#a8abb2', linea='#3a3833'),
}
M = 8  # margen transparente: separa las tarjetas y las alinea con la portada


class Letra:
    """Convierte texto en trazos, porque GitHub no carga letras propias."""

    def __init__(self, archivo, **ejes):
        f = instantiateVariableFont(TTFont(AQUI / 'letras' / archivo), ejes)
        self.glifos, self.mapa, self.u = f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm
        self.pares = []
        for l in f['GPOS'].table.LookupList.Lookup if 'GPOS' in f else []:
            for st in l.SubTable:
                st = st.ExtSubTable if st.LookupType == 9 else st
                if st.LookupType == 2:
                    self.pares.append(st)

    def _kern(self, a, b):
        for st in self.pares:
            if a not in st.Coverage.glyphs:
                continue
            if st.Format == 1:
                for r in st.PairSet[st.Coverage.glyphs.index(a)].PairValueRecord:
                    if r.SecondGlyph == b:
                        return getattr(r.Value1, 'XAdvance', 0) or 0
            else:
                r = st.Class1Record[st.ClassDef1.classDefs.get(a, 0)].Class2Record[st.ClassDef2.classDefs.get(b, 0)]
                if getattr(r.Value1, 'XAdvance', 0):
                    return r.Value1.XAdvance
        return 0

    def trazar(self, texto, x, y, tam, junto=0.0):
        """Devuelve el trazo y la x donde termina."""
        k, antes = tam / self.u, None
        pluma = SVGPathPen(self.glifos, ntos=lambda n: f'{n:.1f}'.rstrip('0').rstrip('.'))
        for c in texto:
            if ord(c) not in self.mapa:
                sys.exit(f'La letra «{c}» de «{texto}» no está en la tipografía.')
            g = self.mapa[ord(c)]
            if antes:
                x += self._kern(antes, g) * k
            self.glifos[g].draw(TransformPen(pluma, (k, 0, 0, -k, x, y)))
            x += self.glifos[g].width * k + junto * tam
            antes = g
        return pluma.getCommands(), x

    def ancho(self, texto, tam, junto=0.0):
        return self.trazar(texto, 0, 0, tam, junto)[1]

    def renglones(self, texto, tam, junto, maximo):
        filas = ['']
        for palabra in texto.split():
            prueba = f'{filas[-1]} {palabra}'.strip()
            if filas[-1] and self.ancho(prueba, tam, junto) > maximo:
                filas.append(palabra)
            else:
                filas[-1] = prueba
        for f in filas:
            if self.ancho(f, tam, junto) > maximo:
                sys.exit(f'«{f}» no cabe. Usa un texto más corto.')
        return filas


TITULO = Letra('fraunces-latin-opsz-normal.woff2', wght=700, opsz=144)
MARCA = Letra('fraunces-latin-opsz-normal.woff2', wght=900, opsz=144)
CURSIVA = Letra('fraunces-latin-opsz-italic.woff2', wght=500, opsz=144)
DATO = Letra('jetbrains-mono-latin-wght-normal.woff2', wght=500)
TEXTO = Letra('work-sans-latin-wght-normal.woff2', wght=440)
FUERTE = Letra('work-sans-latin-wght-normal.woff2', wght=600)

PUENTE = 'M2 2h28v28A14 14 0 0 1 16 16 14 14 0 0 1 2 30z'
PIEZA = {
    'puente': 'M0 0H1V1A.5 .5 0 0 1 .5 .5 .5 .5 0 0 1 0 1Z',
    'punta': 'M.5 .5A.5 .5 0 0 0 1 1H0A.5 .5 0 0 0 .5 .5Z',
    'cuarto': 'M0 0H1A1 1 0 0 1 0 1Z',
    'circulo': 'M.5 0A.5 .5 0 0 1 .5 1 .5 .5 0 0 1 .5 0Z',
}


def trazo(d, color):
    return f'<path d="{d}" fill="{color}"/>'


def guardar(nombre, w, h, cuerpo, titulo):
    t = escape(titulo)
    (IMG / nombre).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{t}">'
        f'<title>{t}</title>{cuerpo}</svg>\n', encoding='utf-8')


def columna(t, colores):
    def p(pieza, x, y, giro, color):
        return f'<path d="{PIEZA[pieza]}" transform="translate({972 + x * 110} {y * 110}) scale(110) rotate({giro * 90} .5 .5)" fill="{color}"/>'
    c1, c2, c3, c4 = colores
    i = t['tinta']
    # Los dos rectángulos tapan la unión entre piezas del mismo color
    return (p('cuarto', 0, 0, 2, i) + p('puente', 1, 0, 0, c1) + p('punta', 1, 0, 0, i)
            + p('circulo', 0, 1, 0, c2) + p('cuarto', 1, 1, 0, i)
            + p('puente', 0, 2, 2, i) + p('cuarto', 1, 2, 2, c3)
            + p('cuarto', 0, 3, 1, i) + p('circulo', 1, 3, 0, c4)
            + f'<path d="M1082 109.4H1192V112H1082ZM972 327H1082V333H972Z" fill="{i}"/>')


def logo_vivo(x, y, tam, color):
    """El puente se vuelve persona una vez. Con animaciones desactivadas se queda quieto."""
    a = json.loads((AQUI / 'logo-animado.json').read_text())

    def anima(k):
        return f'<animate attributeName="d" dur="{a["T"]}s" repeatCount="1" calcMode="discrete" values="{a[k]["v"]}" keyTimes="{a[k]["t"]}"/>'
    return ('<style>.q{display:none}@media(prefers-reduced-motion:reduce){.q{display:inline}.v{display:none}}</style>'
            f'<g transform="translate({x} {y}) scale({tam / 32})" fill="{color}"><path class="q" d="{PUENTE}"/>'
            f'<g class="v"><path fill-rule="evenodd" d="{PUENTE}">{anima("body")}</path><path d="M0 0">{anima("face")}</path></g></g>')


def portada(datos, colores):
    f = datos['frase']
    dicho = f'{f["linea1"]} {f["linea2"]} {f["cursiva"]}'
    for tema, t in TEMAS.items():
        i, h = t['tinta'], 440
        l1, x1 = TITULO.trazar(f['linea1'], 76, 256, 96, -.02)
        l2, x = TITULO.trazar(f['linea2'] + ' ', 76, 368, 96, -.02)
        l3, x3 = CURSIVA.trazar(f['cursiva'], x, 368, 96, -.015)
        if max(x1, x3) > 950:
            sys.exit('La frase choca con la columna. Usa un texto más corto o pasa palabras a la otra línea.')
        guardar(f'portada-{tema}.svg', 1200, h + 2 * M,
                f'<clipPath id="k"><rect x="{M}" width="{1200 - 2 * M}" height="{h}" rx="24"/></clipPath>'
                f'<g clip-path="url(#k)"><path d="M0 0H1200V{h}H0Z" fill="{t["fondo"]}"/>{columna(t, colores)}</g>'
                f'<rect x="{M + 1}" y="1" width="{1198 - 2 * M}" height="{h - 2}" rx="23" fill="none" stroke="{t["linea"]}" stroke-width="2"/>'
                + logo_vivo(76, 58, 64, i) + trazo(MARCA.trazar('omzubi', 160, 106, 52, -.01)[0], i)
                + f'<g transform="translate(12 30) scale(0.9)">{trazo(l1, i)}{trazo(l2, i)}{trazo(l3, i)}</g>', dicho)
    return dicho


def tarjeta(c, color):
    icono = (AQUI / 'iconos' / f'{c["icono"]}.svg').read_text(encoding='utf-8')
    alt = f'{c["titulo"]}: {c["texto"]}' + (f'. {c["etiqueta"]}' if c['etiqueta'] else '')
    # (sufijo, alto, icono, título, interlineado, dato, interlineado, etiqueta)
    for suf, h, zi, zt, lt, zd, ld, ze in (('', 300, 1, 50, 54, 25.5, 32, 24), ('-celular', 560, 1.45, 72, 74, 43, 52, 34)):
        ancho = 600 - 2 * M - 72
        titulos = TITULO.renglones(c['titulo'], zt, -.015, ancho)
        datos = DATO.renglones(c['texto'], zd, -.02, ancho)
        if suf == '' and len(titulos) + len(datos) > 2:
            sys.exit(f'La tarjeta «{c["titulo"]}» no cabe en un renglón por texto. Acórtala.')
        if len(titulos) > 2 or len(datos) > 2:
            sys.exit(f'La tarjeta «{c["titulo"]}» no cabe en celular. Acorta el título o el texto.')
        for tema, t in TEMAS.items():
            dibujo = icono.replace('{tinta}', t['tinta']).replace('{fondo}', t['fondo']).replace('{color}', color)
            b = (f'<rect x="{M + 1}" y="1" width="{598 - 2 * M}" height="{h - 2}" rx="23" fill="{t["fondo"]}" stroke="{t["linea"]}" stroke-width="2"/>'
                 f'<g transform="translate({M + 36} 40) scale({zi})">{dibujo}</g>')
            y = h - 38 - ld * (len(datos) - 1)
            for n, r in enumerate(datos):
                b += trazo(DATO.trazar(r, M + 36, y + n * ld, zd, -.02)[0], t['suave'])
            y -= zd * 1.55 + lt * (len(titulos) - 1)
            for n, r in enumerate(titulos):
                b += trazo(TITULO.trazar(r, M + 35, y + n * lt, zt, -.015)[0], t['tinta'])
            if c['etiqueta']:
                w = DATO.ancho(c['etiqueta'], ze, -.02)
                b += trazo(DATO.trazar(c['etiqueta'], 600 - M - 36 - w, 40 + ze, ze, -.02)[0], t['suave'])
            guardar(f'{c["id"]}{suf}-{tema}.svg', 600, h + 2 * M, b, alt)
    return enlazar(c['enlace'], imagen(c['id'], alt, '50%'))


def marco(t, w, h):
    return (f'<rect x="{M + 1}" y="1" width="{w - 2 - 2 * M}" height="{h - 2}" rx="23" fill="{t["fondo"]}" '
            f'stroke="{t["linea"]}" stroke-width="2"/>')


def presentacion(datos, paleta):
    """Quién soy y con qué trabajo: tres columnas en computadora, una debajo de otra en celular."""
    grupos = datos['stack']
    alt = datos['presentacion'] + ' ' + ' '.join(f'{g["nombre"]}: {g["texto"]}.' for g in grupos)
    for suf, w, zt, lt, zn, zv, lv in (('', 1200, 31, 46, 23, 29, 40), ('-celular', 600, 30, 43, 24, 30, 41)):
        x0 = M + (64 if suf == '' else 36)
        ancho = w - 2 * x0
        filas = TEXTO.renglones(datos['presentacion'], zt, 0, ancho)
        columnas = len(grupos) if suf == '' else 1
        hueco = 44
        cw = (ancho - hueco * (columnas - 1)) / columnas
        celdas = [FUERTE.renglones(g['texto'], zv, 0, cw) for g in grupos]
        for tema, t in TEMAS.items():
            b, y = '', 66
            for n, r in enumerate(filas):
                b += trazo(TEXTO.trazar(r, x0, y + n * lt, zt)[0], t['tinta'])
            y += (len(filas) - 1) * lt + 40
            for n, (g, renglones) in enumerate(zip(grupos, celdas)):
                x = x0 + (cw + hueco) * n if columnas > 1 else x0
                b += f'<path d="M{x:.1f} {y}H{x + cw:.1f}" stroke="{t["linea"]}" stroke-width="2"/>'
                b += (f'<path d="{PIEZA[g["pieza"]]}" transform="translate({x:.1f} {y + 28}) scale(26)" fill="{paleta[g["color"]]}"/>')
                b += trazo(DATO.trazar(g['nombre'], x + 40, y + 49, zn, -.02)[0], t['suave'])
                for k, r in enumerate(renglones):
                    b += trazo(FUERTE.trazar(r, x, y + 98 + k * lv, zv)[0], t['tinta'])
                if columnas == 1:
                    y += 98 + (len(renglones) - 1) * lv + 34
            h = y + 98 + (max(map(len, celdas)) - 1) * lv + 44 if columnas > 1 else y + 6
            contenido = f'<g transform="translate(60 22) scale(0.9)">{b}</g>' if suf == '' else b
            guardar(f'presentacion{suf}-{tema}.svg', w, h + 2 * M, marco(t, w, h) + contenido, alt)
    return imagen('presentacion', alt, '100%')


def titulo_proyectos(texto, colores):
    """Separa la presentación de las tarjetas. Va sobre el fondo de GitHub, no sobre una tarjeta."""
    for suf, w, h, z, p, y in (('', 1200, 122, 54, 30, 80), ('-celular', 600, 122, 60, 30, 82)):
        for tema, t in TEMAS.items():
            d, x = TITULO.trazar(texto, M + 4, y, z, -.015)
            fin = w - M - 4
            inicio = fin - 4 * p
            if x + 60 > inicio:
                sys.exit(f'El título «{texto}» es muy largo.')
            b = trazo(d, t['tinta'])
            b += f'<path d="M{x + 28:.1f} {y - p / 2}H{inicio - 28}" stroke="{TEMAS[tema]["linea"]}" stroke-width="2"/>'
            for n, (pieza, giro) in enumerate((('puente', 0), ('circulo', 0), ('cuarto', 0), ('puente', 2))):
                b += f'<path d="{PIEZA[pieza]}" transform="translate({inicio + n * p} {y - p}) scale({p}) rotate({giro * 90} .5 .5)" fill="{colores[n]}"/>'
            guardar(f'proyectos{suf}-{tema}.svg', w, h, b, texto)
    return imagen('proyectos', texto, '100%')


def nota(texto):
    for suf, w, z, l in (('', 1200, 23, 34), ('-celular', 600, 25, 36)):
        filas = DATO.renglones(texto, z, -.02, w - 2 * M - 8)
        for tema in TEMAS:
            # Va sobre el fondo de GitHub, no sobre una tarjeta
            color = {'light': '#5c5f66', 'dark': '#a8abb2'}[tema]
            b = ''.join(trazo(DATO.trazar(r, M + 4, 36 + n * l, z, -.02)[0], color) for n, r in enumerate(filas))
            guardar(f'nota{suf}-{tema}.svg', w, 36 + (len(filas) - 1) * l + 26, b, texto)
    return imagen('nota', texto, '100%')


def boton(b, principal, cuantos):
    for suf, h, z in (('', 88, 30), ('-celular', 150, 47)):
        w = 300
        largo = FUERTE.ancho(b['texto'], z)
        if largo > w - 2 * M - 12:
            sys.exit(f'El botón «{b["texto"]}» es muy largo.')
        for tema, t in TEMAS.items():
            fondo, letra = (t['tinta'], t['fondo']) if principal else (t['fondo'], t['tinta'])
            r = 18 if suf == '' else 26
            c = (f'<rect x="{M + 1}" y="1" width="{w - 2 - 2 * M}" height="{h - 2}" rx="{r}" fill="{fondo}" stroke="{t["tinta"]}" stroke-width="2"/>'
                 + trazo(FUERTE.trazar(b['texto'], (w - largo) / 2, h / 2 + z * .34, z)[0], letra))
            guardar(f'boton-{b["id"]}{suf}-{tema}.svg', w, h + 2 * M, c, b['texto'])
    return enlazar(b['enlace'], imagen(f'boton-{b["id"]}', b['texto'], f'{100 // cuantos}%'))


def imagen(nombre, alt, ancho):
    celular, oscuro, r = '(max-width: 767px)', '(prefers-color-scheme: dark)', f'img/{nombre}'
    return (f'<picture><source media="{oscuro} and {celular}" srcset="{r}-celular-dark.svg">'
            f'<source media="{celular}" srcset="{r}-celular-light.svg">'
            f'<source media="{oscuro}" srcset="{r}-dark.svg">'
            f'<img src="{r}-light.svg" alt="{escape(alt)}" width="{ancho}"></picture>')


def enlazar(enlace, dentro):
    return f'<a href="{escape(enlace)}">{dentro}</a>'


def main():
    datos = json.loads((RAIZ / 'perfil.json').read_text(encoding='utf-8'))
    paleta = datos['colores']
    IMG.mkdir(exist_ok=True)
    for viejo in IMG.glob('*.svg'):
        viejo.unlink()
    dicho = portada(datos, [paleta[c] for c in datos['columna']])
    partes = [
        '<!-- Este archivo se genera. Edita perfil.json y ejecuta: python fuente/generar.py -->',
        '<picture><source media="(prefers-color-scheme: dark)" srcset="img/portada-dark.svg">'
        f'<img src="img/portada-light.svg" alt="{escape(dicho)}" width="100%"></picture>'
        + presentacion(datos, paleta) + titulo_proyectos(datos['titulo_proyectos'], [paleta[c] for c in datos['columna']]),
        # Sin espacios entre imágenes: dos de 50 % llenan el renglón
        ''.join(tarjeta(c, paleta[c['color']]) for c in datos['tarjetas']),
        nota(datos['nota']) + ''.join(boton(b, n == 0, len(datos['botones'])) for n, b in enumerate(datos['botones'])),
    ]
    # Un solo párrafo, para que la separación sea la misma entre todas las piezas
    (RAIZ / 'README.md').write_text(partes[0] + '\n\n<p>' + ''.join(partes[1:]) + '</p>\n', encoding='utf-8')
    print(f'Listo: {len(list(IMG.glob("*.svg")))} imágenes y README.md.')


if __name__ == '__main__':
    main()

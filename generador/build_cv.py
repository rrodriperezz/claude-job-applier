# -*- coding: utf-8 -*-
"""
Genera el PDF del CV a partir de un archivo de datos, replicando el diseño
original (banda verde arriba, columna gris a la izquierda, foto circular).

Uso:
    python build_cv.py                    # usa datos.py
    python build_cv.py datos_devops_mx    # usa datos_devops_mx.py
    python build_cv.py --todos            # regenera todos los datos_*.py
    python build_cv.py datos_devops_mx --ats  # version plana para ATS
    python build_cv.py datos_pro --pro        # version sobria de una columna

El contenido se edita en los archivos de datos. Acá vive solo el diseño.

Tres renderizadores sobre el MISMO archivo de datos:
  construir()     dos columnas con banda verde, foto y estrellas (el original).
  construir_ats() una columna, negro sobre blanco, sin nada vectorial, porque
                  el diseño de dos columnas es justo lo que rompe a muchos
                  parsers de ATS.
  construir_pro() una columna sobria para el reclutador humano: sin foto ni
                  estrellas, competencias agrupadas por rubro, jerarquia
                  tipografica en vez de decoracion. Tambien parsea bien.
"""

import glob
import importlib
import os
import sys

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Flowable,
    Frame,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

# Títulos de sección. Para un CV en inglés, definí ETIQUETAS en el archivo de
# datos con las claves que quieras cambiar; el resto se completa con estos.
ETIQUETAS_DEFAULT = {
    "competencias": "Competencias",
    "idiomas": "Idiomas",
    "actividades": "Actividades",
    "experiencia": "Experiencia",
    "formacion": "Formación y certificaciones",
    # Sólo la usa construir_ats(), que es el único renderizador que le pone
    # encabezado al resumen. Los otros dos imprimen PERFIL sin título.
    "perfil": "Perfil profesional",
    # construir_ats() escribe "COMPETENCIAS TÉCNICAS"; los otros usan la clave
    # "competencias" a secas, que en dos columnas queda mejor corta.
    "competencias_ats": "Competencias técnicas",
}


def _etiquetas(datos):
    e = dict(ETIQUETAS_DEFAULT)
    e.update(getattr(datos, "ETIQUETAS", {}))
    return e

# ------------------------------------------------------------------ diseño
ANCHO, ALTO = A4

VERDE = HexColor("#367C78")      # banda superior
GRIS = HexColor("#EBEBEE")       # fondo columna izquierda
TINTA = HexColor("#273A53")      # títulos
TEXTO = HexColor("#2E3A4A")      # cuerpo
SUAVE = HexColor("#5A6879")      # secundario
LINEA = HexColor("#D5D9DE")

BANDA_ALTO = 58.5                # alto de la banda verde
COL_ANCHO = 199.0                # ancho de la columna gris
FOTO_CX, FOTO_CY_TOP, FOTO_R = 102.5, 95.0, 47.5

MARGEN_IZQ = 20.0
IZQ_ANCHO = COL_ANCHO - 2 * MARGEN_IZQ + 6
IZQ_TOP = 180.0                  # dónde arranca el texto de la columna izquierda
DER_X = 228.0
DER_ANCHO = ANCHO - DER_X - 28.0
DER_TOP = 138.0                  # dónde arranca el flujo de la columna derecha
PIE = 26.0


def _registrar_fuentes():
    """Segoe UI si está, DejaVu o Helvetica como fallback.

    En Linux, Segoe UI sale de `generador/fuentes/` (copia de Windows, no
    versionada) o de la partición de Windows montada. Sin ella cambian las
    métricas y el chequeo de "entra en una página" deja de valer.

    Las itálicas son opcionales: sin ellas, <i> sale en regular.
    """
    aqui = os.path.dirname(os.path.abspath(__file__))

    def segoe(carpeta):
        return [os.path.join(carpeta, f) for f in
                ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")]

    dejavu = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
    candidatos = [
        segoe(os.path.join(aqui, "fuentes")),
        segoe("/mnt/windows/Windows/Fonts"),
        segoe(r"C:\Windows\Fonts"),
        [dejavu + s + ".ttf" for s in ("", "-Bold", "-Oblique", "-BoldOblique")],
    ]
    for regular, negrita, italica, negrita_italica in candidatos:
        if not (os.path.exists(regular) and os.path.exists(negrita)):
            continue
        try:
            pdfmetrics.registerFont(TTFont("CV", regular))
            pdfmetrics.registerFont(TTFont("CV-Bold", negrita))
            ita, neg_ita = "CV", "CV-Bold"
            if os.path.exists(italica):
                pdfmetrics.registerFont(TTFont("CV-Italic", italica))
                ita = "CV-Italic"
            if os.path.exists(negrita_italica):
                pdfmetrics.registerFont(TTFont("CV-BoldItalic", negrita_italica))
                neg_ita = "CV-BoldItalic"
        except Exception:
            continue
        # Sin la familia registrada, reportlab manda <b> e <i> a la regular
        # sin avisar.
        pdfmetrics.registerFontFamily("CV", normal="CV", bold="CV-Bold",
                                      italic=ita, boldItalic=neg_ita)
        return "CV", "CV-Bold"
    return "Helvetica", "Helvetica-Bold"


F, FB = _registrar_fuentes()

# ------------------------------------------------------------------ estilos
S_NOMBRE = ParagraphStyle("nombre", fontName=F, fontSize=19, leading=23, textColor=TINTA)
S_CONTACTO = ParagraphStyle("contacto", fontName=F, fontSize=8.3, leading=11, textColor=TEXTO)
S_H_IZQ = ParagraphStyle("h_izq", fontName=F, fontSize=14, leading=18, textColor=TINTA,
                         spaceBefore=10, spaceAfter=5)
S_COMP = ParagraphStyle("comp", fontName=F, fontSize=8.0, leading=10, textColor=TEXTO)
S_IDIOMA = ParagraphStyle("idioma", fontName=F, fontSize=8.3, leading=11, textColor=TEXTO)
S_IDIOMA_R = ParagraphStyle("idioma_r", parent=S_IDIOMA, alignment=TA_RIGHT)
S_ACT = ParagraphStyle("act", fontName=F, fontSize=8.3, leading=11.5, textColor=TEXTO)

S_TITULAR = ParagraphStyle("titular", fontName=FB, fontSize=15.5, leading=19, textColor=TINTA)
S_PERFIL = ParagraphStyle("perfil", fontName=F, fontSize=8.6, leading=12, textColor=SUAVE)
S_H_DER = ParagraphStyle("h_der", fontName=F, fontSize=11.5, leading=14, textColor=TINTA,
                         spaceBefore=2, spaceAfter=7)
S_PUESTO = ParagraphStyle("puesto", fontName=FB, fontSize=9.3, leading=12, textColor=TINTA)
S_EMPRESA = ParagraphStyle("empresa", fontName=F, fontSize=8.3, leading=11, textColor=SUAVE)
S_FECHA = ParagraphStyle("fecha", fontName=F, fontSize=8.3, leading=11, textColor=SUAVE,
                         alignment=TA_RIGHT)
S_BULLET = ParagraphStyle("bullet", fontName=F, fontSize=8.4, leading=11.2, textColor=TEXTO,
                          leftIndent=9, bulletIndent=0, spaceAfter=2.4)
S_FORM = ParagraphStyle("form", fontName=F, fontSize=8.5, leading=11.5, textColor=TEXTO,
                        leftIndent=9, bulletIndent=0, spaceAfter=3)

# ---------------------------------------------------------- estilos version ATS
# Una columna, negro sobre blanco, sin graficos: lo que un parser de ATS
# puede leer sin ambiguedad.
S_ATS_NOMBRE = ParagraphStyle("ats_nombre", fontName=FB, fontSize=16, leading=19,
                              textColor=black, spaceAfter=2)
S_ATS_TITULAR = ParagraphStyle("ats_titular", fontName=F, fontSize=11.5, leading=14,
                               textColor=black, spaceAfter=4)
S_ATS_CONTACTO = ParagraphStyle("ats_contacto", fontName=F, fontSize=9.5, leading=12,
                                textColor=black, spaceAfter=10)
S_ATS_H = ParagraphStyle("ats_h", fontName=FB, fontSize=11, leading=14, textColor=black,
                         spaceBefore=10, spaceAfter=4)
S_ATS_BODY = ParagraphStyle("ats_body", fontName=F, fontSize=9.7, leading=13.5,
                            textColor=black, spaceAfter=4)
S_ATS_PUESTO = ParagraphStyle("ats_puesto", fontName=FB, fontSize=10, leading=13,
                              textColor=black, spaceBefore=6)
S_ATS_BULLET = ParagraphStyle("ats_bullet", fontName=F, fontSize=9.7, leading=13.5,
                              textColor=black, leftIndent=10, spaceAfter=2)
S_ATS_LUGAR = ParagraphStyle("ats_lugar", fontName=F, fontSize=9.2, leading=12,
                             textColor=SUAVE, spaceAfter=3)

# ---------------------------------------------------------- estilos version PRO
# Una columna, sobria, sin foto ni estrellas. El objetivo es el reclutador
# humano que escanea 40 CVs: jerarquia tipografica en vez de decoracion, las
# tecnologias agrupadas y visibles arriba, y texto seleccionable de punta a
# punta (o sea, tambien legible por un ATS).
S_PRO_NOMBRE = ParagraphStyle("pro_nombre", fontName=FB, fontSize=17.5, leading=21,
                              textColor=TINTA)
S_PRO_TITULAR = ParagraphStyle("pro_titular", fontName=F, fontSize=10.8, leading=13.5,
                               textColor=VERDE, spaceBefore=1)
S_PRO_CONTACTO = ParagraphStyle("pro_contacto", fontName=F, fontSize=8.6, leading=11,
                                textColor=SUAVE, spaceBefore=3)
S_PRO_H = ParagraphStyle("pro_h", fontName=FB, fontSize=9.4, leading=12,
                         textColor=TINTA, spaceBefore=7, spaceAfter=0)
S_PRO_BODY = ParagraphStyle("pro_body", fontName=F, fontSize=8.8, leading=11.7,
                            textColor=TEXTO)
S_PRO_PUESTO = ParagraphStyle("pro_puesto", fontName=FB, fontSize=9.6, leading=12,
                              textColor=TINTA)
S_PRO_EMPRESA = ParagraphStyle("pro_empresa", fontName=F, fontSize=8.7, leading=11,
                               textColor=SUAVE)
S_PRO_FECHA = ParagraphStyle("pro_fecha", fontName=F, fontSize=8.6, leading=11,
                             textColor=SUAVE, alignment=TA_RIGHT)
S_PRO_BULLET = ParagraphStyle("pro_bullet", fontName=F, fontSize=8.75, leading=11.4,
                              textColor=TEXTO, leftIndent=10, bulletIndent=0,
                              spaceAfter=1.8)
S_PRO_SKILL_K = ParagraphStyle("pro_skill_k", fontName=FB, fontSize=8.6, leading=11.3,
                               textColor=TINTA)
S_PRO_SKILL_V = ParagraphStyle("pro_skill_v", fontName=F, fontSize=8.6, leading=11.3,
                               textColor=TEXTO)


class Estrellas(Flowable):
    """Fila de 5 estrellas; las primeras `llenas` van sólidas."""

    def __init__(self, llenas, total=5, tam=4.2, sep=9.0):
        Flowable.__init__(self)
        self.llenas, self.total, self.tam, self.sep = llenas, total, tam, sep
        self.width = sep * total
        self.height = tam * 2 + 1

    def _puntos(self, cx, cy, r):
        import math
        pts = []
        for i in range(10):
            ang = math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.42
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        return pts

    def draw(self):
        c = self.canv
        for i in range(self.total):
            cx = self.sep * i + self.sep / 2
            cy = self.height / 2
            p = c.beginPath()
            pts = self._puntos(cx, cy, self.tam)
            p.moveTo(*pts[0])
            for x, y in pts[1:]:
                p.lineTo(x, y)
            p.close()
            if i < self.llenas:
                c.setFillColor(TINTA)
                c.setStrokeColor(TINTA)
                c.drawPath(p, stroke=0, fill=1)
            else:
                c.setStrokeColor(TINTA)
                c.setLineWidth(0.5)
                c.drawPath(p, stroke=1, fill=0)


class Regla(Flowable):
    """Línea horizontal separadora."""

    def __init__(self, ancho, color=LINEA, grosor=0.6, arriba=6, abajo=6):
        Flowable.__init__(self)
        self.width, self.color, self.grosor = ancho, color, grosor
        self.arriba, self.abajo = arriba, abajo
        self.height = arriba + abajo

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.grosor)
        self.canv.line(0, self.abajo, self.width, self.abajo)


class FotoCircular(Flowable):
    """Foto recortada en círculo con un aro fino. Para la cabecera de --ats."""

    def __init__(self, ruta, diametro, aro=LINEA):
        Flowable.__init__(self)
        self.ruta, self.aro = ruta, aro
        self.width = self.height = diametro

    def draw(self):
        c, r = self.canv, self.width / 2
        c.saveState()
        p = c.beginPath()
        p.circle(r, r, r)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(self.ruta, 0, 0, self.width, self.height,
                    preserveAspectRatio=True, anchor="c", mask="auto")
        c.restoreState()
        c.setStrokeColor(self.aro)
        c.setLineWidth(0.8)
        c.circle(r, r, r, stroke=1, fill=0)


def _fondo(c):
    """Banda verde, columna gris y foto circular."""
    c.setFillColor(GRIS)
    c.rect(0, 0, COL_ANCHO, ALTO - BANDA_ALTO, stroke=0, fill=1)

    c.setFillColor(VERDE)
    c.rect(0, ALTO - BANDA_ALTO, ANCHO, BANDA_ALTO, stroke=0, fill=1)

    foto = os.path.join(AQUI, "foto.png")
    cy = ALTO - FOTO_CY_TOP
    c.setFillColor(white)
    c.circle(FOTO_CX, cy, FOTO_R + 4.5, stroke=0, fill=1)
    if os.path.exists(foto):
        c.saveState()
        p = c.beginPath()
        p.circle(FOTO_CX, cy, FOTO_R)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(foto, FOTO_CX - FOTO_R, cy - FOTO_R,
                    2 * FOTO_R, 2 * FOTO_R, mask="auto")
        c.restoreState()


def _columna_izquierda(datos):
    et = _etiquetas(datos)
    f = []
    f.append(Paragraph(datos.NOMBRE, S_NOMBRE))
    f.append(Spacer(1, 7))
    for linea in datos.CONTACTO:
        f.append(Paragraph(linea, S_CONTACTO))
        f.append(Spacer(1, 4.5))

    f.append(Paragraph(et["competencias"], S_H_IZQ))
    for etiqueta, n in datos.COMPETENCIAS:
        t = Table(
            [[Paragraph(etiqueta, S_COMP), Estrellas(n)]],
            colWidths=[IZQ_ANCHO - 48, 48],
        )
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        f.append(t)

    if datos.IDIOMAS:
        f.append(Paragraph(et["idiomas"], S_H_IZQ))
        filas = [[Paragraph(a, S_IDIOMA), Paragraph(b, S_IDIOMA_R)]
                 for a, b in datos.IDIOMAS]
        t = Table(filas, colWidths=[IZQ_ANCHO * 0.5, IZQ_ANCHO * 0.5])
        t.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        f.append(t)

    if datos.ACTIVIDADES:
        f.append(Paragraph(et["actividades"], S_H_IZQ))
        for a in datos.ACTIVIDADES:
            f.append(Paragraph(a, S_ACT))
            f.append(Spacer(1, 4))
    return f


def _columna_derecha(datos):
    et = _etiquetas(datos)
    f = []
    if getattr(datos, "PERFIL", ""):
        f.append(Paragraph(datos.PERFIL, S_PERFIL))
        f.append(Spacer(1, 12))

    f.append(Paragraph(et["experiencia"], S_H_DER))
    for i, e in enumerate(datos.EXPERIENCIA):
        cab = Table(
            [[Paragraph(e["puesto"], S_PUESTO), Paragraph(e["fechas"], S_FECHA)],
             [Paragraph(e["empresa"], S_EMPRESA), ""]],
            colWidths=[DER_ANCHO * 0.63, DER_ANCHO * 0.37],
        )
        cab.setStyle(TableStyle([
            ("SPAN", (0, 1), (1, 1)),          # la empresa usa el ancho completo
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        f.append(cab)
        f.append(Spacer(1, 5))
        for b in e["bullets"]:
            f.append(Paragraph(b, S_BULLET, bulletText="\u2022"))
        if i < len(datos.EXPERIENCIA) - 1:
            f.append(Spacer(1, 9))

    f.append(Regla(DER_ANCHO, arriba=10, abajo=10))
    f.append(Paragraph(et["formacion"], S_H_DER))
    for item in datos.FORMACION:
        f.append(Paragraph(item, S_FORM, bulletText="\u2022"))
    return f


def construir(datos, salida=None):
    salida = salida or os.path.join(AQUI, datos.ARCHIVO_SALIDA)
    c = rl_canvas.Canvas(salida, pagesize=A4)
    c.setTitle(f"{datos.NOMBRE} - CV")
    c.setAuthor(datos.NOMBRE)
    c.setSubject(datos.TITULAR)

    _fondo(c)

    # Titular, arriba de la columna derecha. Si ocupa dos líneas, la columna
    # derecha arranca más abajo para no quedar apretada contra el título.
    p = Paragraph(datos.TITULAR, S_TITULAR)
    _, th = p.wrap(DER_ANCHO, 100)
    titular_base = ALTO - 92 - th
    p.drawOn(c, DER_X, titular_base)
    der_tope = min(titular_base - 22, ALTO - DER_TOP)

    izq = Frame(MARGEN_IZQ, PIE, IZQ_ANCHO, ALTO - IZQ_TOP - PIE,
                leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                showBoundary=0)
    der = Frame(DER_X, PIE, DER_ANCHO, der_tope - PIE,
                leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                showBoundary=0)

    resto_i = _agregar(izq, _columna_izquierda(datos), c)
    resto_d = _agregar(der, _columna_derecha(datos), c)
    c.save()

    avisos = []
    if resto_i:
        avisos.append(f"columna izquierda: {len(resto_i)} elemento(s) no entraron")
    if resto_d:
        avisos.append(f"columna derecha: {len(resto_d)} elemento(s) no entraron")
    return salida, avisos


def construir_ats(datos, salida=None):
    """Version de una sola columna, texto plano, para pasar por un ATS.

    Mismo archivo de datos que construir(): nada de contenido se inventa ni
    se omite acá, solo cambia el layout. Las estrellas de COMPETENCIAS se
    descartan (son un grafico vectorial sin texto, no aportan nada a un
    parser) y se deja la lista de etiquetas, que es lo que un ATS matchea
    contra el aviso.

    El layout resultante —una columna, negro sobre blanco— tambien sirve como
    CV sobrio para lectura humana, y de hecho se usa asi. Por eso el archivo de
    datos puede definir dos cosas opcionales:

      ARCHIVO_SALIDA_ATS  nombre del PDF. El sufijo "-ATS" del default queda
                          raro cuando el que abre el adjunto es un reclutador.
      ESCALA_ATS          factor sobre TODOS los tamanios de fuente, p. ej. 0.9.
                          Es la forma de ganar una pagina sin sacar contenido
                          cuando el texto es del usuario y no se puede recortar.
                          Escala tambien interlineado y espaciados, asi que las
                          proporciones del diseno no se rompen.
      FOTO_ATS            archivo de imagen en generador/, recortado en circulo
                          arriba a la derecha. Sin esto no hay foto.
      FOTO_ATS_DIAMETRO   diametro en puntos (default 72), escalado por ESCALA_ATS.

    Devuelve (ruta, paginas), igual que construir_pro().
    """
    salida = salida or os.path.join(
        AQUI,
        getattr(datos, "ARCHIVO_SALIDA_ATS", None)
        or datos.ARCHIVO_SALIDA.replace(".pdf", "-ATS.pdf"),
    )
    k = float(getattr(datos, "ESCALA_ATS", 1.0))
    et = _etiquetas(datos)

    def E(estilo):
        """Copia del estilo con todo escalado por k (identidad si k == 1)."""
        if k == 1.0:
            return estilo
        return ParagraphStyle(
            f"{estilo.name}_k", parent=estilo,
            fontSize=estilo.fontSize * k,
            leading=estilo.leading * k,
            spaceBefore=estilo.spaceBefore * k,
            spaceAfter=estilo.spaceAfter * k,
        )

    s_nombre, s_titular, s_contacto = E(S_ATS_NOMBRE), E(S_ATS_TITULAR), E(S_ATS_CONTACTO)
    s_h, s_body, s_puesto, s_bullet = E(S_ATS_H), E(S_ATS_BODY), E(S_ATS_PUESTO), E(S_ATS_BULLET)
    s_fecha = ParagraphStyle("ats_fecha_k", parent=s_puesto, alignment=TA_RIGHT,
                             spaceBefore=0)
    s_lugar = E(S_ATS_LUGAR)
    # Margenes izq/der de abajo (44+44) mas el padding interno de 6 pt por lado
    # que SimpleDocTemplate le pone al frame. Sin descontar ese padding, las
    # tablas (cabecera con foto, renglon puesto/fechas) desbordan y quedan
    # corridas 6 pt a la izquierda del resto del texto.
    ANCHO_UTIL = ANCHO - 88.0 - 12.0

    doc = SimpleDocTemplate(
        salida, pagesize=A4,
        leftMargin=44, rightMargin=44, topMargin=40, bottomMargin=40,
        title=f"{datos.NOMBRE} - CV", author=datos.NOMBRE,
    )
    cabecera = [
        Paragraph(datos.NOMBRE, s_nombre),
        Paragraph(datos.TITULAR, s_titular),
        Paragraph(" | ".join(datos.CONTACTO), s_contacto),
    ]
    foto = getattr(datos, "FOTO_ATS", None)
    if foto:
        # Arriba a la derecha, a la altura del nombre: no se cruza con el
        # recorrido de la mirada (puesto actual -> fechas a la derecha).
        d = float(getattr(datos, "FOTO_ATS_DIAMETRO", 72)) * k
        t = Table([[cabecera, FotoCircular(os.path.join(AQUI, foto), d)]],
                  colWidths=[ANCHO_UTIL - d - 14, d + 14])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story = [t]
    else:
        story = cabecera

    if getattr(datos, "PERFIL", ""):
        story.append(Paragraph(et["perfil"].upper(), s_h))
        story.append(Paragraph(datos.PERFIL, s_body))

    story.append(Paragraph(et["competencias_ats"].upper(), s_h))
    # COMPETENCIAS_ATS_AGRUPADAS es opcional: un renglón por rubro, para CVs
    # largos donde una sola tira de etiquetas no se puede escanear.
    agrupadas = getattr(datos, "COMPETENCIAS_ATS_AGRUPADAS", None)
    if agrupadas:
        for rubro, tecs in agrupadas:
            story.append(Paragraph(f'<font name="{FB}">{rubro}:</font> {tecs}', s_bullet))
    else:
        etiquetas = " · ".join(etiqueta for etiqueta, _ in datos.COMPETENCIAS)
        story.append(Paragraph(etiquetas, s_body))

    story.append(Paragraph(et["experiencia"].upper(), s_h))
    for e in datos.EXPERIENCIA:
        # Puesto+empresa a la izquierda y fechas a la DERECHA, en el mismo
        # renglon. No es estetica: el estudio de eye-tracking de Ladders (2018,
        # 7,4 s de escaneo promedio) muestra que el reclutador lee puesto y
        # empresa y despues desvia la mirada a la derecha buscando las fechas.
        # Si las fechas estan abajo, ese movimiento no encuentra nada.
        fila = Table(
            [[Paragraph(f"{e['puesto']} — {e['empresa']}", s_puesto),
              Paragraph(e["fechas"], s_fecha)]],
            colWidths=[ANCHO_UTIL * 0.66, ANCHO_UTIL * 0.34],
        )
        fila.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 6 * k),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(fila)
        # Ubicacion y modalidad en su propio renglon, en gris: es contexto, no
        # dato de escaneo, y compite con el puesto si va en negro.
        if e.get("ubicacion"):
            story.append(Paragraph(e["ubicacion"], s_lugar))
        for b in e["bullets"]:
            story.append(Paragraph(f"- {b}", s_bullet))

    story.append(Paragraph(et["formacion"].upper(), s_h))
    for item in datos.FORMACION:
        story.append(Paragraph(f"- {item}", s_bullet))

    if datos.IDIOMAS:
        story.append(Paragraph(et["idiomas"].upper(), s_h))
        idiomas = " | ".join(f"{a}: {b}" for a, b in datos.IDIOMAS)
        story.append(Paragraph(idiomas, s_body))

    if datos.ACTIVIDADES:
        story.append(Paragraph(et["actividades"].upper(), s_h))
        for a in datos.ACTIVIDADES:
            story.append(Paragraph(f"- {a}", s_bullet))

    doc.build(story)
    paginas = doc.page
    if paginas > 1:
        print(f"AVISO: el CV ocupa {paginas} paginas. Bajar ESCALA_ATS en el "
              f"archivo de datos, o recortar contenido.")
    return salida, paginas


PRO_MARGEN = 42.0
PRO_ANCHO = ANCHO - 2 * PRO_MARGEN


def _pro_titulo(texto):
    """Encabezado de sección: mayúsculas + regla fina, pegada al título."""
    return [Paragraph(texto.upper(), S_PRO_H),
            Regla(PRO_ANCHO, color=VERDE, grosor=0.8, arriba=2, abajo=3.2)]


def construir_pro(datos, salida=None):
    """Version sobria de una columna, pensada para el reclutador humano.

    Usa el mismo archivo de datos que construir(). Si el archivo define
    COMPETENCIAS_AGRUPADAS —lista de (rubro, "tec, tec, tec")— las imprime
    agrupadas, que es como un reclutador busca; si no, cae a COMPETENCIAS y
    las lista separadas por punto medio, descartando las estrellas.

    Devuelve (ruta, paginas). Ninguna decision de contenido pasa por acá.
    """
    salida = salida or os.path.join(
        AQUI, datos.ARCHIVO_SALIDA.replace(".pdf", "-Pro.pdf")
    )
    et = _etiquetas(datos)
    doc = SimpleDocTemplate(
        salida, pagesize=A4,
        leftMargin=PRO_MARGEN, rightMargin=PRO_MARGEN,
        topMargin=34, bottomMargin=28,
        title=f"{datos.NOMBRE} - CV", author=datos.NOMBRE,
        subject=datos.TITULAR,
    )

    f = [Paragraph(datos.NOMBRE, S_PRO_NOMBRE),
         Paragraph(datos.TITULAR, S_PRO_TITULAR),
         Paragraph(" &nbsp;·&nbsp; ".join(datos.CONTACTO), S_PRO_CONTACTO),
         Regla(PRO_ANCHO, color=LINEA, grosor=0.7, arriba=7, abajo=1)]

    if getattr(datos, "PERFIL", ""):
        f.append(Paragraph(datos.PERFIL, S_PRO_BODY))

    # --- competencias
    f += _pro_titulo(et["competencias"])
    agrupadas = getattr(datos, "COMPETENCIAS_AGRUPADAS", None)
    if agrupadas:
        filas = [[Paragraph(rubro, S_PRO_SKILL_K), Paragraph(valor, S_PRO_SKILL_V)]
                 for rubro, valor in agrupadas]
        t = Table(filas, colWidths=[112, PRO_ANCHO - 112])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 8),
            ("RIGHTPADDING", (1, 0), (1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
        ]))
        f.append(t)
    else:
        f.append(Paragraph(" · ".join(e for e, _ in datos.COMPETENCIAS), S_PRO_BODY))

    # --- experiencia
    f += _pro_titulo(et["experiencia"])
    for i, e in enumerate(datos.EXPERIENCIA):
        cab = Table(
            [[Paragraph(e["puesto"], S_PRO_PUESTO),
              Paragraph(e["fechas"], S_PRO_FECHA)],
             [Paragraph(e["empresa"], S_PRO_EMPRESA), ""]],
            colWidths=[PRO_ANCHO * 0.66, PRO_ANCHO * 0.34],
        )
        cab.setStyle(TableStyle([
            ("SPAN", (0, 1), (1, 1)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        f.append(cab)
        f.append(Spacer(1, 3.5))
        for b in e["bullets"]:
            f.append(Paragraph(b, S_PRO_BULLET, bulletText="•"))
        if i < len(datos.EXPERIENCIA) - 1:
            f.append(Spacer(1, 6))

    # --- formación
    f += _pro_titulo(et["formacion"])
    for item in datos.FORMACION:
        f.append(Paragraph(item, S_PRO_BULLET, bulletText="•"))

    # --- idiomas y actividades, en una fila para no gastar altura
    if datos.IDIOMAS or datos.ACTIVIDADES:
        idiomas = " · ".join(f"<b>{a}:</b> {b}" for a, b in datos.IDIOMAS)
        acts = " · ".join(datos.ACTIVIDADES)
        f += _pro_titulo(f"{et['idiomas']} / {et['actividades']}"
                         if acts else et["idiomas"])
        partes = [p for p in (idiomas, acts) if p]
        f.append(Paragraph(" &nbsp;|&nbsp; ".join(partes), S_PRO_BODY))

    doc.build(f)
    return salida, doc.page


def _agregar(frame, flowables, c):
    """Mete los flowables en el frame; devuelve los que no entraron."""
    pendientes = list(flowables)
    frame.addFromList(pendientes, c)
    return pendientes


def _modulos_pedidos(argv):
    """Resuelve qué archivos de datos hay que construir."""
    if argv and argv[0] == "--todos":
        nombres = sorted(
            os.path.splitext(os.path.basename(p))[0]
            for p in glob.glob(os.path.join(AQUI, "datos*.py"))
        )
        return nombres or ["datos"]
    if argv:
        return [a[:-3] if a.endswith(".py") else a for a in argv]
    return ["datos"]


if __name__ == "__main__":
    argv = sys.argv[1:]
    solo_ats = "--ats" in argv
    solo_pro = "--pro" in argv
    argv = [a for a in argv if a not in ("--ats", "--pro")]

    hubo_aviso = False
    for nombre in _modulos_pedidos(argv):
        try:
            mod = importlib.import_module(nombre)
        except ImportError:
            print(f"No existe el archivo de datos '{nombre}.py' en {AQUI}")
            sys.exit(2)

        # construir_ats() lee COMPETENCIAS: sin ellas el archivo va a --pro.
        if solo_ats and hasattr(mod, "COMPETENCIAS"):
            ruta, paginas = construir_ats(mod)
            print(f"PDF generado: {ruta} ({paginas} pág.)")
            continue

        # Un archivo de datos que sólo define COMPETENCIAS_AGRUPADAS no puede
        # dibujarse con el layout clásico (necesita las estrellas). Es "pro" por
        # naturaleza, así que --todos lo resuelve solo en vez de reventar.
        if solo_pro or not hasattr(mod, "COMPETENCIAS"):
            ruta, paginas = construir_pro(mod)
            print(f"PDF PRO generado: {ruta} ({paginas} pág.)")
            if paginas > 1:
                hubo_aviso = True
                print(f"  AVISO - ocupa {paginas} páginas. Recortá en {nombre}.py.")
            continue

        ruta, avisos = construir(mod)
        print(f"PDF generado: {ruta}")
        if avisos:
            hubo_aviso = True
            print("  AVISO - el contenido no entra en una página:")
            for a in avisos:
                print(f"   - {a}")
            print(f"  Recortá bullets o competencias en {nombre}.py.")
    if hubo_aviso:
        sys.exit(1)

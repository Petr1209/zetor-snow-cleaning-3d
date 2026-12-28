"""
Procedurální 3D modely pro Zetor 7245 — Odklízení sněhu 3D.
Generuje detailní geometrii (včetně normál) a kompiluje ji do OpenGL display listů
pro plynulý běh při 60 FPS bez jakýchkoli externích souborů.
"""

from __future__ import annotations

import math
from OpenGL.GL import *


def _v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-8:
        return (0.0, 1.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _quad(p0, p1, p2, p3):
    n = _v_norm(_v_cross(_v_sub(p1, p0), _v_sub(p2, p0)))
    glNormal3f(*n)
    glVertex3f(*p0)
    glVertex3f(*p1)
    glVertex3f(*p2)
    glVertex3f(*p3)


def _tri(p0, p1, p2):
    n = _v_norm(_v_cross(_v_sub(p1, p0), _v_sub(p2, p0)))
    glNormal3f(*n)
    glVertex3f(*p0)
    glVertex3f(*p1)
    glVertex3f(*p2)


def _box_at(cx, cy, cz, sx, sy, sz):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy
    z0, z1 = cz - hz, cz + hz
    glBegin(GL_QUADS)
    _quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
    _quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0))
    _quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0))
    _quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
    _quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1))
    _quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
    glEnd()


def _cylinder_z(radius, width, segs=20, cx=0.0, cy=0.0, cz=0.0):
    hw = width * 0.5
    glBegin(GL_QUAD_STRIP)
    for i in range(segs + 1):
        a = (2.0 * math.pi * i) / segs
        nx, ny = math.cos(a), math.sin(a)
        glNormal3f(nx, ny, 0.0)
        glVertex3f(cx + nx * radius, cy + ny * radius, cz - hw)
        glVertex3f(cx + nx * radius, cy + ny * radius, cz + hw)
    glEnd()
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0.0, 0.0, 1.0)
    glVertex3f(cx, cy, cz + hw)
    for i in range(segs + 1):
        a = (2.0 * math.pi * i) / segs
        glVertex3f(cx + math.cos(a) * radius, cy + math.sin(a) * radius, cz + hw)
    glEnd()
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0.0, 0.0, -1.0)
    glVertex3f(cx, cy, cz - hw)
    for i in range(segs, -1, -1):
        a = (2.0 * math.pi * i) / segs
        glVertex3f(cx + math.cos(a) * radius, cy + math.sin(a) * radius, cz - hw)
    glEnd()


def _cylinder_y(radius, height, segs=14, cx=0.0, y0=0.0, cz=0.0):
    y1 = y0 + height
    glBegin(GL_QUAD_STRIP)
    for i in range(segs + 1):
        a = (2.0 * math.pi * i) / segs
        nx, nz = math.cos(a), math.sin(a)
        glNormal3f(nx, 0.0, nz)
        glVertex3f(cx + nx * radius, y0, cz + nz * radius)
        glVertex3f(cx + nx * radius, y1, cz + nz * radius)
    glEnd()


def _build_extruded_profile(profile_xy, z0, z1):
    """Vytáhne 2D polygon (x, y) podél osy Z od z0 do z1 s normálami."""
    n = len(profile_xy)
    glBegin(GL_QUADS)
    for i in range(n):
        x0, y0 = profile_xy[i]
        x1, y1 = profile_xy[(i + 1) % n]
        _quad((x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1))
    glEnd()
    # Víčka
    glBegin(GL_POLYGON)
    glNormal3f(0.0, 0.0, 1.0)
    for x, y in profile_xy:
        glVertex3f(x, y, z1)
    glEnd()
    glBegin(GL_POLYGON)
    glNormal3f(0.0, 0.0, -1.0)
    for x, y in reversed(profile_xy):
        glVertex3f(x, y, z0)
    glEnd()


def build_tractor_wheel(outer_r: float, width: float, rim_r: float, lugs: int = 16) -> int:
    """Procedurální traktorové kolo s V-šípovým (chevron) vzorkem a šroubovaným ráfkem."""
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)

    segs = max(20, lugs * 2)
    hw = width * 0.5
    tire_r = outer_r * 0.945

    # Hlavní plášť pneumatiky
    glColor3f(0.09, 0.10, 0.11)
    _cylinder_z(tire_r, width * 0.96, segs)

    # Boční zaoblený lem pneumatiky
    glColor3f(0.11, 0.12, 0.13)
    for side in (-1.0, 1.0):
        z_out = side * hw
        glBegin(GL_QUAD_STRIP)
        for i in range(segs + 1):
            a = (2.0 * math.pi * i) / segs
            ca, sa = math.cos(a), math.sin(a)
            glNormal3f(ca * 0.3, sa * 0.3, side * 0.95)
            glVertex3f(ca * rim_r * 1.02, sa * rim_r * 1.02, z_out * 0.90)
            glVertex3f(ca * tire_r * 0.99, sa * tire_r * 0.99, z_out * 0.99)
        glEnd()

    # Šípové (chevron) záběrové zuby po obvodu
    lug_h = outer_r * 0.072
    lug_w = width * 0.44
    lug_t = (2.0 * math.pi * tire_r) / lugs * 0.32
    glColor3f(0.06, 0.07, 0.08)
    for i in range(lugs):
        ang_deg = (360.0 * i) / lugs
        for side in (-1.0, 1.0):
            glPushMatrix()
            glRotatef(ang_deg + (6.0 if side > 0 else 0.0), 0.0, 0.0, 1.0)
            glTranslatef(tire_r + lug_h * 0.25, 0.0, side * hw * 0.48)
            glRotatef(side * 28.0, 1.0, 0.0, 0.0)
            _box_at(0.0, 0.0, 0.0, lug_h, lug_t, lug_w)
            glPopMatrix()

    # Krémově-bílý ocelový disk (Zetor)
    glColor3f(0.92, 0.91, 0.87)
    _cylinder_z(rim_r, width * 0.72, 20)

    # Zapuštěný vnější lem disku
    glColor3f(0.78, 0.77, 0.73)
    for side in (-1.0, 1.0):
        glPushMatrix()
        glTranslatef(0.0, 0.0, side * hw * 0.72)
        _cylinder_z(rim_r * 0.62, width * 0.08, 16)
        glPopMatrix()

    # Červený střed náboje + šrouby kola
    glColor3f(0.78, 0.12, 0.12)
    for side in (-1.0, 1.0):
        glPushMatrix()
        glTranslatef(0.0, 0.0, side * hw * 0.79)
        _cylinder_z(rim_r * 0.28, width * 0.12, 12)
        glPopMatrix()
        # 6 šroubů
        glColor3f(0.22, 0.24, 0.28)
        for b in range(6):
            ba = (2.0 * math.pi * b) / 6.0
            bx = math.cos(ba) * rim_r * 0.44
            by = math.sin(ba) * rim_r * 0.44
            _box_at(bx, by, side * hw * 0.82, rim_r * 0.09, rim_r * 0.09, 0.05)
        glColor3f(0.78, 0.12, 0.12)

    glEndList()
    return dl


def build_curved_fender(inner_r: float = 0.82, outer_r: float = 0.91, width: float = 0.50) -> int:
    """Plynule zaoblený červený zadní blatník nad kolem."""
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)

    segs = 14
    a_start = math.radians(24.0)
    a_end = math.radians(156.0)
    hw = width * 0.5
    glColor3f(0.80, 0.11, 0.11)
    glBegin(GL_QUADS)
    for i in range(segs):
        a0 = a_start + (a_end - a_start) * (i / segs)
        a1 = a_start + (a_end - a_start) * ((i + 1) / segs)
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # Horní oblouk
        _quad(
            (c0 * outer_r, s0 * outer_r, -hw),
            (c1 * outer_r, s1 * outer_r, -hw),
            (c1 * outer_r, s1 * outer_r, hw),
            (c0 * outer_r, s0 * outer_r, hw),
        )
        # Vnitřní oblouk
        _quad(
            (c1 * inner_r, s1 * inner_r, -hw),
            (c0 * inner_r, s0 * inner_r, -hw),
            (c0 * inner_r, s0 * inner_r, hw),
            (c1 * inner_r, s1 * inner_r, hw),
        )
        # Boční lemy
        _quad(
            (c0 * inner_r, s0 * inner_r, hw),
            (c1 * inner_r, s1 * inner_r, hw),
            (c1 * outer_r, s1 * outer_r, hw),
            (c0 * outer_r, s0 * outer_r, hw),
        )
        _quad(
            (c1 * inner_r, s1 * inner_r, -hw),
            (c0 * inner_r, s0 * inner_r, -hw),
            (c0 * outer_r, s0 * outer_r, -hw),
            (c1 * outer_r, s1 * outer_r, -hw),
        )
    glEnd()
    glEndList()
    return dl


def build_zetor_chassis() -> int:
    """Detailní procedurální karoserie Zetoru 7245 (zkosená kapota, maska, kabina, sedačka, zrcátka)."""
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)

    # Tmavý podvozek a převodovka
    glColor3f(0.14, 0.16, 0.19)
    _box_at(0.12, 0.66, 0.0, 2.72, 0.34, 0.74)
    # Přední náprava (kyvná)
    _box_at(1.02, 0.46, 0.0, 0.22, 0.18, 1.32)
    # Zadní portálová náprava
    _box_at(-0.82, 0.76, 0.0, 0.34, 0.30, 1.62)

    # Litinová přední závaží (sada desek)
    glColor3f(0.10, 0.11, 0.13)
    for zi in range(-3, 4):
        _box_at(1.66, 0.72, zi * 0.115, 0.28, 0.50, 0.095)

    # Zkosená a zkosenými hranami tvořená kapota Zetor 7245
    hood_prof = [
        (-0.26, 0.86),
        (1.48, 0.86),
        (1.52, 1.44),
        (1.38, 1.58),
        (-0.26, 1.66),
    ]
    glColor3f(0.84, 0.12, 0.12)
    _build_extruded_profile(hood_prof, -0.44, 0.44)

    # Horní zaoblené víko kapoty
    glColor3f(0.88, 0.14, 0.14)
    _box_at(0.58, 1.62, 0.0, 1.62, 0.08, 0.72)

    # Bílé pruhy a nápisové lišty po bocích kapoty
    glColor3f(0.95, 0.95, 0.93)
    for sz in (-0.452, 0.452):
        _box_at(0.60, 1.40, sz, 1.46, 0.09, 0.025)
        # Větrací mřížky na bocích kapoty
        glColor3f(0.11, 0.12, 0.14)
        for lx in (0.18, 0.32, 0.46, 0.60, 0.74):
            _box_at(lx, 1.16, sz * 1.002, 0.05, 0.32, 0.022)
        glColor3f(0.95, 0.95, 0.93)

    # Černá přední maska chladiče s vodorovnými žebry
    glColor3f(0.09, 0.10, 0.12)
    _box_at(1.51, 1.22, 0.0, 0.07, 0.62, 0.76)
    glColor3f(0.28, 0.31, 0.35)
    for ry in (0.98, 1.07, 1.16, 1.25, 1.34, 1.43):
        _box_at(1.545, ry, 0.0, 0.02, 0.03, 0.66)

    # Vertikální výfukový komínek + tlumič + zahnutá koncovka
    glColor3f(0.10, 0.11, 0.13)
    _cylinder_y(0.055, 0.42, 10, 0.72, 1.56, 0.50)
    _cylinder_y(0.088, 0.42, 12, 0.72, 1.88, 0.50)
    _cylinder_y(0.045, 0.38, 10, 0.72, 2.24, 0.50)

    # Schůdky do kabiny
    glColor3f(0.18, 0.20, 0.24)
    for sz in (-0.64, 0.64):
        _box_at(-0.22, 0.78, sz, 0.34, 0.05, 0.20)
        _box_at(-0.22, 0.54, sz * 1.04, 0.34, 0.05, 0.20)

    # Palubní deska, volant a sedačka uvnitř kabiny
    glColor3f(0.16, 0.18, 0.20)
    _box_at(-0.30, 1.62, 0.0, 0.28, 0.28, 0.96)
    # Sedačka řidiče
    glColor3f(0.18, 0.15, 0.13)
    _box_at(-0.92, 1.56, 0.0, 0.44, 0.12, 0.44)
    _box_at(-1.12, 1.82, 0.0, 0.10, 0.48, 0.42)
    # Volant
    glPushMatrix()
    glTranslatef(-0.46, 1.84, 0.0)
    glRotatef(-28.0, 0.0, 0.0, 1.0)
    glColor3f(0.08, 0.09, 0.10)
    glBegin(GL_QUAD_STRIP)
    for i in range(13):
        a = (2.0 * math.pi * i) / 12.0
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(0.0, math.cos(a) * 0.17, math.sin(a) * 0.17)
        glVertex3f(0.03, math.cos(a) * 0.21, math.sin(a) * 0.21)
    glEnd()
    glPopMatrix()

    # Spodní rám kabiny (červeno-černý)
    glColor3f(0.14, 0.16, 0.19)
    _box_at(-0.76, 1.32, 0.0, 1.28, 0.30, 1.18)

    # Sloupky bezpečnostní kabiny BK 7011
    glColor3f(0.12, 0.13, 0.16)
    for cx, tilt in [(-1.35, -4.0), (-0.18, 5.0)]:
        for cz in (-0.56, 0.56):
            glPushMatrix()
            glTranslatef(cx, 1.98, cz)
            glRotatef(tilt, 0.0, 0.0, 1.0)
            _box_at(0.0, 0.0, 0.0, 0.075, 0.92, 0.075)
            glPopMatrix()

    # Zpětná zrcátka na trubkových držácích
    for sz in (-1.0, 1.0):
        glColor3f(0.14, 0.16, 0.19)
        _box_at(-0.20, 2.08, sz * 0.72, 0.03, 0.03, 0.30)
        _box_at(-0.20, 2.04, sz * 0.88, 0.05, 0.24, 0.14)

    # Krémová střecha kabiny se zkoseným lemem a poklopem
    glColor3f(0.95, 0.94, 0.90)
    _box_at(-0.76, 2.42, 0.0, 1.46, 0.11, 1.36)
    _box_at(-0.76, 2.50, 0.0, 1.34, 0.09, 1.24)
    # Výklopný střešní poklop
    glColor3f(0.86, 0.85, 0.81)
    _box_at(-0.72, 2.57, 0.0, 0.58, 0.06, 0.62)

    # Poloprůhledná skla kabiny
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glColor4f(0.56, 0.78, 0.94, 0.34)
    _box_at(-0.76, 1.98, 0.0, 1.12, 0.80, 1.10)
    glDisable(GL_BLEND)

    glEndList()
    return dl


def build_curved_rear_plow(width: float = 3.74, height: float = 0.86) -> int:
    """Procedurálně tvarovaná prohnutá zadní radlice s výztuhami, kluzáky a A-rámem."""
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)

    segs = 10
    hw = width * 0.5
    curve_depth = 0.28
    thick = 0.065

    # Zakřivený plech radlice (moldboard)
    for i in range(segs):
        t0 = i / segs
        t1 = (i + 1) / segs
        y0 = (t0 - 0.5) * height
        y1 = (t1 - 0.5) * height
        # Parabolické prohnutí směrem vzad (-X hrne sníh)
        x0 = -math.sin(t0 * math.pi) * curve_depth
        x1 = -math.sin(t1 * math.pi) * curve_depth

        # Střídání oranžové barvy a horního výstražného pásu
        if t0 > 0.72:
            glColor3f(0.96, 0.60, 0.05)
        else:
            glColor3f(0.95, 0.56, 0.04)

        glBegin(GL_QUADS)
        # Pracovní čelo (-X)
        _quad((x0 - thick * 0.5, y0, -hw), (x0 - thick * 0.5, y0, hw),
              (x1 - thick * 0.5, y1, hw), (x1 - thick * 0.5, y1, -hw))
        # Zadní strana (+X)
        _quad((x1 + thick * 0.5, y1, -hw), (x1 + thick * 0.5, y1, hw),
              (x0 + thick * 0.5, y0, hw), (x0 + thick * 0.5, y0, -hw))
        glEnd()

    # Výstražné šikmé černé pruhy na horní hraně
    glColor3f(0.10, 0.12, 0.15)
    for pz in (-1.52, -1.02, -0.52, 0.0, 0.52, 1.02, 1.52):
        _box_at(-0.22, 0.24, pz, 0.04, 0.20, 0.22)

    # Boční vodicí čela (křídla radlice)
    glColor3f(0.82, 0.45, 0.04)
    for side in (-1.0, 1.0):
        zs = side * hw
        _box_at(-0.14, 0.0, zs, 0.36, height * 0.94, 0.055)

    # Spodní výměnný ocelový/gumový břit
    glColor3f(0.82, 0.86, 0.90)
    _box_at(-0.02, -height * 0.5 - 0.045, 0.0, 0.14, 0.11, width + 0.04)

    # Zadní svislá výztužná žebra a vodorovný nosník
    glColor3f(0.20, 0.23, 0.27)
    _box_at(0.10, 0.05, 0.0, 0.12, 0.14, width * 0.94)
    for rz in (-1.35, -0.68, 0.0, 0.68, 1.35):
        _box_at(0.08, 0.0, rz, 0.24, height * 0.82, 0.075)

    # Otočný čep a rám závěsu radlice
    glColor3f(0.15, 0.17, 0.20)
    _cylinder_y(0.11, 0.62, 12, 0.28, -0.22, 0.0)
    _box_at(0.28, 0.32, 0.0, 0.26, 0.14, 0.38)

    glEndList()
    return dl


def build_spruce_tree() -> int:
    """Procedurální zasněžený smrk s hvězdicovitými větvemi (nikoli prostý kužel)."""
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)

    # Kmen s kořenovým náběhem
    glColor3f(0.30, 0.19, 0.11)
    _cylinder_y(0.24, 1.45, 10, 0.0, 0.0, 0.0)

    # 4 patra zubatých smrkových větví se sněhem
    tiers = [
        (1.05, 1.75, 1.85, 11),
        (2.05, 1.42, 1.75, 10),
        (2.98, 1.05, 1.55, 9),
        (3.82, 0.68, 1.35, 8),
    ]
    for y0, base_r, h, points in tiers:
        apex = (0.0, y0 + h, 0.0)
        # Zelená spodní část větví
        glColor3f(0.08, 0.28, 0.15)
        glBegin(GL_TRIANGLES)
        for i in range(points * 2):
            a0 = (2.0 * math.pi * i) / (points * 2)
            a1 = (2.0 * math.pi * (i + 1)) / (points * 2)
            r0 = base_r if i % 2 == 0 else base_r * 0.66
            r1 = base_r if (i + 1) % 2 == 0 else base_r * 0.66
            droop0 = -0.16 if i % 2 == 0 else 0.08
            droop1 = -0.16 if (i + 1) % 2 == 0 else 0.08
            p0 = (math.cos(a0) * r0, y0 + droop0, math.sin(a0) * r0)
            p1 = (math.cos(a1) * r1, y0 + droop1, math.sin(a1) * r1)
            _tri(apex, p1, p0)
        glEnd()

        # Sněhová pokrývka na horní straně každé větve
        glColor3f(0.92, 0.96, 1.0)
        glBegin(GL_TRIANGLES)
        for i in range(points):
            a0 = (2.0 * math.pi * i) / points
            da = math.pi / points * 0.55
            p_top = (math.cos(a0) * 0.12, y0 + h * 0.92, math.sin(a0) * 0.12)
            p_l = (math.cos(a0 - da) * base_r * 0.64, y0 + h * 0.24, math.sin(a0 - da) * base_r * 0.64)
            p_tip = (math.cos(a0) * base_r * 0.92, y0 + 0.02, math.sin(a0) * base_r * 0.92)
            p_r = (math.cos(a0 + da) * base_r * 0.64, y0 + h * 0.24, math.sin(a0 + da) * base_r * 0.64)
            _tri(p_top, p_tip, p_l)
            _tri(p_top, p_r, p_tip)
        glEnd()

    glEndList()
    return dl


def build_parked_car() -> int:
    """Procedurální tvarované osobní auto (silueta Škoda, zkosené čelní sklo, nárazníky, kola)."""
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)

    # Profil karoserie (boční pohled)
    prof = [
        (-1.72, 0.28),
        (1.72, 0.28),
        (1.72, 0.68),
        (1.52, 0.84),
        (0.86, 0.90),
        (0.42, 1.38),
        (-0.88, 1.38),
        (-1.42, 0.94),
        (-1.72, 0.82),
    ]
    _build_extruded_profile(prof, -0.78, 0.78)

    # Tmavá okna (čelní, zadní, boční)
    glColor3f(0.11, 0.15, 0.21)
    _box_at(-0.22, 1.12, 0.0, 1.62, 0.42, 1.59)
    # Sníh na střeše auta
    glColor3f(0.93, 0.96, 1.0)
    _box_at(-0.23, 1.42, 0.0, 1.24, 0.09, 1.38)
    # Nárazníky
    glColor3f(0.14, 0.16, 0.18)
    _box_at(1.74, 0.34, 0.0, 0.14, 0.20, 1.60)
    _box_at(-1.74, 0.34, 0.0, 0.14, 0.20, 1.60)
    # Světla
    glDisable(GL_LIGHTING)
    glColor3f(0.98, 0.92, 0.65)
    for sz in (-0.54, 0.54):
        _box_at(1.74, 0.66, sz, 0.06, 0.15, 0.26)
    glColor3f(0.85, 0.14, 0.14)
    for sz in (-0.54, 0.54):
        _box_at(-1.74, 0.66, sz, 0.06, 0.15, 0.26)
    glEnable(GL_LIGHTING)

    # Kola s disky
    for wx in (-1.06, 1.06):
        for wz in (-0.79, 0.79):
            glColor3f(0.08, 0.09, 0.10)
            _cylinder_z(0.32, 0.22, 14, wx, 0.32, wz)
            glColor3f(0.75, 0.78, 0.82)
            _cylinder_z(0.18, 0.24, 10, wx, 0.32, wz)

    glEndList()
    return dl


class ProceduralAssets:
    """Sbírka všech zkompilovaných procedurálních 3D modelů."""

    def __init__(self) -> None:
        self.rear_wheel = build_tractor_wheel(outer_r=0.76, width=0.44, rim_r=0.43, lugs=16)
        self.front_wheel = build_tractor_wheel(outer_r=0.46, width=0.28, rim_r=0.25, lugs=12)
        self.fender = build_curved_fender()
        self.zetor_chassis = build_zetor_chassis()
        self.rear_plow = build_curved_rear_plow()
        self.spruce_tree = build_spruce_tree()
        self.parked_car = build_parked_car()

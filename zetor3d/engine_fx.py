"""
Grafické efekty pro Zetor 7245 — Odklízení sněhu 3D.
- Per-pixel GLSL shader pro sníh (dvojvrstvý třpyt krystalků, zimní SSS, mokrý asfalt,
  dynamický dopad světla z majáku, světlometů a až 4 pouličních lamp)
- Procedurální zasněžený horský horizont + zářící zimní slunce / měsíc
- Měkké kontaktní stíny pod traktorem a zadní radlicí
- Objemové kužely světlometů, pracovního světla a záře majáku
"""

from __future__ import annotations

import math
from OpenGL.GL import *
from OpenGL.GL import shaders


SNOW_VERT = """
#version 120
varying vec3 vWorldPos;
varying vec3 vNormal;
varying vec3 vColor;
varying float vFogDepth;

void main() {
    vec4 wp = gl_ModelViewMatrix * gl_Vertex;
    vWorldPos = gl_Vertex.xyz;
    vNormal = normalize(gl_Normal);
    vColor = gl_Color.rgb;
    vFogDepth = length(wp.xyz);
    gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
"""

SNOW_FRAG = """
#version 120
varying vec3 vWorldPos;
varying vec3 vNormal;
varying vec3 vColor;
varying float vFogDepth;

uniform vec3 uLightDir;
uniform vec3 uLightColor;
uniform vec3 uAmbientColor;
uniform vec3 uFogColor;
uniform float uFogStart;
uniform float uFogEnd;
uniform vec3 uCamPos;
uniform vec3 uBeaconPos;
uniform float uBeaconInt;
uniform float uTime;
uniform float uLightsOn;
uniform vec3 uTractorPos;
uniform vec2 uTractorFwd;
uniform int uLampCount;
uniform vec3 uLamps[4];

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

void main() {
    vec3 N = normalize(vNormal);
    vec3 V = normalize(uCamPos - vWorldPos);
    vec3 L = normalize(uLightDir);

    float ndl = max(dot(N, L), 0.0);
    float snowAmt = smoothstep(0.03, 0.14, vWorldPos.y);

    // Zimní subsurface scattering (chladný modravý rozptyl světla v závějích)
    float sss = pow(max(dot(V, -L + N * 0.45), 0.0), 2.3) * 0.18 * snowAmt;
    // Jemný Fresnel lesk na hranách sněhových mantinelů
    float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.2) * 0.16 * snowAmt;

    vec3 diff = uLightColor * ndl;
    vec3 amb = uAmbientColor + vec3(0.06, 0.10, 0.18) * (1.0 - ndl) * snowAmt;

    // Mokro-ledový lesk vyčištěného asfaltu
    vec3 H = normalize(L + V);
    float ndh = max(dot(N, H), 0.0);
    float specAsphalt = pow(ndh, 32.0) * 0.34 * (1.0 - snowAmt);

    // Dvojvrstvý procedurální třpyt sněhových krystalků
    vec2 cell1 = floor(vWorldPos.xz * 9.0);
    float r1 = hash21(cell1);
    float g1 = pow(max(dot(N, normalize(H + vec3(r1 - 0.5, 0.0, fract(r1 * 17.3) - 0.5) * 0.48)), 0.0), 54.0);
    vec2 cell2 = floor(vWorldPos.xz * 19.0 + vec2(3.1, 7.7));
    float r2 = hash21(cell2);
    float g2 = pow(max(dot(N, normalize(H + vec3(r2 - 0.5, 0.0, fract(r2 * 23.1) - 0.5) * 0.55)), 0.0), 40.0);
    float sparkle = (step(0.90, r1) * g1 * 1.15 + step(0.93, r2) * g2 * 0.85) * snowAmt;

    // Dynamický oranžový maják
    vec3 bVec = uBeaconPos - vWorldPos;
    float bDist = length(bVec);
    vec3 bLight = vec3(1.0, 0.50, 0.06) * (uBeaconInt / (1.0 + bDist * bDist * 0.075));
    bLight *= max(dot(N, normalize(bVec)), 0.14);

    // Pouliční lampy (teplé zlatavé kaluže světla na sněhu i asfaltu)
    vec3 lampLight = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        if (i < uLampCount) {
            vec3 lv = uLamps[i] - vWorldPos;
            float ld = length(lv);
            float att = 1.0 / (1.0 + ld * ld * 0.055);
            lampLight += vec3(1.0, 0.82, 0.48) * (att * 0.92 * max(dot(N, normalize(lv)), 0.15));
        }
    }

    // Přední světlomety + zadní pracovní světlo na radlici
    vec3 headLight = vec3(0.0);
    if (uLightsOn > 0.5) {
        vec2 toP = vWorldPos.xz - uTractorPos.xz;
        float dist = length(toP);
        if (dist > 0.5 && dist < 20.0) {
            vec2 dirP = toP / dist;
            float fwdDot = dot(dirP, uTractorFwd);
            float coneF = smoothstep(0.66, 0.94, fwdDot) * (1.0 - dist / 20.0);
            float coneR = smoothstep(0.56, 0.90, -fwdDot) * (1.0 - min(1.0, dist / 10.5));
            headLight = vec3(1.0, 0.95, 0.72) * (coneF * 0.88) + vec3(0.84, 0.94, 1.0) * (coneR * 0.62);
            sparkle += (coneF + coneR) * step(0.88, r2) * 0.42 * snowAmt;
        }
    }

    vec3 col = vColor * (amb + diff + bLight + lampLight + headLight)
             + vec3(sss * 0.55 + fresnel * 0.7, sss * 0.78 + fresnel * 0.85, sss + fresnel)
             + vec3(specAsphalt + sparkle);

    float fogF = clamp((vFogDepth - uFogStart) / max(1.0, uFogEnd - uFogStart), 0.0, 1.0);
    col = mix(col, uFogColor, fogF);

    gl_FragColor = vec4(col, 1.0);
}
"""


class EpicFX:
    """Správce GLSL shaderů, horského horizontu, slunce/měsíce a objemových světel."""

    def __init__(self) -> None:
        self.snow_prog = None
        self.uniforms = {}
        try:
            vs = shaders.compileShader(SNOW_VERT, GL_VERTEX_SHADER)
            fs = shaders.compileShader(SNOW_FRAG, GL_FRAGMENT_SHADER)
            self.snow_prog = shaders.compileProgram(vs, fs)
            for name in (
                "uLightDir", "uLightColor", "uAmbientColor", "uFogColor",
                "uFogStart", "uFogEnd", "uCamPos", "uBeaconPos", "uBeaconInt",
                "uTime", "uLightsOn", "uTractorPos", "uTractorFwd",
                "uLampCount", "uLamps",
            ):
                self.uniforms[name] = glGetUniformLocation(self.snow_prog, name)
        except Exception:
            self.snow_prog = None

        self.sky_list = self._build_mountain_horizon()

    def _build_mountain_horizon(self) -> int:
        dl = glGenLists(1)
        glNewList(dl, GL_COMPILE)
        segs = 80
        radius = 88.0
        glBegin(GL_QUAD_STRIP)
        for i in range(segs + 1):
            a = (2.0 * math.pi * i) / segs
            ca, sa = math.cos(a), math.sin(a)
            h = (
                10.5
                + 5.6 * math.sin(a * 5.0 + 0.6)
                + 3.6 * math.cos(a * 11.0 - 0.3)
                + 2.1 * math.sin(a * 19.0)
            )
            glColor3f(0.44, 0.54, 0.68)
            glVertex3f(ca * radius, -0.5, sa * radius)
            glColor3f(0.92, 0.96, 1.0)
            glVertex3f(ca * (radius + 6.5), h, sa * (radius + 6.5))
        glEnd()
        glEndList()
        return dl

    def draw_horizon(self, sky_rgb: tuple[float, float, float], dusk: float = 0.2) -> None:
        glDisable(GL_LIGHTING)
        glPushMatrix()
        glCallList(self.sky_list)
        # Zářící zimní slunce / měsíc na obloze
        glPushMatrix()
        glTranslatef(42.0, 38.0 - dusk * 10.0, -72.0)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        col = (1.0, 0.92, 0.72) if dusk < 0.4 else (0.82, 0.89, 1.0)
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*col, 0.95)
        glVertex3f(0.0, 0.0, 0.0)
        glColor4f(*col, 0.0)
        for i in range(19):
            a = (2.0 * math.pi * i) / 18.0
            glVertex3f(math.cos(a) * 9.5, math.sin(a) * 9.5, 0.0)
        glEnd()
        glDisable(GL_BLEND)
        glPopMatrix()
        glPopMatrix()
        glEnable(GL_LIGHTING)

    def bind_snow_shader(
        self,
        cam_pos,
        beacon_pos,
        beacon_int: float,
        sky_rgb,
        dusk: float,
        time_s: float,
        lights_on: bool,
        tractor_pos,
        tractor_fwd,
        lamps: list[tuple[float, float, float]],
    ) -> bool:
        if self.snow_prog is None:
            return False
        glUseProgram(self.snow_prog)
        u = self.uniforms
        sun_int = 0.98 - dusk * 0.55
        glUniform3f(u["uLightDir"], 0.45, 0.80, 0.38)
        glUniform3f(u["uLightColor"], sun_int, sun_int * 0.98, sun_int * 1.03)
        glUniform3f(u["uAmbientColor"], 0.36 - dusk * 0.14, 0.42 - dusk * 0.12, 0.50 - dusk * 0.08)
        glUniform3f(u["uFogColor"], *sky_rgb)
        glUniform1f(u["uFogStart"], 34.0)
        glUniform1f(u["uFogEnd"], 96.0)
        glUniform3f(u["uCamPos"], float(cam_pos[0]), float(cam_pos[1]), float(cam_pos[2]))
        glUniform3f(u["uBeaconPos"], float(beacon_pos[0]), float(beacon_pos[1]), float(beacon_pos[2]))
        glUniform1f(u["uBeaconInt"], float(beacon_int))
        glUniform1f(u["uTime"], float(time_s))
        glUniform1f(u["uLightsOn"], 1.0 if lights_on else 0.0)
        glUniform3f(u["uTractorPos"], float(tractor_pos[0]), 0.0, float(tractor_pos[1]))
        glUniform2f(u["uTractorFwd"], float(tractor_fwd[0]), float(tractor_fwd[1]))

        cnt = min(4, len(lamps))
        glUniform1i(u["uLampCount"], cnt)
        if cnt > 0:
            flat = []
            for i in range(4):
                if i < cnt:
                    flat.extend(lamps[i])
                else:
                    flat.extend((0.0, -50.0, 0.0))
            glUniform3fv(u["uLamps"], 4, flat)
        return True

    def unbind_shader(self) -> None:
        if self.snow_prog is not None:
            glUseProgram(0)

    def draw_contact_shadow(self, x: float, y: float, z: float, rx: float, rz: float, yaw: float = 0.0, alpha: float = 0.36) -> None:
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(-math.degrees(yaw), 0.0, 1.0, 0.0)
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(0.03, 0.05, 0.09, alpha)
        glVertex3f(0.0, 0.0, 0.0)
        glColor4f(0.03, 0.05, 0.09, 0.0)
        segs = 18
        for i in range(segs + 1):
            a = (2.0 * math.pi * i) / segs
            glVertex3f(math.cos(a) * rx, 0.0, math.sin(a) * rz)
        glEnd()
        glPopMatrix()
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    def draw_volumetric_lights(self, tx: float, tz: float, yaw: float, beacon_on: bool, beacon_phase: float, lights_on: bool) -> None:
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDepthMask(GL_FALSE)

        glPushMatrix()
        glTranslatef(tx, 0.0, tz)
        glRotatef(-math.degrees(yaw), 0.0, 1.0, 0.0)

        if lights_on:
            for sz in (-0.30, 0.30):
                glBegin(GL_TRIANGLES)
                glColor4f(1.0, 0.94, 0.68, 0.26)
                glVertex3f(1.56, 1.24, sz)
                glColor4f(1.0, 0.92, 0.62, 0.0)
                glVertex3f(10.0, 0.12, sz - 2.5)
                glVertex3f(10.0, 0.12, sz + 2.5)
                glEnd()
            glBegin(GL_TRIANGLES)
            glColor4f(0.84, 0.94, 1.0, 0.22)
            glVertex3f(-1.42, 2.25, 0.0)
            glColor4f(0.84, 0.94, 1.0, 0.0)
            glVertex3f(-6.2, 0.10, -2.7)
            glVertex3f(-6.2, 0.10, 2.7)
            glEnd()

        if beacon_on:
            pulse = 0.45 + 0.55 * max(0.0, math.sin(beacon_phase))
            r = 0.95 + pulse * 0.78
            glPushMatrix()
            glTranslatef(-0.76, 2.66, 0.38)
            glBegin(GL_TRIANGLE_FAN)
            glColor4f(1.0, 0.56, 0.08, 0.54 * pulse)
            glVertex3f(0.0, 0.0, 0.0)
            glColor4f(1.0, 0.45, 0.0, 0.0)
            for i in range(13):
                a = (2.0 * math.pi * i) / 12.0
                glVertex3f(math.cos(a) * r, math.sin(a) * r, 0.0)
            glEnd()
            glBegin(GL_TRIANGLE_FAN)
            glColor4f(1.0, 0.56, 0.08, 0.48 * pulse)
            glVertex3f(0.0, 0.0, 0.0)
            glColor4f(1.0, 0.45, 0.0, 0.0)
            for i in range(13):
                a = (2.0 * math.pi * i) / 12.0
                glVertex3f(0.0, math.sin(a) * r, math.cos(a) * r)
            glEnd()
            glPopMatrix()

        glPopMatrix()
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

"""
Grafické efekty pro Zetor 7245 — Epic 3D edice.
Obsahuje:
- Per-pixel GLSL shader pro sníh (mikro-třpyt, subsurface modrý stín, mokrý asfalt)
- Procedurální zimní sky dome se zasněženým horským horizontem
- Měkké kontaktní stíny pod traktorem, radlicí, auty a stromy
- Objemové kužely světlometů, pracovního světla a pouličních lamp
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
    // Jemný zimní subsurface scattering (modravý nádech ve stínu hlubokého sněhu)
    float snowAmt = smoothstep(0.03, 0.16, vWorldPos.y);
    float sss = pow(max(dot(V, -L + N * 0.45), 0.0), 2.5) * 0.16 * snowAmt;

    vec3 diff = uLightColor * ndl;
    vec3 amb = uAmbientColor + vec3(0.05, 0.09, 0.16) * (1.0 - ndl) * snowAmt;

    // Specular: mokrý asfalt vs. třpytivý sníh
    vec3 H = normalize(L + V);
    float ndh = max(dot(N, H), 0.0);
    float specAsphalt = pow(ndh, 28.0) * 0.28 * (1.0 - snowAmt);

    // Procedurální mikro-třpyt krystalků sněhu
    vec2 cell = floor(vWorldPos.xz * 7.5);
    float r = hash21(cell);
    float glint = pow(max(dot(N, normalize(H + vec3(r - 0.5, 0.0, fract(r * 13.7) - 0.5) * 0.42)), 0.0), 48.0);
    float sparkle = step(0.92, r) * glint * 0.95 * snowAmt;

    // Oranžové dynamické světlo z majáku
    vec3 bVec = uBeaconPos - vWorldPos;
    float bDist = length(bVec);
    vec3 bLight = vec3(1.0, 0.50, 0.06) * (uBeaconInt / (1.0 + bDist * bDist * 0.085));
    bLight *= max(dot(N, normalize(bVec)), 0.12);

    // Přední světlomety + zadní pracovní světlo na sněhu
    vec3 headLight = vec3(0.0);
    if (uLightsOn > 0.5) {
        vec2 toP = vWorldPos.xz - uTractorPos.xz;
        float dist = length(toP);
        if (dist > 0.5 && dist < 18.0) {
            vec2 dirP = toP / dist;
            float fwdDot = dot(dirP, uTractorFwd);
            float coneF = smoothstep(0.68, 0.95, fwdDot) * (1.0 - dist / 18.0);
            float coneR = smoothstep(0.60, 0.92, -fwdDot) * (1.0 - min(1.0, dist / 9.5));
            headLight = vec3(1.0, 0.95, 0.72) * (coneF * 0.75) + vec3(0.84, 0.93, 1.0) * (coneR * 0.52);
        }
    }

    vec3 col = vColor * (amb + diff + bLight + headLight) + vec3(sss * 0.6, sss * 0.8, sss) + vec3(specAsphalt + sparkle);

    // Lineární zimní mlha
    float fogF = clamp((vFogDepth - uFogStart) / max(1.0, uFogEnd - uFogStart), 0.0, 1.0);
    col = mix(col, uFogColor, fogF);

    gl_FragColor = vec4(col, 1.0);
}
"""


class EpicFX:
    """Správce shaderů, oblohy, hor a objemových světel."""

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
            ):
                self.uniforms[name] = glGetUniformLocation(self.snow_prog, name)
        except Exception:
            self.snow_prog = None

        self.sky_list = self._build_mountain_horizon()

    def _build_mountain_horizon(self) -> int:
        """Procedurální zasněžené horské štíty kolem celé mapy."""
        dl = glGenLists(1)
        glNewList(dl, GL_COMPILE)
        segs = 64
        radius = 88.0
        glBegin(GL_QUAD_STRIP)
        for i in range(segs + 1):
            a = (2.0 * math.pi * i) / segs
            ca, sa = math.cos(a), math.sin(a)
            # Kombinace harmonických vln pro přirozené hory
            h = (
                9.5
                + 5.2 * math.sin(a * 5.0 + 0.6)
                + 3.4 * math.cos(a * 11.0 - 0.3)
                + 1.8 * math.sin(a * 19.0)
            )
            # Temnější úpatí
            glColor3f(0.46, 0.56, 0.68)
            glVertex3f(ca * radius, -0.5, sa * radius)
            # Zasněžený hřeben
            glColor3f(0.90, 0.94, 0.99)
            glVertex3f(ca * (radius + 6.0), h, sa * (radius + 6.0))
        glEnd()
        glEndList()
        return dl

    def draw_horizon(self, sky_rgb: tuple[float, float, float]) -> None:
        glDisable(GL_LIGHTING)
        glPushMatrix()
        glCallList(self.sky_list)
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
    ) -> bool:
        if self.snow_prog is None:
            return False
        glUseProgram(self.snow_prog)
        u = self.uniforms
        sun_int = 0.96 - dusk * 0.55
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
        return True

    def unbind_shader(self) -> None:
        if self.snow_prog is not None:
            glUseProgram(0)

    def draw_contact_shadow(self, x: float, y: float, z: float, rx: float, rz: float, yaw: float = 0.0, alpha: float = 0.36) -> None:
        """Měkký kontaktní elipsový stín na zemi pod objektem."""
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
        """Objemové světelné kužely světlometů, pracovního světla a záře majáku."""
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)  # aditivní záře
        glDepthMask(GL_FALSE)

        glPushMatrix()
        glTranslatef(tx, 0.0, tz)
        glRotatef(-math.degrees(yaw), 0.0, 1.0, 0.0)

        if lights_on:
            # Přední kužely světlometů
            for sz in (-0.30, 0.30):
                glBegin(GL_TRIANGLES)
                glColor4f(1.0, 0.94, 0.68, 0.24)
                glVertex3f(1.56, 1.24, sz)
                glColor4f(1.0, 0.92, 0.62, 0.0)
                glVertex3f(9.2, 0.12, sz - 2.3)
                glVertex3f(9.2, 0.12, sz + 2.3)
                glEnd()
            # Zadní pracovní světlo mířící na radlici
            glBegin(GL_TRIANGLES)
            glColor4f(0.84, 0.94, 1.0, 0.20)
            glVertex3f(-1.42, 2.25, 0.0)
            glColor4f(0.84, 0.94, 1.0, 0.0)
            glVertex3f(-5.8, 0.10, -2.5)
            glVertex3f(-5.8, 0.10, 2.5)
            glEnd()

        if beacon_on:
            pulse = 0.45 + 0.55 * max(0.0, math.sin(beacon_phase))
            # Oranžová záře kolem majáku
            r = 0.9 + pulse * 0.7
            glPushMatrix()
            glTranslatef(-0.76, 2.66, 0.38)
            glBegin(GL_TRIANGLE_FAN)
            glColor4f(1.0, 0.56, 0.08, 0.50 * pulse)
            glVertex3f(0.0, 0.0, 0.0)
            glColor4f(1.0, 0.45, 0.0, 0.0)
            for i in range(13):
                a = (2.0 * math.pi * i) / 12.0
                glVertex3f(math.cos(a) * r, math.sin(a) * r, 0.0)
            glEnd()
            glBegin(GL_TRIANGLE_FAN)
            glColor4f(1.0, 0.56, 0.08, 0.46 * pulse)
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

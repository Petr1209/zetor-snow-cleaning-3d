"""
Pokročilý fyzikální engine sněhu pro Zetor 7245 — Odklízení sněhu 3D.
Dvouvrstvý model (sypký prašan + udusaný sníh), relaxace svahů (angle of repose),
komprese stop pneumatik s vyvýšenými okraji a přelévání sněhu přes boky radlice.
"""

from __future__ import annotations

import math
import numpy as np


class SnowPhysicsEngine:
    def __init__(
        self,
        world_w: float,
        world_d: float,
        grid_x: int = 120,
        grid_z: int = 80,
        max_snow: float = 1.05,
        clean_threshold: float = 0.065,
    ) -> None:
        self.world_w = world_w
        self.world_d = world_d
        self.half_w = world_w * 0.5
        self.half_d = world_d * 0.5
        self.grid_x = grid_x
        self.grid_z = grid_z
        self.cell_x = world_w / (grid_x - 1)
        self.cell_z = world_d / (grid_z - 1)
        self.max_snow = max_snow
        self.clean_threshold = clean_threshold

        # Souřadnice vrcholů
        xs = np.linspace(-self.half_w, self.half_w, grid_x, dtype=np.float32)
        zs = np.linspace(-self.half_d, self.half_d, grid_z, dtype=np.float32)
        self.gx, self.gz = np.meshgrid(xs, zs)

        # Dvouvrstvý sníh:
        # loose  = čerstvý prašan (snadno se hrne a odletuje)
        # packed = udusaný/zhutněný sníh (koleje, okraje mantinelů)
        self.loose = np.zeros((grid_z, grid_x), dtype=np.float32)
        self.packed = np.zeros((grid_z, grid_x), dtype=np.float32)
        self.total = np.zeros((grid_z, grid_x), dtype=np.float32)
        self.tracks = np.zeros((grid_z, grid_x), dtype=np.float32)

        # Masky a podklad
        self.target_mask = np.zeros((grid_z, grid_x), dtype=bool)
        self.blocked_mask = np.zeros((grid_z, grid_x), dtype=bool)
        self.base_color = np.zeros((grid_z, grid_x, 3), dtype=np.float32)

        # Geometry buffers pro OpenGL
        self.verts = np.zeros((grid_z, grid_x, 3), dtype=np.float32)
        self.verts[:, :, 0] = self.gx
        self.verts[:, :, 2] = self.gz
        self.norms = np.zeros((grid_z, grid_x, 3), dtype=np.float32)
        self.norms[:, :, 1] = 1.0
        self.colors = np.ones((grid_z, grid_x, 3), dtype=np.float32)

        # Indexy trojúhelníků
        idx_list = []
        for r in range(grid_z - 1):
            row0 = r * grid_x
            row1 = (r + 1) * grid_x
            for c in range(grid_x - 1):
                i0 = row0 + c
                i1 = i0 + 1
                i2 = row1 + c
                i3 = i2 + 1
                idx_list.extend([i0, i2, i1, i1, i2, i3])
        self.indices = np.array(idx_list, dtype=np.uint32)

        # Množství sněhu nesené před radlicí (bow wave / val před čepelí)
        self.blade_load = 0.0
        self.max_blade_load = 6.5
        self.dirty = True
        self._relax_accum = 0.0

    # -------------------------------------------------------------------------
    # Inicializace úrovně
    # -------------------------------------------------------------------------
    def init_level(self, level: dict, start_x: float, start_z: float) -> int:
        self.tracks.fill(0.0)
        self.target_mask.fill(False)
        self.blocked_mask.fill(False)
        self.blade_load = 0.0

        # Zimní podklad mimo silnici
        tex = ((np.sin(self.gx * 2.4) * np.cos(self.gz * 2.1)) * 0.5 + 0.5) * 0.04
        self.base_color[:, :, 0] = 0.21 + tex
        self.base_color[:, :, 1] = 0.25 + tex
        self.base_color[:, :, 2] = 0.28 + tex

        # Cílové zóny (asfalt / kostková dlažba)
        for zx, zz, zw, zd, ztype in level["zones"]:
            m = (
                (self.gx >= zx) & (self.gx <= zx + zw)
                & (self.gz >= zz) & (self.gz <= zz + zd)
            )
            self.target_mask |= m
            if ztype == "asphalt":
                grain = ((np.sin(self.gx * 4.3 + self.gz * 2.7) * 0.5 + 0.5) * 0.045)
                self.base_color[m, 0] = 0.12 + grain[m]
                self.base_color[m, 1] = 0.14 + grain[m]
                self.base_color[m, 2] = 0.17 + grain[m]
                # Středová / okrajová žlutá čára na širokých cestách
                edge = m & (
                    (np.abs(self.gx - zx) < 0.35)
                    | (np.abs(self.gx - (zx + zw)) < 0.35)
                    | (np.abs(self.gz - zz) < 0.35)
                    | (np.abs(self.gz - (zz + zd)) < 0.35)
                )
                self.base_color[edge, 0] = 0.62
                self.base_color[edge, 1] = 0.52
                self.base_color[edge, 2] = 0.18
            else:
                cobble = ((np.floor(self.gx * 2.8) + np.floor(self.gz * 2.8)) % 2) * 0.065
                self.base_color[m, 0] = 0.23 + cobble[m]
                self.base_color[m, 1] = 0.25 + cobble[m]
                self.base_color[m, 2] = 0.29 + cobble[m]

        # Maska překážek
        for o in level["obstacles"]:
            k = o["kind"]
            if k in ("building", "woodpile", "island"):
                m = (
                    (self.gx >= o["x"] - 0.25) & (self.gx <= o["x"] + o["w"] + 0.25)
                    & (self.gz >= o["z"] - 0.25) & (self.gz <= o["z"] + o["d"] + 0.25)
                )
                self.blocked_mask |= m
            elif k == "tree":
                r = 0.85 * o["s"]
                self.blocked_mask |= ((self.gx - o["x"]) ** 2 + (self.gz - o["z"]) ** 2) <= r * r
            elif k == "car":
                self.blocked_mask |= ((self.gx - o["x"]) ** 2 + (self.gz - o["z"]) ** 2) <= 1.25 * 1.25

        self.target_mask &= ~self.blocked_mask

        # Přirozený zvlněný sníh
        base = (
            0.21
            + 0.045 * np.sin(self.gx * 0.32 + self.gz * 0.21)
            + 0.032 * np.cos(self.gx * 0.17 - self.gz * 0.39)
            + 0.015 * np.sin(self.gx * 0.9 - self.gz * 0.7)
        )
        self.loose = np.where(self.target_mask, base * 0.82, base * 0.95 + 0.10).astype(np.float32)
        self.packed = np.where(self.target_mask, base * 0.18, base * 0.20 + 0.04).astype(np.float32)

        for dx, dz, rx, rz, depth in level["drifts"]:
            dist2 = ((self.gx - dx) / rx) ** 2 + ((self.gz - dz) / rz) ** 2
            bell = np.clip(1.0 - dist2, 0.0, 1.0) ** 2
            self.loose += bell * depth * 0.80
            self.packed += bell * depth * 0.20

        # Mírně uježděný start
        d2 = (self.gx - start_x) ** 2 + (self.gz - start_z) ** 2
        self.loose = np.where(d2 < 2.6, self.loose * 0.25, self.loose)
        self.packed = np.where(d2 < 2.6, self.packed * 0.65, self.packed)

        self._sync_total()
        self.rebuild_mesh()
        return max(1, int(np.sum(self.target_mask)))

    # -------------------------------------------------------------------------
    # Vzorkování a dotazy
    # -------------------------------------------------------------------------
    def sample_height(self, wx: float, wz: float) -> float:
        gc = max(0, min(self.grid_x - 1, int(round((wx + self.half_w) / self.cell_x))))
        gr = max(0, min(self.grid_z - 1, int(round((wz + self.half_d) / self.cell_z))))
        return float(self.total[gr, gc])

    def count_clean(self) -> int:
        return int(np.sum((self.total < self.clean_threshold) & self.target_mask))

    # -------------------------------------------------------------------------
    # Komprese stop pneumatik (s vyvýšenými okraji po stranách koleje!)
    # -------------------------------------------------------------------------
    def stamp_wheel_track(self, wx: float, wz: float, perp_x: float, perp_z: float, heavy: bool = False) -> None:
        gc = int(round((wx + self.half_w) / self.cell_x))
        gr = int(round((wz + self.half_d) / self.cell_z))
        if gc < 1 or gc >= self.grid_x - 1 or gr < 1 or gr >= self.grid_z - 1:
            return
        if self.blocked_mask[gr, gc]:
            return
        l_amt = float(self.loose[gr, gc])
        if l_amt > 0.015:
            # Sníh se stlačí do udusané vrstvy a část se vytlačí do stran jako hřeben koleje
            squeezed = l_amt * (0.48 if heavy else 0.34)
            self.loose[gr, gc] -= squeezed
            self.packed[gr, gc] += squeezed * 0.42
            # Okraje koleje
            push_side = squeezed * 0.29
            for side in (-1, 1):
                sc = max(1, min(self.grid_x - 2, gc + int(round(perp_x * side))))
                sr = max(1, min(self.grid_z - 2, gr + int(round(perp_z * side))))
                if not self.blocked_mask[sr, sc]:
                    self.loose[sr, sc] = min(self.max_snow, self.loose[sr, sc] + push_side)
            self.tracks[gr, gc] = min(1.0, self.tracks[gr, gc] + (0.62 if heavy else 0.45))
            self.dirty = True

    # -------------------------------------------------------------------------
    # Posun sněhu zadní radlicí se zásobníkem (bow wave) a přeléváním do stran
    # -------------------------------------------------------------------------
    def apply_plow(
        self,
        cx: float,
        cz: float,
        bx: float,
        bz: float,
        half_w: float,
        mx: float,
        mz: float,
        is_rev: bool,
        plow_angle: float,
        turbo_on: bool,
        dt: float,
    ) -> tuple[float, list[tuple[float, float, float]]]:
        """Vrátí (celkové množství posunutého sněhu, seznam bodů pro částice spršky)."""
        scrape_eff = 0.94 if is_rev else 0.80
        push_dist = 0.88 if is_rev else 0.72
        side_factor = math.sin(plow_angle) * (-1.0 if is_rev else 1.0)
        sx_off = bx * side_factor * 0.92
        sz_off = bz * side_factor * 0.92

        moved = 0.0
        spray_pts: list[tuple[float, float, float]] = []
        samples = 22
        for s in range(samples + 1):
            t = (s / samples) * 2.0 - 1.0
            px = cx + bx * (t * half_w)
            pz = cz + bz * (t * half_w)

            for band in (-0.22, 0.22):
                wx = px + mx * band
                wz = pz + mz * band
                gc = int(round((wx + self.half_w) / self.cell_x))
                gr = int(round((wz + self.half_d) / self.cell_z))
                if gc < 1 or gc >= self.grid_x - 1 or gr < 1 or gr >= self.grid_z - 1:
                    continue
                if self.blocked_mask[gr, gc]:
                    continue

                l_h = float(self.loose[gr, gc])
                p_h = float(self.packed[gr, gc])
                h = l_h + p_h
                if h <= 0.018:
                    continue

                # Prašan jde dolů snadno, udusaný sníh klade větší odpor (turbo pomůže!)
                take_l = l_h * scrape_eff
                packed_eff = scrape_eff * (0.92 if turbo_on else 0.72)
                take_p = max(0.0, p_h - 0.012) * packed_eff
                taken = take_l + take_p
                self.loose[gr, gc] = max(0.0, l_h - take_l)
                self.packed[gr, gc] = max(0.0, p_h - take_p)
                self.tracks[gr, gc] = max(0.0, self.tracks[gr, gc] - 0.55)
                moved += taken
                self.blade_load = min(self.max_blade_load, self.blade_load + taken * 0.22)
                self.dirty = True

                # Uložení nahrnutého sněhu dopředu + boční skluz podle natočení radlice
                tx = wx + mx * push_dist + sx_off
                tz = wz + mz * push_dist + sz_off
                tc = max(1, min(self.grid_x - 2, int(round((tx + self.half_w) / self.cell_x))))
                tr = max(1, min(self.grid_z - 2, int(round((tz + self.half_d) / self.cell_z))))
                if not self.blocked_mask[tr, tc]:
                    dep = taken * 0.90
                    # Při vysokém zatížení radlice se více sněhu valí do boků (windrow!)
                    load_ratio = self.blade_load / self.max_blade_load
                    fwd_share = 0.68 * (1.0 - load_ratio * 0.42)
                    side_share = 1.0 - fwd_share
                    self.loose[tr, tc] = min(self.max_snow, self.loose[tr, tc] + dep * fwd_share)

                    bias = 1.0 if (t + side_factor * 1.1) >= 0.0 else -1.0
                    nc = max(1, min(self.grid_x - 2, tc + int(round(bx * bias))))
                    nr = max(1, min(self.grid_z - 2, tr + int(round(bz * bias))))
                    if not self.blocked_mask[nr, nc]:
                        self.packed[nr, nc] = min(self.max_snow, self.packed[nr, nc] + dep * side_share * 0.35)
                        self.loose[nr, nc] = min(self.max_snow, self.loose[nr, nc] + dep * side_share * 0.65)

            if moved > 0.06:
                # Pozice pro spršku sněhu na okraji a uprostřed radlice
                spray_pts.append((px, pz, abs(t)))

        # Postupné rozpouštění / odpadávání vlny před radlicí
        self.blade_load = max(0.0, self.blade_load - dt * 2.2)
        return moved, spray_pts

    # -------------------------------------------------------------------------
    # Relaxace svahů (angle of repose) — žádné nepřirozené ostré jehly!
    # -------------------------------------------------------------------------
    def relax_step(self, dt: float) -> None:
        self._relax_accum += dt
        if self._relax_accum < 0.065:
            return
        self._relax_accum = 0.0

        h = self.loose
        max_slope = 0.095  # přirozený sypký úhel čerstvého sněhu
        rate = 0.24
        changed = False

        # Vektorizované přesypávání do 4 směrů (jen horní sypká vrstva!)
        for axis, shift in ((0, 1), (0, -1), (1, 1), (1, -1)):
            nbr = np.roll(h, shift, axis=axis)
            diff = h - nbr - max_slope
            flow = np.clip(diff * rate, 0.0, 0.06)
            # Nesmí téct do zdí/překážek ani mimo okraje
            flow = np.where(np.roll(self.blocked_mask, shift, axis=axis), 0.0, flow)
            if np.any(flow > 0.002):
                h -= flow
                h += np.roll(flow, -shift, axis=axis)
                changed = True

        if changed:
            np.clip(self.loose, 0.0, self.max_snow, out=self.loose)
            self.dirty = True

    def add_snowfall(self, rate: float, count: int = 18) -> None:
        if rate <= 0:
            return
        rr = np.random.randint(1, self.grid_z - 1, count)
        cc = np.random.randint(1, self.grid_x - 1, count)
        mask = ~self.blocked_mask[rr, cc] & (self.total[rr, cc] < 0.48)
        if np.any(mask):
            self.loose[rr[mask], cc[mask]] += rate
            self.dirty = True

    # -------------------------------------------------------------------------
    # Aktualizace OpenGL bufferů (vrcholy, hladké normály, AO a barva sněhu)
    # -------------------------------------------------------------------------
    def _sync_total(self) -> None:
        np.add(self.loose, self.packed, out=self.total)
        np.clip(self.total, 0.0, self.max_snow, out=self.total)

    def rebuild_mesh(self) -> None:
        self._sync_total()
        h = self.total
        self.verts[:, :, 1] = h

        # Vektorizované hladké normály
        dh_dx = np.zeros_like(h)
        dh_dz = np.zeros_like(h)
        dh_dx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / (2.0 * self.cell_x)
        dh_dz[1:-1, :] = (h[2:, :] - h[:-2, :]) / (2.0 * self.cell_z)
        nx = -dh_dx
        ny = np.ones_like(h)
        nz = -dh_dz
        inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
        self.norms[:, :, 0] = nx * inv_len
        self.norms[:, :, 1] = ny * inv_len
        self.norms[:, :, 2] = nz * inv_len

        # Procedurální Ambient Occlusion (prohlubně, koleje a paty závějí jsou přirozeně tmavší a modřejší!)
        avg_nbr = (
            np.roll(h, 1, axis=0)
            + np.roll(h, -1, axis=0)
            + np.roll(h, 1, axis=1)
            + np.roll(h, -1, axis=1)
        ) * 0.25
        cavity = np.clip((avg_nbr - h) * 3.8, 0.0, 0.24)

        snow_alpha = np.clip(h / 0.125, 0.0, 1.0)
        packed_ratio = np.clip(self.packed / np.maximum(h, 0.01), 0.0, 1.0)
        bank = np.clip((h - 0.30) / 0.58, 0.0, 1.0)

        # Čerstvý prašan = zářivě bílý, udusaný sníh = lehce chladnější šedomodrý
        sr = 0.90 + bank * 0.05 - packed_ratio * 0.10 - cavity * 0.65
        sg = 0.93 + bank * 0.04 - packed_ratio * 0.06 - cavity * 0.45
        sb = 0.98 + bank * 0.02 - packed_ratio * 0.01 - cavity * 0.18

        # Stopy pneumatik
        tr = np.clip(self.tracks, 0.0, 1.0) * 0.22
        sr -= tr
        sg -= tr * 0.82
        sb -= tr * 0.50

        a = snow_alpha[:, :, None]
        snow_rgb = np.stack([np.clip(sr, 0.0, 1.0), np.clip(sg, 0.0, 1.0), np.clip(sb, 0.0, 1.0)], axis=-1)
        self.colors = self.base_color * (1.0 - a) + snow_rgb * a
        self.dirty = False

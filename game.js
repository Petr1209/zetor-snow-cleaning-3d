(() => {
  'use strict';

  // === DOM prvky ===
  const canvas = document.getElementById('gameCanvas');
  const ctx = canvas.getContext('2d');
  const hud = document.getElementById('hud');
  const controlsHint = document.getElementById('controlsHint');
  const titleScreen = document.getElementById('titleScreen');
  const winScreen = document.getElementById('winScreen');
  const levelPicker = document.getElementById('levelPicker');
  const toastEl = document.getElementById('toast');

  const levelNameEl = document.getElementById('levelName');
  const progressTextEl = document.getElementById('progressText');
  const progressBarEl = document.getElementById('progressBar');
  const goalMarkerEl = document.getElementById('goalMarker');
  const goalTextEl = document.getElementById('goalText');
  const timerTextEl = document.getElementById('timerText');
  const gearTextEl = document.getElementById('gearText');
  const plowStateTextEl = document.getElementById('plowStateText');
  const plowAngleTextEl = document.getElementById('plowAngleText');

  const btnPlay = document.getElementById('btnPlay');
  const btnReplay = document.getElementById('btnReplay');
  const btnNext = document.getElementById('btnNext');
  const btnBeacon = document.getElementById('btnBeacon');
  const btnLights = document.getElementById('btnLights');
  const btnSound = document.getElementById('btnSound');
  const btnRestart = document.getElementById('btnRestart');
  const btnMenu = document.getElementById('btnMenu');

  const winTitleEl = document.getElementById('winTitle');
  const winStarsEl = document.getElementById('winStars');
  const winClearedEl = document.getElementById('winCleared');
  const winTimeEl = document.getElementById('winTime');
  const winLevelEl = document.getElementById('winLevel');

  // === Světové rozměry (virtuální jednotky) ===
  const WORLD_W = 1280;
  const WORLD_H = 720;
  const CELL = 8; // velikost jedné buňky sněhu v px
  const COLS = WORLD_W / CELL; // 160
  const ROWS = WORLD_H / CELL; // 90
  const CLEAN_THRESHOLD = 0.22; // pod touto výškou je sníh "odklizený"

  // Offscreen plátno pro rychlé vykreslování sněhu a terénu
  const baseCanvas = document.createElement('canvas');
  baseCanvas.width = WORLD_W;
  baseCanvas.height = WORLD_H;
  const baseCtx = baseCanvas.getContext('2d');

  const snowCanvas = document.createElement('canvas');
  snowCanvas.width = COLS;
  snowCanvas.height = ROWS;
  const snowCtx = snowCanvas.getContext('2d');
  const snowImg = snowCtx.createImageData(COLS, ROWS);

  // === Definice úrovní ===
  const LEVELS = [
    {
      name: '1. Dvůr u statku',
      goal: 88,
      parTime: 95,
      snowFall: 0.0005,
      dusk: 0.14,
      start: { x: 250, y: 360, angle: 0 },
      zones: [
        // Hlavní vjezd a dvůr
        { x: 60, y: 270, w: 1160, h: 180, type: 'asphalt' },
        { x: 430, y: 150, w: 420, h: 140, type: 'cobble' },
        { x: 520, y: 440, w: 260, h: 165, type: 'cobble' },
      ],
      obstacles: [
        // Stodola nahoře vlevo
        { kind: 'building', x: 100, y: 55, w: 290, h: 155, roof: '#8f2e24', label: 'STODOLA' },
        // Chalupa nahoře vpravo
        { kind: 'building', x: 895, y: 65, w: 280, h: 150, roof: '#6b4226', label: 'STATEK' },
        // Kůlna dole vpravo
        { kind: 'building', x: 860, y: 500, w: 220, h: 130, roof: '#475569', label: 'GARÁŽ' },
        // Valník / dřevo dole vlevo
        { kind: 'woodpile', x: 150, y: 515, w: 160, h: 55 },
        // Stromy
        { kind: 'tree', x: 460, y: 72, r: 30 },
        { kind: 'tree', x: 815, y: 78, r: 28 },
        { kind: 'tree', x: 410, y: 555, r: 32 },
        { kind: 'tree', x: 1170, y: 555, r: 34 },
        { kind: 'tree', x: 1190, y: 130, r: 28 },
      ],
      drifts: [
        { x: 640, y: 350, rx: 140, ry: 75, depth: 0.95 },
        { x: 980, y: 360, rx: 120, ry: 85, depth: 0.88 },
        { x: 640, y: 210, rx: 130, ry: 55, depth: 0.85 },
      ],
    },
    {
      name: '2. Obecní cesta',
      goal: 90,
      parTime: 115,
      snowFall: 0.0009,
      dusk: 0.24,
      start: { x: 170, y: 520, angle: -0.1 },
      zones: [
        // Dlouhá silnice přes vesnici
        { x: 40, y: 440, w: 1200, h: 155, type: 'asphalt' },
        // Odbočka nahoru k zastávce
        { x: 510, y: 120, w: 165, h: 335, type: 'asphalt' },
        // Horní ulice
        { x: 160, y: 120, w: 960, h: 130, type: 'asphalt' },
        // Zastávka / rozšíření
        { x: 760, y: 325, w: 230, h: 130, type: 'cobble' },
      ],
      obstacles: [
        { kind: 'building', x: 90, y: 280, w: 240, h: 120, roof: '#7c2d12', label: 'PEKÁRNA' },
        { kind: 'building', x: 960, y: 270, w: 230, h: 130, roof: '#5b3a29', label: 'OBCHOD' },
        // Zaparkovaná Škoda na okraji
        { kind: 'car', x: 820, y: 350, w: 72, h: 34, color: '#38bdf8' },
        // Zastávka
        { kind: 'building', x: 380, y: 295, w: 90, h: 75, roof: '#334155', label: 'BUS' },
        // Stromy a lampy
        { kind: 'tree', x: 74, y: 120, r: 30 },
        { kind: 'tree', x: 1185, y: 120, r: 30 },
        { kind: 'tree', x: 250, y: 650, r: 28 },
        { kind: 'tree', x: 630, y: 655, r: 32 },
        { kind: 'tree', x: 1020, y: 650, r: 30 },
        { kind: 'tree', x: 745, y: 285, r: 22 },
      ],
      drifts: [
        { x: 590, y: 300, rx: 95, ry: 95, depth: 0.96 },
        { x: 960, y: 515, rx: 145, ry: 75, depth: 0.92 },
        { x: 340, y: 185, rx: 120, ry: 60, depth: 0.88 },
        { x: 890, y: 185, rx: 120, ry: 60, depth: 0.9 },
      ],
    },
    {
      name: '3. Parkoviště u hospody',
      goal: 91,
      parTime: 135,
      snowFall: 0.0012,
      dusk: 0.34,
      start: { x: 170, y: 360, angle: 0 },
      zones: [
        { x: 80, y: 150, w: 1120, h: 460, type: 'asphalt' },
      ],
      obstacles: [
        { kind: 'building', x: 470, y: 35, w: 340, h: 105, roof: '#8c2323', label: 'HOSPODA U ZETORU' },
        // Ostrůvky na parkovišti
        { kind: 'island', x: 345, y: 275, w: 160, h: 56 },
        { kind: 'island', x: 775, y: 275, w: 160, h: 56 },
        { kind: 'island', x: 560, y: 465, w: 160, h: 56 },
        // Zaparkovaná auta
        { kind: 'car', x: 390, y: 190, w: 72, h: 34, color: '#eab308' },
        { kind: 'car', x: 820, y: 190, w: 72, h: 34, color: '#cbd5e1' },
        { kind: 'car', x: 1065, y: 505, w: 34, h: 72, color: '#ef4444' },
        // Stromy kolem
        { kind: 'tree', x: 150, y: 80, r: 30 },
        { kind: 'tree', x: 340, y: 82, r: 28 },
        { kind: 'tree', x: 940, y: 82, r: 28 },
        { kind: 'tree', x: 1130, y: 80, r: 32 },
        { kind: 'tree', x: 240, y: 668, r: 28 },
        { kind: 'tree', x: 1040, y: 668, r: 28 },
      ],
      drifts: [
        { x: 640, y: 360, rx: 140, ry: 75, depth: 0.98 },
        { x: 270, y: 480, rx: 120, ry: 80, depth: 0.94 },
        { x: 1000, y: 375, rx: 110, ry: 90, depth: 0.95 },
        { x: 640, y: 205, rx: 140, ry: 50, depth: 0.88 },
      ],
    },
  ];

  // === Herní stav ===
  let state = 'title'; // 'title' | 'playing' | 'won'
  let currentLevelIdx = 0;
  let currentLevel = LEVELS[0];
  let elapsedTime = 0;
  let clearedPercent = 0;
  let totalTargetCells = 1;
  let lastProgressUpdate = 0;

  let beaconOn = true;
  let lightsOn = true;
  let soundOn = true;
  let beaconPhase = 0;
  let toastTimer = 0;

  // Pole pro buňky sněhu a zóny
  const snowGrid = new Float32Array(COLS * ROWS);
  const targetMask = new Uint8Array(COLS * ROWS);
  const blockedMask = new Uint8Array(COLS * ROWS);
  const trackGrid = new Float32Array(COLS * ROWS);

  // Vstup
  const keys = new Set();

  // Zetor + zadní radlice
  const tractor = {
    x: 250,
    y: 360,
    angle: 0,
    speed: 0,
    steer: 0,
    maxForward: 132,
    maxReverse: 98,
    length: 76,
    width: 42,
    wheelBase: 48,
    plowDown: true,
    plowLift: 0, // 0 = dole, 1 = nahoře
    plowAngle: 0, // radiany (-0.52 .. +0.52)
    plowWidth: 88,
    plowOffsetBack: 56, // jak daleko za středem traktoru je radlice
    pushingIntensity: 0,
    engineRpm: 0,
    smokeTimer: 0,
    trackTimer: 0,
  };

  // Částice
  const snowflakes = [];
  const sprayParticles = [];
  const smokeParticles = [];
  const sparks = [];

  for (let i = 0; i < 140; i++) {
    snowflakes.push({
      x: Math.random() * WORLD_W,
      y: Math.random() * WORLD_H,
      r: 1.0 + Math.random() * 2.2,
      vy: 28 + Math.random() * 48,
      vx: -18 + Math.random() * 14,
      alpha: 0.35 + Math.random() * 0.55,
    });
  }

  // === Jednoduchý Web Audio syntezátor (Zetor diesel + škrábání sněhu) ===
  let audioCtx = null;
  let engineOsc = null;
  let engineSubOsc = null;
  let engineGain = null;
  let scrapeGain = null;
  let scrapeFilter = null;

  function initAudio() {
    if (audioCtx) return;
    try {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AudioContextClass();

      // Zetor diesel chug
      engineOsc = audioCtx.createOscillator();
      engineOsc.type = 'sawtooth';
      engineOsc.frequency.value = 34;

      engineSubOsc = audioCtx.createOscillator();
      engineSubOsc.type = 'triangle';
      engineSubOsc.frequency.value = 17;

      const engFilter = audioCtx.createBiquadFilter();
      engFilter.type = 'lowpass';
      engFilter.frequency.value = 140;

      engineGain = audioCtx.createGain();
      engineGain.gain.value = 0;

      engineOsc.connect(engFilter);
      engineSubOsc.connect(engFilter);
      engFilter.connect(engineGain);
      engineGain.connect(audioCtx.destination);
      engineOsc.start();
      engineSubOsc.start();

      // Šum pro hrnutí sněhu
      const bufSize = audioCtx.sampleRate * 2;
      const noiseBuf = audioCtx.createBuffer(1, bufSize, audioCtx.sampleRate);
      const data = noiseBuf.getChannelData(0);
      for (let i = 0; i < bufSize; i++) {
        data[i] = Math.random() * 2 - 1;
      }
      const noiseSrc = audioCtx.createBufferSource();
      noiseSrc.buffer = noiseBuf;
      noiseSrc.loop = true;

      scrapeFilter = audioCtx.createBiquadFilter();
      scrapeFilter.type = 'bandpass';
      scrapeFilter.frequency.value = 720;
      scrapeFilter.Q.value = 0.8;

      scrapeGain = audioCtx.createGain();
      scrapeGain.gain.value = 0;

      noiseSrc.connect(scrapeFilter);
      scrapeFilter.connect(scrapeGain);
      scrapeGain.connect(audioCtx.destination);
      noiseSrc.start();
    } catch {
      // Pokud prohlížeč nepodporuje Web Audio, tiše pokračujeme
    }
  }

  function updateAudio(dt) {
    if (!audioCtx || !engineGain || !scrapeGain) return;
    if (audioCtx.state === 'suspended' && soundOn && state === 'playing') {
      audioCtx.resume().catch(() => {});
    }
    const active = soundOn && state === 'playing';
    const targetEngVol = active ? 0.045 + tractor.engineRpm * 0.05 : 0;
    const baseFreq = 29 + tractor.engineRpm * 34;
    engineOsc.frequency.setTargetAtTime(baseFreq, audioCtx.currentTime, 0.08);
    engineSubOsc.frequency.setTargetAtTime(baseFreq * 0.5, audioCtx.currentTime, 0.08);
    engineGain.gain.setTargetAtTime(targetEngVol, audioCtx.currentTime, 0.09);

    const scrapeVol = active && tractor.plowDown ? Math.min(0.085, tractor.pushingIntensity * 0.09) : 0;
    scrapeGain.gain.setTargetAtTime(scrapeVol, audioCtx.currentTime, 0.06);
  }

  function playBeep(freq = 520, duration = 0.08, vol = 0.06) {
    if (!audioCtx || !soundOn) return;
    const osc = audioCtx.createOscillator();
    const g = audioCtx.createGain();
    osc.type = 'triangle';
    osc.frequency.value = freq;
    g.gain.value = vol;
    g.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + duration);
    osc.connect(g);
    g.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + duration);
  }

  // === Pomocné funkce ===
  function clamp(v, min, max) {
    return Math.max(min, Math.min(max, v));
  }

  function formatTime(sec) {
    const s = Math.max(0, Math.floor(sec));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
  }

  function showToast(msg, duration = 2.6) {
    toastEl.textContent = msg;
    toastEl.classList.remove('hidden');
    toastTimer = duration;
  }

  function pointInRect(px, py, r) {
    return px >= r.x && px <= r.x + r.w && py >= r.y && py <= r.y + r.h;
  }

  function obstacleContains(px, py, pad = 0) {
    for (const o of currentLevel.obstacles) {
      if (o.kind === 'tree') {
        const dx = px - o.x;
        const dy = py - o.y;
        const rr = (o.r * 0.55) + pad;
        if (dx * dx + dy * dy <= rr * rr) return true;
      } else {
        if (px >= o.x - pad && px <= o.x + o.w + pad && py >= o.y - pad && py <= o.y + o.h + pad) {
          return true;
        }
      }
    }
    return false;
  }

  // === Načtení úrovně a vygenerování podkladu ===
  function loadLevel(idx) {
    currentLevelIdx = idx;
    currentLevel = LEVELS[idx];
    elapsedTime = 0;
    clearedPercent = 0;
    sprayParticles.length = 0;
    smokeParticles.length = 0;
    sparks.length = 0;

    // Reset traktoru
    tractor.x = currentLevel.start.x;
    tractor.y = currentLevel.start.y;
    tractor.angle = currentLevel.start.angle;
    tractor.speed = 0;
    tractor.steer = 0;
    tractor.plowDown = true;
    tractor.plowLift = 0;
    tractor.plowAngle = 0;
    tractor.pushingIntensity = 0;
    tractor.engineRpm = 0;

    // Vymazat mřížky
    targetMask.fill(0);
    blockedMask.fill(0);
    trackGrid.fill(0);
    snowGrid.fill(0);

    // Označit cílovou plochu a překážky
    totalTargetCells = 0;
    for (let r = 0; r < ROWS; r++) {
      const wy = r * CELL + CELL * 0.5;
      for (let c = 0; c < COLS; c++) {
        const wx = c * CELL + CELL * 0.5;
        const i = r * COLS + c;

        const blocked = obstacleContains(wx, wy, 1);
        blockedMask[i] = blocked ? 1 : 0;

        let inZone = false;
        for (const z of currentLevel.zones) {
          if (pointInRect(wx, wy, z)) {
            inZone = true;
            break;
          }
        }

        if (inZone && !blocked) {
          targetMask[i] = 1;
          totalTargetCells++;
        }

        // Počáteční sníh: po celé mapě
        let d = 0.56 + (Math.sin(c * 0.27 + r * 0.19) * 0.08) + (Math.cos(c * 0.11 - r * 0.31) * 0.06);
        if (!inZone) {
          d = 0.72 + Math.sin(c * 0.2 + r * 0.25) * 0.09;
        }
        // Závěje
        for (const dr of currentLevel.drifts) {
          const nx = (wx - dr.x) / dr.rx;
          const ny = (wy - dr.y) / dr.ry;
          const dist2 = nx * nx + ny * ny;
          if (dist2 < 1.0) {
            const bell = (1 - dist2) * (1 - dist2);
            d += bell * dr.depth * 0.55;
          }
        }
        snowGrid[i] = clamp(d, 0.28, 1.35);
      }
    }

    // Mírné vyčištění přímo pod koly na startu
    clearSnowCircle(tractor.x, tractor.y, 26, 0.32);

    buildBaseCanvas();
    updateSnowCanvas();
    updateProgress();
    updateHud();

    levelNameEl.textContent = currentLevel.name;
    goalMarkerEl.style.left = `${currentLevel.goal}%`;
    goalTextEl.textContent = `${currentLevel.goal} %`;

    if (state === 'playing') {
      showToast('Tip: Couvej (S/↓) pro plné hrnutí zadní radlicí, nebo ji natoč Q/E!');
    }
  }

  function clearSnowCircle(wx, wy, radius, factor) {
    const minC = Math.max(0, Math.floor((wx - radius) / CELL));
    const maxC = Math.min(COLS - 1, Math.ceil((wx + radius) / CELL));
    const minR = Math.max(0, Math.floor((wy - radius) / CELL));
    const maxR = Math.min(ROWS - 1, Math.ceil((wy + radius) / CELL));
    const r2 = radius * radius;
    for (let r = minR; r <= maxR; r++) {
      const cy = r * CELL + CELL * 0.5;
      for (let c = minC; c <= maxC; c++) {
        const cx = c * CELL + CELL * 0.5;
        const dx = cx - wx;
        const dy = cy - wy;
        if (dx * dx + dy * dy <= r2) {
          const i = r * COLS + c;
          snowGrid[i] *= factor;
        }
      }
    }
  }

  function buildBaseCanvas() {
    const g = baseCtx;
    // Zimní tráva / podklad pod sněhem
    g.fillStyle = '#334155';
    g.fillRect(0, 0, WORLD_W, WORLD_H);

    // Jemná textura země mimo silnici
    for (let i = 0; i < 650; i++) {
      const x = (i * 197) % WORLD_W;
      const y = (i * 353) % WORLD_H;
      g.fillStyle = i % 2 === 0 ? 'rgba(30, 41, 59, 0.38)' : 'rgba(100, 116, 139, 0.18)';
      g.fillRect(x, y, 14, 6);
    }

    // Zóny (asfalt / dlažba)
    for (const z of currentLevel.zones) {
      // Obrubník
      g.fillStyle = '#64748b';
      g.fillRect(z.x - 4, z.y - 4, z.w + 8, z.h + 8);

      if (z.type === 'asphalt') {
        g.fillStyle = '#26303d';
        g.fillRect(z.x, z.y, z.w, z.h);
        // Jemná zrnitost asfaltu
        for (let k = 0; k < (z.w * z.h) / 520; k++) {
          const px = z.x + ((k * 73) % z.w);
          const py = z.y + ((k * 139) % z.h);
          g.fillStyle = k % 2 === 0 ? 'rgba(255,255,255,0.035)' : 'rgba(0,0,0,0.09)';
          g.fillRect(px, py, 3, 3);
        }
      } else {
        // Kostková dlažba
        g.fillStyle = '#3a424e';
        g.fillRect(z.x, z.y, z.w, z.h);
        g.strokeStyle = 'rgba(15, 23, 42, 0.35)';
        g.lineWidth = 1;
        for (let y = z.y; y < z.y + z.h; y += 14) {
          const off = ((y - z.y) / 14) % 2 === 0 ? 0 : 10;
          for (let x = z.x + off; x < z.x + z.w; x += 20) {
            g.strokeRect(x, y, 20, 14);
          }
        }
      }

      // Žluté / bílé naznačení okrajů parkoviště/cesty
      g.strokeStyle = 'rgba(250, 204, 21, 0.25)';
      g.lineWidth = 2;
      g.setLineDash([12, 10]);
      g.strokeRect(z.x + 8, z.y + 8, z.w - 16, z.h - 16);
      g.setLineDash([]);
    }
  }

  function updateSnowCanvas() {
    const data = snowImg.data;
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        const i = r * COLS + c;
        const p = i * 4;
        const d = snowGrid[i];
        const tr = trackGrid[i];

        if (d <= 0.04) {
          data[p + 3] = 0;
          continue;
        }

        // Výškový gradient pro 3D efekt závějí
        const dL = c > 0 ? snowGrid[i - 1] : d;
        const dU = r > 0 ? snowGrid[i - COLS] : d;
        const shade = clamp((d - dL) * 42 + (d - dU) * 42, -26, 22);

        // Barva podle výšky sněhu
        let rr, gg, bb, aa;
        if (d < CLEAN_THRESHOLD) {
          // Slabý poprašek (často v koleji)
          rr = 205 + shade * 0.6;
          gg = 222 + shade * 0.6;
          bb = 240 + shade * 0.4;
          aa = clamp(d / CLEAN_THRESHOLD * 105, 0, 115);
        } else if (d < 0.85) {
          // Běžný sníh
          const t = (d - CLEAN_THRESHOLD) / (0.85 - CLEAN_THRESHOLD);
          rr = 216 + t * 24 + shade;
          gg = 229 + t * 18 + shade;
          bb = 244 + t * 9 + shade * 0.6;
          aa = clamp(150 + t * 96, 140, 246);
        } else {
          // Nahrnutá závěj / mantinel (modrobílý stín)
          const t = clamp((d - 0.85) / 0.85, 0, 1);
          rr = 238 - t * 16 + shade;
          gg = 246 - t * 10 + shade;
          bb = 255 + shade * 0.3;
          aa = 252;
        }

        // Ztmavení od stop pneumatik
        if (tr > 0.01) {
          const k = clamp(tr, 0, 1) * 0.35;
          rr *= (1 - k);
          gg *= (1 - k * 0.9);
          bb *= (1 - k * 0.72);
        }

        data[p] = clamp(rr, 0, 255);
        data[p + 1] = clamp(gg, 0, 255);
        data[p + 2] = clamp(bb, 0, 255);
        data[p + 3] = clamp(aa, 0, 255);
      }
    }
    snowCtx.putImageData(snowImg, 0, 0);
  }

  function updateProgress() {
    let clean = 0;
    for (let i = 0; i < COLS * ROWS; i++) {
      if (targetMask[i] === 1 && snowGrid[i] < CLEAN_THRESHOLD) {
        clean++;
      }
    }
    clearedPercent = totalTargetCells > 0 ? Math.round((clean / totalTargetCells) * 100) : 0;
    progressTextEl.textContent = `${clearedPercent} %`;
    progressBarEl.style.width = `${clamp(clearedPercent, 0, 100)}%`;

    if (state === 'playing' && clearedPercent >= currentLevel.goal) {
      triggerWin();
    }
  }

  function triggerWin() {
    state = 'won';
    winScreen.classList.remove('hidden');
    hud.classList.add('hidden');
    controlsHint.classList.add('hidden');
    toastEl.classList.add('hidden');

    const par = currentLevel.parTime;
    let stars = 1;
    if (elapsedTime <= par * 1.35) stars = 2;
    if (elapsedTime <= par) stars = 3;
    winStarsEl.textContent = '★'.repeat(stars) + '☆'.repeat(3 - stars);
    winClearedEl.textContent = `${clearedPercent} %`;
    winTimeEl.textContent = formatTime(elapsedTime);
    winLevelEl.textContent = currentLevel.name;
    winTitleEl.textContent = currentLevelIdx === LEVELS.length - 1
      ? 'Celá obec je protažená!'
      : 'Cesta je průjezdná!';
    btnNext.textContent = currentLevelIdx === LEVELS.length - 1
      ? 'Hrát od začátku'
      : 'Další úroveň';

    playBeep(523, 0.14, 0.08);
    setTimeout(() => playBeep(659, 0.14, 0.08), 110);
    setTimeout(() => playBeep(784, 0.25, 0.09), 220);
  }

  // === Geometrie zadní radlice ===
  function getPlowGeometry() {
    const cos = Math.cos(tractor.angle);
    const sin = Math.sin(tractor.angle);
    // Střed radlice za traktorem
    const cx = tractor.x - cos * tractor.plowOffsetBack;
    const cy = tractor.y - sin * tractor.plowOffsetBack;
    // Směr podél čepele (kolmý na osu traktoru + natočení radlice)
    const bladeAngle = tractor.angle + Math.PI * 0.5 + tractor.plowAngle;
    const bx = Math.cos(bladeAngle);
    const by = Math.sin(bladeAngle);
    const half = tractor.plowWidth * 0.5;
    return {
      cx, cy, bx, by, bladeAngle,
      x1: cx - bx * half,
      y1: cy - by * half,
      x2: cx + bx * half,
      y2: cy + by * half,
    };
  }

  // === Fyzika hrnutí sněhu zadní radlicí ===
  function applyPlowPhysics(dt) {
    tractor.pushingIntensity = Math.max(0, tractor.pushingIntensity - dt * 5.0);
    if (!tractor.plowDown) return;

    const absSpeed = Math.abs(tractor.speed);
    if (absSpeed < 5) return;

    const plow = getPlowGeometry();
    const fwdX = Math.cos(tractor.angle);
    const fwdY = Math.sin(tractor.angle);
    // Směr pohybu traktoru
    const moveSign = tractor.speed >= 0 ? 1 : -1;
    const moveX = fwdX * moveSign;
    const moveY = fwdY * moveSign;

    // Když couváme (-1), radlice tlačí sníh přímo před sebou!
    // Když jedeme dopředu (+1), radlice sníh také shrnuje/stahuje (trochu jemněji).
    const isReversing = tractor.speed < 0;
    const scrapeEfficiency = isReversing ? 0.94 : 0.78;
    const pushDist = isReversing ? CELL * 1.9 : CELL * 1.5;

    // Směr posunu sněhu podél úhlu radlice (boční skluz!)
    const sideFactor = Math.sin(tractor.plowAngle) * (isReversing ? -1 : 1);
    const sideX = plow.bx * sideFactor * 1.55;
    const sideY = plow.by * sideFactor * 1.55;

    let movedTotal = 0;
    const samples = 22;
    for (let s = 0; s <= samples; s++) {
      const t = s / samples;
      const sx = plow.x1 + (plow.x2 - plow.x1) * t;
      const sy = plow.y1 + (plow.y2 - plow.y1) * t;

      // Dva řádky kolem břitu radlice pro hladký řez bez mezer
      for (const band of [-3.5, 3.5]) {
        const px = sx + moveX * band;
        const py = sy + moveY * band;
        const c = Math.floor(px / CELL);
        const r = Math.floor(py / CELL);
        if (c < 1 || c >= COLS - 1 || r < 1 || r >= ROWS - 1) continue;
        const i = r * COLS + c;
        if (blockedMask[i]) continue;

        const d = snowGrid[i];
        if (d <= 0.05) continue;

        const taken = Math.max(0, d - 0.04) * scrapeEfficiency;
        snowGrid[i] = d - taken;
        trackGrid[i] = Math.max(0, trackGrid[i] - 0.4);
        movedTotal += taken;

        // Kam se sníh nahrne
        const tx = px + moveX * pushDist + sideX * CELL * 1.3;
        const ty = py + moveY * pushDist + sideY * CELL * 1.3;
        const tc = clamp(Math.floor(tx / CELL), 1, COLS - 2);
        const tr = clamp(Math.floor(ty / CELL), 1, ROWS - 2);
        const ti = tr * COLS + tc;

        if (!blockedMask[ti]) {
          // Přebytek se rozlévá do sousedních buněk -> přirozené mantinely
          const deposit = taken * 0.9;
          if (snowGrid[ti] < 1.55) {
            snowGrid[ti] += deposit * 0.72;
          } else {
            // Rozlití do stran
            const sideIdx = ti + (sideFactor >= 0 ? 1 : -1);
            if (sideIdx >= 0 && sideIdx < snowGrid.length && !blockedMask[sideIdx]) {
              snowGrid[sideIdx] = Math.min(1.85, snowGrid[sideIdx] + deposit * 0.45);
            }
          }
          // Část jde mírně šikmo na okraj radlice
          const edgeBias = (t - 0.5) * 0.65 + sideFactor * 0.8;
          const dc = Math.round(plow.bx * Math.sign(edgeBias));
          const dr = Math.round(plow.by * Math.sign(edgeBias));
          const ni = (tr + dr) * COLS + (tc + dc);
          if (ni >= 0 && ni < snowGrid.length && !blockedMask[ni]) {
            snowGrid[ni] = Math.min(1.8, snowGrid[ni] + deposit * 0.34);
          }
        }
      }

      // Odlétávající sníh z radlice
      if (movedTotal > 0.25 && Math.random() < (isReversing ? 0.42 : 0.24)) {
        const vx = moveX * (38 + Math.random() * 48) + sideX * 55 + (Math.random() - 0.5) * 32;
        const vy = moveY * (38 + Math.random() * 48) + sideY * 55 + (Math.random() - 0.5) * 32;
        sprayParticles.push({
          x: sx,
          y: sy,
          vx,
          vy,
          life: 0.28 + Math.random() * 0.25,
          maxLife: 0.53,
          r: 2 + Math.random() * 3.5,
        });
      }
    }

    if (movedTotal > 0.05) {
      tractor.pushingIntensity = clamp(movedTotal * 0.24, 0, 1.4);
      // Mírný odpor sněhu zpomaluje traktor
      const drag = 1 - Math.min(0.28, movedTotal * 0.015) * dt * 8;
      tractor.speed *= drag;
    } else if (absSpeed > 45 && Math.random() < 0.16) {
      // Malé jiskřičky na čistém asfaltu
      const sparkT = Math.random();
      sparks.push({
        x: plow.x1 + (plow.x2 - plow.x1) * sparkT,
        y: plow.y1 + (plow.y2 - plow.y1) * sparkT,
        vx: -moveX * (30 + Math.random() * 40) + (Math.random() - 0.5) * 28,
        vy: -moveY * (30 + Math.random() * 40) + (Math.random() - 0.5) * 28,
        life: 0.14 + Math.random() * 0.1,
      });
    }
  }

  // === Stopy pneumatik ===
  function leaveTireTracks() {
    const cos = Math.cos(tractor.angle);
    const sin = Math.sin(tractor.angle);
    const perpX = -sin;
    const perpY = cos;
    const wheels = [
      { ox: -16, oy: -18 }, // levá zadní
      { ox: -16, oy: 18 },  // pravá zadní
      { ox: 20, oy: -13 },  // levá přední
      { ox: 20, oy: 13 },   // pravá přední
    ];
    for (const w of wheels) {
      const wx = tractor.x + cos * w.ox + perpX * w.oy;
      const wy = tractor.y + sin * w.ox + perpY * w.oy;
      const c = Math.floor(wx / CELL);
      const r = Math.floor(wy / CELL);
      if (c >= 0 && c < COLS && r >= 0 && r < ROWS) {
        const i = r * COLS + c;
        if (snowGrid[i] > 0.08) {
          trackGrid[i] = Math.min(1, trackGrid[i] + 0.55);
          snowGrid[i] = Math.max(0.08, snowGrid[i] * 0.96);
        }
      }
    }
  }

  // === Aktualizace herní smyčky ===
  function update(dt) {
    beaconPhase += dt * 7.5;

    // Padající sníh (běží i na úvodní obrazovce)
    for (const sf of snowflakes) {
      sf.x += sf.vx * dt;
      sf.y += sf.vy * dt;
      if (sf.y > WORLD_H + 5) {
        sf.y = -5;
        sf.x = Math.random() * WORLD_W;
      }
      if (sf.x < -5) sf.x = WORLD_W + 5;
      if (sf.x > WORLD_W + 5) sf.x = -5;
    }

    if (toastTimer > 0) {
      toastTimer -= dt;
      if (toastTimer <= 0) {
        toastEl.classList.add('hidden');
      }
    }

    if (state !== 'playing') {
      updateAudio(dt);
      return;
    }

    elapsedTime += dt;

    // Ovládání
    const up = keys.has('KeyW') || keys.has('ArrowUp');
    const down = keys.has('KeyS') || keys.has('ArrowDown');
    const left = keys.has('KeyA') || keys.has('ArrowLeft');
    const right = keys.has('KeyD') || keys.has('ArrowRight');
    const angLeft = keys.has('KeyQ');
    const angRight = keys.has('KeyE');

    // Natočení zadní radlice
    if (angLeft) tractor.plowAngle = clamp(tractor.plowAngle - dt * 1.45, -0.52, 0.52);
    if (angRight) tractor.plowAngle = clamp(tractor.plowAngle + dt * 1.45, -0.52, 0.52);

    // Plynulá animace zvedání radlice
    const targetLift = tractor.plowDown ? 0 : 1;
    tractor.plowLift += (targetLift - tractor.plowLift) * Math.min(1, dt * 10);

    // Řízení předních kol
    const targetSteer = (left ? -1 : 0) + (right ? 1 : 0);
    tractor.steer += (targetSteer * 0.62 - tractor.steer) * Math.min(1, dt * 9);

    // Plyn / brzda
    const accel = 185;
    if (up) {
      tractor.speed += accel * dt;
    } else if (down) {
      tractor.speed -= accel * dt;
    } else {
      // Přirozený doběh traktoru
      tractor.speed *= Math.pow(0.08, dt);
      if (Math.abs(tractor.speed) < 2) tractor.speed = 0;
    }

    tractor.speed = clamp(tractor.speed, -tractor.maxReverse, tractor.maxForward);
    tractor.engineRpm = clamp(
      Math.abs(tractor.speed) / tractor.maxForward * 0.8 + (up || down ? 0.28 : 0.06),
      0, 1
    );

    // Kinematička traktoru
    const oldX = tractor.x;
    const oldY = tractor.y;
    const oldAngle = tractor.angle;

    if (Math.abs(tractor.speed) > 0.5) {
      const angularVel = (tractor.speed / tractor.wheelBase) * Math.tan(tractor.steer);
      tractor.angle += angularVel * dt;
      tractor.x += Math.cos(tractor.angle) * tractor.speed * dt;
      tractor.y += Math.sin(tractor.angle) * tractor.speed * dt;
    }

    // Hranice mapy a kolize s budovami/stromy
    tractor.x = clamp(tractor.x, 38, WORLD_W - 38);
    tractor.y = clamp(tractor.y, 38, WORLD_H - 38);

    const cos = Math.cos(tractor.angle);
    const sin = Math.sin(tractor.angle);
    const noseX = tractor.x + cos * 28;
    const noseY = tractor.y + sin * 28;
    const rearX = tractor.x - cos * 28;
    const rearY = tractor.y - sin * 28;

    if (obstacleContains(noseX, noseY, 16) || obstacleContains(rearX, rearY, 16)) {
      tractor.x = oldX;
      tractor.y = oldY;
      tractor.angle = oldAngle;
      tractor.speed *= -0.2;
    }

    // Stopy pneumatik a hrnutí
    tractor.trackTimer += dt;
    if (Math.abs(tractor.speed) > 8 && tractor.trackTimer > 0.04) {
      tractor.trackTimer = 0;
      leaveTireTracks();
    }

    applyPlowPhysics(dt);

    // Lehké postupné sněžení na nezakrytých místech
    if (currentLevel.snowFall > 0) {
      for (let k = 0; k < 28; k++) {
        const idx = Math.floor(Math.random() * snowGrid.length);
        if (!blockedMask[idx] && snowGrid[idx] < 0.8) {
          snowGrid[idx] += currentLevel.snowFall;
        }
      }
    }

    // Kouř z výfuku Zetoru
    tractor.smokeTimer -= dt;
    if (tractor.smokeTimer <= 0) {
      tractor.smokeTimer = 0.24 - tractor.engineRpm * 0.14;
      const exX = tractor.x + cos * 16 + sin * 11;
      const exY = tractor.y + sin * 16 - cos * 11;
      smokeParticles.push({
        x: exX,
        y: exY,
        vx: -10 + (Math.random() - 0.5) * 14,
        vy: -14 + (Math.random() - 0.5) * 12,
        r: 4 + Math.random() * 2.5,
        life: 0.75 + Math.random() * 0.35,
        maxLife: 1.1,
      });
    }

    // Aktualizace částic
    updateParticles(sprayParticles, dt);
    updateParticles(smokeParticles, dt, true);
    updateParticles(sparks, dt);

    // Překreslení sněhové mapy a aktualizace HUD
    updateSnowCanvas();

    lastProgressUpdate += dt;
    if (lastProgressUpdate > 0.2) {
      lastProgressUpdate = 0;
      updateProgress();
    }
    updateHud();
    updateAudio(dt);
  }

  function updateParticles(arr, dt, grow = false) {
    for (let i = arr.length - 1; i >= 0; i--) {
      const p = arr[i];
      p.life -= dt;
      if (p.life <= 0) {
        arr.splice(i, 1);
        continue;
      }
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      if (grow) {
        p.r += dt * 11;
      } else {
        p.vx *= Math.pow(0.25, dt);
        p.vy *= Math.pow(0.25, dt);
      }
    }
  }

  function updateHud() {
    timerTextEl.textContent = formatTime(elapsedTime);
    if (tractor.speed > 5) {
      gearTextEl.textContent = 'D';
      gearTextEl.className = 't-value gear-d';
    } else if (tractor.speed < -5) {
      gearTextEl.textContent = 'R';
      gearTextEl.className = 't-value gear-r';
    } else {
      gearTextEl.textContent = 'N';
      gearTextEl.className = 't-value gear-n';
    }

    if (tractor.plowDown) {
      plowStateTextEl.textContent = 'DOLE';
      plowStateTextEl.className = 't-value plow-down';
    } else {
      plowStateTextEl.textContent = 'NAHOŘE';
      plowStateTextEl.className = 't-value plow-up';
    }

    const deg = Math.round((tractor.plowAngle * 180) / Math.PI);
    const arrow = deg < -4 ? '◀' : deg > 4 ? '▶' : '■';
    plowAngleTextEl.textContent = `${arrow} ${deg}°`;
  }

  // === Vykreslování ===
  function render() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    const targetW = Math.max(1, Math.round(rect.width * dpr));
    const targetH = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }

    ctx.save();
    ctx.fillStyle = '#0f1722';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Letterbox škálování tak, aby byla vidět celá mapa
    const scale = Math.min(canvas.width / WORLD_W, canvas.height / WORLD_H);
    const offsetX = (canvas.width - WORLD_W * scale) * 0.5;
    const offsetY = (canvas.height - WORLD_H * scale) * 0.5;
    ctx.translate(offsetX, offsetY);
    ctx.scale(scale, scale);

    // 1. Podklad (asfalt, dlažba, tráva)
    ctx.drawImage(baseCanvas, 0, 0);

    // 2. Sníh a stopy pneumatik
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(snowCanvas, 0, 0, WORLD_W, WORLD_H);

    // 3. Odlétávající sníh & jiskry
    for (const p of sprayParticles) {
      const a = clamp(p.life / p.maxLife, 0, 1) * 0.85;
      ctx.fillStyle = `rgba(241, 248, 255, ${a})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }
    for (const s of sparks) {
      ctx.fillStyle = `rgba(253, 224, 71, ${clamp(s.life / 0.24, 0, 1)})`;
      ctx.fillRect(s.x - 1.5, s.y - 1.5, 3, 3);
    }

    // 4. Zetor + zadní radlice
    drawRearPlow();
    drawZetor();

    // 5. Kouř z výfuku
    for (const sm of smokeParticles) {
      const a = clamp(sm.life / sm.maxLife, 0, 1) * 0.32;
      ctx.fillStyle = `rgba(148, 163, 184, ${a})`;
      ctx.beginPath();
      ctx.arc(sm.x, sm.y, sm.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // 6. Překážky (budovy, auta, stromy)
    drawObstacles();

    // 7. Lehký večerní/zimní nádech
    if (currentLevel.dusk > 0) {
      ctx.fillStyle = `rgba(15, 29, 52, ${currentLevel.dusk})`;
      ctx.fillRect(0, 0, WORLD_W, WORLD_H);
    }

    // 8. Světla a oranžový maják (vykreslené nad šerem!)
    if (lightsOn) drawTractorLights();
    if (beaconOn) drawBeaconGlow();

    // 9. Padající sníh
    for (const sf of snowflakes) {
      ctx.fillStyle = `rgba(255, 255, 255, ${sf.alpha})`;
      ctx.beginPath();
      ctx.arc(sf.x, sf.y, sf.r, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }

  function drawRearPlow() {
    const plow = getPlowGeometry();
    const cos = Math.cos(tractor.angle);
    const sin = Math.sin(tractor.angle);
    const hitchX = tractor.x - cos * 30;
    const hitchY = tractor.y - sin * 30;

    // Tříbodový závěs (ramena)
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    const perpX = -sin;
    const perpY = cos;
    ctx.beginPath();
    ctx.moveTo(hitchX + perpX * 10, hitchY + perpY * 10);
    ctx.lineTo(plow.cx + plow.bx * 14, plow.cy + plow.by * 14);
    ctx.moveTo(hitchX - perpX * 10, hitchY - perpY * 10);
    ctx.lineTo(plow.cx - plow.bx * 14, plow.cy - plow.by * 14);
    ctx.stroke();

    // Středový třetí bod (červený / šedý)
    ctx.strokeStyle = '#64748b';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(hitchX, hitchY);
    ctx.lineTo(plow.cx, plow.cy);
    ctx.stroke();

    // Radlice
    ctx.save();
    ctx.translate(plow.cx, plow.cy - tractor.plowLift * 5);
    ctx.rotate(plow.bladeAngle);

    const w = tractor.plowWidth;
    // Stín radlice
    ctx.fillStyle = tractor.plowDown ? 'rgba(0,0,0,0.28)' : 'rgba(0,0,0,0.16)';
    ctx.fillRect(-w * 0.5, tractor.plowLift * 6 - 3, w, 13);

    // Tělo radlice (žlutá / oranžová komunální radlice)
    ctx.fillStyle = '#f59e0b';
    ctx.strokeStyle = '#78350f';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.roundRect(-w * 0.5, -7, w, 12, 3);
    ctx.fill();
    ctx.stroke();

    // Výstražné šrafování
    ctx.save();
    ctx.beginPath();
    ctx.roundRect(-w * 0.5, -7, w, 12, 3);
    ctx.clip();
    ctx.fillStyle = '#1e293b';
    for (let x = -w * 0.5 - 6; x < w * 0.5 + 6; x += 16) {
      ctx.beginPath();
      ctx.moveTo(x, -8);
      ctx.lineTo(x + 7, -8);
      ctx.lineTo(x + 1, 7);
      ctx.lineTo(x - 6, 7);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();

    // Spodní gumový břit
    ctx.fillStyle = tractor.plowDown ? '#e2e8f0' : '#475569';
    ctx.fillRect(-w * 0.5, 4, w, 3.2);

    // Záchytné pružiny / výztuhy
    ctx.fillStyle = '#334155';
    ctx.fillRect(-18, -9, 6, 10);
    ctx.fillRect(12, -9, 6, 10);

    ctx.restore();
  }

  function drawZetor() {
    ctx.save();
    ctx.translate(tractor.x, tractor.y);
    ctx.rotate(tractor.angle);

    // Stín pod traktorem
    ctx.fillStyle = 'rgba(0, 0, 0, 0.34)';
    ctx.beginPath();
    ctx.roundRect(-36, -22, 74, 46, 8);
    ctx.fill();

    // Zadní velká kola (s hlubokým vzorkem)
    drawWheel(-16, -21, 26, 12);
    drawWheel(-16, 21, 26, 12);

    // Přední řiditelná kola
    ctx.save();
    ctx.translate(21, -15);
    ctx.rotate(tractor.steer);
    drawWheel(0, 0, 17, 7.5);
    ctx.restore();

    ctx.save();
    ctx.translate(21, 15);
    ctx.rotate(tractor.steer);
    drawWheel(0, 0, 17, 7.5);
    ctx.restore();

    // Přední závaží (černá litina)
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.roundRect(30, -10, 7, 20, 2);
    ctx.fill();

    // Červená kapota Zetor
    ctx.fillStyle = '#dc2626';
    ctx.strokeStyle = '#7f1d1d';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(-6, -11, 38, 22, 4);
    ctx.fill();
    ctx.stroke();

    // Mřížka chladiče + světlomety
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(28, -9, 4, 18);
    ctx.fillStyle = lightsOn ? '#fef08a' : '#64748b';
    ctx.fillRect(30, -9.5, 3, 4);
    ctx.fillRect(30, 5.5, 3, 4);

    // Zlatý/bílý pruh a znak ZETOR na kapotě
    ctx.fillStyle = '#f8fafc';
    ctx.fillRect(2, -10.5, 22, 1.8);
    ctx.fillRect(2, 8.7, 22, 1.8);

    // Výfukový komínek
    ctx.fillStyle = '#0f172a';
    ctx.beginPath();
    ctx.arc(16, -11, 3.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#475569';
    ctx.beginPath();
    ctx.arc(16, -11, 1.6, 0, Math.PI * 2);
    ctx.fill();

    // Zadní blatníky (červené Zetor)
    ctx.fillStyle = '#b91c1c';
    ctx.beginPath();
    ctx.roundRect(-29, -23, 26, 9, 3);
    ctx.roundRect(-29, 14, 26, 9, 3);
    ctx.fill();

    // Kabina (tmavá skla + krémová střecha typická pro Zetor 7245)
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.roundRect(-28, -14, 28, 28, 4);
    ctx.fill();

    // Skleněný lesk oken
    ctx.strokeStyle = 'rgba(186, 230, 253, 0.38)';
    ctx.lineWidth = 2;
    ctx.strokeRect(-26, -12, 24, 24);

    // Krémová / bílá střecha kabiny
    ctx.fillStyle = '#f1f5f9';
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.roundRect(-26, -12.5, 23, 25, 4);
    ctx.fill();
    ctx.stroke();

    // Střešní poklop
    ctx.fillStyle = '#e2e8f0';
    ctx.fillRect(-19, -6, 9, 12);

    // Oranžový maják na střeše
    const pulse = 0.6 + 0.4 * Math.sin(beaconPhase);
    ctx.fillStyle = beaconOn ? `rgba(251, 146, 60, ${pulse})` : '#92400e';
    ctx.beginPath();
    ctx.arc(-14, 8, 3.8, 0, Math.PI * 2);
    ctx.fill();

    // Zadní červená světla
    ctx.fillStyle = tractor.speed < -5 ? '#fef08a' : '#ef4444';
    ctx.fillRect(-29, -18, 2.5, 4.5);
    ctx.fillRect(-29, 13.5, 2.5, 4.5);

    ctx.restore();
  }

  function drawWheel(x, y, len, thick) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = '#111827';
    ctx.beginPath();
    ctx.roundRect(-len * 0.5, -thick * 0.5, len, thick, 2.5);
    ctx.fill();
    // Vzorek pneumatiky
    ctx.fillStyle = '#374151';
    for (let sx = -len * 0.35; sx <= len * 0.35; sx += 5) {
      ctx.fillRect(sx - 1, -thick * 0.48, 2, thick * 0.96);
    }
    ctx.restore();
  }

  function drawTractorLights() {
    ctx.save();
    ctx.translate(tractor.x, tractor.y);
    ctx.rotate(tractor.angle);

    // Přední potkávací kužely
    const gradF = ctx.createRadialGradient(34, 0, 8, 125, 0, 155);
    gradF.addColorStop(0, 'rgba(254, 249, 195, 0.28)');
    gradF.addColorStop(1, 'rgba(254, 249, 195, 0)');
    ctx.fillStyle = gradF;
    ctx.beginPath();
    ctx.moveTo(30, -10);
    ctx.lineTo(185, -72);
    ctx.lineTo(185, 72);
    ctx.lineTo(30, 10);
    ctx.closePath();
    ctx.fill();

    // Zadní pracovní světlo (zář na zadní radlici!)
    const gradR = ctx.createRadialGradient(-28, 0, 6, -78, 0, 95);
    gradR.addColorStop(0, 'rgba(224, 242, 254, 0.24)');
    gradR.addColorStop(1, 'rgba(224, 242, 254, 0)');
    ctx.fillStyle = gradR;
    ctx.beginPath();
    ctx.moveTo(-26, -10);
    ctx.lineTo(-115, -58);
    ctx.lineTo(-115, 58);
    ctx.lineTo(-26, 10);
    ctx.closePath();
    ctx.fill();

    ctx.restore();
  }

  function drawBeaconGlow() {
    const cos = Math.cos(tractor.angle);
    const sin = Math.sin(tractor.angle);
    const bx = tractor.x + cos * -14 - sin * 8;
    const by = tractor.y + sin * -14 + cos * 8;
    const pulse = 0.5 + 0.5 * Math.sin(beaconPhase);
    const radius = 58 + pulse * 48;
    const grad = ctx.createRadialGradient(bx, by, 4, bx, by, radius);
    grad.addColorStop(0, `rgba(251, 146, 60, ${0.32 * pulse})`);
    grad.addColorStop(1, 'rgba(251, 146, 60, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(bx, by, radius, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawObstacles() {
    for (const o of currentLevel.obstacles) {
      if (o.kind === 'building') {
        // Stín
        ctx.fillStyle = 'rgba(15, 23, 42, 0.35)';
        ctx.fillRect(o.x + 8, o.y + 10, o.w, o.h);

        // Střecha
        ctx.fillStyle = o.roof;
        ctx.fillRect(o.x, o.y, o.w, o.h);

        // Zasněžená polovina střechy
        ctx.fillStyle = 'rgba(241, 245, 249, 0.82)';
        ctx.beginPath();
        ctx.moveTo(o.x + 4, o.y + 4);
        ctx.lineTo(o.x + o.w - 4, o.y + 4);
        ctx.lineTo(o.x + o.w - 4, o.y + o.h * 0.48);
        ctx.lineTo(o.x + 4, o.y + o.h * 0.48);
        ctx.closePath();
        ctx.fill();

        // Hřeben střechy
        ctx.strokeStyle = 'rgba(15, 23, 42, 0.45)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(o.x, o.y + o.h * 0.5);
        ctx.lineTo(o.x + o.w, o.y + o.h * 0.5);
        ctx.stroke();

        // Popisek
        if (o.label) {
          ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
          ctx.font = 'bold 13px "Segoe UI", sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(o.label, o.x + o.w * 0.5, o.y + o.h * 0.74);
        }
      } else if (o.kind === 'tree') {
        // Stín stromu
        ctx.fillStyle = 'rgba(15, 23, 42, 0.3)';
        ctx.beginPath();
        ctx.arc(o.x + 6, o.y + 7, o.r, 0, Math.PI * 2);
        ctx.fill();

        // Zelený smrk
        ctx.fillStyle = '#14532d';
        ctx.beginPath();
        ctx.arc(o.x, o.y, o.r, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = '#166534';
        ctx.beginPath();
        ctx.arc(o.x - 2, o.y - 2, o.r * 0.72, 0, Math.PI * 2);
        ctx.fill();

        // Čepice sněhu
        ctx.fillStyle = 'rgba(241, 245, 249, 0.85)';
        ctx.beginPath();
        ctx.arc(o.x - 3, o.y - 4, o.r * 0.48, 0, Math.PI * 2);
        ctx.fill();
      } else if (o.kind === 'car') {
        ctx.fillStyle = 'rgba(0,0,0,0.28)';
        ctx.beginPath();
        ctx.roundRect(o.x + 4, o.y + 4, o.w, o.h, 7);
        ctx.fill();

        ctx.fillStyle = o.color;
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(o.x, o.y, o.w, o.h, 7);
        ctx.fill();
        ctx.stroke();

        // Okna & zasněžená střecha auta
        ctx.fillStyle = '#0f172a';
        const horiz = o.w >= o.h;
        if (horiz) {
          ctx.fillRect(o.x + 14, o.y + 5, o.w - 28, o.h - 10);
          ctx.fillStyle = 'rgba(241,245,249,0.88)';
          ctx.fillRect(o.x + 22, o.y + 6, o.w - 44, o.h - 12);
        } else {
          ctx.fillRect(o.x + 5, o.y + 14, o.w - 10, o.h - 28);
          ctx.fillStyle = 'rgba(241,245,249,0.88)';
          ctx.fillRect(o.x + 6, o.y + 22, o.w - 12, o.h - 44);
        }
      } else if (o.kind === 'island') {
        ctx.fillStyle = '#64748b';
        ctx.beginPath();
        ctx.roundRect(o.x, o.y, o.w, o.h, 16);
        ctx.fill();
        ctx.fillStyle = '#e2e8f0';
        ctx.beginPath();
        ctx.roundRect(o.x + 5, o.y + 5, o.w - 10, o.h - 10, 12);
        ctx.fill();
      } else if (o.kind === 'woodpile') {
        ctx.fillStyle = '#78350f';
        ctx.fillRect(o.x, o.y, o.w, o.h);
        ctx.fillStyle = '#92400e';
        for (let x = o.x + 6; x < o.x + o.w - 6; x += 14) {
          ctx.fillRect(x, o.y + 4, 10, o.h - 8);
        }
        ctx.fillStyle = 'rgba(241, 245, 249, 0.78)';
        ctx.fillRect(o.x + 2, o.y + 2, o.w - 4, o.h * 0.4);
      }
    }
  }

  // === Herní smyčka ===
  let lastTs = 0;
  function loop(ts) {
    if (!lastTs) lastTs = ts;
    const dt = Math.min(0.05, (ts - lastTs) / 1000);
    lastTs = ts;
    update(dt);
    render();
    requestAnimationFrame(loop);
  }

  // === Události a ovládání ===
  function startGame(idx = currentLevelIdx) {
    initAudio();
    state = 'playing';
    titleScreen.classList.add('hidden');
    winScreen.classList.add('hidden');
    hud.classList.remove('hidden');
    controlsHint.classList.remove('hidden');
    loadLevel(idx);
  }

  function renderLevelPicker() {
    levelPicker.innerHTML = '';
    LEVELS.forEach((lv, i) => {
      const btn = document.createElement('button');
      btn.className = 'level-btn' + (i === currentLevelIdx ? ' selected' : '');
      const parts = lv.name.split('. ');
      btn.innerHTML = `<span class="lv-num">Úroveň ${parts[0]}</span><span class="lv-name">${parts[1]}</span>`;
      btn.addEventListener('click', () => {
        currentLevelIdx = i;
        renderLevelPicker();
        loadLevel(i);
      });
      levelPicker.appendChild(btn);
    });
  }

  btnPlay.addEventListener('click', () => startGame(currentLevelIdx));
  btnReplay.addEventListener('click', () => startGame(currentLevelIdx));
  btnNext.addEventListener('click', () => {
    const next = (currentLevelIdx + 1) % LEVELS.length;
    startGame(next);
  });

  btnRestart.addEventListener('click', () => {
    loadLevel(currentLevelIdx);
    showToast('Úroveň restartována.');
  });

  btnMenu.addEventListener('click', () => {
    state = 'title';
    hud.classList.add('hidden');
    controlsHint.classList.add('hidden');
    winScreen.classList.add('hidden');
    titleScreen.classList.remove('hidden');
    renderLevelPicker();
  });

  btnBeacon.addEventListener('click', () => {
    beaconOn = !beaconOn;
    btnBeacon.classList.toggle('active', beaconOn);
  });

  btnLights.addEventListener('click', () => {
    lightsOn = !lightsOn;
    btnLights.classList.toggle('active', lightsOn);
  });

  btnSound.addEventListener('click', () => {
    initAudio();
    soundOn = !soundOn;
    btnSound.classList.toggle('active', soundOn);
    btnSound.textContent = soundOn ? '🔊' : '🔇';
  });

  window.addEventListener('keydown', (e) => {
    if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) {
      e.preventDefault();
    }
    if (keys.has(e.code)) return;
    keys.add(e.code);

    if (state === 'playing') {
      if (e.code === 'Space') {
        tractor.plowDown = !tractor.plowDown;
        playBeep(tractor.plowDown ? 260 : 420, 0.08, 0.05);
        showToast(tractor.plowDown ? 'Zadní radlice spuštěna dolů' : 'Zadní radlice zvednuta nahoru', 1.4);
      } else if (e.code === 'KeyR') {
        loadLevel(currentLevelIdx);
        showToast('Úroveň restartována.', 1.6);
      } else if (e.code === 'KeyB') {
        beaconOn = !beaconOn;
        btnBeacon.classList.toggle('active', beaconOn);
      } else if (e.code === 'KeyL') {
        lightsOn = !lightsOn;
        btnLights.classList.toggle('active', lightsOn);
      } else if (e.code === 'KeyM') {
        initAudio();
        soundOn = !soundOn;
        btnSound.classList.toggle('active', soundOn);
        btnSound.textContent = soundOn ? '🔊' : '🔇';
      }
    } else if (state === 'title' && e.code === 'Enter') {
      startGame(currentLevelIdx);
    }
  });

  window.addEventListener('keyup', (e) => {
    keys.delete(e.code);
  });

  // Inicializace
  renderLevelPicker();
  loadLevel(0);
  requestAnimationFrame(loop);
})();

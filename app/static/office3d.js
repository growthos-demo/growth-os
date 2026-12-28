/* Growth OS — 3D agency office (Three.js / WebGL).
   Renders the same state the HTML panel uses. If WebGL is unavailable the
   SVG scene underneath stays visible and this module does nothing. */
import * as THREE from "./vendor/three.module.min.js";

const stage = document.getElementById("stage");
const canvas = document.getElementById("gl");

const AGENTS = [
  { key: "researcher", name: "الباحث", color: 0x2dd4bf, home: [-5.0, -3.1] },
  { key: "analyst", name: "المحلل", color: 0x38bdf8, home: [-2.4, -5.3] },
  { key: "strategist", name: "الاستراتيجي", color: 0xa3e635, home: [0.6, -5.6] },
  { key: "writer", name: "الكاتب", color: 0xf59e0b, home: [4.4, -3.2] },
  { key: "designer", name: "المصمم", color: 0xf472b6, home: [0.0, 0.8] },
];

const STATUS_COLOR = { working: 0x2dd4bf, done: 0xa3e635, queued: 0x64748b };
const IS_MOBILE = window.matchMedia("(max-width: 820px)").matches;
const SMALL = window.matchMedia("(max-width: 620px)").matches;
const AR = '"PlexAR", system-ui, sans-serif';

function hasWebGL() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")));
  } catch (e) {
    return false;
  }
}

if (!hasWebGL()) {
  stage.classList.add("gl-off");
} else {
  start();
}

function start() {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: !IS_MOBILE, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, IS_MOBILE ? 1.5 : 1.9));
  renderer.shadowMap.enabled = !IS_MOBILE;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.setClearColor(0x050a09, 1);

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x050a09, 34, 62);

  const camera = new THREE.PerspectiveCamera(SMALL ? 46 : 32, 1, 0.1, 160);

  /* ---------------- lights ---------------- */
  scene.add(new THREE.HemisphereLight(0x3d8a80, 0x0a1412, 1.5));

  const key = new THREE.DirectionalLight(0xe6fffb, 2.0);
  key.position.set(9, 15, 10);
  key.castShadow = !IS_MOBILE;
  if (key.castShadow) {
    key.shadow.mapSize.set(1024, 1024);
    key.shadow.camera.left = -13;
    key.shadow.camera.right = 13;
    key.shadow.camera.top = 13;
    key.shadow.camera.bottom = -13;
    key.shadow.camera.near = 1;
    key.shadow.camera.far = 45;
    key.shadow.bias = -0.0014;
    key.shadow.radius = 2.5;
  }
  scene.add(key);

  const fill = new THREE.DirectionalLight(0x8fd8cf, 0.75);
  fill.position.set(-8, 8, 12);
  scene.add(fill);

  const rim = new THREE.PointLight(0x2dd4bf, 40, 26, 2);
  rim.position.set(-7, 4.6, -6);
  scene.add(rim);

  const rim2 = new THREE.PointLight(0xa3e635, 22, 22, 2);
  rim2.position.set(7, 4.2, -5);
  scene.add(rim2);

  const top = new THREE.PointLight(0x7dd3fc, 16, 20, 2);
  top.position.set(0, 7.5, 2);
  scene.add(top);

  /* ---------------- materials ---------------- */
  const mat = {
    floor: new THREE.MeshStandardMaterial({ color: 0x162a27, roughness: 0.88, metalness: 0.1 }),
    floorAlt: new THREE.MeshStandardMaterial({ color: 0x1d3833, roughness: 0.85, metalness: 0.1 }),
    slab: new THREE.MeshStandardMaterial({ color: 0x0a1413, roughness: 0.95, metalness: 0.05 }),
    wall: new THREE.MeshStandardMaterial({ color: 0x11201e, roughness: 0.94, metalness: 0.02 }),
    desk: new THREE.MeshStandardMaterial({ color: 0x27443f, roughness: 0.58, metalness: 0.26 }),
    deskTop: new THREE.MeshStandardMaterial({ color: 0x33564f, roughness: 0.44, metalness: 0.34 }),
    metal: new THREE.MeshStandardMaterial({ color: 0x3d5450, roughness: 0.35, metalness: 0.7 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x101c1a, roughness: 0.7, metalness: 0.3 }),
    body: new THREE.MeshStandardMaterial({ color: 0x3a5f58, roughness: 0.55, metalness: 0.2 }),
    skin: new THREE.MeshStandardMaterial({ color: 0xe8d5c6, roughness: 0.65, metalness: 0.0 }),
  };

  const room = new THREE.Group();
  scene.add(room);

  /* ---------------- raised platform ---------------- */
  const FLOOR = 16.4;
  const slab = new THREE.Mesh(new THREE.BoxGeometry(FLOOR, 0.9, FLOOR), mat.slab);
  slab.position.y = -0.47;
  slab.receiveShadow = true;
  room.add(slab);

  const deck = new THREE.Mesh(new THREE.BoxGeometry(FLOOR - 0.5, 0.08, FLOOR - 0.5), mat.floor);
  deck.position.y = -0.04;
  deck.receiveShadow = true;
  room.add(deck);

  // glowing edge of the platform
  const edgeMat = new THREE.MeshBasicMaterial({ color: 0x2dd4bf });
  const edge = [];
  const half = FLOOR / 2 - 0.1;
  [
    [FLOOR - 0.2, 0.055, 0.055, 0, 0.02, half],
    [FLOOR - 0.2, 0.055, 0.055, 0, 0.02, -half],
    [0.055, 0.055, FLOOR - 0.2, half, 0.02, 0],
    [0.055, 0.055, FLOOR - 0.2, -half, 0.02, 0],
  ].forEach(([w, h, d, x, y, z]) => {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), edgeMat);
    bar.position.set(x, y, z);
    room.add(bar);
    edge.push(bar);
  });

  const grid = new THREE.GridHelper(FLOOR - 1.4, 14, 0x2b5c55, 0x1b3a35);
  grid.position.y = 0.012;
  grid.material.transparent = true;
  grid.material.opacity = 0.5;
  room.add(grid);

  // instanced floor tiles under the desks
  const tileGeo = new THREE.BoxGeometry(1.45, 0.05, 1.45);
  const tiles = new THREE.InstancedMesh(tileGeo, mat.floorAlt, 49);
  tiles.receiveShadow = true;
  const m4 = new THREE.Matrix4();
  let ti = 0;
  for (let ix = -3; ix <= 3; ix++) {
    for (let iz = -3; iz <= 3; iz++) {
      if (ti >= 49) break;
      m4.makeTranslation(ix * 1.55, 0.0, iz * 1.55 - 2.0);
      tiles.setMatrixAt(ti++, m4);
    }
  }
  tiles.count = ti;
  room.add(tiles);

  /* ---------------- walls ---------------- */
  const wallH = 7.4;
  const back = new THREE.Mesh(new THREE.BoxGeometry(FLOOR, wallH, 0.35), mat.wall);
  back.position.set(0, wallH / 2, -FLOOR / 2);
  back.receiveShadow = true;
  room.add(back);

  const left = new THREE.Mesh(new THREE.BoxGeometry(0.35, wallH, FLOOR), mat.wall);
  left.position.set(-FLOOR / 2, wallH / 2, 0);
  left.receiveShadow = true;
  room.add(left);

  // wall accent strips
  for (let i = -2; i <= 2; i++) {
    const strip = new THREE.Mesh(new THREE.BoxGeometry(0.05, wallH - 1.4, 0.05), new THREE.MeshBasicMaterial({ color: 0x1c5f57 }));
    strip.position.set(i * 3.1, wallH / 2, -FLOOR / 2 + 0.2);
    room.add(strip);
  }

  /* ---------------- wall screens ---------------- */
  function screenTexture(draw, w = 1024, h = 576) {
    const cv = document.createElement("canvas");
    cv.width = w;
    cv.height = h;
    const ctx = cv.getContext("2d");
    draw(ctx, w, h);
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    return tex;
  }

  function screenMesh(w, h) {
    const material = new THREE.MeshBasicMaterial({ color: 0xffffff });
    material.toneMapped = false;
    return new THREE.Mesh(new THREE.PlaneGeometry(w, h), material);
  }

  const mainScreen = screenMesh(6.0, 3.38);
  mainScreen.position.set(-3.1, 3.25, -FLOOR / 2 + 0.2);
  room.add(mainScreen);

  const sideScreen = screenMesh(4.6, 2.59);
  sideScreen.position.set(3.6, 3.2, -FLOOR / 2 + 0.2);
  room.add(sideScreen);

  function bezel(w, h, mesh) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(w + 0.18, h + 0.18, 0.09), mat.dark);
    b.position.copy(mesh.position);
    b.position.z -= 0.06;
    room.add(b);
  }
  bezel(6.0, 3.38, mainScreen);
  bezel(4.6, 2.59, sideScreen);

  const brandMat = new THREE.MeshBasicMaterial({
    map: screenTexture((ctx, w, h) => {
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = "#2dd4bf";
      ctx.font = `700 52px ${AR}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.direction = "rtl";
      ctx.fillText("Growth OS  ·  مكتب الوكالة", w / 2, h / 2);
    }, 1024, 128),
    transparent: true,
  });
  brandMat.toneMapped = false;
  const brand = new THREE.Mesh(new THREE.PlaneGeometry(5.4, 0.68), brandMat);
  brand.position.set(-0.6, 5.85, -FLOOR / 2 + 0.2);
  room.add(brand);

  function drawMainScreen(ctx, w, h, audit) {
    const a = audit || {};
    const axes = a.axes || {};
    ctx.fillStyle = "#04100e";
    ctx.fillRect(0, 0, w, h);
    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, "rgba(45,212,191,.16)");
    g.addColorStop(1, "rgba(163,230,53,.06)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(45,212,191,.6)";
    ctx.lineWidth = 4;
    ctx.strokeRect(2, 2, w - 4, h - 4);

    ctx.direction = "rtl";
    ctx.textAlign = "right";
    ctx.fillStyle = "#9db6ba";
    ctx.font = `400 26px ${AR}`;
    ctx.fillText("آخر فحص حقيقي", w - 42, 62);

    ctx.fillStyle = "#f2fbfa";
    ctx.font = `700 40px ${AR}`;
    ctx.fillText("عيادة طلّه لطب الأسنان", w - 42, 112);

    ctx.fillStyle = "#2dd4bf";
    ctx.font = `700 158px ${AR}`;
    ctx.fillText(a.overall != null ? a.overall + "%" : "—", w - 42, 272);

    ctx.fillStyle = "#9db6ba";
    ctx.font = `400 25px ${AR}`;
    ctx.fillText("الدرجة الكلية من 23 فحص", w - 42, 314);

    const rows = [
      ["الظهور", axes.visibility],
      ["الثقة", axes.trust],
      ["التحويل", axes.conversion],
      ["المحتوى", axes.content],
    ];
    const bx = 56;
    let by = 368;
    ctx.textAlign = "left";
    rows.forEach(([label, v]) => {
      ctx.fillStyle = "#9db6ba";
      ctx.font = `400 24px ${AR}`;
      ctx.fillText(label, bx, by + 20);
      const barX = bx + 118;
      const barW = 340;
      ctx.fillStyle = "rgba(255,255,255,.09)";
      ctx.fillRect(barX, by + 2, barW, 16);
      const pct = Math.max(0, Math.min(100, v || 0));
      ctx.fillStyle = pct < 40 ? "#f59e0b" : "#2dd4bf";
      ctx.fillRect(barX, by + 2, (barW * pct) / 100, 16);
      ctx.fillStyle = "#f2fbfa";
      ctx.font = `700 22px ${AR}`;
      ctx.fillText((v != null ? v : "—") + "%", barX + barW + 14, by + 20);
      by += 46;
    });

    ctx.textAlign = "right";
    ctx.fillStyle = "#9db6ba";
    ctx.font = `400 24px ${AR}`;
    const meta = [a.findings != null ? a.findings + " فجوة" : null, a.plan_count != null ? a.plan_count + " مهمة" : null]
      .filter(Boolean)
      .join("  ·  ");
    ctx.fillText(meta, w - 42, h - 32);
    ctx.fillStyle = "#a3e635";
    ctx.font = `700 24px ${AR}`;
    ctx.fillText((a.created_at || "").slice(0, 10) || "—", w - 350, h - 32);
  }

  function drawSideScreen(ctx, w, h, audit) {
    const a = audit || {};
    ctx.fillStyle = "#04100e";
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(163,230,53,.45)";
    ctx.lineWidth = 4;
    ctx.strokeRect(2, 2, w - 4, h - 4);

    ctx.direction = "rtl";
    ctx.textAlign = "right";
    ctx.fillStyle = "#a3e635";
    ctx.font = `700 36px ${AR}`;
    ctx.fillText("خطة 30 يوم", w - 36, 68);

    ctx.fillStyle = "#9db6ba";
    ctx.font = `400 23px ${AR}`;
    ctx.fillText("المهام المولدة من الفحص", w - 36, 108);

    const total = a.plan_count || 0;
    const weeks = 4;
    const per = Math.ceil(total / weeks) || 0;
    for (let i = 0; i < weeks; i++) {
      const count = Math.min(per, Math.max(0, total - i * per));
      const y = 146 + i * 68;
      ctx.fillStyle = "rgba(255,255,255,.06)";
      ctx.fillRect(34, y, w - 68, 46);
      ctx.fillStyle = "rgba(45,212,191,.3)";
      ctx.fillRect(34, y, ((w - 68) * count) / (per || 1), 46);
      ctx.fillStyle = "#f2fbfa";
      ctx.font = `700 23px ${AR}`;
      ctx.textAlign = "right";
      ctx.fillText("أسبوع " + (i + 1), w - 48, y + 31);
      ctx.textAlign = "left";
      ctx.fillStyle = "#2dd4bf";
      ctx.fillText(count + " مهمة", 48, y + 31);
      ctx.textAlign = "right";
    }

    ctx.fillStyle = "#9db6ba";
    ctx.font = `400 21px ${AR}`;
    ctx.fillText("23 فحص مقاس  ·  0 رقم من غير مصدر", w - 36, h - 28);
  }

  function paintScreens(audit) {
    mainScreen.material.map = screenTexture((c, w, h) => drawMainScreen(c, w, h, audit));
    mainScreen.material.needsUpdate = true;
    sideScreen.material.map = screenTexture((c, w, h) => drawSideScreen(c, w, h, audit));
    sideScreen.material.needsUpdate = true;
  }
  paintScreens(null);

  /* ---------------- stations + agents ---------------- */
  const deskGeoTop = new THREE.BoxGeometry(2.4, 0.14, 1.2);
  const legGeo = new THREE.BoxGeometry(0.1, 0.72, 0.1);
  const agents = [];
  const pickables = [];

  AGENTS.forEach((def, idx) => {
    const [x, z] = def.home;
    const toward = new THREE.Vector3(0, 0, -2.2).sub(new THREE.Vector3(x, 0, z)).normalize();
    const rotY = Math.atan2(toward.x, toward.z);

    const station = new THREE.Group();
    station.position.set(x, 0, z);
    station.rotation.y = rotY;
    room.add(station);

    const top = new THREE.Mesh(deskGeoTop, mat.deskTop);
    top.position.set(0, 0.74, 1.0);
    top.castShadow = true;
    top.receiveShadow = true;
    station.add(top);

    // teal underglow
    const glowMat = new THREE.MeshBasicMaterial({ color: def.color, transparent: true, opacity: 0.28 });
    glowMat.toneMapped = false;
    const under = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.0), glowMat);
    under.rotation.x = -Math.PI / 2;
    under.position.set(0, 0.02, 1.0);
    station.add(under);

    const legs = new THREE.InstancedMesh(legGeo, mat.metal, 4);
    const lm = new THREE.Matrix4();
    [
      [-1.05, 0.36, 0.5],
      [1.05, 0.36, 0.5],
      [-1.05, 0.36, 1.5],
      [1.05, 0.36, 1.5],
    ].forEach((c, i) => {
      lm.makeTranslation(c[0], c[1], c[2]);
      legs.setMatrixAt(i, lm);
    });
    legs.castShadow = true;
    station.add(legs);

    const monitor = new THREE.Mesh(new THREE.BoxGeometry(0.94, 0.58, 0.04), mat.dark);
    monitor.position.set(0, 1.16, 1.22);
    monitor.rotation.x = -0.16;
    station.add(monitor);
    const monGlowMat = new THREE.MeshBasicMaterial({ color: def.color, transparent: true, opacity: 0.62 });
    monGlowMat.toneMapped = false;
    const screenGlow = new THREE.Mesh(new THREE.PlaneGeometry(0.84, 0.48), monGlowMat);
    screenGlow.position.set(0, 1.16, 1.195);
    screenGlow.rotation.x = -0.16;
    station.add(screenGlow);

    const chair = new THREE.Group();
    chair.position.set(0, 0, -0.42);
    const seat = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.1, 0.64), mat.desk);
    seat.position.y = 0.46;
    seat.castShadow = true;
    chair.add(seat);
    const backRest = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.58, 0.08), mat.desk);
    backRest.position.set(0, 0.76, -0.29);
    chair.add(backRest);
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.44, 8), mat.metal);
    post.position.y = 0.23;
    chair.add(post);
    station.add(chair);

    /* agent */
    const agent = new THREE.Group();
    const accentMat = new THREE.MeshStandardMaterial({
      color: def.color,
      roughness: 0.35,
      metalness: 0.3,
      emissive: new THREE.Color(def.color).multiplyScalar(0.45),
    });

    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.27, 0.52, 4, 10), mat.body);
    torso.position.y = 1.02;
    torso.castShadow = true;
    agent.add(torso);

    const chest = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.16, 0.06), accentMat);
    chest.position.set(0, 1.12, 0.24);
    agent.add(chest);

    const head = new THREE.Mesh(new THREE.IcosahedronGeometry(0.245, 1), mat.skin);
    head.position.y = 1.62;
    head.castShadow = true;
    agent.add(head);

    const visor = new THREE.Mesh(new THREE.BoxGeometry(0.31, 0.1, 0.05), accentMat);
    visor.position.set(0, 1.63, 0.2);
    agent.add(visor);

    const armGeo = new THREE.CapsuleGeometry(0.075, 0.34, 3, 8);
    const armL = new THREE.Mesh(armGeo, mat.body);
    armL.position.set(-0.33, 1.12, 0);
    armL.castShadow = true;
    agent.add(armL);
    const armR = new THREE.Mesh(armGeo, mat.body);
    armR.position.set(0.33, 1.12, 0);
    armR.castShadow = true;
    agent.add(armR);

    const legL = new THREE.Mesh(new THREE.CapsuleGeometry(0.09, 0.4, 3, 8), mat.dark);
    legL.position.set(-0.12, 0.44, 0);
    agent.add(legL);
    const legR = new THREE.Mesh(new THREE.CapsuleGeometry(0.09, 0.4, 3, 8), mat.dark);
    legR.position.set(0.12, 0.44, 0);
    agent.add(legR);

    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.46, 0.62, 40),
      new THREE.MeshBasicMaterial({ color: STATUS_COLOR.queued, transparent: true, opacity: 0.55, side: THREE.DoubleSide })
    );
    ring.material.toneMapped = false;
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.03;
    agent.add(ring);

    const halo = new THREE.Mesh(
      new THREE.RingGeometry(0.2, 0.46, 32),
      new THREE.MeshBasicMaterial({ color: STATUS_COLOR.queued, transparent: true, opacity: 0.12, side: THREE.DoubleSide })
    );
    halo.material.toneMapped = false;
    halo.rotation.x = -Math.PI / 2;
    halo.position.y = 0.026;
    agent.add(halo);

    const homeWorld = new THREE.Vector3(
      x + Math.sin(rotY) * -0.55,
      0,
      z + Math.cos(rotY) * -0.55
    );
    agent.position.copy(homeWorld);
    agent.scale.setScalar(1.08);
    room.add(agent);

    const plateMat = new THREE.MeshBasicMaterial({
      map: screenTexture((ctx, w, h) => {
        ctx.clearRect(0, 0, w, h);
        ctx.direction = "rtl";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "rgba(5,14,13,.82)";
        ctx.beginPath();
        ctx.roundRect(4, 4, w - 8, h - 8, 26);
        ctx.fill();
        ctx.strokeStyle = "rgba(45,212,191,.55)";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.fillStyle = "#f2fbfa";
        ctx.font = `700 46px ${AR}`;
        ctx.fillText(def.name, w / 2, h / 2 - 4);
      }, 384, 112),
      transparent: true,
    });
    plateMat.toneMapped = false;
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.46), plateMat);
    plate.position.set(0, 2.55, 0);
    agent.add(plate);

    agent.userData.agentKey = def.key;
    pickables.push(agent);

    agents.push({
      def,
      group: agent,
      station,
      armL,
      armR,
      ring,
      halo,
      plate,
      status: "queued",
      home: homeWorld.clone(),
      pos: homeWorld.clone(),
      neighbor: new THREE.Vector3(AGENTS[(idx + 1) % AGENTS.length].home[0], 0, AGENTS[(idx + 1) % AGENTS.length].home[1]),
    });
  });

  /* ---------------- props ---------------- */
  function plant(x, z) {
    const g = new THREE.Group();
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.2, 0.4, 8), mat.metal);
    pot.position.y = 0.2;
    pot.castShadow = true;
    g.add(pot);
    const leaves = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.42, 0),
      new THREE.MeshStandardMaterial({ color: 0x2b7a68, roughness: 0.8, flatShading: true })
    );
    leaves.position.y = 0.8;
    leaves.castShadow = true;
    g.add(leaves);
    g.position.set(x, 0, z);
    room.add(g);
  }
  plant(-6.2, 1.8);
  plant(-6.0, 5.2);
  plant(6.3, -5.6);

  // central round table for the designer
  const table = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.15, 0.1, 24), mat.deskTop);
  table.position.set(0, 0.72, 2.9);
  table.castShadow = true;
  table.receiveShadow = true;
  room.add(table);
  const tableLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.2, 0.7, 10), mat.metal);
  tableLeg.position.set(0, 0.35, 2.9);
  room.add(tableLeg);

  // lounge: rug, sofa, coffee table (front-left of the room)
  const rugMat = new THREE.MeshStandardMaterial({ color: 0x14322d, roughness: 0.95, metalness: 0.0 });
  const rug = new THREE.Mesh(new THREE.CircleGeometry(2.4, 40), rugMat);
  rug.rotation.x = -Math.PI / 2;
  rug.position.set(-3.9, 0.03, 3.2);
  rug.receiveShadow = true;
  room.add(rug);

  const sofa = new THREE.Group();
  const sofaSeat = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.42, 0.95), mat.desk);
  sofaSeat.position.y = 0.42;
  sofaSeat.castShadow = true;
  sofa.add(sofaSeat);
  const sofaBack = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.62, 0.22), mat.desk);
  sofaBack.position.set(0, 0.82, -0.42);
  sofaBack.castShadow = true;
  sofa.add(sofaBack);
  const armGeo = new THREE.BoxGeometry(0.18, 0.5, 0.95);
  const armA = new THREE.Mesh(armGeo, mat.desk);
  armA.position.set(-1.28, 0.62, 0);
  sofa.add(armA);
  const armB = new THREE.Mesh(armGeo, mat.desk);
  armB.position.set(1.28, 0.62, 0);
  sofa.add(armB);
  sofa.position.set(-3.9, 0, 4.3);
  room.add(sofa);

  const coffee = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 0.08, 22), mat.deskTop);
  coffee.position.set(-3.9, 0.46, 2.5);
  coffee.castShadow = true;
  room.add(coffee);
  const coffeeLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.14, 0.44, 10), mat.metal);
  coffeeLeg.position.set(-3.9, 0.22, 2.5);
  room.add(coffeeLeg);

  /* ---------------- camera rig ---------------- */
  const target = new THREE.Vector3(0, 1.9, -2.0);
  let theta = 0.38;
  let phi = SMALL ? 0.9 : 0.92;
  let radius = SMALL ? 33 : 36;
  let thetaGoal = theta;
  let phiGoal = phi;
  let radiusGoal = radius;
  let autoSpin = true;
  let lastInteract = 0;

  function placeCamera() {
    theta += (thetaGoal - theta) * 0.08;
    phi += (phiGoal - phi) * 0.08;
    radius += (radiusGoal - radius) * 0.08;
    camera.position.set(
      target.x + radius * Math.sin(phi) * Math.sin(theta),
      target.y + radius * Math.cos(phi),
      target.z + radius * Math.sin(phi) * Math.cos(theta)
    );
    camera.lookAt(target);
  }

  let dragging = false;
  let moved = 0;
  let lastX = 0;
  let lastY = 0;

  canvas.addEventListener("pointerdown", (e) => {
    dragging = true;
    moved = 0;
    autoSpin = false;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
    stage.classList.add("grabbing");
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    moved += Math.abs(dx) + Math.abs(dy);
    thetaGoal -= dx * 0.006;
    phiGoal = Math.max(0.42, Math.min(1.3, phiGoal - dy * 0.004));
    lastX = e.clientX;
    lastY = e.clientY;
    lastInteract = performance.now();
  });
  function endDrag(e) {
    if (!dragging) return;
    dragging = false;
    stage.classList.remove("grabbing");
    lastInteract = performance.now();
    if (e && e.pointerId != null && canvas.hasPointerCapture?.(e.pointerId)) {
      canvas.releasePointerCapture(e.pointerId);
    }
    if (moved < 6 && e) pick(e.clientX, e.clientY);
  }
  canvas.addEventListener("pointerup", endDrag);
  canvas.addEventListener("pointercancel", endDrag);
  canvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      radiusGoal = Math.max(15, Math.min(60, radiusGoal + e.deltaY * 0.016));
      lastInteract = performance.now();
    },
    { passive: false }
  );

  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  function pick(cx, cy) {
    const r = canvas.getBoundingClientRect();
    pointer.x = ((cx - r.left) / r.width) * 2 - 1;
    pointer.y = -((cy - r.top) / r.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const hits = raycaster.intersectObjects(pickables, true);
    if (!hits.length) return;
    let obj = hits[0].object;
    while (obj && !obj.userData.agentKey) obj = obj.parent;
    if (obj && typeof window.OfficePick === "function") window.OfficePick(obj.userData.agentKey);
  }

  /* ---------------- resize ---------------- */
  function resize() {
    const r = stage.getBoundingClientRect();
    const w = Math.max(1, Math.floor(r.width));
    const h = Math.max(1, Math.floor(r.height));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(stage);
  resize();

  /* ---------------- state ---------------- */
  let statuses = {};
  let lastPaint = "";

  function setState(s) {
    if (!s) return;
    statuses = s.statuses || {};
    const a = s.audit || null;
    const sig = a
      ? [a.overall, a.findings, a.plan_count, (a.created_at || "").slice(0, 10), JSON.stringify(a.axes || {})].join("|")
      : "none";
    if (sig !== lastPaint) {
      lastPaint = sig;
      paintScreens(a);
    }
    agents.forEach((ag) => {
      const st = statuses[ag.def.key] || "queued";
      if (st !== ag.status) {
        ag.status = st;
        const col = STATUS_COLOR[st] || STATUS_COLOR.queued;
        ag.ring.material.color.setHex(col);
        ag.halo.material.color.setHex(col);
      }
    });
  }

  window.Office3D = {
    setState,
    get ready() {
      return true;
    },
    focus(key) {
      const a = agents.find((x) => x.def.key === key);
      if (!a) return;
      thetaGoal = Math.atan2(a.home.x - target.x, a.home.z - target.z) + 0.2;
      radiusGoal = 19;
      autoSpin = false;
      lastInteract = performance.now();
    },
  };

  /* ---------------- loop ---------------- */
  const clock = new THREE.Clock();
  const smooth = (t) => t * t * (3 - 2 * t);
  const tmp = new THREE.Vector3();

  function frame() {
    const dt = Math.min(clock.getDelta(), 0.05);
    const t = clock.elapsedTime;

    if (!dragging && performance.now() - lastInteract > 2800) autoSpin = true;
    if (autoSpin) thetaGoal += dt * 0.07;

    agents.forEach((ag, i) => {
      const working = ag.status === "working";
      const goal = ag.home.clone();

      if (working) {
        const cyc = (t * 0.12 + i * 0.29) % 1;
        const k = cyc < 0.5 ? smooth(cyc * 2) : smooth((1 - cyc) * 2);
        goal.lerp(ag.neighbor, k * 0.76);
      }

      const prev = ag.pos.clone();
      ag.pos.lerp(goal, working ? 0.045 : 0.06);
      const moving = prev.distanceTo(ag.pos) > 0.004;

      ag.group.position.set(ag.pos.x, moving ? Math.abs(Math.sin(t * 9 + i)) * 0.035 : 0, ag.pos.z);
      const dir = tmp.copy(ag.pos).sub(prev);
      if (dir.lengthSq() > 0.00002) {
        const yaw = Math.atan2(dir.x, dir.z);
        ag.group.rotation.y += (yaw - ag.group.rotation.y) * 0.12;
      } else {
        const restYaw = Math.atan2(-ag.pos.x, -2.2 - ag.pos.z);
        ag.group.rotation.y += (restYaw - ag.group.rotation.y) * 0.05;
      }

      if (working) {
        ag.armL.rotation.x = -0.55 + Math.sin(t * 11 + i) * 0.32;
        ag.armR.rotation.x = -0.55 + Math.cos(t * 10 + i) * 0.32;
        ag.ring.material.opacity = 0.6 + Math.sin(t * 4 + i) * 0.25;
        const pulse = 1 + Math.sin(t * 3 + i) * 0.07;
        ag.halo.scale.set(pulse, pulse, pulse);
        ag.halo.material.opacity = 0.14 + Math.sin(t * 3 + i) * 0.06;
      } else {
        ag.armL.rotation.x += (Math.sin(t * 1.6 + i) * 0.06 - ag.armL.rotation.x) * 0.1;
        ag.armR.rotation.x += (Math.cos(t * 1.5 + i) * 0.06 - ag.armR.rotation.x) * 0.1;
        ag.ring.material.opacity = 0.5;
        ag.halo.scale.set(1, 1, 1);
        ag.halo.material.opacity = 0.08;
      }
      ag.group.position.y += Math.sin(t * 1.7 + i) * 0.006;
      // keep the name plate readable from any camera angle
      ag.plate.lookAt(camera.position);
    });

    placeCamera();
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) clock.getDelta();
  });

  requestAnimationFrame(frame);
  stage.classList.add("gl-on");
}

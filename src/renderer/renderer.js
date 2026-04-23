const { ipcRenderer } = require("electron");
const THREE = require("three");
const { createNoise3D } = require("simplex-noise");

const CONFIG = {
  floatStrength: 0.036,
  dragPull: 0.13,
  floatDamping: 0.924,
  bobbingSpeed: 0.0016,
  bobbingRange: 0.28,
  noiseSpeed: 0.00076,
  noiseStrength: 0.11,
  surfacePulse: 0.016,
  deformImpact: 0.08,
  deformRadius: 1.52,
  dragScaleX: 1.9,
  dragScaleY: 2.2,
  pointerRadiusRatio: 0.34,
  restOffsetY: -0.12
};

const host = document.getElementById("scene-host");
const hint = document.getElementById("stage-hint");

const state = {
  scene: null,
  camera: null,
  renderer: null,
  orbRig: null,
  orbMesh: null,
  animationFrameId: 0,
  noise3D: createNoise3D(),
  targetMouse: new THREE.Vector2(),
  position: new THREE.Vector3(),
  velocity: new THREE.Vector3(),
  pointer: {
    active: false,
    id: null
  },
  scratch: {
    target: new THREE.Vector3(),
    worldVertex: new THREE.Vector3(),
    mouseWorld: new THREE.Vector3()
  }
};

function init() {
  setupScene();
  createBlob();
  bindEvents();
  resize();
  animate();
}

function setupScene() {
  state.scene = new THREE.Scene();
  state.camera = new THREE.PerspectiveCamera(
    34,
    host.clientWidth / Math.max(host.clientHeight, 1),
    0.1,
    100
  );
  state.camera.position.set(0, 0.14, 5.5);

  state.renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: "high-performance"
  });
  state.renderer.outputColorSpace = THREE.SRGBColorSpace;
  state.renderer.setClearColor(0x000000, 0);
  state.renderer.domElement.setAttribute("aria-hidden", "true");
  host.appendChild(state.renderer.domElement);
}

function createBlob() {
  const geometry = new THREE.SphereGeometry(1.06, 60, 60);
  geometry.userData.basePositions = Float32Array.from(geometry.attributes.position.array);

  const material = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uColor1: { value: new THREE.Color(0xffa5c5) },
      uColor2: { value: new THREE.Color(0xc7a7ff) },
      uColor3: { value: new THREE.Color(0x97d9ff) },
      uColor4: { value: new THREE.Color(0xd9ffae) }
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewPosition;
      varying vec3 vPosition;

      void main() {
        vUv = uv;
        vPosition = position;
        vNormal = normalize(normalMatrix * normal);
        vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
        vViewPosition = -mvPosition.xyz;
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewPosition;
      varying vec3 vPosition;

      uniform float uTime;
      uniform vec3 uColor1;
      uniform vec3 uColor2;
      uniform vec3 uColor3;
      uniform vec3 uColor4;

      void main() {
        vec3 normal = normalize(vNormal);
        vec3 viewDir = normalize(vViewPosition);

        float facing = 1.0 - max(dot(normal, viewDir), 0.0);
        float fresnel = pow(facing, 1.45);

        float t = uTime * 0.32;
        vec3 p = vPosition * 0.84;
        float ripple = sin(p.x + t) * cos(p.y - t * 0.7) * sin(p.z + t * 1.25);
        float swirl = sin((p.x + p.y + p.z) * 2.1 - t * 1.5) * 0.15;
        float colorPhase = fract(ripple * 0.55 + swirl + facing * 1.38 + 0.08);

        vec3 col;
        if (colorPhase < 0.25) {
          col = mix(uColor1, uColor2, smoothstep(0.0, 0.25, colorPhase));
        } else if (colorPhase < 0.5) {
          col = mix(uColor2, uColor3, smoothstep(0.25, 0.5, colorPhase));
        } else if (colorPhase < 0.75) {
          col = mix(uColor3, uColor4, smoothstep(0.5, 0.75, colorPhase));
        } else {
          col = mix(uColor4, uColor1, smoothstep(0.75, 1.0, colorPhase));
        }

        vec3 pearl = vec3(1.0, 0.98, 1.0);
        vec3 skin = mix(col, pearl, fresnel * 0.42);

        float highlight = pow(max(dot(normal, normalize(vec3(0.4, 0.7, 1.0))), 0.0), 18.0);
        skin += highlight * vec3(0.25, 0.24, 0.28);

        vec2 leftEyePos = vec2(0.24, 0.56);
        vec2 rightEyePos = vec2(0.33, 0.56);
        float eyeRadius = 0.014;
        float edge = 0.006;

        vec2 leftDelta = vUv - leftEyePos;
        leftDelta.x *= 2.05;
        float leftEye = smoothstep(eyeRadius + edge, eyeRadius, length(leftDelta));

        vec2 rightDelta = vUv - rightEyePos;
        rightDelta.x *= 2.05;
        float rightEye = smoothstep(eyeRadius + edge, eyeRadius, length(rightDelta));

        float eyeMask = max(leftEye, rightEye);
        vec3 finalColor = mix(skin, vec3(0.06), eyeMask);

        gl_FragColor = vec4(finalColor, 1.0);
      }
    `
  });

  state.orbRig = new THREE.Group();
  state.orbRig.position.set(0, CONFIG.restOffsetY, 0);

  state.orbMesh = new THREE.Mesh(geometry, material);
  state.orbMesh.rotation.y = -0.9;

  state.orbRig.add(state.orbMesh);
  state.scene.add(state.orbRig);
}

function bindEvents() {
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      ipcRenderer.send("app:toggle-pet");
    }
  });

  const canvas = state.renderer.domElement;
  canvas.addEventListener("pointerdown", handlePointerDown);
  canvas.addEventListener("contextmenu", handleContextMenu);
  window.addEventListener("pointermove", handlePointerMove);
  window.addEventListener("pointerup", handlePointerUp);
  window.addEventListener("pointercancel", handlePointerUp);
  window.addEventListener("resize", resize);
  window.addEventListener("beforeunload", dispose);
}

function handlePointerDown(event) {
  if (event.button !== 0 || !isInsideBlobZone(event)) {
    return;
  }

  state.pointer.active = true;
  state.pointer.id = event.pointerId;
  updateTargetFromPointer(event);
  hint.textContent = "松手它会飘回去";
  state.renderer.domElement.setPointerCapture(event.pointerId);
}

function handleContextMenu(event) {
  if (!isInsideBlobZone(event)) {
    return;
  }

  event.preventDefault();
  ipcRenderer.send("panel:toggle");
}

function handlePointerMove(event) {
  if (!state.pointer.active || event.pointerId !== state.pointer.id) {
    return;
  }

  updateTargetFromPointer(event);
}

function handlePointerUp(event) {
  if (!state.pointer.active || event.pointerId !== state.pointer.id) {
    return;
  }

  state.pointer.active = false;
  state.pointer.id = null;
  hint.textContent = "右键打开任务总览";

  if (state.renderer.domElement.hasPointerCapture(event.pointerId)) {
    state.renderer.domElement.releasePointerCapture(event.pointerId);
  }
}

function isInsideBlobZone(event) {
  const rect = host.getBoundingClientRect();
  const centerX = rect.left + rect.width / 2;
  const centerY = rect.top + rect.height * 0.6;
  const radius = Math.min(rect.width, rect.height) * CONFIG.pointerRadiusRatio;
  return Math.hypot(event.clientX - centerX, event.clientY - centerY) <= radius;
}

function updateTargetFromPointer(event) {
  const rect = host.getBoundingClientRect();
  const localX = (event.clientX - rect.left) / rect.width;
  const localY = (event.clientY - rect.top) / rect.height;

  state.targetMouse.x = localX * 2 - 1;
  state.targetMouse.y = -(localY * 2 - 1);
}

function resize() {
  const width = Math.max(host.clientWidth, 1);
  const height = Math.max(host.clientHeight, 1);

  state.camera.aspect = width / height;
  state.camera.updateProjectionMatrix();

  state.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  state.renderer.setSize(width, height, false);
}

function animate(now = performance.now()) {
  state.animationFrameId = window.requestAnimationFrame(animate);

  state.orbMesh.material.uniforms.uTime.value = now * 0.001;
  updateMotion(now);
  updateSurface(now);
  state.renderer.render(state.scene, state.camera);
}

function updateMotion(now) {
  const bobbingY =
    Math.sin(now * CONFIG.bobbingSpeed) * CONFIG.bobbingRange + CONFIG.restOffsetY;
  const bobbingX = Math.cos(now * CONFIG.bobbingSpeed * 0.72) * CONFIG.bobbingRange * 0.48;

  if (state.pointer.active) {
    state.scratch.target.set(
      state.targetMouse.x * CONFIG.dragScaleX,
      state.targetMouse.y * CONFIG.dragScaleY,
      0
    );
    state.velocity.add(
      state.scratch.target.sub(state.position).multiplyScalar(CONFIG.dragPull)
    );
  } else {
    state.scratch.target.set(bobbingX, bobbingY, 0);
    state.velocity.add(
      state.scratch.target.sub(state.position).multiplyScalar(CONFIG.floatStrength)
    );
  }

  state.velocity.multiplyScalar(CONFIG.floatDamping);
  state.position.add(state.velocity);

  state.orbRig.position.copy(state.position);
  state.orbRig.rotation.z = state.velocity.x * 0.22;
  state.orbRig.rotation.x = -state.velocity.y * 0.16;
  state.orbRig.rotation.y = Math.sin(now * 0.0003) * 0.09;
}

function updateSurface(now) {
  const geometry = state.orbMesh.geometry;
  const positions = geometry.attributes.position;
  const basePositions = geometry.userData.basePositions;
  const time = now * CONFIG.noiseSpeed;

  state.scratch.mouseWorld.set(
    state.targetMouse.x * CONFIG.dragScaleX,
    state.targetMouse.y * CONFIG.dragScaleY,
    0
  );

  state.orbMesh.updateWorldMatrix(true, false);

  for (let index = 0; index < positions.count; index += 1) {
    const x = basePositions[index * 3];
    const y = basePositions[index * 3 + 1];
    const z = basePositions[index * 3 + 2];

    const organicNoise = state.noise3D(
      x * 0.68 + time,
      y * 0.68 - time * 0.8,
      z * 0.68 + time * 1.15
    );
    const pulse = Math.sin(time * 20 + y * 2.2 + z * 0.5) * CONFIG.surfacePulse;

    let deformation = 0;
    if (state.pointer.active) {
      state.scratch.worldVertex.set(x, y, z).applyMatrix4(state.orbMesh.matrixWorld);
      const distance = state.scratch.worldVertex.distanceTo(state.scratch.mouseWorld);
      deformation =
        Math.max(0, CONFIG.deformRadius - distance) * CONFIG.deformImpact * 0.08;
    }

    const ratio = 1 + organicNoise * CONFIG.noiseStrength + pulse + deformation;
    positions.setXYZ(index, x * ratio, y * ratio, z * ratio);
  }

  positions.needsUpdate = true;
  geometry.computeVertexNormals();
}

function dispose() {
  window.cancelAnimationFrame(state.animationFrameId);

  if (state.orbMesh) {
    state.orbMesh.geometry.dispose();
    state.orbMesh.material.dispose();
  }

  if (state.renderer) {
    state.renderer.dispose();
  }
}

init();

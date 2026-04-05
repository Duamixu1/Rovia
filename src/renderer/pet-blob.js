import * as THREE from "../../node_modules/three/build/three.module.js";
import { createNoise3D } from "../../node_modules/simplex-noise/dist/esm/simplex-noise.js";

const STATUS_PALETTES = {
  Disconnected: ["#f1d8d8", "#d7dce8", "#d9cde2", "#ebdfd9"],
  Idle: ["#fadadd", "#cde1f5", "#d8c8f0", "#e8f2cc"],
  Ready: ["#d5e6ff", "#c8ddff", "#dce6ff", "#edf4ff"],
  Support: ["#d7e5ff", "#d8d6fb", "#cee8f9", "#eef3ff"],
  Focusing: ["#cbf3e4", "#c5ebff", "#daf7d8", "#e6f7ef"],
  Away: ["#d8dfef", "#ccd3e6", "#d7d7e9", "#ecedf6"],
  Completed: ["#ffe4a7", "#ffd0a8", "#fff1ba", "#ffe6c9"]
};

const STATUS_MOTION = {
  Disconnected: {
    floatStrength: 0.024,
    floatDamping: 0.968,
    bobbingSpeed: 0.0012,
    bobbingRange: 0.22,
    noiseSpeed: 0.00055,
    noiseStrength: 0.08,
    deformImpact: 1.2,
    alpha: 0.78
  },
  Idle: {
    floatStrength: 0.05,
    floatDamping: 0.95,
    bobbingSpeed: 0.0015,
    bobbingRange: 0.8,
    noiseSpeed: 0.0008,
    noiseStrength: 0.2,
    deformImpact: 1.8,
    alpha: 1
  },
  Ready: {
    floatStrength: 0.056,
    floatDamping: 0.946,
    bobbingSpeed: 0.0018,
    bobbingRange: 0.95,
    noiseSpeed: 0.0009,
    noiseStrength: 0.22,
    deformImpact: 1.95,
    alpha: 1
  },
  Support: {
    floatStrength: 0.042,
    floatDamping: 0.954,
    bobbingSpeed: 0.00125,
    bobbingRange: 0.55,
    noiseSpeed: 0.00072,
    noiseStrength: 0.16,
    deformImpact: 1.55,
    alpha: 0.96
  },
  Focusing: {
    floatStrength: 0.034,
    floatDamping: 0.968,
    bobbingSpeed: 0.00105,
    bobbingRange: 0.28,
    noiseSpeed: 0.00065,
    noiseStrength: 0.1,
    deformImpact: 1.35,
    alpha: 0.98
  },
  Away: {
    floatStrength: 0.02,
    floatDamping: 0.972,
    bobbingSpeed: 0.00095,
    bobbingRange: 0.18,
    noiseSpeed: 0.0005,
    noiseStrength: 0.06,
    deformImpact: 1.1,
    alpha: 0.88
  },
  Completed: {
    floatStrength: 0.065,
    floatDamping: 0.942,
    bobbingSpeed: 0.0022,
    bobbingRange: 1.05,
    noiseSpeed: 0.0011,
    noiseStrength: 0.24,
    deformImpact: 2.05,
    alpha: 1
  }
};

class RoviaBlobController {
  constructor(root) {
    this.root = root;
    this.scene = null;
    this.camera = null;
    this.renderer = null;
    this.blob = null;
    this.frameId = 0;
    this.isDragging = false;
    this.pointer = new THREE.Vector2();
    this.targetMouse = new THREE.Vector2();
    this.currentPos = new THREE.Vector3(0, 0, 0);
    this.velocity = new THREE.Vector3(0, 0, 0);
    this.noise3D = createNoise3D();
    this.status = "Idle";
    this.targetColors = this.createColorSet("Idle");
    this.currentColors = this.createColorSet("Idle");
    this.handlePointerMove = this.handlePointerMove.bind(this);
    this.handlePointerUp = this.handlePointerUp.bind(this);
    this.handleResize = this.handleResize.bind(this);
    this.init();
  }

  createColorSet(status) {
    const palette = STATUS_PALETTES[status] || STATUS_PALETTES.Idle;
    return palette.map((value) => new THREE.Color(value));
  }

  init() {
    const width = this.root.clientWidth || 140;
    const height = this.root.clientHeight || 140;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(48, width / height, 0.1, 100);
    this.camera.position.z = 7.2;

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true
    });
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(width, height);
    this.root.appendChild(this.renderer.domElement);

    const ambient = new THREE.AmbientLight(0xffffff, 1.15);
    this.scene.add(ambient);

    const keyLight = new THREE.PointLight(0xffffff, 1.8, 100);
    keyLight.position.set(6, 7, 10);
    this.scene.add(keyLight);

    const fillLight = new THREE.PointLight(0xbfd9ff, 0.8, 100);
    fillLight.position.set(-7, -4, 8);
    this.scene.add(fillLight);

    this.createBlob();
    this.addListeners();
    this.animate();
  }

  createBlob() {
    const geometry = new THREE.SphereGeometry(2.2, 100, 100);
    geometry.userData.origPos = geometry.attributes.position.array.slice();

    const material = new THREE.ShaderMaterial({
      transparent: true,
      uniforms: {
        uTime: { value: 0 },
        uColor1: { value: this.currentColors[0].clone() },
        uColor2: { value: this.currentColors[1].clone() },
        uColor3: { value: this.currentColors[2].clone() },
        uColor4: { value: this.currentColors[3].clone() },
        uAlpha: { value: 1 }
      },
      vertexShader: `
        varying vec2 vUv;
        varying vec3 vNormal;
        varying vec3 vViewPosition;

        void main() {
          vUv = uv;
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

        uniform float uTime;
        uniform float uAlpha;
        uniform vec3 uColor1;
        uniform vec3 uColor2;
        uniform vec3 uColor3;
        uniform vec3 uColor4;

        void main() {
          vec3 normal = normalize(vNormal);
          vec3 viewDir = normalize(vViewPosition);

          float fTerm = 1.0 - max(0.0, dot(normal, viewDir));
          float fresnel = pow(fTerm, 2.5);

          float iridescencePhase = fTerm * 3.5;
          float t = uTime * 0.4;

          vec3 c1 = mix(uColor1, uColor2, sin(vUv.x * 4.0 + t + iridescencePhase) * 0.5 + 0.5);
          vec3 c2 = mix(uColor3, uColor4, cos(vUv.y * 4.0 - t - iridescencePhase) * 0.5 + 0.5);
          vec3 baseColor = mix(c1, c2, sin(t * 0.3 + fTerm) * 0.5 + 0.5);

          vec3 pearlSheen = vec3(0.98, 0.96, 0.99);
          vec3 skinColor = mix(baseColor, pearlSheen, fresnel * 0.7);

          vec2 leftEyePos = vec2(0.18, 0.55);
          vec2 rightEyePos = vec2(0.28, 0.55);
          float eyeRadius = 0.012;
          float eyeEdge = 0.003;

          vec2 uvL = vUv - leftEyePos;
          uvL.x *= 2.0;
          float dL = length(uvL);

          vec2 uvR = vUv - rightEyePos;
          uvR.x *= 2.0;
          float dR = length(uvR);

          float eyeMask = smoothstep(eyeRadius, eyeRadius + eyeEdge, min(dL, dR));
          vec3 finalColor = mix(vec3(0.09, 0.10, 0.13), skinColor, eyeMask);

          gl_FragColor = vec4(finalColor, uAlpha);
        }
      `
    });

    this.blob = new THREE.Mesh(geometry, material);
    this.scene.add(this.blob);
  }

  addListeners() {
    this.root.addEventListener("pointerdown", (event) => {
      this.isDragging = true;
      this.handlePointerMove(event);
      this.root.setPointerCapture(event.pointerId);
    });

    this.root.addEventListener("pointermove", this.handlePointerMove);
    window.addEventListener("pointerup", this.handlePointerUp);
    window.addEventListener("resize", this.handleResize);
  }

  handlePointerMove(event) {
    const rect = this.root.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    const y = -(((event.clientY - rect.top) / rect.height) * 2 - 1);
    this.targetMouse.set(x, y);
  }

  handlePointerUp() {
    this.isDragging = false;
  }

  handleResize() {
    if (!this.renderer || !this.camera) {
      return;
    }

    const width = this.root.clientWidth || 140;
    const height = this.root.clientHeight || 140;
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height);
  }

  updateColors() {
    const uniforms = this.blob.material.uniforms;
    for (let index = 0; index < this.currentColors.length; index += 1) {
      this.currentColors[index].lerp(this.targetColors[index], 0.08);
      uniforms[`uColor${index + 1}`].value.copy(this.currentColors[index]);
    }
  }

  updateMotion(time) {
    const motion = STATUS_MOTION[this.status] || STATUS_MOTION.Idle;
    const now = performance.now();
    const bobbingY = Math.sin(now * motion.bobbingSpeed) * motion.bobbingRange;
    const bobbingX =
      Math.cos(now * motion.bobbingSpeed * 0.8) * (motion.bobbingRange * 0.6);

    this.pointer.lerp(this.targetMouse, this.isDragging ? 0.28 : 0.1);

    if (this.isDragging) {
      const dragTarget = new THREE.Vector3(this.pointer.x * 6, this.pointer.y * 4, 0);
      this.velocity.add(dragTarget.sub(this.currentPos).multiplyScalar(0.075));
    } else {
      const homeTarget = new THREE.Vector3(bobbingX, bobbingY, 0);
      this.velocity.add(
        homeTarget.sub(this.currentPos).multiplyScalar(motion.floatStrength)
      );
    }

    this.velocity.multiplyScalar(motion.floatDamping);
    this.currentPos.add(this.velocity);

    this.blob.position.copy(this.currentPos);
    this.blob.rotation.z = this.velocity.x * 0.3;
    this.blob.rotation.x = -this.velocity.y * 0.3;
    this.blob.rotation.y = Math.sin(time * 0.6) * 0.05;
  }

  updateSurface(time) {
    const motion = STATUS_MOTION[this.status] || STATUS_MOTION.Idle;
    const positionAttr = this.blob.geometry.attributes.position;
    const orig = this.blob.geometry.userData.origPos;
    const surfaceTime = performance.now() * motion.noiseSpeed;

    for (let index = 0; index < positionAttr.count; index += 1) {
      const baseIndex = index * 3;
      const x = orig[baseIndex];
      const y = orig[baseIndex + 1];
      const z = orig[baseIndex + 2];

      const noise =
        this.noise3D(x * 0.45 + surfaceTime, y * 0.45 + surfaceTime, z * 0.45) *
        motion.noiseStrength;

      let deformation = 0;
      if (this.isDragging) {
        const worldPoint = new THREE.Vector3(x, y, z).applyMatrix4(
          this.blob.matrixWorld
        );
        const pointerPoint = new THREE.Vector3(this.pointer.x * 6, this.pointer.y * 4, 0);
        const distance = worldPoint.distanceTo(pointerPoint);
        deformation =
          Math.max(0, (4 - distance) * 0.12) * motion.deformImpact;
      }

      const ratio = 1 + noise + deformation;
      positionAttr.setXYZ(index, x * ratio, y * ratio, z * ratio);
    }

    positionAttr.needsUpdate = true;
    this.blob.geometry.computeVertexNormals();
  }

  animate() {
    this.frameId = window.requestAnimationFrame(() => this.animate());

    if (!this.blob) {
      return;
    }

    const time = performance.now() * 0.001;
    this.blob.material.uniforms.uTime.value = time;
    this.updateColors();
    this.updateMotion(time);
    this.updateSurface(time);
    this.renderer.render(this.scene, this.camera);
  }

  setStatus(status) {
    this.status = status;
    this.targetColors = this.createColorSet(status);
    const motion = STATUS_MOTION[status] || STATUS_MOTION.Idle;
    this.blob.material.uniforms.uAlpha.value = motion.alpha;
  }

  destroy() {
    window.cancelAnimationFrame(this.frameId);
    window.removeEventListener("pointerup", this.handlePointerUp);
    window.removeEventListener("resize", this.handleResize);
    this.root.replaceChildren();
    this.renderer?.dispose();
    this.blob?.geometry?.dispose();
    this.blob?.material?.dispose();
  }
}

const root = document.getElementById("pet-blob-root");
if (root) {
  window.roviaBlob = new RoviaBlobController(root);
}

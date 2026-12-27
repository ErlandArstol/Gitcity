"""Generate self-contained HTML with Three.js 3D city visualization."""

import json
from datetime import datetime

from .extractor import RepoData
from .layout import City


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GitCity — __REPO_NAME__</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { overflow: hidden; background: #0a0a1a; font-family: 'SF Mono', 'Fira Code', monospace; touch-action: none; }
        #canvas { display: block; touch-action: none; }
        #info {
            position: fixed; top: 16px; left: 16px; color: #e0e0ff;
            background: rgba(10, 10, 26, 0.85); padding: 16px 20px;
            border-radius: 8px; border: 1px solid #2a2a4a; font-size: 12px;
            max-width: 320px; backdrop-filter: blur(8px); z-index: 100;
        }
        #info h1 { font-size: 18px; margin-bottom: 4px; color: #fff; font-weight: 600; }
        #info .subtitle { color: #8888aa; margin-bottom: 12px; font-size: 11px; }
        #info .stat { display: flex; justify-content: space-between; padding: 2px 0; }
        #info .stat span:first-child { color: #8888aa; }
        #info .stat span:last-child { color: #e0e0ff; font-weight: 500; }
        #legend {
            position: fixed; top: 16px; right: 16px; color: #e0e0ff;
            background: rgba(10, 10, 26, 0.85); padding: 12px 16px;
            border-radius: 8px; border: 1px solid #2a2a4a; font-size: 11px;
            max-height: 60vh; overflow-y: auto; backdrop-filter: blur(8px); z-index: 100;
        }
        #legend h2 { font-size: 13px; margin-bottom: 8px; color: #fff; }
        .legend-item { display: flex; align-items: center; gap: 8px; padding: 3px 0; }
        .legend-swatch { width: 12px; height: 12px; border-radius: 3px; flex-shrink: 0; }
        .legend-name { color: #ccc; }
        .legend-count { color: #666; margin-left: auto; padding-left: 12px; }
        #tooltip {
            position: fixed; pointer-events: none; z-index: 200;
            background: rgba(20, 20, 40, 0.95); color: #e0e0ff;
            padding: 10px 14px; border-radius: 6px; font-size: 11px;
            border: 1px solid #3a3a5a; display: none; max-width: 300px;
            backdrop-filter: blur(8px);
        }
        #tooltip .tt-hash { color: #66aaff; font-weight: 600; }
        #tooltip .tt-msg { color: #fff; margin: 4px 0; }
        #tooltip .tt-author { color: #8888aa; }
        #tooltip .tt-stats { color: #66cc66; margin-top: 4px; }
        #controls {
            position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
            display: flex; gap: 8px; z-index: 100;
        }
        #controls button {
            background: rgba(30, 30, 56, 0.9); color: #e0e0ff; border: 1px solid #3a3a5a;
            padding: 8px 16px; border-radius: 6px; cursor: pointer; font-family: inherit;
            font-size: 11px; transition: all 0.2s; backdrop-filter: blur(8px);
        }
        #controls button:hover { background: rgba(50, 50, 86, 0.95); border-color: #5a5a8a; }
        #controls button.active { background: #2a4a7a; border-color: #4a8aff; }
        #timeline {
            position: fixed; bottom: 60px; left: 50%; transform: translateX(-50%);
            width: 60%; height: 4px; background: #1a1a3a; border-radius: 2px; z-index: 100;
            cursor: pointer;
        }
        #timeline-fill {
            height: 100%; background: linear-gradient(90deg, #4a8aff, #aa4aff);
            border-radius: 2px; width: 100%; transition: width 0.1s;
        }
        #loading {
            position: fixed; inset: 0; display: flex; align-items: center;
            justify-content: center; background: #0a0a1a; color: #8888aa;
            font-size: 14px; z-index: 999; transition: opacity 0.5s;
        }

        /* Mobile responsive */
        @media (max-width: 768px) {
            #info {
                top: 8px; left: 8px; right: 8px; max-width: none;
                padding: 10px 14px; font-size: 11px;
            }
            #info h1 { font-size: 15px; }
            #info .subtitle { margin-bottom: 6px; }
            #info .stat { padding: 1px 0; }
            #legend {
                top: auto; bottom: 120px; right: 8px; left: 8px;
                max-height: 30vh; font-size: 10px; padding: 8px 12px;
            }
            #legend h2 { font-size: 11px; margin-bottom: 4px; }
            .legend-item { padding: 2px 0; }
            .legend-swatch { width: 10px; height: 10px; }
            #controls {
                bottom: 72px; gap: 6px; width: calc(100% - 16px);
                justify-content: center; flex-wrap: wrap;
            }
            #controls button {
                padding: 10px 14px; font-size: 12px; flex: 1;
                min-width: 0; white-space: nowrap;
            }
            #timeline {
                bottom: 140px; width: calc(100% - 32px); height: 6px;
            }
            #tooltip { max-width: 240px; font-size: 10px; padding: 8px 10px; }
        }

        /* Toggle button for legend on mobile */
        #legend-toggle {
            display: none; position: fixed; top: 8px; right: 8px; z-index: 101;
            background: rgba(30, 30, 56, 0.9); color: #e0e0ff;
            border: 1px solid #3a3a5a; padding: 8px 12px; border-radius: 6px;
            cursor: pointer; font-family: inherit; font-size: 12px;
            backdrop-filter: blur(8px);
        }
        @media (max-width: 768px) {
            #legend-toggle { display: block; }
            #legend { display: none; }
            #legend.visible { display: block; }
        }
    </style>
</head>
<body>
    <div id="loading">Building city...</div>
    <button id="legend-toggle">☰ Citizens</button>
    <div id="info">
        <h1>__REPO_NAME__</h1>
        <div class="subtitle">a city built from git history</div>
        <div class="stat"><span>Buildings</span><span>__COMMIT_COUNT__</span></div>
        <div class="stat"><span>Citizens</span><span>__AUTHOR_COUNT__</span></div>
        <div class="stat"><span>Time span</span><span>__TIME_SPAN__ days</span></div>
        <div class="stat"><span>Lines added</span><span>__INSERTIONS__</span></div>
        <div class="stat"><span>Lines removed</span><span>__DELETIONS__</span></div>
    </div>
    <div id="legend">
        <h2>Citizens</h2>
        __LEGEND_ITEMS__
    </div>
    <div id="tooltip"></div>
    <div id="timeline"><div id="timeline-fill"></div></div>
    <div id="controls">
        <button id="btn-rotate" class="active">Auto-rotate</button>
        <button id="btn-animate">Replay growth</button>
        <button id="btn-reset">Reset view</button>
    </div>
    <script type="importmap">
        {
            "imports": {
                "three": "https://unpkg.com/three@0.160.0/build/three.module.js",
                "three/addons/": "https://unpkg.com/three@0.160.0/examples/jsm/"
            }
        }
    </script>
    <script type="module">
        import * as THREE from 'three';
        import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

        const CITY_DATA = __CITY_DATA__;

        // --- Scene setup ---
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x0a0a1a);
        scene.fog = new THREE.FogExp2(0x0a0a1a, 0.003);

        const camera = new THREE.PerspectiveCamera(
            60, window.innerWidth / window.innerHeight, 0.1, 2000
        );
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        document.body.appendChild(renderer.domElement);

        const controls = new OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.05;
        controls.maxPolarAngle = Math.PI / 2.1;

        // --- Lighting ---
        const ambient = new THREE.AmbientLight(0x707090, 2.2);
        scene.add(ambient);

        const dirLight = new THREE.DirectionalLight(0xffeedd, 2.0);
        dirLight.position.set(100, 200, 100);
        dirLight.castShadow = true;
        dirLight.shadow.mapSize.width = 2048;
        dirLight.shadow.mapSize.height = 2048;
        dirLight.shadow.camera.near = 1;
        dirLight.shadow.camera.far = 500;
        dirLight.shadow.camera.left = -200;
        dirLight.shadow.camera.right = 200;
        dirLight.shadow.camera.top = 200;
        dirLight.shadow.camera.bottom = -200;
        scene.add(dirLight);

        // Cool fill light from opposite side
        const fillLight = new THREE.DirectionalLight(0x4466ff, 0.8);
        fillLight.position.set(-100, 50, -100);
        scene.add(fillLight);

        // --- Ground ---
        const bounds = CITY_DATA.bounds;
        const groundWidth = bounds.x_max - bounds.x_min + 40;
        const groundDepth = bounds.z_max - bounds.z_min + 40;
        const groundGeo = new THREE.PlaneGeometry(groundWidth, groundDepth);
        const groundMat = new THREE.MeshStandardMaterial({
            color: 0x0d0d20,
            roughness: 0.9,
            metalness: 0.1,
        });
        const ground = new THREE.Mesh(groundGeo, groundMat);
        ground.rotation.x = -Math.PI / 2;
        ground.position.set(
            (bounds.x_min + bounds.x_max) / 2,
            -0.01,
            (bounds.z_min + bounds.z_max) / 2
        );
        ground.receiveShadow = true;
        scene.add(ground);

        // Grid helper for subtle texture
        const grid = new THREE.GridHelper(
            Math.max(groundWidth, groundDepth), 50, 0x1a1a3a, 0x12122a
        );
        grid.position.set(
            (bounds.x_min + bounds.x_max) / 2,
            0,
            (bounds.z_min + bounds.z_max) / 2
        );
        scene.add(grid);

        // --- Buildings ---
        const buildingMeshes = [];
        const buildingData = CITY_DATA.buildings;
        const boxGeo = new THREE.BoxGeometry(1, 1, 1);

        // Pre-compute for animation
        const sortedByTime = [...buildingData].sort((a, b) => a.commit.timestamp - b.commit.timestamp);
        const tMin = sortedByTime[0]?.commit.timestamp || 0;
        const tMax = sortedByTime[sortedByTime.length - 1]?.commit.timestamp || 1;

        for (const b of buildingData) {
            const color = new THREE.Color(b.color);
            const baseEmissive = color.clone().multiplyScalar(0.45);
            const mat = new THREE.MeshStandardMaterial({
                color: color,
                roughness: 0.35,
                metalness: 0.15,
                emissive: baseEmissive,
            });

            const mesh = new THREE.Mesh(boxGeo, mat);
            mesh.scale.set(b.width, b.y, b.depth);
            mesh.position.set(b.x, b.y / 2, b.z);
            mesh.castShadow = true;
            mesh.receiveShadow = true;

            // Store original scale for animation
            mesh.userData = {
                targetY: b.y,
                targetScale: new THREE.Vector3(b.width, b.y, b.depth),
                commit: b.commit,
                isMerge: b.is_merge,
                color: b.color,
                baseEmissive: baseEmissive,
                originalPosition: new THREE.Vector3(b.x, b.y / 2, b.z),
            };

            // Merge commits get a different look - flat and wide
            if (b.is_merge) {
                mesh.material.emissive = new THREE.Color(0xffffff).multiplyScalar(0.55);
                mesh.userData.baseEmissive = mesh.material.emissive.clone();
            }

            scene.add(mesh);
            buildingMeshes.push(mesh);
        }

        // --- Window lights (small emissive dots on buildings) ---
        const windowGeo = new THREE.BufferGeometry();
        const windowPositions = [];
        const windowColors = [];
        for (const b of buildingData) {
            if (b.is_merge) continue;
            const numWindows = Math.min(Math.floor(b.y / 3), 8);
            for (let i = 0; i < numWindows; i++) {
                const wy = (i + 0.5) * (b.y / numWindows);
                const side = Math.floor(Math.random() * 4);
                let wx = b.x, wz = b.z;
                if (side === 0) { wx += b.width / 2; }
                else if (side === 1) { wx -= b.width / 2; }
                else if (side === 2) { wz += b.depth / 2; }
                else { wz -= b.depth / 2; }
                windowPositions.push(wx, wy, wz);
                const c = new THREE.Color(b.color);
                windowColors.push(c.r, c.g, c.b);
            }
        }
        windowGeo.setAttribute('position', new THREE.Float32BufferAttribute(windowPositions, 3));
        windowGeo.setAttribute('color', new THREE.Float32BufferAttribute(windowColors, 3));
        const windowMat = new THREE.PointsMaterial({
            size: 0.3,
            vertexColors: true,
            transparent: true,
            opacity: 0.8,
            blending: THREE.AdditiveBlending,
        });
        const windows = new THREE.Points(windowGeo, windowMat);
        scene.add(windows);

        // --- Roads ---
        const roadMaterial = new THREE.LineBasicMaterial({
            color: 0x2a2a4a,
            transparent: true,
            opacity: 0.6,
        });
        const mergeRoadMaterial = new THREE.LineBasicMaterial({
            color: 0x4a4a7a,
            transparent: true,
            opacity: 0.8,
        });

        for (const road of CITY_DATA.roads) {
            const points = [
                new THREE.Vector3(road.x1, 0.05, road.z1),
                new THREE.Vector3(road.x2, 0.05, road.z2),
            ];
            const geo = new THREE.BufferGeometry().setFromPoints(points);
            const line = new THREE.Line(geo, road.is_merge ? mergeRoadMaterial : roadMaterial);
            scene.add(line);
        }

        // --- Traffic particles (flowing along roads) ---
        const trafficCount = Math.min(CITY_DATA.roads.length * 3, 2000);
        const trafficGeo = new THREE.BufferGeometry();
        const trafficPositions = new Float32Array(trafficCount * 3);
        const trafficData = [];

        for (let i = 0; i < trafficCount; i++) {
            const road = CITY_DATA.roads[i % CITY_DATA.roads.length];
            if (!road) continue;
            const t = Math.random();
            trafficData.push({
                road,
                t,
                speed: 0.002 + Math.random() * 0.005,
            });
            trafficPositions[i * 3] = road.x1 + (road.x2 - road.x1) * t;
            trafficPositions[i * 3 + 1] = 0.3;
            trafficPositions[i * 3 + 2] = road.z1 + (road.z2 - road.z1) * t;
        }
        trafficGeo.setAttribute('position', new THREE.BufferAttribute(trafficPositions, 3));
        const trafficMat = new THREE.PointsMaterial({
            color: 0xffdd88,
            size: 0.4,
            transparent: true,
            opacity: 0.9,
            blending: THREE.AdditiveBlending,
        });
        const traffic = new THREE.Points(trafficGeo, trafficMat);
        scene.add(traffic);

        // --- Camera positioning ---
        const centerX = (bounds.x_min + bounds.x_max) / 2;
        const centerZ = (bounds.z_min + bounds.z_max) / 2;
        const maxDim = Math.max(groundWidth, groundDepth, bounds.y_max);
        
        function resetCamera() {
            camera.position.set(
                centerX - maxDim * 0.7,
                maxDim * 0.6,
                centerZ + maxDim * 0.7
            );
            controls.target.set(centerX, 0, centerZ);
            controls.update();
        }
        resetCamera();

        // --- Animation state ---
        let autoRotate = true;
        let animating = false;
        let animationProgress = 1.0;
        const clock = new THREE.Clock();

        // --- Building growth animation ---
        function startGrowthAnimation() {
            animating = true;
            animationProgress = 0;
            for (const mesh of buildingMeshes) {
                mesh.scale.y = 0.01;
                mesh.position.y = 0.01;
            }
        }

        function updateGrowthAnimation(delta) {
            if (!animating) return;
            animationProgress += delta * 0.15;
            if (animationProgress >= 1) {
                animationProgress = 1;
                animating = false;
            }
            
            const currentTime = tMin + (tMax - tMin) * animationProgress;
            
            for (const mesh of buildingMeshes) {
                const ct = mesh.userData.commit.timestamp;
                if (ct <= currentTime) {
                    // Building should be visible - grow it
                    const age = currentTime - ct;
                    const growDuration = (tMax - tMin) * 0.05;
                    const growT = Math.min(age / growDuration, 1);
                    const easeT = 1 - Math.pow(1 - growT, 3); // ease-out cubic
                    
                    mesh.scale.y = Math.max(0.01, mesh.userData.targetY * easeT);
                    mesh.position.y = mesh.scale.y / 2;
                } else {
                    mesh.scale.y = 0.01;
                    mesh.position.y = 0.01;
                }
            }
            
            // Update timeline
            document.getElementById('timeline-fill').style.width = (animationProgress * 100) + '%';
        }

        // --- Tooltip / raycasting ---
        const raycaster = new THREE.Raycaster();
        const mouse = new THREE.Vector2();
        const tooltip = document.getElementById('tooltip');
        let hoveredBuilding = null;

        renderer.domElement.addEventListener('mousemove', (e) => {
            mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
            mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
            
            raycaster.setFromCamera(mouse, camera);
            const intersects = raycaster.intersectObjects(buildingMeshes);
            
            if (intersects.length > 0) {
                const mesh = intersects[0].object;
                if (hoveredBuilding !== mesh) {
                    if (hoveredBuilding) {
                        hoveredBuilding.material.emissive.copy(hoveredBuilding.userData.baseEmissive);
                    }
                    hoveredBuilding = mesh;
                    hoveredBuilding.material.emissive.copy(mesh.userData.baseEmissive).multiplyScalar(2.2);
                }
                
                const c = mesh.userData.commit;
                const date = new Date(c.timestamp * 1000).toLocaleDateString('en-US', {
                    year: 'numeric', month: 'short', day: 'numeric'
                });
                tooltip.innerHTML = `
                    <div class="tt-hash">${c.short_hash}</div>
                    <div class="tt-msg">${c.message}</div>
                    <div class="tt-author">${c.author} — ${date}</div>
                    <div class="tt-stats">+${c.insertions} −${c.deletions} · ${c.files_changed} files</div>
                `;
                tooltip.style.display = 'block';
                tooltip.style.left = (e.clientX + 16) + 'px';
                tooltip.style.top = (e.clientY + 16) + 'px';
                renderer.domElement.style.cursor = 'pointer';
            } else {
                if (hoveredBuilding) {
                    hoveredBuilding.material.emissive.copy(hoveredBuilding.userData.baseEmissive);
                    hoveredBuilding = null;
                }
                tooltip.style.display = 'none';
                renderer.domElement.style.cursor = 'default';
            }
        });

        // --- Click to focus on building ---
        renderer.domElement.addEventListener('click', (e) => {
            if (hoveredBuilding) {
                const pos = hoveredBuilding.userData.originalPosition;
                controls.target.set(pos.x, pos.y, pos.z);
            }
        });

        // --- UI Controls ---
        document.getElementById('btn-rotate').addEventListener('click', (e) => {
            autoRotate = !autoRotate;
            e.target.classList.toggle('active', autoRotate);
        });
        document.getElementById('btn-animate').addEventListener('click', () => {
            startGrowthAnimation();
        });
        document.getElementById('btn-reset').addEventListener('click', resetCamera);

        // Legend toggle (mobile)
        const legendToggle = document.getElementById('legend-toggle');
        const legend = document.getElementById('legend');
        if (legendToggle && legend) {
            legendToggle.addEventListener('click', () => {
                legend.classList.toggle('visible');
            });
        }
        
        // Timeline scrubbing
        const timeline = document.getElementById('timeline');
        timeline.addEventListener('click', (e) => {
            const rect = timeline.getBoundingClientRect();
            const pct = (e.clientX - rect.left) / rect.width;
            animationProgress = Math.max(0, Math.min(1, pct));
            animating = false;
            const currentTime = tMin + (tMax - tMin) * animationProgress;
            for (const mesh of buildingMeshes) {
                const ct = mesh.userData.commit.timestamp;
                if (ct <= currentTime) {
                    mesh.scale.y = mesh.userData.targetY;
                    mesh.position.y = mesh.scale.y / 2;
                } else {
                    mesh.scale.y = 0.01;
                    mesh.position.y = 0.01;
                }
            }
            document.getElementById('timeline-fill').style.width = (animationProgress * 100) + '%';
        });

        // --- Resize ---
        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        });

        // --- Main loop ---
        function animate() {
            requestAnimationFrame(animate);
            const delta = clock.getDelta();
            const elapsed = clock.getElapsedTime();
            
            if (autoRotate && !animating) {
                const angle = elapsed * 0.1;
                const radius = maxDim * 0.8;
                camera.position.x = centerX + Math.cos(angle) * radius;
                camera.position.z = centerZ + Math.sin(angle) * radius;
            }
            
            updateGrowthAnimation(delta);
            
            // Animate traffic
            const positions = traffic.geometry.attributes.position.array;
            for (let i = 0; i < trafficData.length; i++) {
                const td = trafficData[i];
                td.t += td.speed * delta * 60;
                if (td.t > 1) td.t = 0;
                positions[i * 3] = td.road.x1 + (td.road.x2 - td.road.x1) * td.t;
                positions[i * 3 + 2] = td.road.z1 + (td.road.z2 - td.road.z1) * td.t;
            }
            traffic.geometry.attributes.position.needsUpdate = true;
            
            // Pulse window lights
            windowMat.opacity = 0.6 + Math.sin(elapsed * 2) * 0.2;
            
            controls.update();
            renderer.render(scene, camera);
        }

        // Hide loading, start
        document.getElementById('loading').style.opacity = '0';
        setTimeout(() => document.getElementById('loading').remove(), 500);
        
        // Start with growth animation
        startGrowthAnimation();
        animate();
    </script>
</body>
</html>
"""


def render(data: RepoData, city: City, repo_name: str, output_path: str) -> None:
    """Render the city to a self-contained HTML file."""
    # Prepare building data for JSON
    buildings_json = []
    for b in city.buildings:
        buildings_json.append({
            "x": round(b.x, 3),
            "y": round(b.y, 3),
            "z": round(b.z, 3),
            "width": round(b.width, 3),
            "depth": round(b.depth, 3),
            "color": b.color,
            "is_merge": b.is_merge,
            "commit": {
                "hash": b.commit.hash,
                "short_hash": b.commit.short_hash,
                "author": b.commit.author,
                "email": b.commit.email,
                "timestamp": b.commit.date.timestamp(),
                "message": b.commit.message,
                "files_changed": b.commit.files_changed,
                "insertions": b.commit.insertions,
                "deletions": b.commit.deletions,
            },
        })

    roads_json = [
        {
            "x1": round(r["x1"], 3),
            "z1": round(r["z1"], 3),
            "x2": round(r["x2"], 3),
            "z2": round(r["z2"], 3),
            "is_merge": r["is_merge"],
        }
        for r in city.roads
    ]

    city_json = {
        "buildings": buildings_json,
        "roads": roads_json,
        "bounds": city.bounds,
    }

    # Build legend items
    legend_items = []
    sorted_authors = sorted(
        city.authors.items(),
        key=lambda x: x[1]["commit_count"],
        reverse=True,
    )
    for email, info in sorted_authors[:20]:
        legend_items.append(
            f'<div class="legend-item">'
            f'<div class="legend-swatch" style="background:{info["color"]}"></div>'
            f'<span class="legend-name">{info["name"]}</span>'
            f'<span class="legend-count">{info["commit_count"]}</span>'
            f'</div>'
        )

    html = HTML_TEMPLATE
    html = html.replace("__REPO_NAME__", repo_name)
    html = html.replace("__COMMIT_COUNT__", str(len(data.commits)))
    html = html.replace("__AUTHOR_COUNT__", str(len(data.authors)))
    html = html.replace("__TIME_SPAN__", str(int(data.time_span_days)))
    html = html.replace("__INSERTIONS__", f"{data.total_insertions:,}")
    html = html.replace("__DELETIONS__", f"{data.total_deletions:,}")
    html = html.replace("__LEGEND_ITEMS__", "\n".join(legend_items))
    html = html.replace("__CITY_DATA__", json.dumps(city_json))

    with open(output_path, "w") as f:
        f.write(html)

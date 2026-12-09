window.AppMap = (() => {
  let leafletMap = null;
  let markerLayer = null;
  let activeTileLayer = null;
  let currentLayerMode = "hybrid";
  let googleMap = null;
  let googleMarkers = [];
  let googleInfoWindow = null;
  let googleApiKey = "";
  let googleLoadPromise = null;
  let lastHotspots = [];

  const TILE_LAYERS = {
    hybrid: {
      url: "https://mt{s}.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
      subdomains: ["0", "1", "2", "3"],
      attribution: "&copy; Google Satellite Hybrid",
      apiLabel: "API: Google Satellite Hybrid (Google Maps Tile API)",
    },
    satellite: {
      url: "https://mt{s}.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
      subdomains: ["0", "1", "2", "3"],
      attribution: "&copy; Google Satellite",
      apiLabel: "API: Google Satellite (Google Maps Tile API)",
    },
    dark: {
      url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
      subdomains: ["a", "b", "c", "d"],
      attribution: "&copy; OpenStreetMap &copy; CARTO",
      apiLabel: "API: CartoDB Dark Vector Tiles",
    },
  };

  function riskColor(level) {
    if (level === "Critical") return "#EF4444";
    if (level === "High") return "#F59E0B";
    if (level === "Medium") return "#20CFAF";
    return "#39C779";
  }

  function updateApiLabel(text) {
    const labelEl = document.getElementById("map-api-name");
    if (labelEl) labelEl.textContent = text;
  }

  let googleAuthFailed = false;

  function loadGoogleMapsSDK(key) {
    if (!key || googleAuthFailed) return Promise.resolve(false);
    if (window.google && window.google.maps) return Promise.resolve(true);
    if (googleLoadPromise) return googleLoadPromise;

    window.gm_authFailure = () => {
      googleAuthFailed = true;
      googleMap = null;
      const container = document.getElementById("hotspot-map-canvas");
      if (container && typeof window.L !== "undefined") {
        leafletMap = null;
        renderLeafletMap(container, lastHotspots);
      }
    };

    googleLoadPromise = new Promise((resolve) => {
      const script = document.createElement("script");
      script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(key)}`;
      script.async = true;
      script.onload = () => resolve(Boolean(window.google && window.google.maps) && !googleAuthFailed);
      script.onerror = () => resolve(false);
      document.head.appendChild(script);
    });
    return googleLoadPromise;
  }

  function applyTileLayer(mode) {
    currentLayerMode = mode;
    if (googleMap && window.google && window.google.maps) {
      const mapType = mode === "satellite" ? "satellite" : mode === "dark" ? "roadmap" : "hybrid";
      googleMap.setMapTypeId(mapType);
      updateApiLabel(`API: Google Maps JavaScript API (${mode === "satellite" ? "Satellite" : mode === "dark" ? "Roadmap" : "Hybrid Satellite"})`);
      return;
    }

    if (!leafletMap || typeof window.L === "undefined") return;
    const cfg = TILE_LAYERS[mode] || TILE_LAYERS.hybrid;
    if (activeTileLayer) leafletMap.removeLayer(activeTileLayer);
    activeTileLayer = window.L.tileLayer(cfg.url, {
      subdomains: cfg.subdomains,
      attribution: cfg.attribution,
      maxZoom: 20,
    }).addTo(leafletMap);
    updateApiLabel(cfg.apiLabel);
  }

  function renderSVGFallback(container, hotspots) {
    const w = 680;
    const h = 480;
    const project = (lat, lon) => {
      const x = ((lon - 67) / (96 - 67)) * (w - 80) + 40;
      const y = h - (((lat - 7) / (36 - 7)) * (h - 70) + 35);
      return { x, y };
    };

    const circles = hotspots
      .map((spot) => {
        const { x, y } = project(spot.latitude, spot.longitude);
        const r = Math.max(7, Math.min(24, spot.risk_score / 4.2));
        const col = riskColor(spot.risk_level);
        return `
          <g>
            <circle cx="${x}" cy="${y}" r="${r + 6}" fill="${col}" fill-opacity="0.16" />
            <circle cx="${x}" cy="${y}" r="${r}" fill="${col}" fill-opacity="0.82" stroke="#F5F5F5" stroke-width="1.5">
              <title>${spot.city}, ${spot.state}: ${spot.total_crimes} cases (${spot.risk_level})</title>
            </circle>
            <text x="${x}" y="${y - r - 5}" text-anchor="middle" fill="#F5F5F5" font-size="10.5" font-weight="600">${spot.city}</text>
          </g>
        `;
      })
      .join("");

    container.innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" style="width:100%; height:100%; background:#111111;">
        <defs>
          <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
            <path d="M 32 0 L 0 0 0 32" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="1"/>
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#grid)" />
        <text x="20" y="28" fill="#20CFAF" font-size="13" font-weight="700">Spatial Crime Hotspot Grid</text>
        ${circles}
      </svg>
    `;
    updateApiLabel("API: Local Spatial Grid (Offline Fallback)");
  }

  function renderGoogleMap(container, hotspots) {
    if (!googleMap) {
      container.innerHTML = "";
      googleMap = new window.google.maps.Map(container, {
        center: { lat: 21.5, lng: 78.9 },
        zoom: 5,
        mapTypeId: currentLayerMode === "satellite" ? "satellite" : currentLayerMode === "dark" ? "roadmap" : "hybrid",
        streetViewControl: false,
      });
      googleInfoWindow = new window.google.maps.InfoWindow();
    }

    googleMarkers.forEach((m) => m.setMap(null));
    googleMarkers = [];

    hotspots.forEach((h) => {
      const col = riskColor(h.risk_level);
      const marker = new window.google.maps.Marker({
        position: { lat: h.latitude, lng: h.longitude },
        map: googleMap,
        title: `${h.city}, ${h.state}`,
        icon: {
          path: window.google.maps.SymbolPath.CIRCLE,
          scale: Math.max(8, Math.min(20, h.risk_score / 4.8)),
          fillColor: col,
          fillOpacity: 0.78,
          strokeColor: "#F5F5F5",
          strokeWeight: 1.8,
        },
      });
      marker.addListener("click", () => {
        googleInfoWindow.setContent(`
          <div style="color:#111111; min-width:170px; font-family:Inter,sans-serif;">
            <strong style="font-size:14px;">${h.city}, ${h.state}</strong><br/>
            <span>Total Crimes: <b>${h.total_crimes.toLocaleString()}</b></span><br/>
            <span>Risk Score: <b>${h.risk_score}/100 (${h.risk_level})</b></span><br/>
            <span>Top Offense: <b>${h.dominant_category}</b></span><br/>
            <span>Clearance: <b>${h.avg_clearance}%</b></span>
          </div>
        `);
        googleInfoWindow.open(googleMap, marker);
      });
      googleMarkers.push(marker);
    });

    applyTileLayer(currentLayerMode);
  }

  function init() {
    const centerBtn = document.getElementById("center-map-btn");
    if (centerBtn) {
      centerBtn.addEventListener("click", () => {
        if (googleMap) {
          googleMap.setCenter({ lat: 21.5, lng: 78.9 });
          googleMap.setZoom(5);
        } else if (leafletMap) {
          leafletMap.setView([21.5, 78.9], 5);
        }
      });
    }

    document.querySelectorAll("#map-layer-toggle button").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#map-layer-toggle button").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        applyTileLayer(btn.dataset.layer);
      });
    });
  }

  function renderLeafletMap(container, hotspots) {
    if (!leafletMap) {
      container.innerHTML = "";
      leafletMap = window.L.map(container, { zoomControl: true }).setView([21.5, 78.9], 5);
      markerLayer = window.L.layerGroup().addTo(leafletMap);
      applyTileLayer(currentLayerMode);
    }
    setTimeout(() => leafletMap.invalidateSize(), 120);
    markerLayer.clearLayers();

    hotspots.forEach((h) => {
      const col = riskColor(h.risk_level);
      const marker = window.L.circleMarker([h.latitude, h.longitude], {
        radius: Math.max(8, Math.min(22, h.risk_score / 4.4)),
        color: "#F5F5F5",
        fillColor: col,
        fillOpacity: 0.78,
        weight: 1.8,
      }).bindPopup(`
        <div style="min-width:170px;">
          <strong style="font-size:14px; color:#F5F5F5;">${h.city}, ${h.state}</strong><br/>
          <span>Total Crimes: <b>${h.total_crimes.toLocaleString()}</b></span><br/>
          <span>Risk Score: <b>${h.risk_score}/100 (${h.risk_level})</b></span><br/>
          <span>Top Offense: <b>${h.dominant_category}</b></span><br/>
          <span>Clearance: <b>${h.avg_clearance}%</b></span>
        </div>
      `);
      marker.addTo(markerLayer);
    });
  }

  async function render(filters) {
    const [data, cfg] = await Promise.all([
      window.AppAPI.getHotspots(filters),
      window.AppAPI.request("/api/map/config").catch(() => ({ google_maps_api_key: "" })),
    ]);

    googleApiKey = cfg.google_maps_api_key || "";
    const hotspots = data.hotspots || [];
    lastHotspots = hotspots;
    const container = document.getElementById("hotspot-map-canvas");

    let googleReady = false;
    if (googleApiKey && !googleAuthFailed) {
      googleReady = await loadGoogleMapsSDK(googleApiKey);
    }

    if (googleReady && !googleAuthFailed) {
      renderGoogleMap(container, hotspots);
    } else if (typeof window.L !== "undefined") {
      renderLeafletMap(container, hotspots);
    } else {
      renderSVGFallback(container, hotspots);
    }

    const listEl = document.getElementById("hotspot-list");
    listEl.innerHTML = hotspots.length
      ? hotspots
          .map(
            (h) => `
          <div class="hotspot-item" data-lat="${h.latitude}" data-lon="${h.longitude}">
            <div class="hotspot-item-top">
              <strong>${h.city} <span style="color:var(--text-muted); font-weight:400;">(${h.state})</span></strong>
              <span class="risk-pill risk-${h.risk_level.toLowerCase()}">${h.risk_level} · ${h.risk_score}</span>
            </div>
            <div class="hotspot-item-meta">
              <span>${h.total_crimes.toLocaleString()} cases · Top: ${h.dominant_category}</span>
              <span>Clearance ${h.avg_clearance}%</span>
            </div>
          </div>`
          )
          .join("")
      : `<p style="color:var(--text-muted);">No hotspots match the active filters.</p>`;

    listEl.querySelectorAll(".hotspot-item").forEach((item) => {
      item.addEventListener("click", () => {
        const lat = Number(item.dataset.lat);
        const lon = Number(item.dataset.lon);
        if (googleMap) {
          googleMap.panTo({ lat, lng: lon });
          googleMap.setZoom(10);
        } else if (leafletMap) {
          leafletMap.flyTo([lat, lon], 10, { duration: 0.7 });
        }
      });
    });
  }

  return { init, render };
})();

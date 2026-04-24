// Tizen-friendly ES module. Uses noVNC 1.4.0 from jsDelivr.
// Target: Chromium 56-94 on Tizen 5-7. ES2019 ceiling, no optional chaining,
// no top-level await.

import RFB from "https://cdn.jsdelivr.net/npm/@novnc/novnc@1.4.0/core/rfb.js";

var state = {
  rfb: null,
  status: "idle",
  reconnectTimer: null,
  countdownTimer: null,
  serverIp: null,
  novncPort: 6080,
  reconnectInterval: 5,
  hasPassword: false
};

var el = {
  screen: document.getElementById("screen"),
  overlay: document.getElementById("overlay"),
  overlayMsg: document.getElementById("overlay-msg"),
  status: document.getElementById("status"),
  statusText: document.getElementById("status-text")
};

function qs(name) {
  var m = new RegExp("[?&]" + name + "=([^&]+)").exec(window.location.search);
  return m ? decodeURIComponent(m[1]) : null;
}

function setStatus(kind, label, overlayMsg) {
  state.status = kind;
  el.status.className = "status status-" + kind;
  el.statusText.textContent = label;
  if (overlayMsg !== undefined) {
    el.overlayMsg.textContent = overlayMsg;
  }
  if (kind === "connected") {
    el.overlay.classList.remove("visible");
  } else {
    el.overlay.classList.add("visible");
  }
}

function clearTimers() {
  if (state.reconnectTimer) {
    clearTimeout(state.reconnectTimer);
    state.reconnectTimer = null;
  }
  if (state.countdownTimer) {
    clearInterval(state.countdownTimer);
    state.countdownTimer = null;
  }
}

function scheduleReconnect() {
  clearTimers();
  var remaining = state.reconnectInterval;
  setStatus(
    "disconnected",
    "Getrennt – neu in " + remaining + "s",
    "Verbindung verloren. Neuer Versuch in " + remaining + "s…"
  );
  state.countdownTimer = setInterval(function () {
    remaining -= 1;
    if (remaining <= 0) {
      clearInterval(state.countdownTimer);
      state.countdownTimer = null;
      return;
    }
    el.statusText.textContent = "Getrennt – neu in " + remaining + "s";
    el.overlayMsg.textContent =
      "Verbindung verloren. Neuer Versuch in " + remaining + "s…";
  }, 1000);
  state.reconnectTimer = setTimeout(connect, state.reconnectInterval * 1000);
}

function buildUrl() {
  var proto = window.location.protocol === "https:" ? "wss" : "ws";
  var host = state.serverIp || window.location.hostname;
  return proto + "://" + host + ":" + state.novncPort + "/";
}

function connect() {
  clearTimers();
  setStatus("connecting", "Verbinde…", "Verbinde mit Relay…");

  // Drop any previous instance before creating a new one.
  if (state.rfb) {
    try { state.rfb.disconnect(); } catch (e) { /* ignore */ }
    state.rfb = null;
  }
  // Clear the screen div so noVNC starts fresh.
  while (el.screen.firstChild) {
    el.screen.removeChild(el.screen.firstChild);
  }

  var url = buildUrl();
  var opts = {};
  // Only pass credentials if the server advertises a password in /config.json.
  if (state.hasPassword) {
    opts.credentials = { password: "" };
  }

  try {
    state.rfb = new RFB(el.screen, url, opts);
  } catch (err) {
    console.error("RFB construction failed", err);
    scheduleReconnect();
    return;
  }

  state.rfb.viewOnly = false;
  state.rfb.scaleViewport = true;
  state.rfb.resizeSession = false;
  state.rfb.background = "#000";

  state.rfb.addEventListener("connect", function () {
    setStatus("connected", "Verbunden", "");
  });

  state.rfb.addEventListener("disconnect", function (ev) {
    var clean = ev && ev.detail && ev.detail.clean;
    console.warn("RFB disconnected (clean=" + clean + ")");
    scheduleReconnect();
  });

  state.rfb.addEventListener("securityfailure", function (ev) {
    console.error("RFB security failure", ev && ev.detail);
    scheduleReconnect();
  });

  state.rfb.addEventListener("credentialsrequired", function () {
    // Server wants credentials but we have none configured — surface the issue.
    setStatus(
      "disconnected",
      "Passwort nötig",
      "VNC-Passwort erforderlich. In config.yaml setzen oder entfernen."
    );
  });
}

function tryFullscreen() {
  var root = document.documentElement;
  var req =
    root.requestFullscreen ||
    root.webkitRequestFullscreen ||
    root.mozRequestFullScreen ||
    root.msRequestFullscreen;
  if (req) {
    try { req.call(root); } catch (e) { /* Tizen may block without gesture */ }
  }
}

// First user gesture (touch/click) upgrades to true fullscreen.
// The layout is already full-viewport, so this is a no-op visually on Tizen.
window.addEventListener("click", tryFullscreen, { once: true });
window.addEventListener("touchend", tryFullscreen, { once: true });

// Fetch runtime config from the relay, then connect.
function bootstrap() {
  // URL param overrides: ?server=192.168.1.42&port=6080
  state.serverIp = qs("server") || window.location.hostname;
  var portOverride = qs("port");
  if (portOverride) {
    state.novncPort = parseInt(portOverride, 10);
  }

  fetch("/config.json")
    .then(function (r) { return r.json(); })
    .then(function (cfg) {
      if (!portOverride && cfg.novnc_port) {
        state.novncPort = cfg.novnc_port;
      }
      if (cfg.reconnect_interval) {
        state.reconnectInterval = cfg.reconnect_interval;
      }
      state.hasPassword = !!cfg.has_password;
      connect();
    })
    .catch(function (err) {
      console.warn("config.json fetch failed, using defaults", err);
      connect();
    });
}

bootstrap();

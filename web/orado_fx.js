(function () {
  if (window.__oradoEngineInitialized) return;
  window.__oradoEngineInitialized = true;

  // Guard: redam error async flet_js.send saat worker Pyodide belum siap
  window.addEventListener("unhandledrejection", function (ev) {
    var msg = ev && ev.reason ? String(ev.reason.message || ev.reason) : "";
    if (msg.indexOf("flet_js") !== -1) {
      ev.preventDefault();
    }
  });
  window.addEventListener("error", function (ev) {
    var msg = ev && ev.message ? String(ev.message) : "";
    if (msg.indexOf("flet_js") !== -1) {
      ev.preventDefault();
    }
  });

  var BASE_TITLE = "ORADO Domino 101";
  var STORAGE_KEY = "ORADO_DOMINO_101_AUTOSAVE_V1";
  var state = {
    audioCtx: null,
    compressor: null,
    soundUnlocked: false,
    speechUnlocked: false,
    lastSeq: -1,
    latestState: null,
    sigs: {
      ref: "",
      red: "",
      blue: ""
    },
    sigTs: ""
  };

  function unlockMobileWebAudio(ctx) {
    try {
      var buf = ctx.createBuffer(1, 1, 22050);
      var src = ctx.createBufferSource();
      src.buffer = buf;
      src.connect(ctx.destination);
      src.start(0);
    } catch (e) {}
  }

  function ensureAudio(callback, fromUserGesture) {
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      if (!state.audioCtx) {
        state.audioCtx = new AC();
        if (state.audioCtx.createDynamicsCompressor) {
          state.compressor = state.audioCtx.createDynamicsCompressor();
          state.compressor.threshold.setValueAtTime(-18, state.audioCtx.currentTime);
          state.compressor.knee.setValueAtTime(24, state.audioCtx.currentTime);
          state.compressor.ratio.setValueAtTime(6, state.audioCtx.currentTime);
          state.compressor.attack.setValueAtTime(0.005, state.audioCtx.currentTime);
          state.compressor.release.setValueAtTime(0.15, state.audioCtx.currentTime);
          state.compressor.connect(state.audioCtx.destination);
        }
      }

      if (fromUserGesture) {
        unlockMobileWebAudio(state.audioCtx);
      }

      if (state.audioCtx.state === "suspended") {
        state.audioCtx.resume().then(function () {
          if (state.audioCtx.state === "running") {
            state.soundUnlocked = true;
            if (typeof callback === "function") callback(state.audioCtx);
          }
        }).catch(function () {});
        return state.audioCtx;
      }

      if (state.audioCtx.state === "running") {
        state.soundUnlocked = true;
        if (typeof callback === "function") callback(state.audioCtx);
      }
      return state.audioCtx;
    } catch (e) {
      return null;
    }
  }

  function unlockSpeech(forcePrimer) {
    try {
      if (!("speechSynthesis" in window)) return;
      window.speechSynthesis.getVoices();
      if (state.speechUnlocked && !forcePrimer) return;
      window.speechSynthesis.cancel();
      var primer = new SpeechSynthesisUtterance(".");
      primer.volume = 0.02;
      primer.rate = 10;
      primer.onend = function () {
        state.speechUnlocked = true;
      };
      window.speechSynthesis.speak(primer);
      state.speechUnlocked = true;
    } catch (e) {}
  }

  function tone(freq, dur, type, vol, delay) {
    ensureAudio(function (ctx) {
      if (!ctx || ctx.state !== "running") return;
      try {
        var t0 = ctx.currentTime + (delay || 0);
        var d = dur || 0.16;
        var osc = ctx.createOscillator();
        var gain = ctx.createGain();
        var outNode = state.compressor || ctx.destination;
        osc.type = type || "triangle";
        osc.frequency.setValueAtTime(freq, t0);
        gain.gain.setValueAtTime(0.001, t0);
        gain.gain.exponentialRampToValueAtTime(Math.min(0.85, (vol || 0.45) * 1.25), t0 + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.001, t0 + d);
        osc.connect(gain);
        gain.connect(outNode);
        osc.start(t0);
        osc.stop(t0 + d + 0.02);
      } catch (e) {}
    }, false);
  }

  function playSfx(key) {
    if (key === "click") {
      tone(740, 0.09, "triangle", 0.36, 0);
    } else if (key === "beep") {
      tone(880, 0.13, "triangle", 0.46, 0);
    } else if (key === "tick_321") {
      tone(980, 0.11, "square", 0.4, 0);
    } else if (key === "sfx_score_pop") {
      tone(523.25, 0.14, "triangle", 0.5, 0);
      tone(783.99, 0.22, "triangle", 0.54, 0.08);
    } else if (key === "sfx_big_score") {
      tone(523.25, 0.14, "sawtooth", 0.46, 0);
      tone(659.25, 0.14, "sawtooth", 0.46, 0.09);
      tone(783.99, 0.16, "sawtooth", 0.5, 0.18);
      tone(1046.5, 0.34, "triangle", 0.58, 0.27);
    } else if (key === "sfx_combo") {
      tone(620, 0.12, "triangle", 0.46, 0);
      tone(930, 0.18, "triangle", 0.5, 0.07);
    } else if (key === "sfx_whistle") {
      tone(2750, 0.24, "sine", 0.46, 0);
      tone(2880, 0.28, "sine", 0.46, 0.26);
    } else if (key === "sfx_beradu") {
      tone(180, 0.2, "sawtooth", 0.52, 0);
      tone(110, 0.3, "square", 0.52, 0.09);
    } else if (key === "sfx_apollo" || key === "sfx_7balak") {
      tone(392, 0.15, "sawtooth", 0.48, 0);
      tone(523.25, 0.15, "sawtooth", 0.48, 0.11);
      tone(659.25, 0.15, "sawtooth", 0.48, 0.22);
      tone(1046.5, 0.48, "triangle", 0.6, 0.33);
    } else {
      tone(587.33, 0.14, "triangle", 0.44, 0);
      tone(880, 0.2, "triangle", 0.48, 0.09);
    }
  }

  var VOICE_MAP = {
    skor_besar: "Poin besar masuk!",
    kritis: "Perhatian, skor kritis delapan puluh lima!",
    menang_set: "Set selesai! Pemenang set telah dikunci.",
    menang_laga: "Pertandingan selesai! Selamat kepada tim pemenang.",
    beradu: "Batu beradu! Silakan hitung sisa mata kedua tim.",
    beradu_menang: "Pemanggil menang adu batu!",
    beradu_kalah: "Pemanggil kalah adu batu! Poin lawan dikali dua.",
    beradu_seri: "Adu batu seri! Poin masuk ke tim lawan.",
    "2x": "Mode dua kali ujung aktif.",
    balak50: "Bonus lima puluh balak aktif.",
    apollo: "Apollo! Kemenangan mutlak dua set langsung!",
    "7balak": "Tujuh balak! Kunci seratus satu poin!",
    ringan: "Peringatan ringan dari wasit.",
    penalti_11: "Penalti sebelas poin untuk lawan.",
    penalti_25: "Penalti dua puluh lima poin untuk lawan.",
    pass_palsu_50: "Pass palsu! Penalti lima puluh poin untuk lawan.",
    pass_palsu_kalah: "Pass palsu berat! Tim dinyatakan kalah set.",
    wo: "Walkover! Pertandingan dimenangkan tim lawan.",
    "10_detik": "Sisa waktu sepuluh detik.",
    waktu_habis: "Waktu giliran habis!",
    balak_0: "Pembuka set baru, balak kosong kosong.",
    balak_1: "Pembuka set baru, balak satu satu.",
    balak_2: "Pembuka set baru, balak dua dua.",
    balak_3: "Pembuka set baru, balak tiga tiga.",
    balak_4: "Pembuka set baru, balak empat empat.",
    balak_5: "Pembuka set baru, balak lima lima.",
    balak_6: "Pembuka set baru, balak enam enam."
  };

  function speakVoice(key) {
    try {
      if (!("speechSynthesis" in window)) return;
      var text = VOICE_MAP[key];
      if (!text) return;
      if (window.speechSynthesis.paused) {
        window.speechSynthesis.resume();
      }
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.rate = 1.03;
      u.pitch = 1.02;
      u.volume = 1.0;

      var voices = window.speechSynthesis.getVoices() || [];
      var foundId = null;
      for (var i = 0; i < voices.length; i++) {
        var vLang = (voices[i].lang || "").toLowerCase();
        if (vLang.indexOf("id") !== -1) {
          foundId = voices[i];
          break;
        }
      }
      if (foundId) {
        u.voice = foundId;
        u.lang = foundId.lang || "id-ID";
      }
      window.speechSynthesis.speak(u);
    } catch (e) {}
  }

  var canvas = document.createElement("canvas");
  canvas.id = "orado-fx-canvas";
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:9997;";
  document.body.appendChild(canvas);
  var ctx2d = canvas.getContext("2d");
  var particles = [];
  var bolts = [];

  function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  window.addEventListener("resize", resizeCanvas);
  resizeCanvas();

  function spawnLightning(side) {
    var xBase = side === "left" ? canvas.width * 0.25 : (side === "right" ? canvas.width * 0.75 : canvas.width * 0.5);
    var pts = [{ x: xBase, y: 0 }];
    var curX = xBase;
    var curY = 0;
    while (curY < canvas.height * 0.85) {
      curY += 35 + Math.random() * 45;
      curX += (Math.random() - 0.5) * 90;
      pts.push({ x: curX, y: curY });
    }
    bolts.push({ pts: pts, life: 1.0 });
  }

  function spawnParticles(side, color, count) {
    var cx = side === "left" ? canvas.width * 0.25 : (side === "right" ? canvas.width * 0.75 : canvas.width * 0.5);
    var cy = canvas.height * 0.45;
    for (var i = 0; i < (count || 36); i++) {
      var ang = Math.random() * Math.PI * 2;
      var spd = 2 + Math.random() * 8;
      particles.push({
        x: cx,
        y: cy,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - 2,
        r: 2.5 + Math.random() * 4,
        color: color || "#FDE047",
        life: 1.0
      });
    }
  }

  function tickFx() {
    ctx2d.clearRect(0, 0, canvas.width, canvas.height);
    for (var i = bolts.length - 1; i >= 0; i--) {
      var b = bolts[i];
      ctx2d.save();
      ctx2d.strokeStyle = "rgba(125, 211, 252, " + b.life + ")";
      ctx2d.shadowColor = "#38BDF8";
      ctx2d.shadowBlur = 18;
      ctx2d.lineWidth = 3.5;
      ctx2d.beginPath();
      ctx2d.moveTo(b.pts[0].x, b.pts[0].y);
      for (var j = 1; j < b.pts.length; j++) ctx2d.lineTo(b.pts[j].x, b.pts[j].y);
      ctx2d.stroke();
      ctx2d.restore();
      b.life -= 0.07;
      if (b.life <= 0) bolts.splice(i, 1);
    }
    for (var k = particles.length - 1; k >= 0; k--) {
      var p = particles[k];
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.18;
      p.life -= 0.022;
      ctx2d.save();
      ctx2d.globalAlpha = Math.max(0, p.life);
      ctx2d.fillStyle = p.color;
      ctx2d.beginPath();
      ctx2d.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx2d.fill();
      ctx2d.restore();
      if (p.life <= 0) particles.splice(k, 1);
    }
    requestAnimationFrame(tickFx);
  }
  requestAnimationFrame(tickFx);

  var initialSavedSnapshot = null;
  try {
    var rawSaved = localStorage.getItem(STORAGE_KEY);
    if (rawSaved) initialSavedSnapshot = JSON.parse(rawSaved);
  } catch (e) {}

  function saveToLocalStorage(st) {
    if (!st) return;
    state.latestState = st;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(st));
    } catch (e) {}
  }

  function showRecoveryModalIfNeeded() {
    var s = initialSavedSnapshot;
    if (!s || s.match_over) return;
    if ((s.score_a || 0) === 0 && (s.score_b || 0) === 0 && (s.sets_a || 0) === 0 && (s.sets_b || 0) === 0) return;

    var old = document.getElementById("orado-recovery-modal");
    if (old) old.remove();

    var overlay = document.createElement("div");
    overlay.id = "orado-recovery-modal";
    overlay.style.cssText =
      "position:fixed;inset:0;z-index:10001;background:rgba(2,6,23,0.88);display:flex;align-items:center;justify-content:center;padding:14px;font-family:Arial,sans-serif;";

    var card = document.createElement("div");
    card.style.cssText =
      "background:#0F172A;border:1.5px solid #F59E0B;border-radius:14px;padding:16px;width:100%;max-width:410px;color:#F8FAFC;box-shadow:0 20px 50px rgba(0,0,0,0.7);";

    var modeHeader = s.ui_profile === "casual"
      ? "Mode Santai • Set " + (s.set_no || 1) + " — Ronde " + (s.round_no || 1)
      : (s.table_no || "MEJA 01") + " • Set " + (s.set_no || 1) + " — Ronde " + (s.round_no || 1);

    card.innerHTML =
      "<div style='font-size:15px;font-weight:800;color:#FDE047;margin-bottom:6px;'>PERTANDINGAN BELUM SELESAI DITEMUKAN</div>" +
      "<div style='background:#1E293B;border:1px solid #334155;border-radius:10px;padding:10px;font-size:12.5px;line-height:1.55;'>" +
      "<b>" + (s.event_name || "ORADO Domino 101") + "</b><br>" +
      modeHeader + "<br>" +
      "<span style='color:#F87171;font-weight:700;'>" + (s.team_a || "MERAH") + ": " + (s.score_a || 0) + " (Set " + (s.sets_a || 0) + ")</span> — " +
      "<span style='color:#60A5FA;font-weight:700;'>" + (s.team_b || "BIRU") + ": " + (s.score_b || 0) + " (Set " + (s.sets_b || 0) + ")</span><br>" +
      "<span style='color:#94A3B8;font-size:11px;'>Terakhir disimpan: " + (s.last_saved || "-") + "</span>" +
      "</div>" +
      "<div style='display:flex;gap:8px;margin-top:12px;'>" +
      "  <button id='rec-discard' style='flex:1;background:#7F1D1D;color:#FCA5A5;border:none;border-radius:9px;padding:9px;font-weight:700;font-size:12px;cursor:pointer;'>BUANG & MULAI BARU</button>" +
      "  <button id='rec-export' style='flex:1;background:#10B981;color:#052E16;border:none;border-radius:9px;padding:9px;font-weight:800;font-size:12px;cursor:pointer;'>CETAK / LIHAT DATA LAMA</button>" +
      "</div>";

    overlay.appendChild(card);
    document.body.appendChild(overlay);

    document.getElementById("rec-discard").onclick = function () {
      initialSavedSnapshot = null;
      overlay.remove();
    };
    document.getElementById("rec-export").onclick = function () {
      exportPdfA4(s);
      overlay.remove();
    };
  }

  function openSignaturePadModal(meta) {
    var old = document.getElementById("orado-sig-modal");
    if (old) old.remove();

    state.sigTs = meta.timestamp_wib || "";

    var overlay = document.createElement("div");
    overlay.id = "orado-sig-modal";
    overlay.style.cssText =
      "position:fixed;inset:0;z-index:10000;background:rgba(2,6,23,0.88);display:flex;align-items:center;justify-content:center;padding:12px;font-family:Arial,sans-serif;";

    var card = document.createElement("div");
    card.style.cssText =
      "background:#0F172A;border:1.5px solid #38BDF8;border-radius:14px;padding:14px;width:100%;max-width:760px;color:#F8FAFC;box-shadow:0 20px 50px rgba(0,0,0,0.65);";

    card.innerHTML =
      "<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;'>" +
      "<b style='font-size:14.5px;color:#FDE047;'>Gores Tanda Tangan Pengesahan (Sentuh Layar / Mouse)</b>" +
      "<button id='sig-close-top' style='background:#334155;color:#fff;border:none;border-radius:8px;padding:5px 10px;cursor:pointer;font-weight:700;'>✕</button>" +
      "</div>" +
      "<div style='font-size:11px;color:#94A3B8;margin-bottom:8px;'>Timestamp otomatis tercatat: <b style='color:#38BDF8;'>" + state.sigTs + "</b></div>" +
      "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;'>" +
      "  <div style='background:#1E293B;padding:8px;border-radius:10px;border:1px solid #475569;'>" +
      "    <div style='display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;'><b>Wasit: " + (meta.ref_name || "WASIT") + "</b><button data-clr='ref' style='background:#7F1D1D;color:#FCA5A5;border:none;border-radius:6px;padding:2px 7px;cursor:pointer;font-size:11px;'>Hapus</button></div>" +
      "    <canvas id='pad-ref' width='240' height='115' style='width:100%;height:115px;background:#FFFFFF;border-radius:8px;touch-action:none;cursor:crosshair;display:block;'></canvas>" +
      "  </div>" +
      "  <div style='background:#1E293B;padding:8px;border-radius:10px;border:1px solid #EF4444;'>" +
      "    <div style='display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;'><b>Merah: " + (meta.red_name || "KAPTEN MERAH") + "</b><button data-clr='red' style='background:#7F1D1D;color:#FCA5A5;border:none;border-radius:6px;padding:2px 7px;cursor:pointer;font-size:11px;'>Hapus</button></div>" +
      "    <canvas id='pad-red' width='240' height='115' style='width:100%;height:115px;background:#FFFFFF;border-radius:8px;touch-action:none;cursor:crosshair;display:block;'></canvas>" +
      "  </div>" +
      "  <div style='background:#1E293B;padding:8px;border-radius:10px;border:1px solid #3B82F6;'>" +
      "    <div style='display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;'><b>Biru: " + (meta.blue_name || "KAPTEN BIRU") + "</b><button data-clr='blue' style='background:#7F1D1D;color:#FCA5A5;border:none;border-radius:6px;padding:2px 7px;cursor:pointer;font-size:11px;'>Hapus</button></div>" +
      "    <canvas id='pad-blue' width='240' height='115' style='width:100%;height:115px;background:#FFFFFF;border-radius:8px;touch-action:none;cursor:crosshair;display:block;'></canvas>" +
      "  </div>" +
      "</div>" +
      "<div style='display:flex;justify-content:flex-end;gap:8px;margin-top:12px;'>" +
      "  <button id='sig-save-btn' style='background:#10B981;color:#052E16;border:none;border-radius:9px;padding:9px 18px;font-weight:800;font-size:13px;cursor:pointer;'>✓ Simpan Semua Goresan TTD</button>" +
      "</div>";

    overlay.appendChild(card);
    document.body.appendChild(overlay);

    var pads = {};
    ["ref", "red", "blue"].forEach(function (key) {
      var c = document.getElementById("pad-" + key);
      var ctx = c.getContext("2d");
      ctx.lineWidth = 2.6;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = "#0F172A";
      var drawing = false;
      var hasStroke = false;

      if (state.sigs[key]) {
        var img = new Image();
        img.onload = function () {
          ctx.drawImage(img, 0, 0, c.width, c.height);
          hasStroke = true;
        };
        img.src = state.sigs[key];
      }

      function getPos(ev) {
        var rect = c.getBoundingClientRect();
        var clientX = ev.touches ? ev.touches[0].clientX : ev.clientX;
        var clientY = ev.touches ? ev.touches[0].clientY : ev.clientY;
        return {
          x: (clientX - rect.left) * (c.width / rect.width),
          y: (clientY - rect.top) * (c.height / rect.height)
        };
      }

      function startDraw(ev) {
        ev.preventDefault();
        drawing = true;
        hasStroke = true;
        var p = getPos(ev);
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
      }

      function moveDraw(ev) {
        if (!drawing) return;
        ev.preventDefault();
        var p = getPos(ev);
        ctx.lineTo(p.x, p.y);
        ctx.stroke();
      }

      function endDraw(ev) {
        if (!drawing) return;
        ev.preventDefault();
        drawing = false;
      }

      c.addEventListener("pointerdown", startDraw);
      c.addEventListener("pointermove", moveDraw);
      window.addEventListener("pointerup", endDraw);
      c.addEventListener("touchstart", startDraw, { passive: false });
      c.addEventListener("touchmove", moveDraw, { passive: false });
      c.addEventListener("touchend", endDraw);

      pads[key] = {
        clear: function () {
          ctx.clearRect(0, 0, c.width, c.height);
          hasStroke = false;
          state.sigs[key] = "";
        },
        exportData: function () {
          return hasStroke ? c.toDataURL("image/png") : "";
        }
      };
    });

    card.querySelectorAll("[data-clr]").forEach(function (b) {
      b.onclick = function () {
        var k = b.getAttribute("data-clr");
        if (pads[k]) pads[k].clear();
      };
    });

    document.getElementById("sig-close-top").onclick = function () {
      overlay.remove();
    };
    document.getElementById("sig-save-btn").onclick = function () {
      state.sigs.ref = pads.ref.exportData();
      state.sigs.red = pads.red.exportData();
      state.sigs.blue = pads.blue.exportData();
      playSfx("beep");
      overlay.remove();
    };
  }

  function strokesToSvg(strokes) {
    if (!Array.isArray(strokes) || strokes.length === 0) return "";
    var paths = [];
    for (var i = 0; i < strokes.length; i++) {
      var st = strokes[i];
      if (!Array.isArray(st) || st.length === 0) continue;
      var d = "M " + st[0][0] + " " + st[0][1];
      if (st.length === 1) {
        d += " L " + (st[0][0] + 0.5) + " " + (st[0][1] + 0.5);
      } else {
        for (var j = 1; j < st.length; j++) {
          d += " L " + st[j][0] + " " + st[j][1];
        }
      }
      paths.push("<path d='" + d + "' fill='none' stroke='#0F172A' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>");
    }
    if (paths.length === 0) return "";
    return "<svg viewBox='0 0 300 135' preserveAspectRatio='xMidYMid meet' style='width:100%;max-width:160px;height:auto;aspect-ratio:300/135;display:block;margin:4px auto;'>" + paths.join("") + "</svg>";
  }

  function renderSigHtml(dataImg, strokeArr) {
    if (dataImg) {
      return "<img src='" + dataImg + "' style='width:auto;max-width:160px;height:54px;object-fit:contain;display:block;margin:4px auto;'/>";
    }
    var svg = strokesToSvg(strokeArr);
    if (svg) return svg;
    return "<div style='height:54px;'></div>";
  }

  function ensurePrintStyles() {
    if (document.getElementById("orado-print-style")) return;
    var st = document.createElement("style");
    st.id = "orado-print-style";
    st.textContent =
      "@page{size:A4 portrait;margin:0;}" +
      "#orado-print-overlay{position:fixed;inset:0;z-index:10050;background:rgba(2,6,23,0.92);display:flex;flex-direction:column;align-items:center;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:12px;box-sizing:border-box;font-family:Arial,sans-serif;}" +
      "#orado-print-toolbar{width:100%;max-width:210mm;display:flex;gap:8px;justify-content:flex-end;margin-bottom:10px;position:sticky;top:0;z-index:2;}" +
      "#orado-print-sheet{width:100%;max-width:210mm;min-height:297mm;background:#FFFFFF;color:#111111;font-size:12px;padding:14mm 14mm 16mm 14mm;box-sizing:border-box;position:relative;overflow:hidden;border-radius:6px;box-shadow:0 12px 40px rgba(0,0,0,0.45);-webkit-print-color-adjust:exact;print-color-adjust:exact;}" +
      "#orado-print-sheet .watermark{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:55%;max-width:340px;height:auto;object-fit:contain;opacity:0.10;pointer-events:none;z-index:0;}" +
      "#orado-print-sheet .sheet-body{position:relative;z-index:1;}" +
      "#orado-print-sheet .hdr{display:flex;align-items:center;justify-content:center;gap:14px;border-bottom:2px solid #111;padding-bottom:10px;margin-bottom:14px;}" +
      "#orado-print-sheet .hdr img{width:54px;height:54px;object-fit:contain;flex-shrink:0;}" +
      "#orado-print-sheet .hdr-txt{text-align:center;}" +
      "#orado-print-sheet h2{margin:0 0 3px;font-size:16px;}" +
      "#orado-print-sheet p.sub{margin:0;color:#444;font-size:11.5px;}" +
      "#orado-print-sheet table{width:100%;border-collapse:collapse;margin:12px 0;table-layout:fixed;background:transparent;}" +
      "#orado-print-sheet th,#orado-print-sheet td{border:1px solid #333;padding:6px 8px;text-align:left;vertical-align:top;word-wrap:break-word;background:transparent;}" +
      "#orado-print-sheet .sec-title{display:block;margin-top:14px;margin-bottom:6px;font-size:12.5px;}" +
      "#orado-print-sheet .logs{border:1px solid #94A3B8;border-radius:6px;font-family:monospace;font-size:10.5px;overflow:visible;page-break-inside:auto;background:transparent;}" +
      "#orado-print-sheet .signs{display:flex;justify-content:space-between;gap:10px;margin-top:26px;text-align:center;page-break-inside:avoid;}" +
      "#orado-print-sheet .signs div.col{flex:1;min-width:0;font-size:11px;}" +
      "#orado-print-sheet .sig-line{border-top:1px solid #334155;margin:6px 6px 4px;padding-top:4px;}" +
      "#orado-print-sheet .doc-footer{margin-top:22px;padding-top:8px;border-top:1px dashed #94A3B8;text-align:center;font-size:9.5px;color:#64748B;}" +
      "@media print{" +
      "  body > *:not(#orado-print-overlay){display:none !important;}" +
      "  #orado-print-overlay{position:static !important;inset:auto !important;background:#FFFFFF !important;padding:0 !important;overflow:visible !important;display:block !important;}" +
      "  #orado-print-toolbar{display:none !important;}" +
      "  #orado-print-sheet{width:210mm !important;max-width:none !important;min-height:auto !important;margin:0 !important;padding:14mm 14mm 16mm 14mm !important;border-radius:0 !important;box-shadow:none !important;overflow:visible !important;}" +
      "  #orado-print-sheet .watermark{position:fixed !important;top:50% !important;left:50% !important;transform:translate(-50%,-50%) !important;}" +
      "}";
    document.head.appendChild(st);
  }

  function exportPdfA4(d) {
    ensurePrintStyles();
    var old = document.getElementById("orado-print-overlay");
    if (old) old.remove();

    var logoUrl = new URL("icon.png", window.location.href).href;

    var setsHtml = (d.set_summary || []).map(function (s) {
      return "<li style='margin-bottom:4px;'>" + s + "</li>";
    }).join("") || "<li>Belum ada set selesai</li>";

    var filteredLogs = (d.logs || []).filter(function (l) {
      return String(l || "").indexOf("Papan Skor Resmi ORADO Domino 101 siap.") === -1;
    });
    var logsHtml = filteredLogs.map(function (l, idx) {
      var bg = idx % 2 === 0 ? "transparent" : "rgba(248, 250, 252, 0.45)";
      return "<div style='padding:4px 8px;background:" + bg + ";border-bottom:1px solid #CBD5E1;line-height:1.55;'>" + l + "</div>";
    }).join("") || "<div style='padding:6px 8px;background:transparent;'>-</div>";

    var sigStrokes = d.sig_strokes || {};
    var sigRefImg = renderSigHtml(d.sig_ref || state.sigs.ref, sigStrokes.ref);
    var sigRedImg = renderSigHtml(d.sig_red || state.sigs.red, sigStrokes.red);
    var sigBlueImg = renderSigHtml(d.sig_blue || state.sigs.blue, sigStrokes.blue);

    var tsRef = d.ref_ts || state.sigTs || "";
    var tsRed = d.red_ts || state.sigTs || "";
    var tsBlue = d.blue_ts || state.sigTs || "";

    var overlay = document.createElement("div");
    overlay.id = "orado-print-overlay";

    overlay.innerHTML =
      "<div id='orado-print-toolbar'>" +
      "  <button id='orado-print-close' style='background:#334155;color:#F8FAFC;border:none;border-radius:8px;padding:9px 14px;font-weight:700;font-size:12.5px;cursor:pointer;'>Tutup</button>" +
      "  <button id='orado-print-go' style='background:#10B981;color:#052E16;border:none;border-radius:8px;padding:9px 18px;font-weight:800;font-size:12.5px;cursor:pointer;'>Cetak / Simpan PDF</button>" +
      "</div>" +
      "<div id='orado-print-sheet'>" +
      "  <img class='watermark' src='" + logoUrl + "' onerror=\"this.style.display='none'\"/>" +
      "  <div class='sheet-body'>" +
      "    <div class='hdr'>" +
      "      <img src='" + logoUrl + "' onerror=\"this.style.display='none'\"/>" +
      "      <div class='hdr-txt'><h2>ORGANISASI DOMINO INDONESIA (ORADO)</h2>" +
      "      <p class='sub'>BERITA ACARA HASIL PERTANDINGAN RESMI • " + (d.event_name || "") + "</p></div>" +
      "    </div>" +
      "    <table><tr><th style='width:20%;'>Lokasi / Meja</th><td style='width:38%;'>" + (d.venue_name || "-") + " • " + d.table_no + " • " + d.stage_name + " (" + d.match_mode + " • " + d.format + ")</td><th style='width:18%;'>Waktu Cetak</th><td style='width:24%;'>" + d.timestamp + "</td></tr>" +
      "    <tr><th>Tim Merah</th><td><b>" + d.team_a + "</b> (" + d.player_a1 + (d.match_mode === "2V2" ? " & " + d.player_a2 : "") + ")</td><th>Set / Poin</th><td><b>SET " + d.sets_a + "</b> | Poin " + d.score_a + "</td></tr>" +
      "    <tr><th>Tim Biru</th><td><b>" + d.team_b + "</b> (" + d.player_b1 + (d.match_mode === "2V2" ? " & " + d.player_b2 : "") + ")</td><th>Set / Poin</th><td><b>SET " + d.sets_b + "</b> | Poin " + d.score_b + "</td></tr>" +
      "    <tr><th>Status Laga</th><td colspan='3'><b>" + d.status_label + "</b></td></tr>" +
      "    <tr><th>Catatan Wasit</th><td colspan='3'>" + (d.ref_note || "-") + "</td></tr></table>" +
      "    <b class='sec-title'>Rekap Per Set:</b><ul style='margin-top:4px;margin-bottom:8px;padding-left:20px;'>" + setsHtml + "</ul>" +
      "    <b class='sec-title'>Log Pertandingan:</b><div class='logs'>" + logsHtml + "</div>" +
      "    <div class='signs'>" +
      "      <div class='col'>Wasit Utama (ID: " + (d.ref_id || "-") + ")" + sigRefImg + "<div class='sig-line'><b>" + d.ref_name + "</b><br>[" + d.ref_dec + "]" + (tsRef ? "<br><small>" + tsRef + "</small>" : "") + "</div></div>" +
      "      <div class='col'>Kapten Merah" + sigRedImg + "<div class='sig-line'><b>" + d.red_name + "</b><br>[" + d.red_dec + "]" + (tsRed ? "<br><small>" + tsRed + "</small>" : "") + "</div></div>" +
      "      <div class='col'>Kapten Biru" + sigBlueImg + "<div class='sig-line'><b>" + d.blue_name + "</b><br>[" + d.blue_dec + "]" + (tsBlue ? "<br><small>" + tsBlue + "</small>" : "") + "</div></div>" +
      "    </div>" +
      "    <div class='doc-footer'>Dokumen ini sah dan dihasilkan secara otomatis oleh Sistem Skor ORADO Domino 101</div>" +
      "  </div>" +
      "</div>";

    document.body.appendChild(overlay);

    document.getElementById("orado-print-close").onclick = function () {
      overlay.remove();
    };
    document.getElementById("orado-print-go").onclick = function () {
      var prevTitle = document.title;
      document.title = "";
      try {
        window.print();
      } catch (e) {}
      setTimeout(function () {
        document.title = prevTitle || BASE_TITLE;
      }, 300);
    };
  }

  function handleCommand(item) {
    if (!item || typeof item !== "object") return;
    if (typeof item.seq === "number") {
      if (item.seq <= state.lastSeq) return;
      state.lastSeq = item.seq;
    }

    var cmd = item.cmd;
    var p = item.payload || item.data || item;

    if (cmd === "sfx") {
      playSfx(p.key || item.key);
    } else if (cmd === "voice") {
      speakVoice(p.key || item.key);
    } else if (cmd === "fx") {
      var kind = p.kind || item.kind || "particles";
      var side = p.side || item.side || "center";
      if (kind === "lightning" || kind === "apollo") {
        spawnLightning(side);
        spawnParticles(side, p.color || "#38BDF8", p.count || 40);
      } else {
        spawnParticles(side, p.color || "#FDE047", p.count || 36);
      }
    } else if (cmd === "save_state" || cmd === "autosave") {
      saveToLocalStorage(p.state || p);
    } else if (cmd === "show_recovery" || cmd === "check_recovery") {
      showRecoveryModalIfNeeded();
    } else if (cmd === "open_sig_pad" || cmd === "sig_pad") {
      openSignaturePadModal(p);
    } else if (cmd === "export_pdf_a4" || cmd === "print_pdf") {
      exportPdfA4(p);
    }
  }

  function checkTitleCommand() {
    var t = document.title || "";
    if (t.indexOf("ORADO_BATCH:") !== 0) return;

    var rawJson = t.slice("ORADO_BATCH:".length);
    if (rawJson.charAt(0) === ":") rawJson = rawJson.slice(1);
    document.title = BASE_TITLE;

    try {
      var parsed = JSON.parse(rawJson);
      if (Array.isArray(parsed)) {
        for (var i = 0; i < parsed.length; i++) {
          handleCommand(parsed[i]);
        }
      } else if (parsed && typeof parsed === "object") {
        handleCommand(parsed);
      }
    } catch (e) {}
  }

  var titleEl = document.querySelector("title");
  if (titleEl && typeof MutationObserver !== "undefined") {
    new MutationObserver(checkTitleCommand).observe(titleEl, { childList: true, characterData: true, subtree: true });
  }
  setInterval(checkTitleCommand, 120);

  if ("speechSynthesis" in window) {
    window.speechSynthesis.onvoiceschanged = function () {
      window.speechSynthesis.getVoices();
    };
  }

  function onMobileUserGesture() {
    ensureAudio(null, true);
    unlockSpeech(false);
  }
  document.addEventListener("touchstart", onMobileUserGesture, { capture: true, passive: true });
  document.addEventListener("touchend", onMobileUserGesture, { capture: true, passive: true });
  document.addEventListener("pointerup", onMobileUserGesture, { capture: true, passive: true });
  document.addEventListener("click", onMobileUserGesture, { capture: true, passive: true });
})();

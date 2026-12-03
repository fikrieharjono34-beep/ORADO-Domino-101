(function () {
  if (window.__oradoEngineInitialized) return;
  window.__oradoEngineInitialized = true;

  var state = {
    audioCtx: null,
    soundUnlocked: false,
    lastSeq: -1,
    archive: [],
    daylight: false
  };

  function ensureAudio() {
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      if (!state.audioCtx) state.audioCtx = new AC();
      if (state.audioCtx.state === "suspended") state.audioCtx.resume();
      state.soundUnlocked = true;
      var badge = document.getElementById("orado-sound-unlock");
      if (badge) badge.style.display = "none";
      return state.audioCtx;
    } catch (e) {
      return null;
    }
  }

  function tone(freq, dur, type, vol, delay) {
    var ctx = ensureAudio();
    if (!ctx) return;
    try {
      var t0 = ctx.currentTime + (delay || 0);
      var osc = ctx.createOscillator();
      var gain = ctx.createGain();
      osc.type = type || "triangle";
      osc.frequency.setValueAtTime(freq, t0);
      gain.gain.setValueAtTime(0.0001, t0);
      gain.gain.exponentialRampToValueAtTime(vol || 0.22, t0 + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + (dur || 0.14));
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t0);
      osc.stop(t0 + (dur || 0.14) + 0.02);
    } catch (e) {}
  }

  function playSfx(key) {
    ensureAudio();
    if (key === "click") {
      tone(680, 0.055, "sine", 0.16, 0);
    } else if (key === "beep") {
      tone(880, 0.09, "triangle", 0.22, 0);
    } else if (key === "tick_321") {
      tone(980, 0.08, "square", 0.2, 0);
    } else if (key === "sfx_score_pop") {
      tone(523.25, 0.11, "triangle", 0.24, 0);
      tone(783.99, 0.16, "triangle", 0.26, 0.07);
    } else if (key === "sfx_big_score") {
      tone(523.25, 0.12, "sawtooth", 0.22, 0);
      tone(659.25, 0.12, "sawtooth", 0.22, 0.08);
      tone(783.99, 0.14, "sawtooth", 0.24, 0.16);
      tone(1046.5, 0.28, "triangle", 0.28, 0.24);
    } else if (key === "sfx_combo") {
      tone(620, 0.09, "triangle", 0.22, 0);
      tone(930, 0.14, "triangle", 0.24, 0.06);
    } else if (key === "sfx_whistle") {
      tone(2750, 0.22, "sine", 0.24, 0);
      tone(2880, 0.26, "sine", 0.24, 0.25);
    } else if (key === "sfx_beradu") {
      tone(180, 0.18, "sawtooth", 0.28, 0);
      tone(110, 0.26, "square", 0.28, 0.08);
    } else if (key === "sfx_apollo" || key === "sfx_7balak") {
      tone(392, 0.14, "sawtooth", 0.24, 0);
      tone(523.25, 0.14, "sawtooth", 0.24, 0.1);
      tone(659.25, 0.14, "sawtooth", 0.24, 0.2);
      tone(1046.5, 0.45, "triangle", 0.3, 0.3);
    } else {
      tone(587.33, 0.12, "triangle", 0.2, 0);
      tone(880, 0.18, "triangle", 0.22, 0.09);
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
    balak_0: "Pembuka balak kosong kosong.",
    balak_1: "Pembuka balak satu satu.",
    balak_2: "Pembuka balak dua dua.",
    balak_3: "Pembuka balak tiga tiga.",
    balak_4: "Pembuka balak empat empat.",
    balak_5: "Pembuka balak lima lima.",
    balak_6: "Pembuka balak enam enam."
  };

  function speakVoice(key) {
    try {
      if (!("speechSynthesis" in window)) return;
      var text = VOICE_MAP[key];
      if (!text) return;
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = "id-ID";
      u.rate = 1.06;
      u.pitch = 1.02;
      u.volume = 1.0;
      var voices = window.speechSynthesis.getVoices() || [];
      for (var i = 0; i < voices.length; i++) {
        if ((voices[i].lang || "").toLowerCase().indexOf("id") !== -1) {
          u.voice = voices[i];
          break;
        }
      }
      window.speechSynthesis.speak(u);
    } catch (e) {}
  }

  // Canvas Efek Petir & Partikel 60fps
  var canvas = document.createElement("canvas");
  canvas.id = "orado-fx-canvas";
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:9998;";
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

  function exportPdfA4(d) {
    var w = window.open("", "_blank");
    if (!w) return;
    var setsHtml = (d.set_summary || []).map(function (s) { return "<li>" + s + "</li>"; }).join("") || "<li>Belum ada set selesai</li>";
    var logsHtml = (d.logs || []).map(function (l) { return "<div>" + l + "</div>"; }).join("") || "<div>-</div>";
    w.document.write(
      "<!doctype html><html><head><meta charset='utf-8'><title>Berita Acara ORADO</title>" +
      "<style>@page{size:A4;margin:14mm}body{font-family:Arial,sans-serif;color:#111;font-size:12px}" +
      "h2{margin:0 0 4px;text-align:center}p.sub{margin:0 0 12px;text-align:center;color:#444}" +
      "table{width:100%;border-collapse:collapse;margin:10px 0}th,td{border:1px solid #333;padding:6px 8px;text-align:left}" +
      ".signs{display:flex;justify-content:space-between;margin-top:26px;text-align:center}.signs div{width:31%}" +
      ".logs{border:1px solid #999;padding:8px;font-family:monospace;font-size:10.5px;max-height:260px;overflow:hidden}</style></head><body>" +
      "<h2>ORGANISASI DOMINO INDONESIA (ORADO)</h2><p class='sub'>BERITA ACARA HASIL PERTANDINGAN RESMI • " + (d.event_name || "") + "</p>" +
      "<table><tr><th>Meja / Babak</th><td>" + d.table_no + " • " + d.stage_name + " (" + d.match_mode + " • " + d.format + ")</td><th>Waktu Cetak</th><td>" + d.timestamp + "</td></tr>" +
      "<tr><th>Tim Merah</th><td><b>" + d.team_a + "</b> (" + d.player_a1 + (d.match_mode === "2V2" ? " & " + d.player_a2 : "") + ")</td><th>Set / Poin</th><td><b>SET " + d.sets_a + "</b> | Poin " + d.score_a + "</td></tr>" +
      "<tr><th>Tim Biru</th><td><b>" + d.team_b + "</b> (" + d.player_b1 + (d.match_mode === "2V2" ? " & " + d.player_b2 : "") + ")</td><th>Set / Poin</th><td><b>SET " + d.sets_b + "</b> | Poin " + d.score_b + "</td></tr>" +
      "<tr><th>Status Laga</th><td colspan='3'><b>" + d.status_label + "</b></td></tr></table>" +
      "<b>Rekap Per Set:</b><ul>" + setsHtml + "</ul>" +
      "<b>Log Pertandingan:</b><div class='logs'>" + logsHtml + "</div>" +
      "<div class='signs'><div>Wasit Utama<br><br><br><b>" + d.ref_name + "</b><br>[" + d.ref_dec + "]</div>" +
      "<div>Kapten Merah<br><br><br><b>" + d.red_name + "</b><br>[" + d.red_dec + "]</div>" +
      "<div>Kapten Biru<br><br><br><b>" + d.blue_name + "</b><br>[" + d.blue_dec + "]</div></div>" +
      "<script>window.onload=function(){window.print();};</script></body></html>"
    );
    w.document.close();
  }

  window.oradoBridge = function (msg) {
    if (!msg || typeof msg !== "object") return;
    if (typeof msg.seq === "number" && msg.seq === state.lastSeq) return;
    if (typeof msg.seq === "number") state.lastSeq = msg.seq;

    var cmd = msg.cmd;
    var data = msg.data || {};
    if (cmd === "sfx") playSfx(data.key);
    else if (cmd === "voice") speakVoice(data.key);
    else if (cmd === "thor_lightning") spawnLightning(data.side || "center");
    else if (cmd === "visual_fx") {
      var col = data.fx === "critical_embers" ? "#EF4444" : (data.fx === "apollo_pillar" ? "#C084FC" : "#FDE047");
      spawnParticles(data.side || "center", col, 42);
    } else if (cmd === "fullscreen") {
      try {
        if (data.enabled && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
        else if (!data.enabled && document.exitFullscreen) document.exitFullscreen();
      } catch (e) {}
    } else if (cmd === "export_pdf_a4") {
      exportPdfA4(data);
    } else if (cmd === "export_txt") {
      var blob = new Blob([data.text || ""], { type: "text/plain;charset=utf-8" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = data.filename || "BeritaAcara_ORADO.txt";
      a.click();
    }
  };

  function consumeHash() {
    try {
      var h = window.location.hash || "";
      var idx = h.indexOf("orado_cmd=");
      if (idx === -1) return;
      var raw = decodeURIComponent(h.slice(idx + 10));
      history.replaceState(null, "", window.location.pathname + window.location.search);
      window.oradoBridge(JSON.parse(raw));
    } catch (e) {}
  }

  window.addEventListener("hashchange", consumeHash);
  setInterval(consumeHash, 120);

  if (typeof BroadcastChannel !== "undefined") {
    try {
      var bc = new BroadcastChannel("orado_bridge_channel");
      bc.onmessage = function (ev) { window.oradoBridge(ev.data); };
    } catch (e) {}
  }

  // Tombol Aktivasi Audio (hilang otomatis begitu disentuh)
  var btn = document.createElement("button");
  btn.id = "orado-sound-unlock";
  btn.innerHTML = "🔊 Ketuk Aktifkan Suara Wasit";
  btn.style.cssText = "position:fixed;top:48px;right:14px;z-index:9999;background:#1E293B;color:#FDE047;border:1.5px solid #F59E0B;border-radius:999px;padding:6px 14px;font-weight:700;font-size:12px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,0.45);";
  btn.onclick = function () {
    ensureAudio();
    playSfx("sfx_big_score");
    speakVoice("skor_besar");
  };
  document.body.appendChild(btn);

  document.addEventListener("pointerdown", ensureAudio, { passive: true });
})();

from pathlib import Path
src=Path('tests/winter/hall_before.html').read_text(encoding="utf-8-sig")
def between(a,b,x):
    global src
    i=src.index(a)
    j=src.index(b,i+len(a))
    src=src[:i]+x+src[j:]
def rep(a,b,n=-1):
    global src
    assert a in src,a
    src=src.replace(a,b,n)
between('    /* 小熊陪伴位','    /* 大厅 1920','')
rep('      <div id="bearSpotlight" aria-hidden="true"></div>','      <video id="hearthMovie" muted loop playsinline preload="none"></video>')
rep('    #hearthCanvas {','    #hearthCanvas, #hearthMovie {')
rep('    #frame.hall-mode #hearthCanvas.ready {','    #frame.hall-mode #hearthCanvas.ready, #frame.hall-mode #hearthMovie.ready {')
rep('      mix-blend-mode: normal;','      clip-path: polygon(15% 50%,22% 36%,75% 36%,83% 47%,83% 87%,14% 88%);\n      mix-blend-mode: normal;',1)
rep('    #giftCanvas {','    #giftMovie, #giftCanvas {')
rep('    #wishBgCanvas {','    #wishMovie, #wishBgCanvas {')
rep('  </style>\n</head>','''  </style>
  <link rel="stylesheet" href="./winter/rooms.css">
</head>''')
rep('          <canvas id="giftFxCanvas"', '          <video id="giftMovie" muted playsinline preload="none" style="visibility:hidden"></video>\n          <canvas id="giftFxCanvas"')
rep('        <div id="wishBackdrop">','        <video id="wishMovie" muted playsinline loop preload="none" style="visibility:hidden"></video>\n        <div id="wishBackdrop">')
rep('          <div class="wish-btn-row">','''          <form id="wishForm" hidden>
            <input id="personalWish" aria-label="写给自己的新年愿望" maxlength="28" placeholder="愿新的一年……" autocomplete="off">
            <button type="submit" class="btn-primary">放到星空里</button>
          </form>
          <div class="wish-btn-row">
            <button id="writeWish">写下心愿</button>''')
rep('✦ 再放一轮烟花盛典','再放一轮烟花')
rep('轻点上方 3D 庄园夜空任意位置，即可亲手点亮一朵烟花','轻点夜空，给自己放一朵烟花')
rep('  <script>\n    (() => {','''  <script src="./winter/media.js"></script>
  <script src="./winter/rooms.js"></script>
  <script>
    (() => {''')
rep('      const cinematicVideo = $("#cinematicVideo");','''      const cinematicVideo = $("#cinematicVideo");
      const movies = new Set(window.WINTER_FILMS || []);
      if (movies.has("arrival")) {
        const v = document.createElement("source");
        v.src = "./winter/arrival.mp4";
        v.type = "video/mp4";
        cinematicVideo.prepend(v);
        cinematicVideo.load();
      }
      const giftMovie = $("#giftMovie"), hearthMovie = $("#hearthMovie"), wishMovie = $("#wishMovie");
      // 每次播放只保留一组监听器，解码器送出有效画面后再盖住底图。
      function playFilm(el, name, onFail, onEnd) {
        stopFilm(el);
        if (!movies.has(name)) { onFail(); return; }
        const active = new AbortController();
        const ev = { once:true, signal:active.signal };
        el._job = active;
        let timer = setTimeout(fail, 4000);
        active.signal.addEventListener("abort", () => clearTimeout(timer), {once:true});
        function fail() {
          if (active.signal.aborted) return;
          stopFilm(el);
          onFail();
        }
        el.onloadeddata = null;
        el.addEventListener("error", fail, ev);
        if (onEnd) el.addEventListener("ended", onEnd, ev);
        el.addEventListener("playing", () => {
          clearTimeout(timer);
          if (!active.signal.aborted && el.readyState >= 2) {
            el.style.visibility = "visible";
            el.classList.add("ready");
          }
        }, ev);
        el.muted = true;
        el.src = "./winter/" + name + ".mp4";
        el.play().catch(fail);
      }
      function stopFilm(el) {
        el._job?.abort();
        el._job = null;
        el.pause();
        el.style.visibility = "hidden";
        el.classList.remove("ready");
        if (el.hasAttribute("src")) {
          el.removeAttribute("src");
          el.load();
        }
      }''')
rep('      function startSnow() {','''      function startSnow() {''')
rep('        let t = 0;\n        function tick() {\n          t += 0.016;','''        let t = 0, last = performance.now();
        function tick(now) {
          const dt = Math.min(0.06, Math.max(0, (now - last) / 1000));
          last = now;
          if (frameEl.matches(".room-open,.modal-open,.letter-open,.wish-open")) {
            state.snowRaf = requestAnimationFrame(tick);
            return;
          }
          t += dt;''')
rep('            p.y += p.vy;\n            p.x += p.vx + Math.sin(t + p.phase) * 0.35;','''            p.y += p.vy * dt * 60;
            p.x += (p.vx + Math.sin(t + p.phase) * 0.35) * dt * 60;
            if (hallMode && state.bearSeated && p.x < 341 && p.y > 632) continue;''')
rep('        if (img) {\n          drawCover(stageCtx, stageCanvas, img);','        if (img && state.phase === "cover") {\n          drawCover(stageCtx, stageCanvas, img);')
rep('        if (baseImg) {','        if (state.phase !== "hall") return;\n        if (baseImg) {')
rep('        // 步骤 A：','        if (state.phase !== "hall") return;\n        // 步骤 A：')
rep('        stopHearthAnimation();\n        let idx = 30;','''        stopHearthAnimation();
        playFilm(hearthMovie, "hearth", startHearthFallback);
      }
      function startHearthFallback() {
        let idx = 30;''')
rep('      function stopHearthAnimation() {','      function stopHearthAnimation() {\n        stopFilm(hearthMovie);')
rep('      async function enterHallInteractive() {','''      let cancelCine;
      async function enterHallInteractive() {
        if (state.phase !== "cinematic") return;
        cancelCine?.();
        cancelCine = null;''')
rep('        frameEl.classList.remove("cover-mode", "cinematic-mode", "cinematic-video-mode");\n        frameEl.classList.add("hall-mode");\n        await renderHallBackground();','''        await renderHallBackground();
        if (state.phase !== "hall") return;
        frameEl.classList.remove("cover-mode", "cinematic-mode", "cinematic-video-mode");
        frameEl.classList.add("hall-mode");''')
rep('        say("欢迎来到圣诞庄园，树下五份礼物正等着你亲手拆开", 4200);','''        rooms?.enterHall();
        say("点一点发光的物件，或拆开列车上的礼物", 3600);''')
rep('      function startCinematicSequence() {\n        if (state.phase === "cinematic") return;', '''      function startCinematicSequence() {
        if (state.phase !== "cover") return;
        for (const fname of ["photos8_0335","hall_empty_boxes_0335","hall_all_placed_0335"]) {
          loadImageSingle("../raw/" + fname + ".png").catch(() => {});
        }
        ensureAudioCtx();''')
rep('        const fallback = () => {','''        cancelCine = () => { settled = true; cleanup(); };
        const fallback = () => {''')
rep('meta.id === 146','meta.id >= 146')
rep('          if (meta) $("#cineCaption").textContent = meta.caption;', '''          if (meta && $("#cineCaption").textContent !== meta.caption) $("#cineCaption").textContent = meta.caption;''')
rep('          if (meta && meta.id >= 146','          if (meta && meta.id >= 146')
rep('          cinematicVideo.currentTime = 0;\n          const playPromise','          if (cinematicVideo.currentTime) cinematicVideo.currentTime = 0;\n          const playPromise')
rep('        cinematicVideo.load();\n        // 立即','        if (cinematicVideo.error) cinematicVideo.load();\n        // 立即')
rep('          if (cinematicVideo.readyState >= 1) begin();\n          else fallback();\n        }, 1200);','          if (cinematicVideo.readyState < 2 || !raf) fallback();\n        }, 3500);')
rep('        if (state.cineRaf) { cancelAnimationFrame(state.cineRaf); state.cineRaf = 0; }\n        cinematicVideo.pause();','''        cancelCine?.();
        cancelCine = null;
        rooms?.reset();
        say("");
        audioEl.pause();
        if (audioEl.readyState) audioEl.currentTime = 0;
        $("#personalWish").value = "";
        $("#skyWishText").textContent = defaultWish;
        $("#wishForm").hidden = true;
        $("#writeWish").textContent = "写下心愿";
        if (state.cineRaf) { cancelAnimationFrame(state.cineRaf); state.cineRaf = 0; }
        cinematicVideo.pause();''')
rep('          const spot = document.createElement("div");\n          spot.className = "frame-hotspot";','''          const spot = document.createElement("button");
          spot.className = "frame-hotspot";
          spot.setAttribute("aria-label", infoLabel(idx));'''.replace('infoLabel(idx)','PHOTO_SLOTS[idx].label'))
rep('          const box = document.createElement("div");','          const box = document.createElement("button");')
rep('          const spot = document.createElement("div");\n          spot.className = "box-hotspot";','          const spot = document.createElement("button");\n          spot.className = "box-hotspot";')
rep('        fxBurstCtx.globalCompositeOperation = "lighter";','''        fxBurstCtx.save();
        if (state.bearSeated) {
          fxBurstCtx.beginPath();
          fxBurstCtx.rect(0,0,1920,1080);
          fxBurstCtx.rect(54,626,286,338);
          fxBurstCtx.clip("evenodd");
        }
        fxBurstCtx.globalCompositeOperation = "lighter";''')
rep('        fxBurstCtx.globalCompositeOperation = "source-over";','        fxBurstCtx.restore();')
rep('      function stopGiftAnimations() {','''      let giftVersion = 0;
      function stopGiftAnimations() {
        ++giftVersion;
        if (giftMovie.readyState >= 2 && giftMovie.classList.contains("ready")) {
          giftCtx.drawImage(giftMovie, 0, 0, 1920, 1080);
        }
        stopFilm(giftMovie);
        giftMovie.style.transform = "";''')
rep('        if (fxType === "steam") {','        if (fxType === "bear" || fxType === "letter") return;\n        if (fxType === "steam") {')
between('      /** 在全屏 1920×1080 礼物舞台上','        const total = gift.end', '''      function playGiftSequence(gift, onFinished) {
        stopGiftAnimations();
        const version = giftVersion;
        const isCurrent = () => version === giftVersion && state.currentGift === gift.id;
        giftCtx.drawImage(stageCanvas, 0, 0);
        const firstFrame = "../raw/" + gift.prefix + "_0000.png";
        loadImageSingle(firstFrame).then(img => {
          if (isCurrent() && !giftMovie.classList.contains("ready") && !state.giftRaf)
            drawCover(giftCtx, giftCanvas, img);
        }).catch(() => {});
        startGiftOverlayFx(gift.fx);
        playFilm(giftMovie, gift.prefix, () => {
          if (isCurrent()) playGiftFrames(gift, onFinished, isCurrent);
        }, () => { if (isCurrent()) onFinished?.(); });
      }

      function playGiftFrames(gift, onFinished, isCurrent) {
''')
rep('          if (state.currentGift !== gift.id) return;', '          if (!isCurrent()) return;')
rep('          const limit = Math.min(total - 1, i + 14);','''          for (const k of cache.keys()) if (k < i - 2) cache.delete(k);
          const limit = Math.min(total - 1, i + 7);''')
rep('                  if (fb && state.currentGift === gift.id) drawCover(giftCtx, giftCanvas, fb);','                  if (!isCurrent()) return;\n                  if (fb) drawCover(giftCtx, giftCanvas, fb);')
rep('        giftCanvas.style.transform = \u0060scale', '        giftMovie.style.transform = giftCanvas.style.transform = \u0060scale')
rep('        giftCanvas.style.transform = "";\n      });','        giftMovie.style.transform = giftCanvas.style.transform = "";\n      });')
rep('        spawnMagicBurst(pt[0], pt[1], 130, tintMap[idx] || "#ffe29c");','''        if (idx === 0) {
          if (burstRaf) cancelAnimationFrame(burstRaf);
          burstRaf = 0;
          burstRings.length = burstParticles.length = 0;
          fxBurstCtx.clearRect(0, 0, 1920, 1080);
        } else spawnMagicBurst(pt[0], pt[1], 36, tintMap[idx]);''')
rep('        if (prevGift >= 0 && prevGift < BOARD_LAYOUT.placedRects.length) {','        if (state.phase === "hall" && prevGift >= 0 && prevGift < BOARD_LAYOUT.placedRects.length) {')
rep('          spawnMagicBurst(bPt[0], bPt[1] - 30, 55, "#f7ca78");\n          spawnMagicBurst((x0 + x1) * 0.5, (y0 + y1) * 0.5, 95, "#ffe4a0");','''          if (prevGift !== 0) spawnMagicBurst(bPt[0], bPt[1] - 30, 27, "#f7ca78");''')
rep('        drawFallbackNight(wishBgCtx, wishBgCanvas);','        wishBgCtx.drawImage(stageCanvas, 0, 0);')
rep('        loadImageSingle("../raw/fireworks3d_loop_0095.png")\n          .then(() => runWishSequence("fireworks3d_loop", 96, 24, true))\n          .catch(() => runWishSequence("fireworks3d", 120, 20, false));','''        playFilm(wishMovie, "fireworks", () => {
          if (wishBgActive) runWishSequence("fireworks3d_loop", 96, 24, true);
        });''')
rep('      function stopWish3DStage() {','      function stopWish3DStage() {\n        stopFilm(wishMovie);')
rep('        closeLetterModal();\n        closePhotoViewer();','''        if (state.phase !== "hall" || wishEl.classList.contains("on")) return;
        if (letterEl.classList.contains("on")) {
          letterEl.classList.remove("on");
          frameEl.classList.remove("letter-open");
          renderHallBackground();
        }
        if (state.currentGift >= 0) closeGiftModal();
        closePhotoViewer();
        rooms?.leave();
        $("#upload").classList.remove("on");''')
rep('        wishEl.classList.remove("on");\n        frameEl.classList.remove("wish-open");','''        wishEl.classList.remove("on");
        frameEl.classList.remove("wish-open");
        $("#wishForm").hidden = true;
        $("#writeWish").textContent = "写下心愿";
        say("");''')
rep('        $("#skyWishDisplay").classList.add("show");','''        state.climaxTimers.forEach(clearTimeout);
        state.climaxTimers.length = 0;
        $("#skyWishDisplay").classList.add("show");''')
rep('      $("#wishfire").onclick = triggerWishClimax;', '''      $("#wishfire").onclick = triggerWishClimax;
      const defaultWish = $("#skyWishText").textContent;
      $("#writeWish").onclick = () => {
        $("#wishForm").hidden = !$("#wishForm").hidden;
        $("#writeWish").textContent = $("#wishForm").hidden ? "写下心愿" : "收起";
        if (!$("#wishForm").hidden) $("#personalWish").focus();
      };
      $("#wishForm").onsubmit = e => {
        e.preventDefault();
        $("#skyWishText").textContent = $("#personalWish").value.trim() || defaultWish;
        $("#writeWish").click();
        triggerWishClimax();
      };''')
rep('          img.src = state.customPhotos[i] || info.fallback;\n          img.onerror = () => { img.src = info.src; };','''          img.src = state.customPhotos[i] || info.src;
          img.onerror = () => { img.onerror = null; img.src = info.fallback; };''')
rep('      // 首屏启动','''      const rooms = window.PawlightRooms?.({
        frame: frameEl, state, audio: audioEl, ensureAudioCtx, say, openWishScene,
        startHearthAnimation, stopHearthAnimation, toggleFullscreen,
        photoAt: i => state.photoMode === 4 && i >= 4 ? null : state.customPhotos[i],
        photoNames: PHOTO_SLOTS.map(p => p.label.split(" · ").at(-1))
      });
      // 首屏启动''')
rep('        say("点击「轻轻推开门，炉火还亮着」，重新开启这一晚", 3600);','        say("");')
rep('      initOverlayElements();','''      initOverlayElements();
      const syncFocus = () => {
        const hall = state.phase === "hall";
        const busy = frameEl.matches(".modal-open,.letter-open,.wish-open,.room-open");
        overlayLayer.inert = hallEl.inert = !hall || busy;
        veilEl.inert = state.phase !== "cover";
        $("#cinematicBar").inert = state.phase !== "cinematic";
        $("#top").inert = busy;
      };
      new MutationObserver(syncFocus).observe(frameEl, {attributes:true, attributeFilter:["class"]});
      syncFocus();
      window.addEventListener("keydown", e => {
        if (e.key !== "Escape" || e.defaultPrevented || frameEl.classList.contains("room-open")) return;
        if ($("#upload").classList.contains("on")) $("#uploadClose").click();
        else if (wishEl.classList.contains("on")) $("#wishForm").hidden ? closeWishScene() : $("#writeWish").click();
        else if (letterEl.classList.contains("on")) closeLetterModal();
        else if (state.currentGift >= 0) closeGiftModal();
        else if ($("#photoViewer").classList.contains("on")) closePhotoViewer();
        else if (state.phase === "cinematic") enterHallInteractive();
      });''')
Path("web/index.html").write_text(src,encoding="utf-8")


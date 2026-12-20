from pathlib import Path
src=Path('web/index.html')
raw=src.read_text(encoding="utf-8-sig")
i=raw.index('      <!-- 第五份礼物：欧式精装')
j=raw.index('      <!-- 烟花夜景',i)
new='''      <!-- 2027 · 手工装帧。文案由同一份 LETTER_PARAGRAPHS 排入两页与大字版。 -->
      <div id="letter" role="dialog" aria-modal="true" aria-label="写给素未谋面的你">
        <div class="paper-shell">
          <article class="paper" id="letterPaper">
            <div class="paper-spread" id="letterbody">
              <img class="page-sprig north-west" src="./winter/art/spray.svg" alt="">
              <img class="page-sprig north-east" src="./winter/art/spray.svg" alt="">
              <div class="paper-col paper-left">
                <header class="folio-head">
                  <div class="folio-deck"><i></i>A WINTER LETTER<i></i></div>
                  <h2>写给素未谋面的你</h2>
                  <div class="folio-year">✧　 2027 　✧</div>
                </header>
                <div class="letter-col-body" id="letterLeft"></div>
              </div>
              <div class="paper-col paper-right">
                <div class="letter-col-body" id="letterRight"></div>
                <div class="letter-signature"><div>雪夜，写于圣诞庄园<br><small>DECEMBER &nbsp; / &nbsp; 2026</small></div>
                  <img src="./winter/art/seal.svg" class="stamp-red" alt="雪花火漆印章"></div>
              </div>
              <img class="postal-view" src="./winter/art/panorama.svg" alt="">
              <div class="card-ribbon" aria-hidden="true"></div>
            </div>
          </article>
        </div>
        <div id="readingPane" tabindex="0" aria-label="大字阅读" hidden>
          <div class="page-reader">
            <div class="folio-deck"><i></i>A WINTER LETTER<i></i></div>
            <h2>写给素未谋面的你</h2>
            <div id="letterBig"></div>
            <img class="read-art" src="./winter/art/panorama.svg" alt="">
          </div>
        </div>
        <nav class="mail-buttons" aria-label="信件操作">
          <button id="letterclose">合上贺卡</button>
          <button id="letterReader" aria-pressed="false">大字阅读</button>
          <a id="letterSave" href="./winter/art/letter2027.png" download="写给素未谋面的你·2027.png">保存信笺</a>
          <button id="letterBack">回大厅</button>
          <button id="letterToWish" class="btn-primary">去看新年烟花</button>
        </nav>
      </div>

'''
raw=raw[:i]+new+raw[j:]
raw=raw.replace('  <link rel="stylesheet" href="./winter/rooms.css">','  <link rel="stylesheet" href="./winter/rooms.css">\n  <link rel="stylesheet" href="./winter/paper.css">')
raw=raw.replace('左 9 段 + 右 10 段','左 8 段 + 右 11 段').replace('if (i < 9) left.appendChild(p);','$("#letterBig").appendChild(p.cloneNode(true));\n          if (i < 8) left.appendChild(p);')
raw=raw.replace('      function openLetterModal() {','''      function readingMode(on) {
        letterEl.classList.toggle("magnified", on);
        $("#readingPane").hidden = !on;
        $("#letterReader").setAttribute("aria-pressed", String(on));
        $("#letterReader").textContent = on ? "双页全览" : "大字阅读";
        if (on) {
          $("#readingPane").scrollTop = 0;
          $("#readingPane").focus({preventScroll:true});
        }
      }
      $("#letterReader").onclick = () => readingMode($("#readingPane").hidden);
      function openLetterModal() {''')
raw=raw.replace('        $("#letterPaper").scrollTop = 0;','        $("#letterPaper").scrollTop = 0;\n        readingMode(frameEl.clientWidth < 960);')
raw=raw.replace('        else if (letterEl.classList.contains("on")) closeLetterModal();','        else if (letterEl.classList.contains("on")) $("#readingPane").hidden ? closeLetterModal() : readingMode(false);')
src.write_text(raw,encoding='utf8')


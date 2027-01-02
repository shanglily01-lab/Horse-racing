const playerUI = (() => {
  const $ = id => document.getElementById(id);
  const tr = (zh,en) => lang === "zh" ? zh : en;
  const panel = $("player-panel"), body = $("panel-body");
  const volume = () => Math.max(0, Math.min(1, Number(localStorage.getItem("race-volume") ?? 0.8) || 0));
  let generation = 0, summaryKey = "", rows = [], phaseKey = "", crowdTimer;
  let reminderAt = Date.now(), reminder = Number(localStorage.getItem("race-reminder") || 30);
  const badges = code => code.split("-").map(n => `<b class="bib bib-${n}">${n}</b>`).join("");
  const pairs = bets => Object.entries(bets).map(([code,n]) =>
    `<span class="pick">${badges(code)} × ${n}</span>`).join("");
  const net = row => signedCoins(row.won-row.bet);
  function show(title, html) {
    generation++;
    $("panel-title").textContent = title;
    body.innerHTML = html;
    if (!panel.open) panel.showModal();
    panel.scrollTop = 0;
    return generation;
  }
  panel.onclose = () => {
    if (panel.open) return;
    generation++;
    body.replaceChildren();
  };
  function mix() {
    for (const audio of [gallop,warn,coinHit,betDing,...betDings,...Object.values(winSounds)]) {
      const level = audio === winSounds.clap2 ? 0.25 : audio === warn || betDings.includes(audio) ? 0.8 : 1;
      audio.volume = volume() * level;
    }
  }
  function labels() {
    $("play-menu").textContent = tr("☰ 菜单","☰ Menu");
    $("undo").textContent = tr("撤销上笔","Undo");
    $("chance").textContent = tr("概率与规则","Chances");
    $("practice").textContent = tr("免费练习","Practice");
    $("intro-start").textContent = tr("新手教学 · 3 步免费练习","New here? Try a free practice race");
    $("intro-skip").textContent = tr("跳过","Skip");
    $("intro").hidden = !!(clientToken() || localStorage.getItem("race-intro") || localStorage.getItem("horse-known"));
    mix();
  }
  $("undo").onclick = () => {
    if (seat().last) post("/api/refund", {last:seat().last});
  };
  $("chance").onclick = () => $("rules-btn").click();
  function fetchRows(count) {
    return authPost("/api/results",{token:clientToken(),client:clientId(),count});
  }
  function strip() {
    const mine = clientToken() && state.recent?.[0];
    const active = clientToken() && betSum(seat().bets);
    const link = $("results-open");
    if (active && state.phase !== "result") {
      const keys = Object.keys(seat().bets);
      const max = matchMedia("(max-width: 560px)").matches ? 1 : 3;
      const preview = Object.fromEntries(Object.entries(seat().bets).slice(0,max));
      link.innerHTML = `<strong>${tr("已选","Picks")}</strong> ${pairs(preview)}
        ${keys.length>max ? "+"+(keys.length-max) : ""} ›`;
    } else {
      const last = state.phase === "result" ? state.winner : rows[0];
      link.innerHTML = `<strong>${tr("赛果","Results")}</strong> ${last ? badges(last.code) : ""}
        ${mine ? `<span>#${mine.round} ${tr("净额","Net")} ${net(mine)}</span>` :
        rows.slice(1,4).map(r=>`<span>${r.code}</span>`).join("")} ›`;
    }
  }
  function render() {
    $("undo").hidden = !seat().last || state.phase !== "bet";
    if (clientToken()) $("intro").hidden = true;
    const key = [state.table,state.round,authGen].join("/");
    if (summaryKey !== key) {
      summaryKey = key;
      fetchRows(5).then(data => {
        if (summaryKey !== key || !data.ok) return;
        rows = data.rows;
        strip();
      });
    }
    strip();
    if (phaseKey !== state.phase) {
      clearTimeout(crowdTimer);
      winSounds.clap2.pause();
      if (state.phase === "race") {
        crowdTimer = setTimeout(() => {
          if (!soundOn || document.hidden || state.phase !== "race") return;
          winSounds.clap2.currentTime = 0;
          winSounds.clap2.play().catch(()=>{});
        }, Math.max(0, (state.remain - 2.5)*1000));
      }
      if (phaseKey && soundOn && !document.hidden) {
        const cue = state.phase === "race" ? betDing : state.phase === "result" ? winSounds.clap1 : null;
        if (cue) { cue.currentTime = 0; cue.play().catch(()=>{}); }
      }
      phaseKey = state.phase;
    }
  }
  function summary(u) {
    return u ? `<p class="today">${tr("今日投入","Today’s stakes")} <b>${u.spent}${u.daily ? " / "+u.daily : ""}</b>
      · ${tr("已结算净额","Settled net")} <b>${signedCoins(u.net)}</b><br>
      <small>${u.day} · ${tr("按服务器下注日统计","Server date placed")}</small></p>` : "";
  }
  async function history(count=10) {
    const token = clientToken();
    const view = show(tr("赛果与回放","Results & replay"), tr("读取中…","Loading…"));
    const data = await fetchRows(count);
    if (generation !== view || token !== clientToken()) return;
    if (!data.ok) { body.textContent = tr("加载失败，请重试","Could not load results"); return; }
    body.innerHTML = summary(data.usage) + `<div class="tabs">${[10,30,100].map(n =>
      `<button data-count="${n}" aria-pressed="${n===count}">${n} ${tr("场","races")}</button>`).join("")}</div>
      <p>${tr("本桌已结束的比赛。历史赛果不影响下一场。","Completed races at this table. Past outcomes do not affect the next race.")}</p>` +
      (data.rows.map(row => `<article class="score">
        <header>#${row.round} ${badges(row.code)} <b>${row.odds}×</b> · ${row.chance.toFixed(2)}%
        <button data-replay="${row.code}">▷ ${tr("慢放","Replay")}</button></header>
        ${row.bet ? `<div>${pairs(row.bets)}</div><p>${tr("投入","Stake")} ${row.bet} · ${tr("返还","Return")} ${row.won}
        · <b>${tr("净额","Net")} ${net(row)}</b></p>` : ""}
      </article>`).join("") || tr("暂无赛果","No results yet"));
    body.querySelectorAll("[data-count]").forEach(b => b.onclick = () => history(Number(b.dataset.count)));
    body.querySelectorAll("[data-replay]").forEach(b => b.onclick = () => replay(b.dataset.replay,count));
  }
  function replay(code,count) {
    show(tr("冲线回放","Finish replay")+" · "+code, `
      <video controls muted playsinline preload="metadata" poster="assets/races/${code}-end.png" src="assets/races/${code}.mp4"></video>
      <p>0.5× · ${tr("当前比赛照常进行","Live race continues")}</p>
      <button id="history-back">${tr("返回赛果","Back to results")}</button>`);
    const video = body.querySelector("video");
    video.onloadedmetadata = () => {
      video.currentTime = Math.max(0,video.duration-4);
      video.playbackRate = 0.5;
      video.play().catch(()=>{});
    };
    $("history-back").onclick = () => history(count);
  }
  $("results-open").onclick = () => {
    if (!state) return;
    if (!betSum(seat().bets) || state.phase==="result") return history();
    show(tr("本场选择","My picks"),Object.entries(seat().bets).map(([code,n]) =>
      `<article class="score">${badges(code)} · ${tr("投入","Stake")} ${n} · ${state.board.find(c=>c.code===code).odds}×</article>`).join("") +
      `<button id="history-all">${tr("历史赛果与回放","Results & replay")}</button>`);
    $("history-all").onclick = () => history();
  };
  function practice(step=1) {
    const steps = [
      tr("6 匹马中，选出前两名，不分先后。试着选一组。","Pick two of six horses to finish first and second, in either order."),
      tr("示例赔率为 3 倍。投入 5 枚练习币，选中返还 15 枚，含本金。实际概率请查看本场规则。","At 3×, a 5 practice coin stake returns 15 including stake if correct. Check live chances in Rules."),
      tr("示例冲线顺序为 3 号、1 号。","Sample finish order is 3, then 1.")
    ];
    show(tr("免费练习","Practice")+" · "+step+"/3", `<p>${steps[step-1]}</p>
      <p>${tr("仅作演示，不扣账户金币。","Demo only. No account coins spent.")}</p>
      <div class="tabs">${step===1 ? ["1-3","2-5","4-6"].map(c=>`<button data-demo="${c}">${badges(c)}</button>`).join("") :
      badges(demoCode)}</div>
      ${step===3 ? `<img alt="1-3" src="assets/races/1-3-end.png"><p>${tr("投入 5 · 返还","Stake 5 · Return")} ${demoCode==="1-3"?15:0} · ${tr("净额","Net")} ${demoCode==="1-3"?"+10":"-5"}</p>` : ""}
      <button id="demo-next">${step===2?tr("查看示例赛果","Show sample result"):tr("退出练习","Exit practice")}</button>`);
    body.querySelectorAll("[data-demo]").forEach(b => b.onclick = () => { demoCode = b.dataset.demo; practice(2); });
    $("demo-next").onclick = () => step===2 ? practice(3) : panel.close();
  }
  let demoCode;
  function dismissIntro() {
    localStorage.setItem("race-intro","done");
    $("intro").hidden = true;
  }
  $("intro-skip").onclick = dismissIntro;
  $("intro-start").onclick = $("practice").onclick = () => { dismissIntro(); practice(); };
  $("play-menu").onclick = () => {
    show(tr("游戏菜单","Game menu"), `<div class="tabs">
      <button id="learn">${tr("免费练习","Practice")}</button>
      <button id="guide-link" ${$("guide-btn").hidden?"hidden":""}>${t("guide")}</button>
      <button id="rules-link">${t("rules")}</button>
      <a target="_blank" rel="noopener noreferrer" href="${document.querySelector(".tg-btn").href}">${t("joinTg")}</a>
      </div><button id="my-history">${tr("赛果与回放","Results & replay")}</button>
      <label>${tr("音量","Volume")}<input type="range" min="0" max="100" id="volume" value="${Math.round(volume()*100)}"></label>
      <button id="toggle-sound"></button>
      <label>${tr("休息提醒（分钟）","Break reminder (minutes)")}<select id="reminder">
      ${[0,15,30,60].map(n=>`<option value="${n}" ${n===reminder?"selected":""}>${n||tr("关闭","Off")}</option>`).join("")}</select></label>
      <div id="limits"></div>`);
    $("learn").onclick = $("intro-start").onclick;
    $("my-history").onclick = () => history();
    for (const name of ["guide","rules"]) $(name+"-link").onclick = () => {panel.close(); $(name+"-btn").click();};
    $("volume").oninput = e => { localStorage.setItem("race-volume",e.target.value/100); mix(); };
    const muteLabel = () => $("toggle-sound").textContent = soundOn ? tr("静音","Mute") : tr("开启声音","Unmute");
    muteLabel();
    $("toggle-sound").onclick = () => { $("menu-sound").click(); muteLabel(); };
    $("reminder").onchange = e => {
      reminder = Number(e.target.value);
      localStorage.setItem("race-reminder",reminder);
      reminderAt = Date.now();
    };
    if (clientToken()) loadLimits();
  };
  async function loadLimits() {
    const token = clientToken(), box = $("limits");
    const data = await fetchRows(5);
    if (!box.isConnected || token!==clientToken() || !data.usage) return;
    const u = data.usage;
    box.innerHTML = `<form id="limit-form">
      <div id="usage"></div>
      <label>${tr("每日投入上限（0 为不限）","Daily stake limit (0 for unlimited)")}
        <input type="number" min="0" max="100000000" required value="${u.daily}" id="daily"></label>
      <label>${tr("暂停下注（生效后无法提前结束）","Pause betting (cannot end early)")}
        <select id="pause-time"><option value="0">${tr("保持现状","No change")}</option><option value="15">15 min</option><option value="60">1 h</option><option value="1440">24 h</option></select></label>
      <p>${tr("暂停不影响已有下注。封盘前仍可撤回。","Existing stakes remain. You can undo them before close.")}</p>
      <button class="auth-solid">${tr("保存设置","Save settings")}</button> <span role="status" id="saved"></span></form>`;
    function update(info) {
      $("usage").innerHTML = summary(info) + (info.remaining ? tr("暂停剩余","Pause remaining")+" "+Math.ceil(info.remaining/60)+" min" : "");
    }
    update(u);
    $("limit-form").onsubmit = async e => {
      e.preventDefault();
      if (token!==clientToken()) return;
      const submit = e.target.querySelector("button");
      submit.disabled = true;
      const info = await authPost("/api/limits",{token,daily:Number($("daily").value), minutes:Number($("pause-time").value)});
      if (!box.isConnected) return;
      submit.disabled = false;
      $("saved").textContent = info.ok ? tr("已保存","Saved") : tr("保存失败","Save failed");
      if (info.ok) { update(info); $("pause-time").value = "0"; }
    };
  }
  setInterval(()=>{
    if (!reminder || document.hidden || panel.open || Date.now()-reminderAt<reminder*60000) return;
    reminderAt = Date.now();
    $("break-note").hidden = false;
    $("break-note").textContent = tr("已在页面停留 "+reminder+" 分钟，休息一下吧。","Here for "+reminder+" minutes. Time for a break.")+" ×";
  },10000);
  $("break-note").onclick = () => $("break-note").hidden = true;
  return {labels,render,volume};
})();

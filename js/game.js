const ROW_SIZES = [5, 4, 3, 2, 1];
const TEXT = {
  en: {
    eyebrow: "JP / QUINELLA", title: "HORSE RACING", login: "LOGIN", register: "REGISTER",
    name: "NAME", password: "PASSWORD", noAccount: "If you don't have an account",
    haveAccount: "Already have an account", cancel: "CANCEL", save: "SAVE",
    clear: "CLEAR ALL", next: "NEXT", claim: "Claim 500", coins: "COINS:",
    nickname: "NICKNAME", avatar: "AVATAR", email: "EMAIL", mailCode: "CODE", sendCode: "SEND CODE", bindMail: "BIND", stake: "BET SIZE",
    changePassword: "CHANGE PASSWORD", currentPassword: "CURRENT PASSWORD", newPassword: "NEW PASSWORD", confirmPassword: "CONFIRM",
    remember: "Remember username",
    logout: "LOG OUT", language: "LANGUAGE", sound: "SOUND", joinTg: "JOIN", guide: "GUIDE",
    deposit: "DEPOSIT", withdraw: "WITHDRAW", invite: "INVITE FRIENDS", checkin: "DAILY CHECK-IN", rules: "RULES", close: "CLOSE",
    inviteCode: "INVITE CODE (OPTIONAL)", inviteBlank: "Leave blank if you have no code",
    inviteText: "Your account name is your invite code. Invite up to 3 friends per account. Earn 200 coins each time a friend registers with your code.",
    copy: "COPY", copied: "Copied", checkinText: "Check in once a day for 100 coins.",
    checkinDone: "CHECKED IN TODAY", checkinBtn: "CHECK IN", perTap: "COINS PER TAP",
    stakeHint: "Bet size: 1–300",
    last10: "MY LAST 10 RACES", roundCol: "RACE", horses: "HORSES", odds: "ODDS", bet: "BET", won: "WON",
    oddsMark: "— ODDS", betMark: "— BET", place: "Place your bets",
    registerReward: "Register to bet. New accounts get 500 coins.",
    loginToBet: "Log in to bet.",
    winnerLine: "Winner {code} at {odds}x",
    settleLine: "Stake {bet} · Return {won} · Net {net}",
    noBetRound: "No bet this race",
    wonAmount: "Won {n}",
    secLeft: "SEC",
    tapToBet: "Tap a cell to bet {n} coins each time.",
    closingSoon: "Betting closes in {n} seconds.",
    closingSoonOne: "Betting closes in 1 second.",
    raceRunning: "Betting closed. Watch the race.",
    nextSoon: "Next race starts in a few seconds.",
    playHint: "Each cell is two horses, either order. Smaller number first, such as 1-6.",
    tapHint: "Each tap adds {n} coins. One cell holds at most {cap}.",
    checkinQuick: "CHECK IN +100",
    checkinRemind: "Daily check-in gives 100 coins.",
    nameHint: "Name: 3 to 16 letters or numbers.",
    passwordHint: "Password: 4 to 32 characters.",
    loginHint: "Bind an email after login if you want to recover this account.",
    clearHint: "Clear all bets this race",
    needCoins: "Not enough coins. Check in or deposit from the account menu.",
    bannerWon: "{name} won {n}", someone: "Someone",
    phaseBet: "Bet", phaseRace: "Running", phaseResult: "Result",
    race: "Race {n}",
    table: "Table {n}",
    kicked: "This account was signed in somewhere else.",
    mailSent: "Code sent. The mail may land in spam. Check the spam folder.",
    mailPreview: "No mail server on this machine. Your code is {n}",
    amount: "AMOUNT", payMethod: "PAY WITH",
    payTip: "1 yuan = 10 coins. Alipay works most often. Coins arrive after the payment succeeds.",
    coinsOut: "COINS", tronAddress: "TRON ADDRESS", saveAddress: "Save this address",
    uploadQr: "UPLOAD QR",
    qrRead: "Tron address filled in from the QR code.",
    withdrawTip: "USDT on TRON only. You have {n} coins. More than 10000 coins. 1 yuan = 10 coins, 1 USDT = 7 yuan. Arrives within 24 hours.",
    withdrawDone: "Submitted. {n} USDT will arrive within 24 hours.",
    payOpened: "Payment page opened. Coins arrive after it succeeds. If the jump fails, refresh the home page.",
    usdtLine: "Send {n} USDT on TRON (TRC20). Coins arrive after the transfer is confirmed.",
    mailNeed: "Only a bound email can recover the account and password. The mail may land in spam. Check the spam folder.",
    forgot: "Forgot account or password", recover: "RECOVER", recoverSend: "SEND",
    backLogin: "BACK TO LOGIN",
    recoverHint: "Enter the bound email. The account and a new password will be sent there. The mail may land in spam. Check the spam folder.",
    recoverSent: "Sent. The old password is now the new one in that mail. The mail may land in spam. Check the spam folder.",
    recoverPreview: "No mail server on this machine. Account {name}, new password {password}",
    rulesTitle: "HOW TO PLAY",
    rulesPlay: "Six horses. You bet a quinella: two horses, either order. The cell shows the smaller number first, such as 1-6.",
    rulesDraw: "Each race has 15 cells and 15 fixed odds, one odds on each cell. The places are shuffled every race. After betting closes, one of {total} tickets is drawn. The cell showing that odds wins. The chance belongs to the odds, not to a fixed pair of horses.",
    rulesPay: "A hit pays the coins on that cell times the odds. A miss pays 0 on that cell. One cell holds at most {cap} coins.",
    rulesHeadOdds: "ODDS", rulesHeadTickets: "TICKETS", rulesHeadChance: "CHANCE",
  },
  zh: {
    eyebrow: "JP / 连赢", title: "赛马", login: "登录", register: "注册",
    name: "名字", password: "密码", noAccount: "如果没有账号",
    haveAccount: "已有账号", cancel: "取消", save: "保存",
    clear: "全部撤回", next: "下一场", claim: "领取 500", coins: "金币:",
    nickname: "昵称", avatar: "头像", email: "邮箱", mailCode: "验证码", sendCode: "发送验证码", bindMail: "绑定", stake: "单次下注",
    changePassword: "修改密码", currentPassword: "当前密码", newPassword: "新密码", confirmPassword: "再输入一次",
    remember: "记住用户名",
    logout: "登出", language: "语言", sound: "音效", joinTg: "加入TG群", guide: "游戏指导",
    deposit: "充值", withdraw: "提现", invite: "邀请好友", checkin: "每日签到", rules: "玩法规则", close: "关闭",
    inviteCode: "邀请码（选填）", inviteBlank: "没有邀请码可以不填",
    inviteText: "邀请码就是你的账号。每个账号累计最多邀请 3 人，每位好友使用邀请码注册成功后，你立即获得 200 金币。",
    copy: "复制", copied: "已复制", checkinText: "每天签到一次，领取 100 金币。",
    checkinDone: "今日已签到", checkinBtn: "签到", perTap: "每次金币",
    stakeHint: "单次下注设置：1～300",
    last10: "近 10 场", roundCol: "场次", horses: "马号", odds: "赔率", bet: "下注", won: "赢得",
    oddsMark: "— 赔率", betMark: "— 下注", place: "请下注",
    registerReward: "注册后可下注，新账号送 500 金币。",
    loginToBet: "登录后才能下注。",
    winnerLine: "赛果 {code} · {odds} 倍",
    settleLine: "投入 {bet} · 返还 {won} · 净额 {net}",
    noBetRound: "本场没有下注",
    wonAmount: "赢得 {n}",
    secLeft: "秒",
    tapToBet: "点格子下注，每次 {n} 金币。",
    closingSoon: "还有 {n} 秒封盘。",
    closingSoonOne: "还有 1 秒封盘。",
    raceRunning: "已经封盘，请看比赛。",
    nextSoon: "几秒后开始下一场。",
    playHint: "每格是两匹马，不分先后。小号在前，例如 1-6。",
    tapHint: "每点一次加 {n} 金币。一格最多 {cap}。",
    checkinQuick: "签到 +100",
    checkinRemind: "每日签到可领 100 金币。",
    nameHint: "名字用 3 到 16 位字母或数字。",
    passwordHint: "密码用 4 到 32 位。",
    loginHint: "登录后绑定邮箱，以后才能找回账号。",
    clearHint: "撤回本场全部下注",
    needCoins: "金币不够。可在账号菜单里签到或充值。",
    bannerWon: "{name} 赢得 {n}", someone: "有人",
    phaseBet: "下注", phaseRace: "开跑", phaseResult: "结算",
    race: "第 {n} 场",
    table: "{n}号桌",
    kicked: "用户账号已在别处登录",
    mailSent: "验证码已发出。邮件有可能发到垃圾邮箱，请到垃圾邮箱里找。",
    mailPreview: "本机还没配发信，验证码是 {n}",
    amount: "金额", payMethod: "支付方式",
    payTip: "1 元 = 10 金币。优先用支付宝，成功率更高。支付成功后金币到账。",
    coinsOut: "金币", tronAddress: "波场地址", saveAddress: "自动保存地址",
    uploadQr: "上传二维码",
    qrRead: "已从二维码识别出波场地址。",
    withdrawTip: "只能提到波场地址的 USDT。当前实际金币 {n}。金币要大于 10000，1 元 = 10 金币，1 U = 7 元，24 小时内到账。",
    withdrawDone: "已提交。{n} USDT 将在 24 小时内到账。",
    payOpened: "已打开支付页。支付成功后金币到账。如果没跳转，回到主页刷新。",
    usdtLine: "请用波场 TRC20 转 {n} USDT。到账确认后金币才会加上。",
    mailNeed: "只有绑定了邮箱，才能找回账号和密码。邮件有可能发到垃圾邮箱，请到垃圾邮箱里找。",
    forgot: "忘记账号或密码", recover: "找回账号", recoverSend: "发送",
    backLogin: "返回登录",
    recoverHint: "填写绑定的邮箱。账号和新密码会发到这个邮箱。邮件有可能发到垃圾邮箱，请到垃圾邮箱里找。",
    recoverSent: "已发到邮箱。原来的密码已换成信里的新密码。邮件有可能发到垃圾邮箱，请到垃圾邮箱里找。",
    recoverPreview: "本机还没配发信。账号 {name}，新密码 {password}",
    rulesTitle: "玩法规则",
    rulesPlay: "六匹马。买的是两匹马的连赢，不分先后。格子上小号在前，例如 1-6。",
    rulesDraw: "每局 15 个格子，15 个固定倍率各放一格，位置每局打乱。封盘后从 {total} 张签里抽一张，抽出的倍率所在的那一格获胜。概率跟的是倍率，不是固定马号。",
    rulesPay: "押中：这一格的下注金币 × 倍率。没押中：这一注赢得是 0。一格最多 {cap} 金币。",
    rulesHeadOdds: "倍率", rulesHeadTickets: "张数", rulesHeadChance: "概率",
  },
};
const MESSAGES = {
  "Daily stake limit reached": "已达到今日投入上限",
  "Play is paused": "暂停期间无法下注",
  "Stake changed": "下注记录已更新，请核对后再操作",
  "Use 3 to 16 letters or numbers": "请用 3 到 16 位字母或数字",
  "Use 4 to 32 characters": "密码请用 4 到 32 位",
  "That name is taken": "这个名字已被占用",
  "Name or password is wrong": "名字或密码不对",
  "Current password is wrong": "当前密码不对",
  "The two passwords do not match": "两次输入的新密码不一样",
  "This account is blocked": "这个账号已停用",
  "Use 1 to 16 characters": "昵称请用 1 到 16 位，不要空格",
  "Pick an avatar": "请选一个头像",
  "Pick an amount": "请选择充值金额",
  "Pick a pay method": "请选择支付方式",
  "Card payment is not configured": "微信和支付宝还没配置",
  "USDT address is not configured": "波场 USDT 收款地址还没配置",
  "Could not start payment": "支付没发起",
  "More than 10000 coins": "提现要大于 10000 金币",
  "Enter a Tron address": "请填写正确的波场钱包地址",
  "Could not read the QR code": "没有识别出波场地址",
  "Enter a real email": "请填写有效邮箱",
  "This email is already bound": "这个邮箱已经绑好了",
  "That email is already used": "这个邮箱已经绑定过了",
  "Wait a minute before sending again": "刚刚发过，请稍等一分钟",
  "Could not send the email": "邮件没发出去",
  "That code is wrong": "验证码不对",
  "Send a code first": "请先发送验证码",
  "That code expired": "验证码已过期",
  "That email is not bound": "这个邮箱还没绑定账号",
  "Bet 1 to 300 coins": "单次下注请填 1 到 300",
  "Enter a coin amount": "请填写金币数量",
  "Not enough coins": "金币数量不足",
  "Not enough coins. Check in or deposit from the account menu.": "金币不够。可在账号菜单里签到或充值。",
  "Log in again": "请重新登录",
  "That action is not allowed": "这个操作不行",
  "Betting is closed": "已经封盘",
  "This table waits for the countdown": "这桌要等倒计时结束才开跑",
  "This race is still on": "这局还没结束",
  "That bet is not allowed": "这个下注不行",
  "1000 coins max on one cell": "一格最多 1000",
  "Can't claim now": "现在不能领取",
  "That invite code is wrong": "邀请码不对",
  "This code has reached its 3-person limit. Remove it or use another code.": "该邀请码已满 3 人，请清空邀请码或换一个再注册。",
  "Already checked in today": "今天已经签过了",
  "Checked in! +100 coins": "签到成功，+100 金币",
  "Try again": "请再试一次",
};
let lang = (localStorage.getItem("horse-lang") || navigator.language.split("-")[0]) === "zh" ? "zh" : "en";
let soundOn = localStorage.getItem("horse-sound") !== "off";

function t(key) {
  return (TEXT[lang] && TEXT[lang][key]) || TEXT.en[key] || key;
}

function say(text) {
  if (!text) return "";
  if (lang === "zh") return MESSAGES[text] || text;
  const english = Object.keys(MESSAGES).find((key) => MESSAGES[key] === text);
  return english || text;
}

function fill(key, value) {
  return t(key).replace("{n}", value);
}

function cellCap() {
  return Number(state && state.cellCap) || 1000;
}

const boardEl = document.querySelector("#board");
const filmEl = document.querySelector("#film");
const stillEl = document.querySelector("#film-still");
const gallop = new Audio("assets/races/run.mp3");
const warn = new Audio("assets/races/warn.wav");
warn.preload = "auto";
warn.volume = 0.8;
let warnSecond = -1;
const coinHit = new Audio("assets/races/coin-hit.wav");
coinHit.preload = "auto";
const betDing = new Audio("assets/races/bet-ding.wav");
betDing.preload = "auto";
let coinHitTimers = [];
const WIN_SOUND_NAMES = ["clap1", "clap2", "flowers1", "flowers2", "coins1", "coins2", "medal1", "medal2", "burst1", "burst2", "fireworks", "fireworksB"];
const winSounds = Object.fromEntries(WIN_SOUND_NAMES.map((name) => {
  const audio = new Audio(`assets/races/${name}.wav`);
  audio.preload = "auto";
  return [name, audio];
}));

function stopWinSounds() {
  WIN_SOUND_NAMES.forEach((name) => {
    const audio = winSounds[name];
    audio.pause();
    try { audio.currentTime = 0; } catch (error) {}
  });
}

function stopWarn() {
  warnSecond = -1;
  warn.pause();
  try { warn.currentTime = 0; } catch (error) {}
}

function playWarnTick(seconds) {
  if (warnSecond === seconds) return;
  warnSecond = seconds;
  try { warn.currentTime = 0; } catch (error) {}
  warn.play().catch(() => {});
}

function unlockWinSounds() {
  const audio = winSounds.fireworks;
  audio.play().then(() => {
    audio.pause();
    audio.currentTime = 0;
  }).catch(() => {});
  coinHit.play().then(() => {
    coinHit.pause();
    coinHit.currentTime = 0;
  }).catch(() => {});
  betDing.play().then(() => {
    betDing.pause();
    betDing.currentTime = 0;
  }).catch(() => {});
  warn.play().then(() => {
    warn.pause();
    warn.currentTime = 0;
  }).catch(() => {});
}

const betDings = [0, 1, 2, 3].map(() => {
  const audio = betDing.cloneNode();
  audio.volume = 0.8;
  return audio;
});
let betDingAt = 0;

function playBetDing() {
  if (!soundOn) return;
  const audio = betDings[betDingAt % betDings.length];
  betDingAt += 1;
  audio.currentTime = 0;
  audio.play().catch(() => {});
}

function clearCoinHits() {
  coinHitTimers.forEach((id) => window.clearTimeout(id));
  coinHitTimers = [];
}

function playCoinHit() {
  if (!soundOn) return;
  const audio = new Audio(coinHit.src);
  audio.volume = 0.9 * playerUI.volume();
  audio.playbackRate = 0.92 + Math.random() * 0.16;
  audio.play().catch(() => {});
}
const finishEl = document.querySelector("#finish-win");
const calloutEl = document.querySelector("#callout");
const noteEl = document.querySelector("#note");

let note = "";
let state = null;
let audioRound = 0;
let winRound = 0;
let flashRound = 0;

let stateGen = 0;
let lastSig = "";


function seat() {
  return state.seats[0];
}

function purseCoins() {
  if (state && state.seats && state.seats[0] && Number.isFinite(Number(seat().medals))) {
    return Math.max(0, Number(seat().medals) || 0);
  }
  return Math.max(0, Number(profile && profile.coins) || 0);
}

function clientToken() {
  return localStorage.getItem("horse-token") || sessionStorage.getItem("horse-token") || "";
}

function keepToken(token) {
  const value = String(token || "");
  if (!value) {
    authGen++;
    document.querySelector("#ledger").close();
    document.querySelector("#ledger-body").replaceChildren();
    document.querySelector("#player-panel").close();
    document.querySelector("#feedback").close();
    document.querySelector("#feedback-text").value = "";
    localStorage.removeItem("horse-token");
    sessionStorage.removeItem("horse-token");
    return;
  }
  localStorage.setItem("horse-token", value);
  sessionStorage.setItem("horse-token", value);
}

function rememberUser(name) {
  const value = String(name || "").trim();
  if (value) localStorage.setItem("horse-known", value);
}

function unregisteredGuest() {
  return !clientToken() && !localStorage.getItem("horse-known");
}

function loggedIn() {
  return Boolean(clientToken()) || !document.querySelector("#auth-user").hidden;
}

const feedbackDialog = document.querySelector("#feedback");
const feedbackText = document.querySelector("#feedback-text");
const feedbackSend = document.querySelector("#feedback-send");
const feedbackMore = document.querySelector("#feedback-more");
const feedbackList = document.querySelector("#feedback-list");
const feedbackMessage = document.querySelector("#feedback-message");
let feedbackVersion = 0;
let feedbackCursor = null;

function countFeedback() {
  document.querySelector("#feedback-count").textContent = feedbackText.value.length + " / 1000";
  feedbackSend.disabled = !feedbackText.value.trim() || feedbackDialog.hasAttribute("aria-busy");
}

function openFeedback() {
  const zh = lang === "zh";
  document.querySelector("#feedback-title").textContent = zh ? "意见箱" : "Feedback";
  document.querySelector("#feedback-info").textContent = zh
    ? "每条意见被采纳后，系统将自动发放 50 金币。请勿填写密码或支付信息。"
    : "Each accepted suggestion earns 50 coins. Leave out passwords and payment details.";
  document.querySelector("#feedback-mine").textContent = zh ? "我的意见" : "My suggestions";
  document.querySelector("#feedback-close").setAttribute("aria-label", t("close"));
  feedbackText.placeholder = zh ? "你希望我们改进什么？" : "What could we improve?";
  feedbackSend.textContent = zh ? "提交意见" : "Send feedback";
  feedbackMore.textContent = zh ? "查看更多" : "Show more";
  feedbackMore.hidden = true;
  feedbackList.replaceChildren();
  feedbackDialog.showModal();
  feedbackText.focus();
  loadFeedback();
}

async function loadFeedback(action = "list", before = null) {
  const version = ++feedbackVersion;
  const token = clientToken();
  const zh = lang === "zh";
  const sending = action === "submit";
  feedbackDialog.setAttribute("aria-busy", "true");
  feedbackMore.disabled = true;
  feedbackText.readOnly = sending;
  countFeedback();
  feedbackMessage.textContent = zh ? "处理中…" : "Please wait…";
  const data = await authPost("/api/feedback", { token, action, before,
    content: sending ? feedbackText.value.trim() : undefined });
  if (version !== feedbackVersion) return;
  feedbackDialog.removeAttribute("aria-busy");
  feedbackMore.disabled = false;
  feedbackText.readOnly = false;
  countFeedback();
  if (!feedbackDialog.open || token !== clientToken()) return;
  if (!data.ok) {
    feedbackMessage.textContent = zh ? "操作失败，请检查登录状态和网络后重试。" : "Check your login and connection and try again.";
    return;
  }
  feedbackMessage.textContent = !sending ? "" : data.duplicate
    ? (zh ? "这条意见已提交，无需重复提交。" : "You already submitted this suggestion.")
    : (zh ? "提交成功，等待审核。" : "Sent for review.");
  if (sending) feedbackText.value = "";
  countFeedback();
  if (!before) feedbackList.replaceChildren();
  const labels = zh ? {pending:"待审核", accepted:"已采纳", declined:"未采纳"}
    : {pending:"Pending", accepted:"Accepted", declined:"Declined"};
  for (const row of data.rows) {
    const item = document.createElement("article");
    const header = document.createElement("small");
    const status = document.createElement("strong");
    status.className = row.status;
    status.textContent = labels[row.status] + (row.reward ? " +" + row.reward + (zh ? " 金币" : " coins") : "");
    header.textContent = "#" + row.id + " · " + new Date(row.created * 1000).toLocaleDateString(zh ? "zh-CN" : "en-GB");
    header.append(status);
    const message = document.createElement("p");
    message.textContent = row.content;
    item.append(header, message);
    feedbackList.append(item);
    feedbackCursor = row.id;
  }
  if (!feedbackList.childElementCount) feedbackList.textContent = zh ? "暂无意见" : "No suggestions yet";
  feedbackMore.hidden = !data.more;
}

feedbackText.addEventListener("input", countFeedback);
feedbackMore.addEventListener("click", () => loadFeedback("list", feedbackCursor));
document.querySelector("#feedback-form").addEventListener("submit", event => {
  event.preventDefault();
  if (!feedbackSend.disabled) loadFeedback("submit");
});

async function openLedger(before) {
  const dialog = document.querySelector("#ledger");
  const box = document.querySelector("#ledger-body");
  const zh = lang === "zh";
  const token = clientToken();
  document.querySelector("#ledger-title").textContent = zh ? "金币流水" : "Coin history";
  const page = String((Number(box.dataset.page) || 0) + 1);
  box.dataset.page = page;
  if (!before) {
    box.textContent = zh ? "正在同步…" : "Syncing…";
    dialog.showModal();
  }
  const data = await authPost("/api/ledger", {token, before});
  if (!dialog.open || clientToken() !== token || box.dataset.page !== page) return;
  if (!data.ok) { box.textContent = say(data.message || "Try again"); return; }
  const names = {bet:"下注", refund:"退注", win:"派彩", start:"注册", checkin:"签到", invite:"邀请",
    admin:"调整",deposit:"充值",withdraw:"提现",payout_refund:"退回",refill:"补币"};
  if (!before) box.textContent = "";
  const entries = data.rows.map(row => {
    const kind = row.kind === "feedback" ? (zh ? "意见采纳奖励" : "Feedback reward")
      : zh ? names[row.kind] || row.kind : row.kind;
    const stamp = new Date(row.time * 1000).toLocaleString(zh ? "zh-CN" : "en-GB");
    return `<div class="entry"><div>${escapeHtml(kind)} ${row.race ? "#" + escapeHtml(row.race) : ""}
      <small>${stamp}</small></div><div>${signedCoins(row.delta)}
      <small>${zh ? "余额" : "Balance"} ${row.balance}</small></div></div>`;
  }).join("") || (zh ? "暂无记录" : "No transactions");
  box.insertAdjacentHTML("beforeend", entries);
  if (data.more) {
    const more = document.createElement("button");
    more.className = "auth-ghost";
    more.textContent = zh ? "加载更早记录" : "Load older records";
    more.onclick = () => { more.remove(); openLedger(data.rows.at(-1).id); };
    box.append(more);
  }
}

function paintGuideButton() {
  const button = document.querySelector("#guide-btn");
  if (!button) return;
  button.hidden = false;
}

function paintGuestEntry() {
  const button = document.querySelector("#login");
  if (!button) return;
  const register = unregisteredGuest();
  const key = register ? "register" : "login";
  button.dataset.mode = key;
  const label = button.querySelector("[data-i18n]");
  if (label) {
    label.dataset.i18n = key;
    label.textContent = t(key);
  }
  const registerIcon = button.querySelector(".icon-register");
  const loginIcon = button.querySelector(".icon-login");
  if (registerIcon) registerIcon.hidden = !register;
  if (loginIcon) loginIcon.hidden = register;
  paintGuideButton();
}

function clientId() {
  let id = sessionStorage.getItem("horse-client");
  if (!id) {
    const raw = window.crypto && crypto.randomUUID ? crypto.randomUUID() : (Date.now().toString(16) + Math.random().toString(16).slice(2));
    id = raw.replace(/-/g, "");
    sessionStorage.setItem("horse-client", id);
  }
  return id;
}

function betSum(bets) {
  return Object.keys(bets || {}).reduce((sum, code) => sum + (Number(bets[code]) || 0), 0);
}

let submitting = false;
let failures = 0;
let deadline = 0;

function connection(ok) {
  failures = ok ? 0 : failures + 1;
  const el = document.querySelector("#network");
  el.hidden = ok;
  el.textContent = lang === "zh" ? "连接中断，正在同步… 请核对注单" : "Reconnecting… Check your slip before retrying.";
}

async function post(url, body) {
  if (submitting || failures || !state || state.phase !== "bet" || performance.now() >= deadline) return;
  submitting = true;
  const token = clientToken();
  const auth = authGen;
  stateGen++;
  boardEl.setAttribute("aria-busy", "true");
  try {
    const response = await fetch(url, {
      method: "POST", signal: AbortSignal.timeout(8000),
      headers: { "Content-Type": "application/json", "X-Token": token, "X-Client": clientId() },
      body: JSON.stringify({ ...body, token, round: state.round, request: crypto.randomUUID() })
    });
    const payload = await response.json();
    if (auth !== authGen || kickAside(payload, token)) return;
    note = payload.message || "";
    apply(payload.state);
    if (payload.ok && url === "/api/bet") playBetDing();
  } catch {
    connection(false);
  } finally {
    boardEl.removeAttribute("aria-busy");
    submitting = false;
    stateGen++;
    refresh();
  }
}

function apply(next) {
  deadline = performance.now() + next.remain * 1000;
  const previous = state;
  if (previous && (previous.round !== next.round || previous.phase !== next.phase)) note = "";
  next.recent = (next.recent || []).map(row => ({ ...row, id: `${next.table}-${row.round}` }));
  state = next;
  if (!rulesMask.hidden && previous?.round !== state.round) paintRules();
  if (next.phase === "bet" || (next.phase === "race" && Number(next.remain) > 0.35)) {
    leftFinishRound = 0;
    if (next.phase === "bet") window.clearTimeout(leaveTimer);
  } else if (next.phase === "result" && leftFinishRound !== next.round) {
    scheduleLeave(Math.max(0, Number(next.remain) || 0) * 1000);
  }
  syncFilm();
  showFinish();
  const sig = JSON.stringify([next.phase, next.round, next.board, next.seats, next.winner, next.lines, next.recent, next.feed, note]);
  if (sig !== lastSig) {
    lastSig = sig;
    render();
  }
  paintTimer();
  if (previous && previous.phase !== "race" && next.phase === "race") {
    audioRound = next.round;
    if (soundOn) {
      gallop.currentTime = 0;
      gallop.play().catch(() => {});
    }
    if (myWinAmount() > 0 && flashRound !== next.round) {
      flashRound = next.round;
      playFlash();
    }
  }
  if (next.phase !== "race" || !soundOn || atFinish()) gallop.pause();
}

function myWinAmount() {
  if (!state || !state.winner) return 0;
  const staked = seat().bets[state.winner.code] || 0;
  return staked * state.winner.odds;
}

function atFinish() {
  if (!state || !state.winner) return false;
  const key = `${state.table || 1}:${state.round}:${state.winner.code}`;
  if (filmHold === key) return true;
  if (state.phase === "result") return true;
  return state.phase === "race" && state.remain <= 0.35;
}

function scheduleLeave(ms) {
  window.clearTimeout(leaveTimer);
  if (!state) return;
  const round = state.round;
  leaveTimer = window.setTimeout(() => {
    if (!state || state.round !== round || state.phase === "bet") return;
    leaveFinish();
  }, Math.max(0, ms));
}

function leaveFinish() {
  if (!state || state.phase === "bet" || leftFinishRound === state.round) return;
  if (state.phase === "race" && state.remain > 0.35 && filmHold !== filmKey()) return;
  leftFinishRound = state.round;
  filmHold = "";
  window.clearTimeout(filmTimer);
  stillEl.hidden = true;
  finishEl.hidden = true;
  finishEl.innerHTML = "";
  finishEl.classList.remove("flash");
  stopMovie();
  filmEl.onload = null;
  if (filmEl.dataset.file !== "gate.png") {
    filmEl.dataset.file = "gate.png";
    filmEl.src = "assets/races/gate.png";
  }
  render();
}

function pastFinish() {
  return !!(state && leftFinishRound === state.round && state.phase !== "bet");
}

function showFinish() {
  if (state && leftFinishRound === state.round) {
    finishEl.hidden = true;
    finishEl.innerHTML = "";
    finishEl.classList.remove("flash");
    return;
  }
  if (!atFinish()) {
    finishEl.hidden = true;
    finishEl.innerHTML = "";
    finishEl.classList.remove("flash");
    delete finishEl.dataset.round;
    return;
  }
  const mine = myWinAmount();
  finishEl.textContent = clientToken() && betSum(seat().bets) ? (lang === "zh" ? "净额 " : "Net ") + signedCoins(mine - betSum(seat().bets)) : `${state.winner.code} · ${state.winner.odds}`;
  if (finishEl.dataset.round !== String(state.round)) {
    finishEl.dataset.round = String(state.round);
    finishEl.classList.remove("flash");
    void finishEl.offsetWidth;
    finishEl.classList.add("flash");
  }
  finishEl.hidden = false;
  if (mine <= 0 || winRound === state.round) return;
  winRound = state.round;
  playWinFx(mine);
  gallop.pause();
}

const fxEl = document.querySelector("#fx");
const cheerEl = document.querySelector("#cheer");
let fxTimer = 0;

function playFlash() {
  window.clearTimeout(fxTimer);
  fxEl.className = "fx";
  fxEl.innerHTML = `<i class="wash"></i><i class="flare"></i><i class="ring"></i><i class="spark s1"></i><i class="spark s2"></i><i class="spark s3"></i><i class="spark s4"></i>`;
  fxEl.hidden = false;
  fxTimer = window.setTimeout(() => {
    fxEl.hidden = true;
    fxEl.className = "fx";
    fxEl.innerHTML = "";
  }, 1600);
}

const coinFlyEl = document.querySelector("#coin-fly");
let coinTimer = 0;
let shownCoins = null;
let coinGoal = null;
let coinHop = 1;
let coinTickTimer = 0;

function coinCount(amount) {
  if (amount >= 1000) return 18;
  if (amount >= 500) return 14;
  if (amount >= 200) return 11;
  if (amount >= 50) return 8;
  return 6;
}

function playCoinFly(amount) {
  const track = document.querySelector("#track").getBoundingClientRect();
  const target = (document.querySelector(".coin-mark") || document.querySelector("#coins")).getBoundingClientRect();
  const endX = target.left + target.width / 2;
  const endY = target.top + target.height / 2;
  const count = coinCount(amount);
  window.clearTimeout(coinTimer);
  clearCoinHits();
  const coins = [];
  for (let i = 0; i < count; i += 1) {
    const x = track.left + track.width * (0.26 + Math.random() * 0.48);
    const y = track.top + track.height * (0.38 + Math.random() * 0.34);
    const delay = (i / Math.max(count - 1, 1)) * 0.55;
    const sway = (Math.random() - 0.5) * 80;
    coins.push(`<i style="left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;--dx:${(endX - x).toFixed(1)}px;--dy:${(endY - y).toFixed(1)}px;--sway:${sway.toFixed(1)}px;--delay:${delay.toFixed(3)}s"></i>`);
  }
  coinFlyEl.innerHTML = coins.join("");
  coinFlyEl.hidden = false;
  if (soundOn) {
    coinHitTimers.push(window.setTimeout(playCoinHit, 1050));
    coinHitTimers.push(window.setTimeout(playCoinHit, 1600));
  }
  coinTimer = window.setTimeout(() => {
    coinFlyEl.hidden = true;
    coinFlyEl.innerHTML = "";
  }, 1880);
}

function bumpCoin() {
  const el = document.querySelector("#coins");
  el.classList.remove("tick");
  void el.offsetWidth;
  el.classList.add("tick");
}

function runCoinTick() {
  const el = document.querySelector("#coins");
  if (shownCoins >= coinGoal) {
    coinTickTimer = 0;
    shownCoins = coinGoal;
    el.textContent = String(shownCoins);
    return;
  }
  shownCoins = Math.min(coinGoal, shownCoins + coinHop);
  el.textContent = String(shownCoins);
  bumpCoin();
  coinTickTimer = shownCoins >= coinGoal ? 0 : window.setTimeout(runCoinTick, 110);
}

function paintCoins(next) {
  const el = document.querySelector("#coins");
  if (!clientToken()) {
    shownCoins = null;
    coinGoal = 0;
    el.textContent = "—";
    return;
  }
  const value = Math.max(0, Number(next) || 0);
  if (shownCoins === null) {
    shownCoins = value;
    coinGoal = value;
    el.textContent = String(value);
    return;
  }
  if (value === coinGoal) return;
  if (value < shownCoins) {
    window.clearTimeout(coinTickTimer);
    coinTickTimer = 0;
    coinGoal = value;
    shownCoins = value;
    el.textContent = String(value);
    bumpCoin();
    return;
  }
  coinGoal = value;
  const gap = coinGoal - shownCoins;
  const hops = Math.min(coinCount(gap), gap);
  coinHop = Math.max(1, Math.round(gap / hops));
  if (!coinTickTimer) runCoinTick();
}

function fireworkCount(amount) {
  if (amount >= 1000) return 18;
  if (amount >= 500) return 14;
  if (amount >= 200) return 10;
  if (amount >= 50) return 7;
  return 5;
}

function fireworkHtml(count) {
  const hues = [8, 42, 0, 28, 350, 45];
  const shells = [];
  for (let n = 0; n < count; n += 1) {
    const left = 8 + Math.random() * 84;
    const top = 8 + Math.random() * 58;
    const delay = (n / Math.max(count - 1, 1)) * 1.6;
    const life = Math.max(0.9, 2.9 - delay - 0.42);
    const hue = hues[n % hues.length];
    const sparks = [];
    for (let s = 0; s < 18; s += 1) {
      const angle = (Math.PI * 2 * s) / 18;
      const dist = 46 + (s % 2) * 28 + Math.random() * 10;
      const drop = 36 + Math.random() * 40;
      sparks.push(`<i style="--dx:${(Math.cos(angle) * dist).toFixed(1)}px;--dy:${(Math.sin(angle) * dist).toFixed(1)}px;--rot:${(angle * 180 / Math.PI + 90).toFixed(1)}deg;--drop:${drop.toFixed(1)}px"></i>`);
    }
    shells.push(`<span class="shell" style="left:${left.toFixed(1)}%;top:${top.toFixed(1)}%;--delay:${delay.toFixed(3)}s;--life:${life.toFixed(2)}s;--hue:${hue}"><em></em><s></s><b></b>${sparks.join("")}</span>`);
  }
  return shells.join("");
}

function playWinFx(amount) {
  const count = fireworkCount(amount);
  window.clearTimeout(fxTimer);
  fxEl.hidden = true;
  fxEl.className = "fx";
  fxEl.innerHTML = "";
  cheerEl.className = "cheer fire";
  cheerEl.innerHTML = fireworkHtml(count);
  cheerEl.hidden = false;
  fxTimer = window.setTimeout(() => {
    cheerEl.hidden = true;
    cheerEl.className = "cheer";
    cheerEl.innerHTML = "";
  }, 3000);
  playCoinFly(amount);
  if (!soundOn) return;
  stopWinSounds();
  winSounds.fireworks.currentTime = 0;
  winSounds.fireworks.playbackRate = 1;
  winSounds.fireworks.play().catch(() => {});
  winSounds.fireworksB.currentTime = 0;
  winSounds.fireworksB.playbackRate = 1;
  winSounds.fireworksB.play().catch(() => {});
}

const movie = document.querySelector("#movie");

function stopMovie() {
  if (movie.hidden) return;
  movie.hidden = true;
  movie.onerror = movie.onloadedmetadata = null;
  movie.pause();
  movie.removeAttribute("src");
  movie.load();
}

function playMovie(code, key) {
  const fallback = () => {
    if (movie.hidden || filmKey() !== key || state.phase !== "race") return;
    stopMovie();
    filmEl.src = `assets/races/${code}.gif`;
  };
  movie.hidden = false;
  movie.onerror = fallback;
  movie.onloadedmetadata = () => {
    if (filmKey() !== key) return;
    movie.currentTime = Math.max(0, movie.duration - (deadline - performance.now()) / 1000);
    movie.play().catch(fallback);
  };
  movie.src = `assets/races/${code}.mp4`;
}
let filmHold = "";
let filmTimer = 0;
let leaveTimer = 0;
let leftFinishRound = 0;

function filmKey() {
  const code = state && state.winner && state.winner.code;
  return `${(state && state.table) || 1}:${state && state.round}:${code || ""}`;
}

function holdFinish() {
  if (!state || !state.winner || state.phase === "bet") return;
  filmHold = filmKey();
  if (state.phase !== "result") scheduleLeave(4200);

  syncFilm();
  showFinish();
  renderRecent();
  paintBanner();
  playerUI.render();
  gallop.pause();
}

function endFile(code) {
  return `assets/races/${code}-end.png`;
}

function prepareStill(code) {
  const file = endFile(code);
  if (stillEl.dataset.file === file) return;
  stillEl.dataset.file = file;
  stillEl.dataset.ready = "";
  stillEl.onload = () => {
    if (stillEl.dataset.file !== file) return;
    stillEl.dataset.ready = "1";
    if (filmHold && filmHold === filmKey() && state && state.phase !== "bet") stillEl.hidden = false;
  };
  stillEl.src = file;
  if (stillEl.complete && stillEl.naturalWidth) stillEl.dataset.ready = "1";
}

function showStill(code) {
  prepareStill(code);
  if (stillEl.dataset.ready === "1" && stillEl.dataset.file === endFile(code)) stillEl.hidden = false;
}

let stillWarmTimer = 0;

function prepareStillLater(code, key) {
  window.clearTimeout(stillWarmTimer);
  stillWarmTimer = window.setTimeout(() => {
    if (!state || state.phase === "bet" || filmKey() !== key) return;
    prepareStill(code);
  }, 1500);
}

function syncFilm() {
  if (!state) return;
  const code = state.winner && state.winner.code;
  const key = filmKey();
  const racing = state.phase === "race" && state.remain > 0.35 && filmHold !== key;
  if (!racing && (state.phase === "bet" || leftFinishRound === state.round)) {
    stopMovie();
    filmHold = "";
    window.clearTimeout(filmTimer);
    stillEl.hidden = true;
    filmEl.onload = null;
    if (filmEl.dataset.file !== "gate.png") {
      filmEl.dataset.file = "gate.png";
      filmEl.dataset.play = "";
      filmEl.src = "assets/races/gate.png";
    }
    return;
  }
  const pinned = filmHold === key && code;
  if (!pinned && state.phase === "race" && code && state.remain > 0.35) {
    const file = `${code}.gif`;
    const play = `${state.round}:${file}`;
    if (filmEl.dataset.play === play) return;
    prepareStillLater(code, key);
    stillEl.hidden = true;
    filmEl.onload = null;
    filmEl.dataset.file = file;
    filmEl.dataset.play = play;
    playMovie(code, key);
    window.clearTimeout(filmTimer);
    const wait = Math.max(0, state.remain * 1000 - 200);
    filmTimer = window.setTimeout(() => {
      if (!state || state.phase === "bet" || filmKey() !== key) return;
      holdFinish();
    }, wait);
    return;
  }
  if (!code) return;
  filmHold = key;
  stopMovie();
  showStill(code);
}

function raceScore(next) {
  const bets = (next.seats && next.seats[0] && next.seats[0].bets) || {};
  let bet = 0;
  Object.keys(bets).forEach((code) => {
    bet += Number(bets[code]) || 0;
  });
  let won = (Number(bets[next.winner.code]) || 0) * (Number(next.winner.odds) || 0);
  const line = (next.lines || []).find((row) => row && Number(row.id) === 1);
  if (line) {
    bet = Math.max(bet, Number(line.staked) || 0);
    won = Math.max(won, Number(line.won) || 0);
  }
  return { bet, won };
}

function recentRound(row) {
  const tail = String((row && row.id) || "").split("-").pop();
  if (/^\d+$/.test(tail)) return tail;
  if (row && row.round != null) return String(row.round);
  return "";
}

function renderRecent() {
  const recent = state.recent || [];
  const box = document.querySelector("#recent");
  if (!recent.length) {
    box.hidden = true;
    box.innerHTML = "";
    return;
  }
  box.hidden = false;
  const rows = recent.map((row) => {
    const bet = row.bet || 0;
    const won = row.won || 0;
    return `<p><span>${recentRound(row)}</span><span>${row.code}</span><span>${row.odds}</span><span>${bet}</span><span class="${won > 0 ? "hit" : ""}">${won}</span><span>${signedCoins(won-bet)}</span></p>`;
  }).join("");
  box.innerHTML = `
    <span>${t("last10")}</span>
    <p class="head"><span>${t("roundCol")}</span><span>${t("horses")}</span><span>${t("odds")}</span><span>${t("bet")}</span><span>${t("won")}</span><span>${lang === "zh" ? "净额" : "Net"}</span></p>
    ${rows}`;
}

function fillPair(key, code, odds) {
  return t(key).replace("{code}", code).replace("{odds}", odds);
}

function signedCoins(value) {
  const amount = Number(value) || 0;
  return amount > 0 ? `+${amount}` : String(amount);
}

function guestBetHint() {
  return unregisteredGuest() ? t("registerReward") : t("loginToBet");
}

function betCallout() {
  if (!clientToken()) return guestBetHint();
  const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
  if (seconds === 1) return t("closingSoonOne");
  if (seconds <= 10) return t("closingSoon").replace("{n}", seconds);
  return t("tapToBet").replace("{n}", stake);
}

function paintHints() {
  const hint = document.querySelector("#play-hint");
  const quick = document.querySelector("#checkin-quick");
  if (!hint || !quick) return;
  const lines = [t("playHint")];
  if (clientToken()) lines.push(t("tapHint").replace("{n}", stake).replace("{cap}", cellCap()));
  if (clientToken() && profile && !profile.checked) lines.push(t("checkinRemind"));
  if (state && (state.phase === "result" || pastFinish())) lines.push(t("nextSoon"));
  hint.textContent = lines.join(" ");
  quick.hidden = !(clientToken() && profile && !profile.checked);
  const menu = document.querySelector("#menu-checkin");
  menu.disabled = Boolean(profile && profile.checked);
  menu.querySelector("span").textContent = t(menu.disabled ? "checkinDone" : "checkin");
  const refund = document.querySelector("#refund");
  if (refund) refund.title = t("clearHint");
}

function settleCopy() {
  const winner = state.winner || {};
  const head = fillPair("winnerLine", winner.code || "", winner.odds || 0);
  if (!clientToken()) return [head, guestBetHint()];
  const { bet, won } = raceScore(state);
  if (bet <= 0) return [head, t("noBetRound")];
  const picks = Object.keys(seat().bets);
  const detail = picks.slice(0,2).join(" / ") + (picks.length>2 ? " …" : "");
  const line = t("settleLine")
    .replace("{bet}", bet)
    .replace("{won}", won)
    .replace("{net}", signedCoins(won - bet));
  return [head + (lang === "zh" ? "　已选 " : " · Picks ") + detail, line];
}

function setCallout() {
  if (state.phase === "bet" || pastFinish()) {
    const text = betCallout();
    const mode = `bet:${text}`;
    if (calloutEl.dataset.mode === mode) return;
    calloutEl.dataset.mode = mode;
    calloutEl.className = "callout";
    calloutEl.textContent = text;
    return;
  }
  if (state.phase === "result") {
    const lines = settleCopy();
    const mode = `result:${lines.join("|")}`;
    if (calloutEl.dataset.mode === mode) return;
    calloutEl.dataset.mode = mode;
    calloutEl.className = "callout result";
    calloutEl.innerHTML = `<span>${escapeHtml(lines[0])}</span><span>${escapeHtml(lines[1])}</span>`;
    return;
  }
  if (calloutEl.dataset.mode === "race") return;
  calloutEl.dataset.mode = "race";
  calloutEl.className = "callout";
  calloutEl.textContent = t("raceRunning");
}

function render() {
  document.querySelector("#race-no").textContent = fill("table", state.table || 1) + " · " + fill("race", state.round);
  const phase = pastFinish() ? "bet" : state.phase;
  document.querySelector("#phase-label").textContent = t(phase === "bet" ? "phaseBet" : phase === "race" ? "phaseRace" : "phaseResult");
  setCallout();

  paintBoard();
  paintBanner();
  playerUI.render();

  noteEl.textContent = say(note);
  paintCoins(clientToken() ? seat().medals : 0);
  paintHints();
  renderRecent();

  document.querySelector("#refund").hidden = state.phase !== "bet" || !seat().last;
  document.querySelector("#menu-balance").textContent = seat().medals;
  document.querySelector("#total-stake").textContent = betSum(seat().bets);
  document.querySelector("#refill").hidden = true;
}

let stateBusy = false;
let refreshQueued = false;
let authGen = 0;

function adoptPurse(coins) {
  const amount = Number(coins);
  if (!Number.isFinite(amount) || !state || !state.seats || !state.seats[0]) return;
  const mine = state.seats[0];
  if (betSum(mine.bets) > 0) return;
  mine.medals = amount;
  paintCoins(amount);
  render();
}

async function refresh() {
  if (submitting) return;
  if (stateBusy) {
    refreshQueued = true;
    return;
  }
  stateBusy = true;
  const mine = stateGen;
  const auth = authGen;
  const token = clientToken();
  try {
    const response = await fetch("/api/state", { signal: AbortSignal.timeout(6000), headers: { "X-Token": token, "X-Client": clientId() } });
    const next = await response.json();
    if (mine !== stateGen || auth !== authGen) return;
    if (kickAside(next, token)) return;
    if (next.expired) {
      if (token === clientToken()) {
        keepToken("");
        showUser("");
        paintGuestEntry();
        note = lang === "zh" ? "会话过期，请重新登录" : "Session expired. Please sign in again.";
        refreshQueued = true;
      }
      return;
    }
    apply(next);
    connection(true);
  } catch (error) {
    connection(false);
    console.warn("State sync", error);
  } finally {
    stateBusy = false;
    if (refreshQueued) {
      refreshQueued = false;
      refresh();
    }
  }
}

function paintTimer() {
  const el = document.querySelector("#timer");
  const num = document.querySelector("#timer-num");
  const unit = document.querySelector("#timer-unit");
  if (!state || state.phase !== "bet") {
    num.textContent = "";
    el.classList.remove("warn");
    el.hidden = true;
    stopWarn();
    return;
  }
  const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
  el.hidden = false;
  num.textContent = String(seconds);
  unit.textContent = t("secLeft");
  el.classList.toggle("warn", seconds <= 10);
  if (soundOn && seconds >= 1 && seconds <= 5) playWarnTick(seconds);
  else stopWarn();
  if (state.phase === "bet") setCallout();
}

function cellClass(cell) {
  const mine = seat().bets[cell.code] || 0;
  const win = state.phase === "result" && !pastFinish() && state.winner && state.winner.code === cell.code;
  return [cell.enabled === false ? "unavailable" : "", mine ? "active" : "", win ? "win" : ""].filter(Boolean).join(" ");
}

const CHEERS = [
  { min: 5000, tier: 10, sets: ["👑💎🏆", "💎👑✨", "🏆💎👑"] },
  { min: 2000, tier: 9, sets: ["✨🏆🎉", "🔥✨🏆", "🎉👑✨"] },
  { min: 1000, tier: 8, sets: ["👑💎✨", "👑🏆💰", "💎👑🎉"] },
  { min: 700, tier: 7, sets: ["💐🎁🌹", "🎀🌹🎁", "🎁🌸🎊"] },
  { min: 400, tier: 6, sets: ["🏆🥇✨", "🏅🏆✨", "🥇🏆🎉"] },
  { min: 200, tier: 5, sets: ["💰💵✨", "💵💰🎉", "💰✨🎁"] },
  { min: 100, tier: 4, sets: ["🎉🎈🎁", "🎊🎁✨", "🎈🎉🎊"] },
  { min: 50, tier: 3, sets: ["🌸🌷🌺", "🌼💐🌸", "🌺🌷🌼"] },
  { min: 20, tier: 2, sets: ["🍬🎀🎉", "🍭🎉🎀", "🎊🍬✨"] },
  { min: 0, tier: 1, sets: ["👏🙌", "👍🎵", "🙌👏"] },
];

function cheer(won, n) {
  const band = CHEERS.find((row) => won >= row.min);
  return { tier: band.tier, icons: band.sets[n % band.sets.length] };
}

function escapeHtml(text) {
  return String(text).replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[ch]));
}

function paintBanner() {
  const el = document.querySelector("#win-banner");
  const round = Number(state && state.round) || 0;
  const feed = ((state && state.feed) || []).filter((row) => row.won > 0);
  const mineRace = ((state && state.recent) || [])[0];
  const mineRound = Number(String((mineRace && mineRace.id) || "").split("-").pop());
  const feedRound = Number((feed[0] && feed[0].round) || 0);
  const showRound = feed.some((row) => Number(row.round) === round) ? round : (feedRound || mineRound);
  const crowd = feed.filter((row) => Number(row.round) === showRound);
  const mine = mineRace && mineRace.won > 0 && mineRound === showRound ? mineRace : null;
  const wins = crowd.concat(mine ? [mine] : []);
  if (!wins.length) { el.hidden = true; el.dataset.sig = ""; return; }
  const name = (profile && (profile.display || profile.name)) || t("someone");
  const sig = `${lang}|${name}|${showRound}|${wins.map((row) => `${row.name || ""}:${row.won}`).join(",")}`;
  if (el.dataset.sig === sig) return;
  el.dataset.sig = sig;
  el.hidden = false;
  const seen = new Set();
  const rows = [];
  wins.forEach((row) => {
    const who = row.name || name;
    if (seen.has(who)) return;
    seen.add(who);
    rows.push(row);
  });
  const mineName = profile && (profile.display || profile.name) || "";
  const html = rows.map((row, index) => {
    const mark = cheer(row.won, index);
    const who = row.name || name;
    const text = t("bannerWon").replace("{name}", who).replace("{n}", row.won);
    const mine = !row.bot && mineName && who === mineName ? " mine" : "";
    return `<span class="hit hit-${mark.tier}${mine}"><span class="icons">${mark.icons}</span><span class="words">${escapeHtml(text)}</span></span>`;
  }).join("");
  el.innerHTML = `<span class="ticker"><span class="lane">${html}</span><span class="lane">${html}</span></span>`;
  const ticker = el.querySelector(".ticker");
  const distance = ticker.scrollWidth / 2;
  ticker.style.animationDuration = `${Math.max(8, Math.round(distance / 90))}s`;
}

function paintBoard() {
  const key = state.board.map((cell) => `${cell.code}:${cell.odds}:${cell.enabled}`).join(",");
  const table = boardEl.querySelector("table");
  if (!table || boardEl.dataset.board !== key) {
    let cursor = 0;
    const rows = ROW_SIZES.map((size, row) => {
      const cells = state.board.slice(cursor, cursor + size).map((cell) => {
        const mine = seat().bets[cell.code] || 0;
        return `<td class="${cellClass(cell)}" role="button" tabindex="${cell.enabled ? 0 : -1}" aria-disabled="${!cell.enabled}" data-key="${cell.code}"><span class="pair">${cell.code}</span><b>${cell.enabled ? cell.odds : "—"}</b>${mine ? `<i>${mine}</i>` : ""}</td>`;
      }).join("");
      cursor += size;
      return `<tr><td class="row-no"><span>${row + 1}</span></td>${cells}</tr>`;
    }).join("");
    boardEl.dataset.board = key;
    boardEl.innerHTML = `
      <div class="grid">
        <table>
          <thead><tr><th></th><th>6</th><th>5</th><th>4</th><th>3</th><th>2</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
        <button type="button" id="stake-btn"></button>
        <p class="marks"><span class="odds">${t("oddsMark")}</span><span class="bet">${t("betMark")}</span></p>
      </div>`;
    paintStake();
    return;
  }
  state.board.forEach((cell) => {
    const td = table.querySelector(`td[data-key="${cell.code}"]`);
    if (!td) return;
    td.className = cellClass(cell);
    const mine = seat().bets[cell.code] || 0;
    let badge = td.querySelector("i");
    if (mine) {
      if (!badge) {
        badge = document.createElement("i");
        td.appendChild(badge);
      }
      if (badge.textContent !== String(mine)) badge.textContent = String(mine);
    } else if (badge) {
      badge.remove();
    }
    const crowdBadge = td.querySelector("em");
    if (crowdBadge) crowdBadge.remove();
  });
  const oddsEl = boardEl.querySelector(".odds");
  const betEl = boardEl.querySelector(".bet");
  if (oddsEl) oddsEl.textContent = t("oddsMark");
  if (betEl) betEl.textContent = t("betMark");
  paintStake();
}

function paintStake() {
  const button = boardEl.querySelector("#stake-btn");
  if (button) button.textContent = `${t("stake")} ${stake}`;
  paintHints();
}

boardEl.addEventListener("keydown", event => {
  if (event.target.matches("td[data-key]") && ["Enter"," "].includes(event.key)) {
    event.preventDefault();
    event.target.click();
  }
});
boardEl.addEventListener("mousedown", (event) => {
  if (event.target.closest("td")) event.preventDefault();
});
boardEl.addEventListener("click", (event) => {
  if (event.target.closest("#stake-btn")) {
    if (clientToken()) openProfile("stake");
    else openGuestAuth();
    return;
  }
  const cell = event.target.closest("td[data-key]");
  if (!cell || !state || state.phase !== "bet" || cell.classList.contains("unavailable")) return;
  if (!clientToken()) {
    openGuestAuth();
    return;
  }
  const code = cell.dataset.key;
  const have = seat().bets[code] || 0;
  const purse = seat().medals || 0;
  const cap = cellCap();
  if (have >= cap) {
    note = `${cap} coins max on one cell`;
    noteEl.textContent = say(note);
    return;
  }
  if (purse <= 0 || purse < stake) {
    note = t("needCoins");
    noteEl.textContent = note;
    return;
  }
  const cost = Math.min(stake, cap - have, purse);
  const mine = seat();
  post("/api/bet", { seat: mine.id, code, amount: cost });
});

document.querySelector("#refund").addEventListener("click", () => {
  post("/api/refund", { seat: seat().id });
});
document.addEventListener("pointerdown", () => {
  if (!soundOn) return;
  unlockWinSounds();
}, { once: true });

const TOKEN_KEY = "horse-token";
const authMask = document.querySelector("#auth-mask");
const authForm = document.querySelector("#auth-form");
const authTitle = document.querySelector("#auth-title");
const authError = document.querySelector("#auth-error");
const authSubmit = document.querySelector("#auth-submit");
let authMode = "login";
let stake = 5;
let profile = null;
const userMenu = document.querySelector("#user-menu");
const profileMask = document.querySelector("#profile-mask");
const profileForm = document.querySelector("#profile-form");
let emailStep = "send";
const profileInput = document.querySelector("#profile-input");
const profileError = document.querySelector("#profile-error");
let profileKind = "nickname";
let selectedAvatar = 1;
let selectedYuan = 30;
let selectedChannel = "alipay";
const YUAN_PACKS = [30, 50, 100, 200, 300];
const PAY_CHANNELS = [
  { id: "alipay", label: "支付宝" },
  { id: "wechat", label: "微信" },
  { id: "usdt", label: "USDT" },
];

function avatarSrc(id) {
  const n = Math.min(20, Math.max(1, Number(id) || 1));
  return `assets/avatars/${String(n).padStart(2, "0")}.jpg`;
}

function paintAvatar(id) {
  document.querySelector("#avatar-img").src = avatarSrc(id);
}

function paintPick() {
  document.querySelectorAll("#avatar-pick button").forEach((button) => {
    button.classList.toggle("on", Number(button.dataset.avatar) === selectedAvatar);
  });
}

const avatarPick = document.querySelector("#avatar-pick");
for (let i = 1; i <= 20; i += 1) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.avatar = String(i);
  button.innerHTML = `<img src="${avatarSrc(i)}" alt="">`;
  button.addEventListener("click", () => {
    selectedAvatar = i;
    paintPick();
  });
  avatarPick.appendChild(button);
}

function paintDeposit() {
  document.querySelectorAll("#deposit-amounts button").forEach((button) => {
    button.classList.toggle("on", Number(button.dataset.yuan) === selectedYuan);
  });
  document.querySelectorAll("#deposit-channels button").forEach((button) => {
    button.classList.toggle("on", button.dataset.channel === selectedChannel);
  });
}

const amountPick = document.querySelector("#deposit-amounts");
YUAN_PACKS.forEach((yuan) => {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.yuan = String(yuan);
  button.innerHTML = `<b>¥${yuan}</b><small>${yuan * 10}</small>`;
  button.addEventListener("click", () => {
    selectedYuan = yuan;
    paintDeposit();
  });
  amountPick.appendChild(button);
});
const channelPick = document.querySelector("#deposit-channels");
PAY_CHANNELS.forEach((item) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = item.id;
  button.dataset.channel = item.id;
  button.textContent = item.label;
  button.addEventListener("click", () => {
    selectedChannel = item.id;
    paintDeposit();
  });
  channelPick.appendChild(button);
});
document.querySelector("#deposit-copy").addEventListener("click", async () => {
  const address = document.querySelector("#deposit-address").textContent;
  try {
    await navigator.clipboard.writeText(address);
    document.querySelector("#deposit-copy").textContent = t("copied");
  } catch (error) {
    document.querySelector("#deposit-copy").textContent = address;
  }
});
document.querySelector("#withdraw-qr").addEventListener("change", async (event) => {
  const file = event.target.files && event.target.files[0];
  event.target.value = "";
  if (!file) return;
  const response = await fetch("/api/tron-qr", {
    method: "POST",
    headers: { "Content-Type": file.type || "application/octet-stream" },
    body: file,
  });
  let payload = {};
  try {
    payload = await response.json();
  } catch (error) {
    payload = {};
  }
  if (!payload.address) {
    profileError.textContent = say(payload.message || "Could not read the QR code");
    return;
  }
  document.querySelector("#withdraw-address").value = payload.address;
  profileError.textContent = "";
  document.querySelector("#withdraw-note").textContent = t("qrRead");
});

function showUser(next) {
  const name = !next ? "" : (typeof next === "string" ? next : (next.display || next.name || ""));
  profile = next && typeof next === "object" ? next : null;
  stake = profile && profile.stake ? profile.stake : 5;
  document.querySelector("#auth-guest").hidden = Boolean(name);
  document.querySelector("#auth-user").hidden = !name;
  paintGuideButton();
  paintHints();
  document.querySelector("#user-name").textContent = name;
  document.querySelector("#avatar").setAttribute("aria-label", name || "Account");
  paintAvatar(profile && profile.avatar);
  if (!name) userMenu.hidden = true;
  if (state) {
    if (!name) state.recent = [];
    paintBanner();
    playerUI.render();
    renderRecent();
  }
  paintStake();
}

function setAuthMode(mode) {
  authMode = mode;
  const recover = mode === "recover";
  const title = recover ? t("recover") : (mode === "register" ? t("register") : t("login"));
  authTitle.textContent = title;
  authSubmit.textContent = recover ? t("recoverSend") : title;
  document.querySelector("#name-row").hidden = recover;
  document.querySelector("#password-row").hidden = recover;
  document.querySelector("#recover-email-row").hidden = !recover;
  document.querySelector("#recover-row").hidden = recover;
  authForm.name.required = !recover;
  authForm.password.required = !recover;
  authForm.recoverEmail.required = recover;
  const note = document.querySelector("#recover-note");
  note.hidden = !recover;
  note.textContent = recover ? t("recoverHint") : "";
  document.querySelector("#auth-hint-text").hidden = recover;
  document.querySelector("#auth-hint-text").textContent = mode === "register" ? t("haveAccount") : t("noAccount");
  document.querySelector("#auth-account-hint").classList.toggle("is-back", recover);
  document.querySelector("#auth-switch").textContent = recover ? t("backLogin") : (mode === "register" ? t("login") : t("register"));
  document.querySelector("#invite-row").hidden = mode !== "register";
  authForm.invite.required = false;
  authForm.invite.placeholder = t("inviteBlank");
  document.querySelector("#remember-row").hidden = mode !== "login";
  const reward = document.querySelector("#auth-reward");
  reward.hidden = mode !== "register";
  reward.textContent = mode === "register" ? t("registerReward") : "";
  const rule = document.querySelector("#auth-rule");
  rule.hidden = recover;
  rule.textContent = mode === "register"
    ? `${t("nameHint")} ${t("passwordHint")}`
    : (mode === "login" ? t("loginHint") : "");
  authError.textContent = "";
  authForm.password.autocomplete = mode === "register" ? "new-password" : "current-password";
}

function rememberedLogin() {
  try {
    const saved = JSON.parse(localStorage.getItem("horse-login") || "null");
    if (!saved?.name) return null;
    if (saved.password) storeLogin(saved.name, true);
    return { name: String(saved.name) };
  } catch (error) {
    return null;
  }
}

function storeLogin(name, remember) {
  if (!remember) {
    localStorage.removeItem("horse-login");
    return;
  }
  localStorage.setItem("horse-login", JSON.stringify({ name: String(name || "") }));
}

function openGuestAuth() {
  openAuth(unregisteredGuest() ? "register" : "login");
}

function openAuth(mode) {
  setAuthMode(mode);
  authForm.reset();
  const box = document.querySelector("#remember-password");
  const saved = mode === "login" ? rememberedLogin() : null;
  if (saved) {
    authForm.name.value = saved.name;
    authForm.password.value = "";
    box.checked = true;
  } else {
    box.checked = false;
  }
  authMask.hidden = false;
  (mode === "recover" ? authForm.recoverEmail : authForm.name).focus();
}

function closeAuth() {
  authMask.hidden = true;
}

function kickAside(payload, token) {
  if (!payload || !payload.kicked) return false;
  const current = clientToken();
  if (token && token === current) {
    keepToken("");
    paintGuestEntry();
    closeMenu();
    closeProfile();
    closeBonus();
    closeRules();
    closeGuide();
    closeAuth();
    showUser("");
    document.querySelector("#kick-mask").hidden = false;
  }
  return true;
}

async function authPost(url, body) {
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
      signal: AbortSignal.timeout(15000),
    });
    const payload = await response.json();
    kickAside(payload, (body && body.token) || "");
    return payload;
  } catch (error) {
    return { ok: false, message: "Try again" };
  }
}

document.querySelector("#login").addEventListener("click", () => openAuth(document.querySelector("#login").dataset.mode === "login" ? "login" : "register"));
document.querySelector("#auth-switch").addEventListener("click", () => {
  const next = authMode === "recover" ? "login" : (authMode === "register" ? "login" : "register");
  const saved = rememberedLogin();
  const carried = saved && authForm.name.value === saved.name && !authForm.password.value;
  setAuthMode(next);
  if (next === "login" && saved && !authForm.name.value) {
    authForm.name.value = saved.name;
    authForm.password.value = "";
    document.querySelector("#remember-password").checked = true;
  } else if (next !== "login" && carried) {
    authForm.name.value = "";
    authForm.password.value = "";
  }
});
document.querySelector("#auth-recover").addEventListener("click", () => setAuthMode("recover"));
document.querySelector("#auth-cancel").addEventListener("click", closeAuth);
document.querySelector("#kick-close").addEventListener("click", () => {
  document.querySelector("#kick-mask").hidden = true;
});
authMask.addEventListener("click", (event) => {
  if (event.target === authMask) closeAuth();
});
function closeMenu() {
  userMenu.hidden = true;
  document.querySelector("#avatar").setAttribute("aria-expanded", "false");
}

function logout() {
  const token = clientToken();
  keepToken("");
  closeMenu();
  closeProfile();
  closeBonus();
  closeRules();
  closeGuide();
  showUser("");
  paintGuestEntry();
  paintHints();
  paintCoins(0);
  authPost("/api/logout", { token });
}

function openProfile(kind) {
  profileKind = kind;
  closeMenu();
  const titles = {
    nickname: [t("nickname"), t("nickname"), profile && profile.nickname || ""],
    email: [t("email"), t("email"), profile && profile.email || ""],
    deposit: [t("deposit"), t("coins").replace(":", ""), ""],
    withdraw: [t("withdraw"), t("coins").replace(":", ""), ""],
    stake: [t("stake"), t("perTap"), String(stake || 5)],
    password: [t("changePassword"), "", ""],
  };
  const [title, label, value] = titles[kind];
  const cash = kind === "deposit" || kind === "withdraw";
  emailStep = "send";
  document.querySelector("#profile-code-row").hidden = true;
  document.querySelector("#profile-code").value = "";
  document.querySelector("#profile-mail-hint").hidden = true;
  const mailNote = document.querySelector("#profile-mail-note");
  mailNote.hidden = kind !== "email";
  mailNote.textContent = kind === "email" ? t("mailNeed") : "";
  const stakeNote = document.querySelector("#stake-note");
  stakeNote.hidden = kind !== "stake";
  stakeNote.textContent = kind === "stake" ? t("stakeHint") : "";
  document.querySelector("#avatar-pick-wrap").hidden = kind !== "nickname";
  document.querySelector("#deposit-box").hidden = kind !== "deposit";
  document.querySelector("#deposit-usdt").hidden = true;
  document.querySelector("#withdraw-box").hidden = kind !== "withdraw";
  document.querySelector("#profile-label").hidden = kind === "deposit" || kind === "withdraw" || kind === "password";
  profileInput.required = kind !== "deposit" && kind !== "withdraw" && kind !== "password";
  const passwordBox = document.querySelector("#password-box");
  passwordBox.hidden = kind !== "password";
  ["#password-old", "#password-new", "#password-again"].forEach((sel) => {
    const field = document.querySelector(sel);
    field.required = kind === "password";
    if (kind === "password") field.value = "";
  });
  if (kind === "withdraw") {
    const have = purseCoins();
    document.querySelector("#withdraw-amount").value = "";
    document.querySelector("#withdraw-amount").max = String(have);
    document.querySelector("#withdraw-address").value = profile && profile.tron || "";
    document.querySelector("#withdraw-save").checked = false;
    document.querySelector("#withdraw-note").textContent = t("withdrawTip").replace("{n}", have);
  }
  if (kind === "deposit") {
    selectedYuan = 30;
    selectedChannel = "alipay";
    paintDeposit();
    document.querySelector("#deposit-note").textContent = t("payTip");
    document.querySelector("#deposit-copy").textContent = t("copy");
  }
  if (kind === "nickname") {
    selectedAvatar = Math.min(20, Math.max(1, Number(profile && profile.avatar) || 1));
    paintPick();
  }
  document.querySelector("#profile-title").textContent = title;
  document.querySelector("#profile-label-text").textContent = label;
  profileInput.value = value;
  profileInput.type = kind === "email" ? "email" : "text";
  profileInput.inputMode = cash || kind === "stake" ? "numeric" : "text";
  profileError.textContent = "";
  document.querySelector("#profile-save").textContent = kind === "email" ? t("sendCode") : (cash ? t(kind) : t("save"));
  profileMask.hidden = false;
  paintSlot("sheet", false);
  if (kind === "deposit") document.querySelector("#deposit-amounts button").focus();
  else if (kind === "withdraw") document.querySelector("#withdraw-amount").focus();
  else if (kind === "password") document.querySelector("#password-old").focus();
  else profileInput.focus();
}

function closeProfile() {
  profileMask.hidden = true;
  releaseHiddenAds();
}

const bonusMask = document.querySelector("#bonus-mask");
const bonusForm = document.querySelector("#bonus-form");
let bonusKind = "";
let checkingIn = false;

function openBonus(kind) {
  bonusKind = kind;
  closeMenu();
  if (kind === "checkin" && profile && profile.checked) return closeBonus();
  document.querySelector("#bonus-title").textContent = t(kind);
  document.querySelector("#bonus-text").textContent = kind === "invite"
    ? t("inviteText")
    : t("checkinText");
  const code = document.querySelector("#bonus-code");
  code.hidden = kind !== "invite";
  code.textContent = kind === "invite" && profile ? profile.name || profile.code || "" : "";
  const go = document.querySelector("#bonus-go");
  go.disabled = kind === "checkin" && checkingIn;
  go.textContent = kind === "invite" ? t("copy") : t("checkinBtn");
  document.querySelector("#bonus-error").textContent = "";
  bonusMask.hidden = false;
  paintSlot("sheet", false);
}

function closeBonus() {
  bonusMask.hidden = true;
  releaseHiddenAds();
}

async function saveProfile() {
  const token = sessionStorage.getItem(TOKEN_KEY) || "";
  const cash = profileKind === "deposit" || profileKind === "withdraw";
  if (profileKind === "email" && emailStep === "code") {
    const payload = await authPost("/api/profile", {
      token,
      kind: "email-code",
      value: document.querySelector("#profile-code").value,
    });
    if (!payload.ok) {
      profileError.textContent = say(payload.message || "Try again");
      return;
    }
    showUser(payload.profile);
    closeProfile();
    return;
  }
  if (profileKind === "deposit") {
    const payload = await authPost("/api/cash", {
      token,
      action: "deposit",
      amount: selectedYuan,
      channel: selectedChannel,
    });
    if (!payload.ok) {
      profileError.textContent = say(payload.message || "Try again");
      return;
    }
    profileError.textContent = "";
    const note = document.querySelector("#deposit-note");
    const usdt = document.querySelector("#deposit-usdt");
    if (payload.payUrl) {
      usdt.hidden = true;
      note.textContent = t("payOpened");
      window.open(payload.payUrl, "_blank");
      return;
    }
    if (payload.address) {
      note.textContent = t("usdtLine").replace("{n}", String(payload.yuan));
      document.querySelector("#deposit-usdt-line").textContent = "TRON · TRC20";
      document.querySelector("#deposit-address").textContent = payload.address;
      document.querySelector("#deposit-copy").textContent = t("copy");
      usdt.hidden = false;
      return;
    }
    note.textContent = t("payTip");
    return;
  }
  if (profileKind === "password") {
    const oldPass = document.querySelector("#password-old").value;
    const newPass = document.querySelector("#password-new").value;
    const again = document.querySelector("#password-again").value;
    if (newPass !== again) {
      profileError.textContent = say("The two passwords do not match");
      return;
    }
    const payload = await authPost("/api/profile", { token, kind: "password", old: oldPass, value: newPass });
    if (!payload.ok) {
      profileError.textContent = say(payload.message || "Try again");
      return;
    }
    showUser(payload.profile);
    closeProfile();
    return;
  }
  if (profileKind === "withdraw") {
    const have = purseCoins();
    const amount = Number(document.querySelector("#withdraw-amount").value);
    if (!Number.isFinite(amount) || amount > have) {
      profileError.textContent = say("Not enough coins");
      document.querySelector("#withdraw-note").textContent = t("withdrawTip").replace("{n}", have);
      return;
    }
    const payload = await authPost("/api/cash", {
      token,
      action: "withdraw",
      amount,
      address: document.querySelector("#withdraw-address").value,
      save: document.querySelector("#withdraw-save").checked,
    });
    if (!payload.ok) {
      profileError.textContent = say(payload.message || "Try again");
      return;
    }
    showUser(payload.profile);
    profileError.textContent = "";
    document.querySelector("#withdraw-note").textContent = t("withdrawDone").replace("{n}", payload.usdt || "");
    document.querySelector("#withdraw-amount").value = "";
    return;
  }
  const payload = cash
    ? await authPost("/api/cash", { token, action: profileKind, amount: Number(profileInput.value) })
    : await authPost("/api/profile", {
      token,
      kind: profileKind,
      value: profileKind === "stake" ? Number(profileInput.value) : profileInput.value,
      avatar: selectedAvatar,
    });
  if (!payload.ok) {
    profileError.textContent = say(payload.message || "Try again");
    return;
  }
  if (profileKind === "email") {
    emailStep = "code";
    document.querySelector("#profile-code-row").hidden = false;
    document.querySelector("#profile-code").focus();
    const hint = document.querySelector("#profile-mail-hint");
    hint.hidden = false;
    hint.textContent = payload.preview ? t("mailPreview").replace("{n}", payload.preview) : t("mailSent");
    document.querySelector("#profile-save").textContent = t("bindMail");
    profileError.textContent = "";
    return;
  }
  showUser(payload.profile);
  closeProfile();
}

document.querySelector("#lang-btn").addEventListener("click", () => {
  lang = lang === "zh" ? "en" : "zh";
  localStorage.setItem("horse-lang", lang);
  applyLang();
});
document.querySelector("#avatar").addEventListener("click", (event) => {
  event.stopPropagation();
  userMenu.hidden = !userMenu.hidden;
  document.querySelector("#avatar").setAttribute("aria-expanded", userMenu.hidden ? "false" : "true");
});
userMenu.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.id === "menu-feedback") {
    closeMenu();
    openFeedback();
    return;
  }
  if (button.id === "menu-ledger") {
    closeMenu();
    openLedger();
    return;
  }
  if (button.id === "menu-sound") {
    soundOn = !soundOn;
    localStorage.setItem("horse-sound", soundOn ? "on" : "off");
    if (soundOn) unlockWinSounds();
    applySound();
    return;
  }
  if (button.id === "menu-invite" || button.id === "menu-checkin") {
    openBonus(button.id === "menu-invite" ? "invite" : "checkin");
    return;
  }
  if (button.id === "menu-logout") {
    logout();
    return;
  }
  if (button.dataset.kind) openProfile(button.dataset.kind);
});
document.addEventListener("click", (event) => {
  if (!document.querySelector("#auth-user").contains(event.target)) closeMenu();
});
const rulesMask = document.querySelector("#rules-mask");
const guideMask = document.querySelector("#guide-mask");
const guideGif = document.querySelector("#guide-gif");

function guideGifSrc() {
  return lang === "zh" ? "assets/nav-guide.gif" : "assets/nav-guide-en.gif";
}

function paintGuideGif() {
  document.querySelector("#guide-steps").textContent = lang === "zh"
    ? "先查看本场概率。点击组合会直接扣除所选金币，封盘前可清除整场注单。结算后在头像菜单查看金币流水。"
    : "Check this race’s chances in Rules. Selecting a pair spends coins immediately. Clear cancels all stakes before closing. Open your avatar for coin history.";
  const src = guideGifSrc();
  guideGif.alt = t("guide");
  if (guideGif.getAttribute("src") !== src) guideGif.src = src;
}

function openGuide() {
  paintGuideGif();
  guideGif.src = guideGifSrc();
  guideMask.hidden = false;
}

function closeGuide() {
  if (!guideMask) return;
  guideMask.hidden = true;
}

document.querySelector("#guide-btn").addEventListener("click", openGuide);
document.querySelector("#rules-btn").addEventListener("click", openRules);
document.querySelector("#checkin-quick").addEventListener("click", () => openBonus("checkin"));
document.querySelector("#guide-close").addEventListener("click", closeGuide);
guideMask.addEventListener("click", (event) => {
  if (event.target === guideMask) closeGuide();
});

function paintRules() {
  document.querySelector("#rules-title").textContent = t("rulesTitle");
  if (!state) {
    document.querySelector("#rules-body").textContent = lang === "zh" ? "正在同步…" : "Syncing…";
    return;
  }
  const total = state.ticketTotal;
  const weights = new Map(state.tickets);
  const rows = state.board.map(({code, odds}) => {
    const count = weights.get(odds);
    return `<tr><td>${code}</td><td>${odds}</td><td class="num">${count}</td><td class="num">${(count * 100 / total).toFixed(2)}%</td></tr>`;
  }).join("");
  document.querySelector("#rules-body").innerHTML = `
    <p class="rule-version">#${state?.round || "—"} · ${lang === "zh" ? "本场概率已锁定，零概率格不可选。滚动公告包含系统模拟玩家的赛果和你自己的中奖记录。" : "Odds locked for this race. Zero-chance cells are disabled. The ticker includes results from simulated players and your own wins."}</p>
    <p>${t("rulesPlay")}</p>
    <p>${t("rulesDraw").replace("{total}", total)}</p>
    <p>${lang === "zh" ? "比赛动画展示抽取结果，马匹速度不影响结果。" : "The animation illustrates the draw. Horse speed does not affect the result."}</p>
    <p>${t("rulesPay").replace("{cap}", cellCap())}</p>
    <table>
      <thead><tr><th>${t("horses")}</th><th>${t("rulesHeadOdds")}</th><th>${t("rulesHeadTickets")}</th><th>${t("rulesHeadChance")}</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

function openRules() {
  closeMenu();
  paintRules();
  rulesMask.hidden = false;
  paintSlot("sheet", false);
}

function closeRules() {
  rulesMask.hidden = true;
  releaseHiddenAds();
}

document.querySelector("#rules-close").addEventListener("click", closeRules);
rulesMask.addEventListener("click", (event) => {
  if (event.target === rulesMask) closeRules();
});
document.querySelector("#bonus-cancel").addEventListener("click", closeBonus);
bonusMask.addEventListener("click", (event) => {
  if (event.target === bonusMask) closeBonus();
});
bonusForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (bonusKind === "invite") {
    const code = document.querySelector("#bonus-code").textContent;
    try {
      await navigator.clipboard.writeText(code);
      document.querySelector("#bonus-error").textContent = t("copied");
    } catch (error) {
      document.querySelector("#bonus-error").textContent = code;
    }
    return;
  }
  if (checkingIn || (profile && profile.checked)) return;
  const token = clientToken();
  checkingIn = true;
  document.querySelector("#bonus-go").disabled = true;
  const payload = await authPost("/api/checkin", { token });
  checkingIn = false;
  document.querySelector("#bonus-go").disabled = false;
  if (clientToken() !== token) return;
  const already = payload.message === "Already checked in today";
  if (!payload.ok && !already) {
    if (bonusKind === "checkin") {
      document.querySelector("#bonus-error").textContent = say(payload.message || "Try again");
    }
    if (payload.profile) showUser(payload.profile);
    return;
  }
  if (bonusKind === "checkin") closeBonus();
  showUser(payload.profile || { ...profile, checked: true });
  if (payload.profile) adoptPurse(payload.profile.coins);
  const receipt = already ? payload.message : "Checked in! +100 coins";
  note = receipt;
  noteEl.textContent = say(note);
  setTimeout(() => {
    if (note !== receipt) return;
    note = "";
    noteEl.textContent = "";
  }, 3500);
});
document.querySelector("#profile-cancel").addEventListener("click", closeProfile);
profileMask.addEventListener("click", (event) => {
  if (event.target === profileMask) closeProfile();
});
profileForm.addEventListener("submit", (event) => {
  event.preventDefault();
  saveProfile();
});
authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (authMode === "recover") {
    const payload = await authPost("/api/recover", { email: authForm.recoverEmail.value });
    if (!payload.ok) {
      authError.textContent = say(payload.message || "Try again");
      return;
    }
    const note = document.querySelector("#recover-note");
    note.hidden = false;
    note.textContent = payload.preview
      ? t("recoverPreview").replace("{name}", payload.preview.name).replace("{password}", payload.preview.password)
      : t("recoverSent");
    authError.textContent = "";
    return;
  }
  const payload = await authPost(authMode === "register" ? "/api/register" : "/api/login", {
    name: authForm.name.value,
    password: authForm.password.value,
    invite: authMode === "register" ? authForm.invite.value : "",
  });
  if (!payload.ok) {
    authError.textContent = say(payload.message || "Try again");
    return;
  }
  if (authMode === "login") {
    storeLogin(authForm.name.value, document.querySelector("#remember-password").checked);
  }
  authGen += 1;
  keepToken(payload.token);
  rememberUser((payload.profile && payload.profile.name) || authForm.name.value);
  showUser(payload.profile || payload.name);
  if (payload.profile) adoptPurse(payload.profile.coins);
  closeAuth();
  refresh();
});

function applyLang() {
  playerUI.labels();
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.querySelector("#menu-feedback span").textContent = lang === "zh" ? "意见箱" : "FEEDBACK";
  document.querySelector("#menu-ledger").textContent = lang === "zh" ? "金币流水" : "COIN HISTORY";
  document.title = "JP · " + t("title");
  document.querySelector("#stake-caption").textContent = lang === "zh" ? "本场已投" : "STAKED";
  document.querySelector("#board-caption").textContent = lang === "zh" ? "连赢 · 任选两匹" : "QUINELLA · PICK TWO";
  document.querySelector("#lang-label").textContent = lang === "zh" ? "中文" : "EN";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  filmEl.alt = t("title");
  if (!authMask.hidden) {
    const err = authError.textContent;
    setAuthMode(authMode);
    authError.textContent = say(err);
  }
  if (!profileMask.hidden) {
    const kept = profileInput.value;
    const err = profileError.textContent;
    const oldPass = document.querySelector("#password-old").value;
    const newPass = document.querySelector("#password-new").value;
    const again = document.querySelector("#password-again").value;
    openProfile(profileKind);
    profileInput.value = kept;
    document.querySelector("#password-old").value = oldPass;
    document.querySelector("#password-new").value = newPass;
    document.querySelector("#password-again").value = again;
    profileError.textContent = say(err);
  }
  if (!bonusMask.hidden) openBonus(bonusKind);
  if (!rulesMask.hidden) paintRules();
  if (!guideMask.hidden) paintGuideGif();
  if (state) {
    calloutEl.dataset.mode = "";
    lastSig = "";
    render();
    showFinish();
  }
  applySound();
  paintGuestEntry();
  paintHints();
  paintTimer();
}

function applySound() {
  const button = document.querySelector("#menu-sound");
  button.classList.toggle("is-off", !soundOn);
  button.setAttribute("aria-checked", soundOn ? "true" : "false");
  if (!soundOn) {
    gallop.pause();
    [betDing,...betDings].forEach(audio => audio.pause());
    stopWinSounds();
    clearCoinHits();
    stopWarn();
    return;
  }
  if (state && state.phase === "bet") {
    const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    if (seconds >= 1 && seconds <= 5) playWarnTick(seconds);
  }
  if (state && state.phase === "race" && state.remain > 0.35 && !atFinish()) gallop.play().catch(() => {});
}

const AD_MS = 5000;
const adRows = { main: [], foot: [], sheet: [] };
const adIndex = { main: 0, foot: 0, sheet: 0 };
const mobileAds = window.matchMedia("(max-width: 899px)");
let adSlots = {};

function slotLive(el) {
  const mask = el.closest(".mask");
  return !mask || !mask.hidden;
}

function mountAd(row, slide) {
  const node = document.createElement(row.href ? "a" : "div");
  node.className = "ad-slide" + (slide ? " in" : "");
  if (row.href) {
    node.href = row.href;
    node.target = "_blank";
    node.rel = "noopener noreferrer";
    node.addEventListener("click", () => noteAd(row.id, "click"));
  }
  const img = document.createElement("img");
  img.alt = lang === "zh" ? "广告" : "Advertisement";
  img.addEventListener("load", () => {
    if (node.isConnected && !node.classList.contains("out")) noteAd(row.id, "view");
  }, { once: true });
  img.src = row.src;
  node.appendChild(img);
  return node;
}

const adNoted = new Map();

function noteAd(id, kind) {
  if (!id || (kind !== "view" && kind !== "click")) return;
  const key = kind + ":" + id;
  const now = Date.now();
  if (now - (adNoted.get(key) || 0) < (kind === "click" ? 800 : 500)) return;
  adNoted.set(key, now);
  const body = JSON.stringify({ id: id, kind: kind });
  try {
    if (navigator.sendBeacon) {
      const sent = navigator.sendBeacon("/api/ad/stat", new Blob([body], { type: "application/json" }));
      if (sent) return;
    }
  } catch (err) {
    /* fall through to fetch */
  }
  fetch("/api/ad/stat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body,
    keepalive: true,
  }).catch(() => {});
}

function paintSlot(slot, slide) {
  const rows = adRows[slot] || [];
  document.querySelectorAll(`.ad[data-slot="${slot}"]`).forEach((el) => {
    if (!rows.length || !slotLive(el)) {
      el.hidden = !rows.length || !slotLive(el);
      el.replaceChildren();
      return;
    }
    el.hidden = false;
    const row = rows[adIndex[slot] % rows.length];
    el.style.aspectRatio = row.width && row.height ? row.width + " / " + row.height : "";
    const current = el.querySelector(".ad-slide:not(.out)");
    if (current && sameAd(current, row)) return;
    if (slide && current) {
      current.classList.add("out");
      el.appendChild(mountAd(row, true));
      window.setTimeout(() => current.remove(), 420);
      return;
    }
    el.replaceChildren(mountAd(row, false));
  });
}

function sameAd(current, row) {
  const img = current.querySelector("img");
  const src = img ? (img.getAttribute("src") || "") : "";
  if (src !== row.src && !src.endsWith(row.src)) return false;
  if ((current.tagName === "A") !== Boolean(row.href)) return false;
  return !row.href || current.getAttribute("href") === row.href;
}

function releaseHiddenAds() {
  document.querySelectorAll('.ad[data-slot="sheet"]').forEach((el) => {
    if (!slotLive(el)) {
      el.replaceChildren();
      el.hidden = true;
    }
  });
}

function selectAdSlots() {
  for (const slot of Object.keys(adRows)) {
    const mobile = adSlots["mobile_" + slot];
    const rows = mobileAds.matches && Array.isArray(mobile) ? mobile : adSlots[slot];
    if (adRows[slot] === rows) continue;
    adRows[slot] = Array.isArray(rows) ? rows : [];
    adIndex[slot] = 0;
    paintSlot(slot, false);
  }
}
if (mobileAds.addEventListener) mobileAds.addEventListener("change", selectAdSlots);
else mobileAds.addListener(selectAdSlots);

async function loadAds() {
  try {
    const response = await fetch("/api/ads");
    const payload = await response.json();
    if (!payload.ok) return;
    adSlots = payload.slots || {};
    selectAdSlots();
  } catch (err) {
    /* the board still works when the ad list cannot be loaded */
  }
}

window.setInterval(() => {
  ["main", "foot", "sheet"].forEach((slot) => {
    const rows = adRows[slot] || [];
    if (rows.length < 2) return;
    const live = Array.from(document.querySelectorAll(`.ad[data-slot="${slot}"]`)).some(slotLive);
    if (!live) return;
    adIndex[slot] = (adIndex[slot] + 1) % rows.length;
    paintSlot(slot, true);
  });
}, AD_MS);

loadAds();

rememberedLogin();
const savedToken = localStorage.getItem("horse-token") || sessionStorage.getItem("horse-token") || "";
if (savedToken) keepToken(savedToken);
applyLang();

if (savedToken) {
  authPost("/api/me", { token: savedToken }).then((payload) => {
    if (clientToken() !== savedToken || payload.message === "Try again") return;
    if (payload.kicked) return;
    if (payload.ok) {
      rememberUser((payload.profile && payload.profile.name) || payload.name);
      showUser(payload.profile || payload.name);
    } else {
      keepToken("");
      paintGuestEntry();
    }
  });
}

async function poll() {
  if (!document.hidden) await refresh();
  const delay = failures ? Math.min(15000, 1000 * 2 ** failures) : 1500;
  const untilPhase = deadline - performance.now();
  window.setTimeout(poll, !failures && untilPhase > 0 ? Math.min(delay, untilPhase + 80) : delay);
}
window.setInterval(() => {
  if (!document.hidden && state?.phase === "bet") paintTimer();
}, 200);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    if (!movie.hidden) filmEl.dataset.play = "";
    refresh();
  }
});
window.addEventListener("online", refresh);
window.addEventListener("offline", () => connection(false));
poll();

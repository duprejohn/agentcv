// agentCV dashboard: shared renderer for dashboard.html, roles.html and network.html.
// Data comes from data.js (window.DATA), written by scripts/build_dashboard.py. Each block only runs if its element is on the page.
(() => {
const D = window.DATA || {};
const TODAY = D.today || new Date().toISOString().slice(0, 10);
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const calBtn = c => { const u = c && (c.on || c.add); if (!u || !/^https:\/\/calendar\.google\.com\//.test(u)) return "";
  return `<a class="calbtn${c.on ? " on" : ""}" href="${esc(u)}" target="_blank" rel="noopener">${c.on ? "See on calendar" : "Add reminder to calendar"} <span aria-hidden="true">↗</span><span class="sr"> (opens Google Calendar in a new tab)</span></a>`; };
const allRoles = D.roles || [], agencies = D.agencies || [], ondeck = D.ondeck || [], outreach = D.outreach || [];
const roles = allRoles.filter(r => r.track !== "contract");
const contracts = allRoles.filter(r => r.track === "contract");
const ORDER = {offer:0,final:1,interviewing:2,"recruiter-screen":3,applied:4,shortlisted:5,sourced:7,passed:8,rejected:9,withdrawn:9,declined:9};
[roles, contracts].forEach(L => L.sort((a, b) => (ORDER[a.stage] ?? 7) - (ORDER[b.stage] ?? 7) || b.fit - a.fit));
const stageLabel = s => ({rejected: "not moving forward", "recruiter-screen": "recruiter screen"}[s] || s);
const dayName = d => new Date(d + "T12:00:00").toLocaleDateString("en-US", {weekday:"short", month:"short", day:"numeric"});

if ($("stamp")) $("stamp").innerHTML = `<span>Updated ${esc(TODAY)}</span><a href="https://agentcv.github.io/feedback.html" target="_blank" rel="noopener">Send feedback<span class="sr"> (opens a new tab)</span></a>`;
// Version: this copy's agentCV version and the newest one on GitHub (from the last rebuild; rechecked live when the page
// can reach GitHub). "Check for updates" rechecks, then copies "update agentCV" for the user to paste into their agent,
// which runs the update routine in AGENTS.md (it asks before changing anything).
if ($("stamp") && D.version && D.version.current) {
  const V = D.version, vkey = v => String(v || "").split(".").map(n => parseInt(n, 10) || 0);
  const newer = (a, b) => { const x = vkey(a), y = vkey(b); for (let i = 0; i < 3; i++) { if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); } return false; };
  let latest = V.latest || "";
  const fb = $("stamp").querySelector("a");
  const box = document.createElement("span"); box.className = "ver";
  if (fb) $("stamp").insertBefore(box, fb); else $("stamp").appendChild(box);
  const draw = note => {
    const st = !latest ? `<span class="vst">latest unknown</span>` : newer(latest, V.current)
      ? `<span class="vst up">Update available: ${esc(latest)}</span>` : `<span class="vst ok">Up to date</span>`;
    box.innerHTML = `<span>agentCV ${esc(V.current)}</span>${st}<button type="button" class="vbtn" data-upd="1">Check for updates</button><span class="sr" aria-live="polite">${esc(note || "")}</span>`;
  };
  const live = () => !V.repo ? Promise.resolve() : fetch(`https://raw.githubusercontent.com/${V.repo}/main/VERSION`, {cache: "no-store"})
    .then(r => r.ok ? r.text() : "").then(t => { t = t.trim(); if (/^\d+\.\d+\.\d+$/.test(t)) latest = t; }).catch(() => {});
  draw();
  live().then(() => draw());
  box.addEventListener("click", async e => {
    const b = e.target.closest("button[data-upd]"); if (!b) return;
    await live();
    const msg = newer(latest, V.current) ? `Update ${latest} is available. Copied “update agentCV”: paste it into your chat with your agent.`
      : `You're on the latest version. Copied “update agentCV” in case you want your agent to double-check.`;
    let copied = false; try { await navigator.clipboard.writeText("update agentCV"); copied = true; } catch (err) {}
    draw(copied ? msg : `Tell your agent: “update agentCV”.`);
    const nb = box.querySelector("button[data-upd]"); nb.textContent = copied ? "Copied: paste in chat" : "Say “update agentCV”"; nb.focus();
    setTimeout(() => { const x = box.querySelector("button[data-upd]"); if (x) x.textContent = "Check for updates"; }, 4000);
  });
}
if (D.title && $("desk-title")) { $("desk-title").textContent = D.title; document.title = document.title.replace("agentCV", D.title); }
if ($("desk-sub")) { $("desk-sub").textContent = D.subtitle || ""; $("desk-sub").hidden = !D.subtitle; }

// Updates (overview): findings from the newest "start the day" run. Info tiles up top, then findings; actionable ones
// carry CTAs: links open a posting or page, "ask" buttons copy a ready-made request to paste into the chat with your agent.
// "Done" and "Do later" grey a card out in place (with Undo) so the day's progress shows; "Do later" also and queues it to come back in the next run's Updates (the agent
// carries it forward at "start the day"). Both are saved to the db `dismissed` collection (same as On deck's Skip),
// with later:true and the whole card for "Do later"; without db they're kept in this browser only.
if ($("upd-sec") && !D.updates) $("upd-sec").hidden = true;
if ($("updates") && D.updates) {
  const U = D.updates, items = U.items || [];
  const n = new Date(), localToday = `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, "0")}-${String(n.getDate()).padStart(2, "0")}`;
  const ago = Math.round((new Date(localToday + "T12:00:00") - new Date(U.date + "T12:00:00")) / 864e5);  // from the viewer's own date
  if ($("h-upd")) $("h-upd").innerHTML = `Updates · ${esc(dayName(U.date))} run <span class="upd-age${ago > 1 ? " old" : ""}">${ago <= 0 ? "today" : ago === 1 ? "yesterday" : ago + " days ago"}</span>`;
  const tiles = (U.stats || []).map(t => `<div class="ut"><span class="ul">${esc(t.label)}</span><b>${esc(t.value)}<small>${esc(t.unit || "")}</small></b><span class="ud">${esc(t.detail || "")}</span></div>`).join("");
  const uid = i => `upd_${U.date}_${i}`;
  const cta = (c, i, j) => c.href
    ? `<a class="cta${j ? " alt" : ""}" href="${esc(c.href)}"${/^https:/.test(c.href) ? ' target="_blank" rel="noopener"' : ""}>${esc(c.label)}${/^https:/.test(c.href) ? ' <span aria-hidden="true">↗</span>' : ""}</a>`
    : `<button type="button" class="cta${j ? " alt" : ""}" data-ask="${i}:${j}" title="Copies: ${esc(c.ask)}">${esc(c.label)}</button>`;
  const card = (it, i, st) => `<li class="ui ${it.tone === "info" ? "info" : "act"}${st ? " resolved" : ""}">
      <div class="uhead"><span class="kind uk-${esc(it.tone || "act")}">${esc(it.kind)}</span><span class="utitle">${esc(it.title)}</span>${it.from && it.from !== U.date ? `<span class="ufrom">From ${esc(dayName(it.from))}</span>` : ""}${st ? `<span class="ubtns"><span class="ustate ${st.later ? "later" : "done"}">${st.later ? "Later · back next run" : st.by ? "Done in chat" : "Done"}</span><button type="button" class="udone" data-undo="${i}" aria-label="Undo: ${esc(it.title)}">Undo</button></span>` : it.tone !== "info" ? `<span class="ubtns"><button type="button" class="udone" data-later="${i}" aria-label="Do later: ${esc(it.title)}">Do later</button><button type="button" class="udone" data-done="${i}" aria-label="Done: ${esc(it.title)}">Done</button></span>` : ""}</div>
      ${it.detail ? `<div class="udetail">${esc(it.detail)}</div>` : ""}
      ${(it.links || []).length ? `<div class="ulinks">${it.links.map(l => `<a href="${esc(l.href)}" target="_blank" rel="noopener">${esc(l.label)}</a>`).join("")}</div>` : ""}
      ${(it.ctas || []).length || calBtn(it.cal) ? `<div class="uctas">${(it.ctas || []).map((c, j) => cta(c, i, j)).join("")}${calBtn(it.cal)}<span class="ucopied" aria-live="polite"></span></div>` : ""}
    </li>`;
  let gone = {}, coll = null, local = true;
  try { gone = JSON.parse(localStorage.getItem("updDone") || "{}"); } catch (e) {}
  const saveLocal = () => { try { localStorage.setItem("updDone", JSON.stringify(gone)); } catch (e) {} };
  const draw = () => {
    const acts = items.map((it, i) => [it, i]).filter(([it]) => it.tone !== "info");
    const made = acts.filter(([it, i]) => gone[uid(i)]).length, left = acts.length - made;
    const sum = !acts.length ? "Nothing to decide from this run" : left ? `${made} of ${acts.length} decisions made today` : `All ${acts.length} decisions made. Nice.`;
    const bar = acts.length ? `<div class="uprog" role="progressbar" aria-label="Decisions made today" aria-valuemin="0" aria-valuemax="${acts.length}" aria-valuenow="${made}"><span style="width:${Math.round(100 * made / acts.length)}%"></span></div>` : "";
    $("updates").innerHTML = `<div class="ustats">${tiles}</div>${items.length ? `<p class="usum">${left ? `<span class="ualert" aria-hidden="true">!</span>` : `<span class="ucheck" aria-hidden="true">✓</span>`}${sum}${local && made ? `<span class="ulocal"> · saved on this device only</span>` : ""}</p>${bar}<ul class="ulist">${items.map((it, i) => card(it, i, gone[uid(i)])).join("")}</ul>` : ""}`;
  };
  draw();
  $("updates").addEventListener("click", async e => {
    const b = e.target.closest("button[data-ask]"), d = e.target.closest("button[data-done],button[data-later],button[data-undo]");
    if (d) {
      const i = Number(d.dataset.done ?? d.dataset.later ?? d.dataset.undo), id = uid(i), it = items[i], isLater = d.dataset.later !== undefined;
      if (d.dataset.undo === undefined) { gone[id] = {at: localToday, later: isLater}; draw();
        const doc = {id, title: it.title, kind: "Update", rows: [], followup: false, later: isLater, run: U.date, at: new Date().toISOString()};
        if (isLater) doc.item = {kind: it.kind, tone: it.tone, title: it.title, detail: it.detail || "", links: it.links || [], ctas: it.ctas || [], from: it.from || U.date};
        if (coll) { try { await coll.doc(id).set(doc); } catch (err) { local = true; saveLocal(); draw(); } } else saveLocal();
      } else { delete gone[id]; draw();
        if (coll) { try { await coll.doc(id).delete(); } catch (err) {} } else saveLocal(); }
      return;
    }
    if (!b) return;
    const [i, j] = b.dataset.ask.split(":").map(Number), text = items[i].ctas[j].ask, note = b.parentElement.querySelector(".ucopied");
    const ok = yes => { note.textContent = yes ? `Copied: “${text}”. Paste it into your chat with your agent.` : `Tell your agent: “${text}”`; };
    try { navigator.clipboard.writeText(text).then(() => ok(true), () => ok(false)); } catch (err) { ok(false); }
  });
  if (window.claude && window.claude.use) window.claude.use("db").then(db => { if (!db) return; coll = db.collection("dismissed");
    coll.onSnapshot(snap => { const next = {}; snap.docs.forEach(x => { const v = x.data(); if (v && v.id && String(v.id).startsWith("upd_")) next[v.id] = {at: v.at, later: !!v.later, by: v.by || ""}; }); gone = next; local = false; draw(); }, () => {}); }).catch(() => {});
}

// Pipeline tiles
if ($("funnel")) {
  const stages = [["sourced","Sourced"],["shortlisted","Shortlisted"],["applied","Applied"],["interviewing","Interviewing"],["offer","Offer"]];
  $("funnel").innerHTML = stages.map(([k, l]) => {
    const n = roles.filter(r => r.stage === k || (k === "interviewing" && ["recruiter-screen","interviewing","final"].includes(r.stage))).length;
    return `<div class="${n ? "" : "zero"}"><b>${n}</b><span>${l}</span></div>`;
  }).join("");
  const Fl = D.flow || {};
  if (Fl.applied > 0) {  // callback = reached a recruiter screen or interview, out of everything applied to
    const pct = Math.round(100 * (Fl.screened || 0) / Fl.applied);
    $("funnel").innerHTML += `<div class="rate"><b>${pct}%</b><span>Callback rate · ${Fl.screened || 0} of ${Fl.applied}</span></div>`;
  }
}

// Search criteria (overview): the live filter settings from companies/sweep-filters.txt, editable through a queue
if ($("profile") && D.search) {
  const S = D.search;
  // Values with an "x" queue a removal; "Add" opens a box where Claude (sample) turns a request into one edit.
  // Queued edits live in db `filter-edits` and are applied to companies/sweep-filters.txt at the next job sweep.
  const nice = x => (/^[a-z0-9 ]+$/.test(x) ? x.replace(/\b\w/g, c => c.toUpperCase()) : x);
  const chips = (xs, section, label) => (xs || []).map(x => `<span class="chip" data-sec="${esc(section || "")}" data-val="${esc(x)}">${esc(label ? label(x) : x)}${section ? `<button type="button" class="x" data-rm="1" aria-label="Remove ${esc(label ? label(x) : x)}">×</button>` : ""}</span>`).join("");
  const groups = [
    ["roles", "Roles", () => chips(S.roles, "profile roles") + `<span class="fine">${esc(S.levels)}</span>`, ["profile roles", "profile levels", "keep titles"]],
    ["industries", "Industries", () => chips(S.industries, "profile industries"), ["profile industries"]],
    ["where", "Where", () => chips(S.where, "profile where"), ["profile where", "locations ok", "hybrid or on-site ok in"]],
    ["pay", "Pay", () => `<span class="fine strong">${esc(S.pay)}</span>`, ["settings", "profile pay target"]],
    ["fresh", "Freshness", () => `<span class="fine">${esc(S.fresh)}</span><span class="fine">${esc(S.backlog)}</span>`, ["settings"]],
    ["skip", "Skipping", () => chips(S.skipBoards || [], "skip companies", nice) + chips(S.skipLinkedin || [], "skip linkedin companies", nice) + chips(S.avoid, "profile avoid"), ["skip companies", "skip linkedin companies", "profile avoid"]],
    ["sources", "Sources", () => `<span class="fine">${S.boards} job boards · ${S.linkedin} LinkedIn searches · ${S.keepCount} title words kept, ${S.dropCount} dropped</span>`, ["keep titles", "drop titles"]],
  ];
  const TIP = "This page can't open files on your computer. Your agent reads this queue and applies it at your next job sweep (\u201cstart the day\u201d), or right away if you say \u201capply my edits.\u201d";
  const block = ([k, h, body]) => `<div class="pg" data-g="${k}"><div class="ph">${h} <button type="button" class="chg" data-chg="${k}" aria-expanded="false">${["pay", "fresh"].includes(k) ? "Change" : "Add"}</button></div><div class="pb">${body()}</div><form class="chgform" data-form="${k}" hidden><label class="sr" for="in-${k}">${["pay", "fresh"].includes(k) ? "Change" : "Add to"} ${h}</label><input id="in-${k}" type="text" maxlength="200" placeholder="e.g. ${({roles: "Program management", industries: "fintech", where: "Chicago hybrid", pay: "raise the pay floor to 120K", fresh: "only roles from the last 14 days", skip: "skip Acme", sources: "drop titles with 'marketing'"})[k]}"><button type="submit" class="ask">Propose</button><div class="chgmsg" aria-live="polite"></div></form></div>`;
  $("profile").innerHTML = groups.slice(0, 4).map(block).join("");
  if ($("profile-more")) $("profile-more").innerHTML = groups.slice(4).map(block).join("");
  const tog = $("prof-toggle");
  if (tog && $("prof-full")) {
    const set = open => { $("prof-full").hidden = !open; tog.setAttribute("aria-expanded", String(open)); tog.textContent = open ? "Show fewer criteria" : "Show all criteria";
      try { localStorage.setItem("critOpen", open ? "1" : ""); } catch (e) {} };
    let start = false; try { start = localStorage.getItem("critOpen") === "1"; } catch (e) {}
    set(start);
    tog.addEventListener("click", () => set($("prof-full").hidden));
  }
  const sec = $("profile").closest("section");
  let edits = {}, ecoll = null, samp;
  // A queued Remove whose value is no longer a tag (e.g. the list was split into one item per line) has nothing to apply
  const isGone = e => e.op === "remove" && !Array.from(sec.querySelectorAll(".chip[data-sec]")).some(c => c.dataset.sec === e.section && c.dataset.val.toLowerCase() === String(e.value || "").toLowerCase());
  const queueDraw = () => {
    const list = Object.values(edits).sort((a, b) => String(a.at).localeCompare(String(b.at)));
    const q = $("queued");
    if (q) {
      q.hidden = !list.length;
      q.innerHTML = list.length ? `<div class="qh">Queued changes (${list.length}) <span class="tip" tabindex="0" role="note" aria-label="${esc(TIP)}" data-tip="${esc(TIP)}">i</span></div><ul>${list.map(e => { const gone = isGone(e); return `<li><span class="ptag">${gone ? "Already gone" : e.op === "remove" ? "Remove" : e.op === "set" ? "Change" : e.op === "replace" ? "Change" : "Add"}</span> ${esc(e.summary)}${gone ? ` <span class="fine">That item is no longer on the list, so there's nothing to apply.</span>` : ""} <button type="button" class="undo" data-undo="${esc(e.id)}">${gone ? "Clear" : "Undo"}</button></li>`; }).join("")}</ul>` : "";
    }
    sec.querySelectorAll(".chip[data-sec]").forEach(c => c.classList.toggle("removing", list.some(e => e.op === "remove" && e.section === c.dataset.sec && e.value.toLowerCase() === c.dataset.val.toLowerCase())));
  };
  const queue = async e => {
    if (!ecoll) return false;
    try { await ecoll.doc(e.id).set(e); edits[e.id] = e; queueDraw(); return true; } catch (err) { return false; }
  };
  const newId = () => "fe" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  const getSample = async () => { if (samp !== undefined) return samp; try { samp = window.claude && window.claude.use ? await window.claude.use("sample") : null; } catch (e) { samp = null; } return samp; };
  if (window.claude && window.claude.use) window.claude.use("db").then(db => { if (!db) return; ecoll = db.collection("filter-edits");
    ecoll.onSnapshot(snap => { const n = {}; snap.docs.forEach(d => { const v = d.data(); if (v && v.id) n[v.id] = v; }); edits = n; queueDraw(); }, () => {}); }).catch(() => {});
  sec.addEventListener("click", async ev => {
    const c = ev.target.closest("button[data-chg]"), u = ev.target.closest("button[data-undo]"), ok = ev.target.closest("button[data-ok]"), no = ev.target.closest("button[data-no]"), rm = ev.target.closest("button[data-rm]"), opt = ev.target.closest("button[data-opt]");
    if (c) { const f = sec.querySelector(`[data-form="${c.dataset.chg}"]`); f.hidden = !f.hidden; c.setAttribute("aria-expanded", String(!f.hidden)); if (!f.hidden) f.querySelector("input").focus(); }
    if (rm) {
      const chip = rm.closest(".chip"), section = chip.dataset.sec, value = chip.dataset.val;
      const dup = Object.values(edits).find(e => e.op === "remove" && e.section === section && e.value.toLowerCase() === value.toLowerCase());
      if (dup) return;
      const g = groups.find(x => x[3].includes(section));
      const ok2 = await queue({id: newId(), group: g ? g[0] : "", op: "remove", section, value, old: "", key: "", summary: `Remove ${nice(value)} from your ${(g ? g[1] : section).toLowerCase()}`, request: "x", at: new Date().toISOString()});
      if (!ok2) chip.title = "Couldn't queue that here. Tell your agent in chat instead.";
    }
    if (u) { const id = u.dataset.undo; delete edits[id]; queueDraw(); if (ecoll) { try { await ecoll.doc(id).delete(); } catch (e) {} } }
    if (no) { const f = no.closest("form"); f.querySelector(".chgmsg").textContent = ""; f._edit = null; f._thread = []; }
    if (opt) { const f = opt.closest("form"); f.querySelector("input").value = opt.dataset.opt; f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event("submit", {cancelable: true, bubbles: true})); }
    if (ok) { const f = ok.closest("form"), e = f._edit, msg = f.querySelector(".chgmsg"); if (!e) return;
      if (await queue(e)) { f.reset(); f._edit = null; f._thread = []; f.querySelector("input").placeholder = ""; msg.textContent = "Queued. See Queued changes below."; }
      else msg.textContent = "Couldn't save here (sign in to claude.ai). Tell your agent in chat instead: " + e.summary; }
  });
  sec.addEventListener("submit", async ev => {
    const f = ev.target.closest("form[data-form]"); if (!f) return; ev.preventDefault();
    const k = f.dataset.form, g = groups.find(x => x[0] === k), input = f.querySelector("input"), msg = f.querySelector(".chgmsg"), req = input.value.trim();
    if (!req) { msg.textContent = "Type what you'd like to add first."; input.focus(); return; }
    const sample = await getSample();
    if (!sample) { msg.textContent = "Claude isn't available on this page right now. Tell your agent in chat: " + req; return; }
    msg.textContent = "Thinking…"; f.querySelector("button[type=submit]").disabled = true;
    const current = {roles: S.roles, levels: S.levels, industries: S.industries, where: S.where, pay: S.pay, fresh: [S.fresh, S.backlog], skip: S.skip.concat(S.avoid), sources: `${S.keepCount} keep / ${S.dropCount} drop title lines`}[k];
    const prompt = `Turn a job seeker's request into ONE edit to their plain-text filter file, or ask one short question if it's unclear. Plain text "X" in an Add box usually means add X.
Section group: ${g[1]}. Current values: ${JSON.stringify(current)}.
Allowed sections for this group: ${JSON.stringify(g[3])}. Each section is a list of lines, one phrase per line. [settings] holds "key: number" lines with keys: max age days, pay floor, backlog window days.
Section meanings: profile roles/levels/industries/where/pay target/avoid = what their dashboard shows as their targets; keep titles / drop titles = words a job title must contain / must not contain; locations ok = acceptable location words; hybrid or on-site ok in = places where non-remote work is fine; skip companies = job-board slugs to ignore (lowercase, no spaces, e.g. acme); skip linkedin companies = company names to ignore on LinkedIn.
${f._thread && f._thread.length ? "Earlier in this exchange: " + f._thread.map(t => `request ${JSON.stringify(t.req)} -> you asked ${JSON.stringify(t.q)}`).join("; ") + ". The new text answers your question.\n" : ""}Request: ${JSON.stringify(req)}
Reply with JSON only, either {"op":"add"|"remove"|"replace"|"set","section":"<one allowed section>","value":"<one short line or number>","old":"<existing line, only for replace>","key":"<setting key, only for set>","summary":"<plain English addressed to the user as 'your', under 12 words, e.g. Add Fintech to your industries>"} or {"question":"<one short question>","options":["<short answer 1>","<short answer 2>"]} (2-3 options when the answer is a choice). Use exact existing lines for remove/replace. Numbers for pay are whole dollars (160K = 160000).`;
    let r = null; try { r = await sample.json(prompt, {modelTier: "quick", cache: false}); } catch (e) { r = null; }
    f.querySelector("button[type=submit]").disabled = false;
    if (!r || typeof r !== "object") { msg.textContent = "Couldn't work that out. Try rewording, or tell your agent in chat."; return; }
    if (r.question) {
      f._thread = (f._thread || []).concat([{req, q: String(r.question)}]).slice(-3);
      input.value = ""; input.placeholder = "Type your answer, then Propose";
      const opts = Array.isArray(r.options) ? r.options.slice(0, 3).map(o => String(o).slice(0, 60)).filter(Boolean) : [];
      msg.innerHTML = `<span class="prop">${esc(r.question)}</span>${opts.length ? `<span class="opts">${opts.map(o => `<button type="button" class="opt" data-opt="${esc(o)}">${esc(o)}</button>`).join("")}</span>` : ""}<span class="hint">Pick an answer${opts.length ? " or type your own" : ""} above, then Propose.</span>`;
      input.focus(); return;
    }
    f._thread = [];
    const okOp = ["add", "remove", "replace", "set"].includes(r.op), okSec = g[3].includes(String(r.section || "").toLowerCase()), val = String(r.value || "").trim();
    if (!okOp || !okSec || !val || val.length > 200 || /\n/.test(val) || (r.op === "set" && !/^\d[\d,]*$/.test(val))) { msg.textContent = "That change doesn't fit this section. Try rewording it."; return; }
    f._edit = {id: newId(), group: k, op: r.op, section: String(r.section).toLowerCase(), value: val, old: r.old ? String(r.old) : "", key: r.key ? String(r.key).toLowerCase() : "", summary: String(r.summary || req).slice(0, 120), request: req, at: new Date().toISOString()};
    msg.innerHTML = `<span class="prop">${esc(f._edit.summary)}</span><span class="choice"><button type="button" class="confirm" data-ok="1">Confirm</button><button type="button" class="cancel" data-no="1">Cancel</button></span>`;
  });
}

// On deck, with Skip. Skips are saved to the artifact's `dismissed` collection (db capability) so they hold on every
// device and Claude can apply them to pipeline.csv (scripts/apply_dismissals.py). Without db (signed out, outside
// viewer), skips fall back to this browser only.
if ($("deck")) {
  const unit = it => it.kind === "Apply" || it.kind === "Sprint" ? "to send" : it.kind === "Follow-up" ? "due" : "";
  const docId = id => { const s = String(id).replace(/[^A-Za-z0-9_-]/g, "_"); if (s.length <= 120) return s;
    let h = 0; for (const c of String(id)) h = (h * 31 + c.charCodeAt(0)) | 0; return s.slice(0, 100) + "_" + (h >>> 0).toString(36); };
  let skipped = {}, coll = null, local = false;
  try { skipped = JSON.parse(localStorage.getItem("deckSkipped") || "{}"); } catch (e) {}
  const saveLocal = () => { try { localStorage.setItem("deckSkipped", JSON.stringify(skipped)); } catch (e) {} };
  const itemHTML = it => {
    const st = !it.date ? "" : it.date < TODAY ? "past" : it.date === TODAY ? "today" : "";
    const when = it.date ? `<b>${it.date === TODAY ? "Today" : dayName(it.date)}</b>${esc(it.when || "")}` : `<b>${esc(it.when || "Unscheduled")}</b>`;
    const ref = it.plan || it.ref;
    return `<li class="${st}" data-id="${esc(it.id || "")}"><div class="when">${when}</div><div class="what"><div class="title">${esc(it.title)}</div>${it.detail ? `<div class="detail">${esc(it.detail)}</div>` : ""}${ref ? `<div class="ref">${esc(ref)}</div>` : ""}${calBtn(it.cal) ? `<div class="calrow">${calBtn(it.cal)}</div>` : ""}</div><div class="side"><span class="kind k-${esc(it.kind)}">${esc(it.kind)}</span>${it.count ? `<span class="count">${it.count}<small>${unit(it)}</small></span>` : ""}${it.id ? `<button type="button" class="skip" data-skip="${esc(it.id)}" aria-label="Skip: ${esc(it.title)}">Skip</button>` : ""}</div></li>`;
  };
  const draw = () => {
    const live = ondeck.filter(it => !(it.id && skipped[it.id]));
    const gone = ondeck.filter(it => it.id && skipped[it.id]);
    $("deck").innerHTML = (live.length ? live.map(itemHTML).join("") : `<li><div class="when"><b>Clear</b></div><div class="what"><div class="title">Nothing on deck</div><div class="detail">Say "prep tomorrow" and your agent will line up the next sprint.</div></div></li>`)
      + (gone.length ? `<li class="skipped"><details><summary>Skipped (${gone.length})${local ? " · saved on this device only" : ""}</summary><ul>${gone.map(it => `<li><span>${esc(it.title)}</span><button type="button" class="skip" data-restore="${esc(it.id)}">Restore</button></li>`).join("")}</ul></details></li>` : "");
  };
  draw();
  $("deck").addEventListener("click", async e => {
    const b = e.target.closest("button[data-skip],button[data-restore]"); if (!b) return;
    const id = b.dataset.skip || b.dataset.restore, it = ondeck.find(x => x.id === id); if (!it) return;
    if (b.dataset.skip) {
      skipped[id] = {at: TODAY}; draw();
      if (coll) {
        try { await coll.doc(docId(id)).set({id, title: it.title, kind: it.kind, rows: it.rows || [], followup: !!it.followup, at: new Date().toISOString()}); }
        catch (err) { local = true; saveLocal(); draw(); }
      } else saveLocal();
    } else {
      delete skipped[id]; draw();
      if (coll) { try { await coll.doc(docId(id)).delete(); } catch (err) {} } else saveLocal();
    }
  });
  if (window.claude && window.claude.use) {
    window.claude.use("db").then(db => {
      if (!db) { local = true; draw(); return; }
      coll = db.collection("dismissed");
      coll.onSnapshot(snap => {
        const next = {};
        snap.docs.forEach(d => { const v = d.data(); if (v && v.id) next[v.id] = {at: v.at}; });
        skipped = next; local = false; draw();
      }, () => { local = true; draw(); });
    }).catch(() => { local = true; draw(); });
  } else { local = true; }
}

// Active conversations (overview): each live role moves along checkpoints; network/agency threads listed below (data from build_dashboard.py)
if ($("hot")) {
  const hot = D.hot || [];
  const since = h => h.days == null ? "" : h.days === 0 ? "today" : h.days === 1 ? "1 day ago" : `${h.days} days ago`;
  const md = d => d ? new Date(d + "T12:00:00").toLocaleDateString("en-US", {month: "short", day: "numeric"}) : "";
  const prog = h => (h.steps || []).filter(st => st.state === "done").length;
  const roleCards = hot.filter(h => h.kind === "Role").sort((a, b) => prog(b) - prog(a) || (a.days ?? 999) - (b.days ?? 999)).map(h => {
    const steps = (h.steps || []).map(st => `<li class="cp ${st.state}"><span class="dot" aria-hidden="true"></span><span class="lbl">${esc(st.label)}</span><span class="dt">${st.state === "done" ? (st.date ? md(st.date) : "passed") : st.state === "current" ? "next" : ""}</span></li>`).join("");
    const doneN = (h.steps || []).filter(st => st.state === "done").length, total = (h.steps || []).length;
    return `<li class="track${h.stale ? " stale" : ""}">
      <div class="thead"><div><div class="co">${h.link ? `<a href="${esc(h.link)}">${esc(h.co)}</a>` : esc(h.co)}${h.track === "contract" ? ` <span class="ctag">Contract</span>` : ""}</div><div class="role">${esc(h.what)}</div></div>
      <div class="tmeta"><span class="last${h.stale ? " old" : ""}">Last contact ${esc(since(h))}${h.stale ? " · gone quiet" : ""}</span></div></div>
      <ol class="cps" aria-label="${esc(h.co)}: ${doneN} of ${total} checkpoints passed; next: ${esc(h.waitingOn)}">${steps}</ol>
      <div class="tnext">${h.status ? `<b>${esc(h.status)}</b> ` : ""}${esc(h.next)}</div></li>`;
  }).join("");
  const others = hot.filter(h => h.kind !== "Role");
  const otherHTML = others.length ? `<li class="also"><span class="alsoh">Also in conversation</span>${others.map(h => `<span class="alsoi${h.stale ? " old" : ""}"><b>${esc(h.co)}</b> <span class="kind k-${h.kind === "Agency" ? "Sprint" : "Outreach"}">${esc(h.kind)}</span> ${esc(since(h))}${h.stale ? " · gone quiet" : ""}</span>`).join("")}</li>` : "";
  $("hot").innerHTML = (roleCards || `<li><div class="role">No roles past the application stage right now.</div></li>`) + otherHTML;
}

// Role cards with search and filters (roles.html). Each role is a collapsed <details> card:
// the summary shows employer, role, stage, fit, pay, place and the next step; opening it shows the dates and the notes
// split into a timeline (newest first). Search matches every word anywhere (employer, role, people, notes, next step).
const DATE_RE = /^(20\d\d-\d\d-\d\d(?:\/\d\d-\d\d)?|\d{1,2}\/\d{1,2})[:,]?\s+/;
const splitNote = note => {
  const parts = String(note || "").split(/\s+\|\s+/).flatMap(p => p.split(/(?<=[.!?)"'])\s+(?=20\d\d-\d\d-\d\d[:/ ]|\d{1,2}\/\d{1,2}:)/));
  const about = [], log = [];
  parts.forEach(p => { p = p.trim(); if (!p) return; const m = p.match(DATE_RE); if (m) log.push({d: m[1], t: p.slice(m[0].length)}); else if (log.length) log[log.length - 1].t += " " + p; else about.push(p); });
  return {about: about.join(" "), log: log.reverse()};
};
const shortDate = d => /^20\d\d-\d\d-\d\d/.test(d) ? new Date(d.slice(0, 10) + "T12:00:00").toLocaleDateString("en-US", {month: "short", day: "numeric", year: d.slice(0, 4) === TODAY.slice(0, 4) ? undefined : "numeric"}) : d;
const terms = q => q.toLowerCase().split(/\s+/).filter(Boolean);
const hay = r => [r.id, r.co, r.role, r.stage, r.where, r.pay, r.next, r.note, r.src, r.contact].join(" ").toLowerCase();
const mark = (s, ts) => { let h = esc(s); ts.forEach(t => { const e = esc(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); h = h.replace(new RegExp(`(${e})(?![^<]*>)`, "gi"), "<mark>$1</mark>"); }); return h; };
const snippet = (r, ts) => {
  const top = [r.co, r.role, r.next, r.where, r.stage, r.id].join(" ").toLowerCase();
  const t = ts.find(x => !top.includes(x) && (r.note || "").toLowerCase().includes(x)); if (!t) return "";
  const i = r.note.toLowerCase().indexOf(t), a = Math.max(0, i - 70), b = Math.min(r.note.length, i + t.length + 90);
  return `<div class="rsnip">${a ? "…" : ""}${mark(r.note.slice(a, b), ts)}${b < r.note.length ? "…" : ""}</div>`;
};
const cardHTML = (r, ts, open) => {
  const n = splitNote(r.note), overdue = r.due && r.due < TODAY;
  const facts = [["ID", r.id], ["Found", r.found && shortDate(r.found)], ["Applied", r.applied && shortDate(r.applied)], ["Last contact", r.last && shortDate(r.last)], ["Source", r.src], ["Contact", r.contact]].filter(([, v]) => v);
  return `<details class="rcard${r.closed ? " closed" : ""}" id="r-${esc(r.id)}"${open ? " open" : ""}><summary>
    <div class="rtop"><span class="rco">${mark(r.co, ts)}</span><span class="pill s-${esc(r.stage)}">${esc(stageLabel(r.stage))}</span><span class="fit" role="img" aria-label="Fit ${r.fit} of 5">${[1,2,3,4,5].map(i => `<i class="${i <= r.fit ? "on" : ""}"></i>`).join("")}</span></div>
    <div class="rrole">${mark(r.role, ts)}</div>
    <div class="rline"><span class="num ${r.payLow ? "pay-low" : ""}">${esc(r.pay)}</span><span>${mark(r.where, ts)}</span></div>
    ${r.next ? `<div class="rnext"><b>Next${r.due ? ` · <span class="${overdue ? "late" : ""}">${overdue ? "overdue since " : "due "}${esc(shortDate(r.due))}</span>` : ""}:</b> ${mark(r.next, ts)}</div>` : ""}
    ${snippet(r, ts)}</summary>
    <div class="rbody">
      <dl class="rfacts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}${r.link && /^https:\/\//.test(r.link) ? `<div><dt>Posting</dt><dd><a href="${esc(r.link)}" target="_blank" rel="noopener">Open<span class="sr"> (opens a new tab)</span></a></dd></div>` : ""}</dl>
      ${n.about ? `<h4>Screening notes</h4><p class="rabout">${mark(n.about, ts)}</p>` : ""}
      ${n.log.length ? `<h4>History <small>newest first · ${n.log.length}</small></h4><ol class="rlog">${n.log.map(x => `<li><time>${esc(shortDate(x.d))}</time><span>${mark(x.t, ts)}</span></li>`).join("")}</ol>` : ""}
    </div></details>`;
};
if ($("rows")) {
  const F = {
    open: ["Open", r => !r.closed && r.stage !== "sourced"],
    active: ["Talking", r => ["recruiter-screen","interviewing","final","offer"].includes(r.stage)],
    applied: ["Applied", r => r.stage === "applied"],
    queued: ["Queued", r => r.stage === "shortlisted"],
    held: ["On hold", r => r.stage === "sourced"],
    closed: ["Closed", r => r.closed],
    all: ["All", () => true],
  };
  let cur = "open", q = "", all = false;
  try { cur = localStorage.getItem("roleFilter") || "open"; } catch (e) {}
  if (!F[cur]) cur = "open";
  const H = new Map(roles.map(r => [r, hay(r)]));
  const draw = () => {
    const ts = terms(q), hit = r => ts.every(t => H.get(r).includes(t));
    const list = roles.filter(r => F[cur][1](r) && hit(r));
    $("rows").innerHTML = list.length ? list.map(r => cardHTML(r, ts, all)).join("") : `<p class="sub">Nothing here${q ? ` for “${esc(q)}”` : ""}.</p>`;
    $("filters").innerHTML = Object.entries(F).map(([k, [l, fn]]) => `<button type="button" data-f="${k}" aria-pressed="${k === cur}">${l}<span class="cnt">${roles.filter(r => fn(r) && hit(r)).length}</span></button>`).join("");
    const elsewhere = q ? roles.filter(r => hit(r) && !F[cur][1](r)).length : 0;
    $("rmeta").innerHTML = q ? `${list.length} match${list.length === 1 ? "" : "es"} in ${esc(F[cur][0])}${elsewhere && cur !== "all" ? ` · <button type="button" class="linkbtn" data-f="all">${elsewhere} more in All</button>` : ""}` : "";
  };
  draw();
  let tm;
  $("rq").addEventListener("input", e => { clearTimeout(tm); tm = setTimeout(() => { q = e.target.value.trim(); draw(); }, 120); });
  document.addEventListener("keydown", e => { if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); $("rq").focus(); } });
  $("rtog").addEventListener("click", e => { all = !all; e.currentTarget.setAttribute("aria-pressed", all); e.currentTarget.textContent = all ? "Collapse all" : "Expand all"; draw(); });
  document.querySelector(".wrap").addEventListener("click", e => {
    const b = e.target.closest("button[data-f]"); if (!b) return;
    cur = b.dataset.f; try { localStorage.setItem("roleFilter", cur); } catch (err) {}
    draw();
  });
  if (location.hash.startsWith("#r-")) { const id = location.hash.slice(3); cur = "all"; draw(); const el = $("r-" + id); if (el) { el.open = true; el.scrollIntoView({block: "start"}); } }
}
if ($("crows")) $("crows").innerHTML = contracts.length ? contracts.map(r => cardHTML(r, [], false)).join("") : `<p class="sub">No contract leads yet.</p>`;

// Outreach table
const fmt = d => new Date(d + "T12:00:00").toLocaleDateString("en-US", {month:"short", day:"numeric"});
if ($("orows")) $("orows").innerHTML = outreach.length ? outreach.map(o => `<tr class="${["closed","no-response","declined"].includes(o.stage) ? "closed" : ""}"><td><div class="co">${esc(o.name)}</div><div class="role">${esc(o.org)}${o.rel ? " · " + esc(o.rel) : ""}</div><div class="note">${esc(o.note)}</div></td><td>${esc(o.purpose)}</td><td><span class="pill">${esc(o.stage)}</span></td><td>${o.sent ? fmt(o.sent) : ""}</td><td>${esc(o.next)}</td></tr>`).join("") : `<tr><td colspan="5">No outreach yet. Drafts go in outreach/; sent messages get a row in outreach.csv.</td></tr>`;

// Agencies: summary, progress bars, table
const AGO = {"in-conversation":0, active:0, registered:1, "to-register":2, dormant:3, skip:4};
agencies.sort((a, b) => (AGO[a.stage] ?? 2) - (AGO[b.stage] ?? 2) || a.pri - b.pri);
const agCount = k => agencies.filter(a => a.stage === k).length;
if ($("agsum")) $("agsum").textContent = `${agencies.length} tracked · ${agCount("registered")} registered · ${agCount("in-conversation") + agCount("active")} in conversation · ${agCount("to-register")} to go. Playbook: companies/agencies.md.`;
if ($("agprog")) {
  const live = agencies.filter(a => !["skip","dormant"].includes(a.stage));
  const isConv = a => ["in-conversation","active"].includes(a.stage), isReg = a => a.stage === "registered";
  const row = (label, list) => {
    const n = list.length || 1, c = list.filter(isConv).length, r = list.filter(isReg).length, done = c + r, pct = Math.round(done / n * 100);
    return `<div class="row"><span class="lbl">${label}</span><div class="bar" role="img" aria-label="${label}: ${done} of ${list.length} done, ${c} in conversation, ${r} registered">${c ? `<span class="conv" style="width:${c / n * 100}%" title="In conversation: ${c}"></span>` : ""}${r ? `<span class="reg" style="width:${r / n * 100}%" title="Registered or contacted: ${r}"></span>` : ""}</div><span class="num">${done} of ${list.length} · ${pct}%</span></div>`;
  };
  const F = D.agfresh || {};
  const fresh = F.registered != null ? `<p class="sub agfresh">${F.quiet ? `<b>${F.quiet} of ${F.registered}</b> registered agencies haven't heard from you in 30+ days (${esc((F.quietNames || []).join(", "))}).` : `All ${F.registered} registered agencies contacted in the last 30 days.`} ${F.toRegister} still to register. Last agency contact: ${F.lastTouch ? dayName(F.lastTouch) : "none"}.</p>` : "";
  $("agprog").innerHTML = fresh + row("Priority 1", live.filter(a => a.pri === 1)) + row("All agencies", live) +
    `<div class="flowkey" style="margin-top:0"><span><i style="background:var(--good)"></i>In conversation</span><span><i style="background:var(--accent)"></i>Registered or contacted</span><span><i style="background:var(--idle-soft);outline:1px solid var(--line)"></i>To go</span></div>`;
}
if ($("agrows")) $("agrows").innerHTML = agencies.map(a => `<tr class="${["skip","dormant"].includes(a.stage) ? "closed" : ""}"><td><div class="co">${a.url ? `<a href="${esc(a.url)}">${esc(a.name)}</a>` : esc(a.name)}</div><div class="role">${esc(a.model)}</div>${a.contact ? `<div class="note">${esc(a.contact)}</div>` : ""}<div class="note">${esc(a.note)}</div></td><td>${esc(a.cat)}</td><td>${a.pri === 1 ? "<b>1 · now</b>" : a.pri}</td><td><span class="pill">${esc(a.stage)}</span></td><td>${esc(a.how)}</td></tr>`).join("");

// Funnel flow Sankey (plain SVG, no libraries)
if ($("flow") && D.flow && D.flow.found) {
  const F = D.flow, svg = $("flow"), NS = "http://www.w3.org/2000/svg";
  const W = 1000, H = 150, NW = 12, PAD = 12, LABW = 190;
  const cols = [[{k:"found",n:"Roles found",c:"idle"}],
    [{k:"applied",n:"Applied",c:"good"},{k:"queued",n:"Queued to apply",c:"idle"},{k:"held",n:"On hold",c:"idle"},{k:"passed",n:"Passed or closed",c:"idle"}],
    [{k:"screened",n:"Recruiter screens",c:"good"},{k:"waiting",n:"No response yet",c:"idle"},{k:"rejected",n:"Not moving forward",c:"idle"}],
    [{k:"active",n:"Active",c:"good"},{k:"rejectedAfter",n:"Ended after screen",c:"idle"}]];
  const links = [["found","applied"],["found","queued"],["found","held"],["found","passed"],["applied","screened"],["applied","waiting"],["applied","rejected"],["screened","active"],["screened","rejectedAfter"]];
  const scale = (H - PAD * 3) / F.found, xs = [0,1,2,3].map(i => i * ((W - LABW - NW) / 3)), N = {};
  const h = v => v > 0 ? Math.max(3, v * scale) : 0;
  cols.forEach((col, i) => {
    let y = i < 2 ? 0 : (N[i === 2 ? "applied" : "screened"] || {y: 0}).y;
    col.forEach(d => { if (!(F[d.k] > 0)) return; N[d.k] = {...d, v: F[d.k], x: xs[i], y, h: h(F[d.k]), out: 0, inn: 0}; y += h(F[d.k]) + PAD; });
  });
  const el = (t, a, p = svg) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
  const gl = el("g", {fill: "none"});
  links.forEach(([a, b]) => { const s = N[a], t = N[b]; if (!s || !t) return; const w = h(t.v);
    const y0 = s.y + s.out + w / 2, y1 = t.y + t.inn + w / 2; s.out += w; t.inn += w;
    const x0 = s.x + NW, x1 = t.x, mx = (x0 + x1) / 2;
    const p = el("path", {d: `M${x0},${y0}C${mx},${y0} ${mx},${y1} ${x1},${y1}`, stroke: `var(--${t.c})`, "stroke-opacity": t.c === "idle" ? .22 : .35, "stroke-width": Math.max(2, w)}, gl);
    el("title", {}, p).textContent = `${s.n} → ${t.n}: ${t.v}`; });
  Object.values(N).forEach(d => {
    const r = el("rect", {x: d.x, y: d.y, width: NW, height: d.h, rx: 3, fill: `var(--${d.c})`}); el("title", {}, r).textContent = `${d.n}: ${d.v}`;
    const t = el("text", {x: d.x + NW + 6, y: Math.min(Math.max(d.y + d.h / 2, 0), H), dy: "0.35em", class: "lab"});
    const v = el("tspan", {class: "v"}, t); v.textContent = d.v + " "; const n = el("tspan", {}, t); n.textContent = d.n; });
  if ($("flow-desc")) $("flow-desc").textContent = `${F.found} roles found: ${F.applied} applied, ${F.queued} queued, ${F.held} on hold, ${F.passed} passed or closed. Of those applied: ${F.waiting} awaiting a response, ${F.rejected} not moving forward, ${F.screened} reached a recruiter screen (${F.active} active, ${F.rejectedAfter} ended after the screen); callback rate ${Math.round(100 * F.screened / Math.max(1, F.applied))}%.`;
}


// Resume page: render the primary resume markdown as a document
const inline = t => esc(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
const plainResume = md => md.split("\n").map(l => l.startsWith("# ") ? l.slice(2).replace(" | ", "\n")
  : l.startsWith("#### ") ? l.slice(5) : l.startsWith("### ") ? "\n" + l.slice(4) : l.startsWith("## ") ? "\n" + l.slice(3).toUpperCase() : l.replace(/\*\*/g, ""))
  .join("\n").replace(/\n{3,}/g, "\n\n").trim();
const COPY = {};
if ($("resume-doc") && D.resume) {
  const lines = D.resume.md.split("\n");
  let html = "", inList = false, sawName = false, sawContact = false;
  const close = () => { if (inList) { html += "</ul>"; inList = false; } };
  for (const raw of lines) {
    const l = raw.trimEnd();
    if (!l.trim()) { close(); continue; }
    if (l.startsWith("# ")) { close(); const [n, t] = l.slice(2).split(" | "); html += `<p class="rname">${esc(n)}</p>${t ? `<p class="rtag">${esc(t)}</p>` : ""}`; sawName = true; continue; }
    if (sawName && !sawContact && !l.startsWith("#") && !l.startsWith("**")) { html += `<p class="rcontact">${esc(l)}</p>`; sawContact = true; continue; }
    if (/^\*\*.+\*\*$/.test(l) && !html.includes('class="rhead"')) { close(); html += `<p class="rhead">${esc(l.replace(/\*\*/g, ""))}</p>`; continue; }
    if (l.startsWith("#### ")) { close(); const p = l.slice(5).split(" | "); html += `<h5>${esc(p[0])}${p.length > 1 ? `<span>${esc(p[p.length - 1])}</span>` : ""}</h5>`; continue; }
    if (l.startsWith("### ")) { close(); const p = l.slice(4).split(" | "); html += `<h4>${esc(p[0])}${p.length > 1 ? `<span>${esc(p.slice(1).join(" · "))}</span>` : ""}</h4>`; continue; }
    if (l.startsWith("## ")) { close(); html += `<h3>${esc(l.slice(3))}</h3>`; continue; }
    if (l.startsWith("- ")) { if (!inList) { html += "<ul>"; inList = true; } html += `<li>${inline(l.slice(2))}</li>`; continue; }
    close(); html += `<p>${inline(l)}</p>`;
  }
  close();
  $("resume-doc").innerHTML = html;
  COPY["resume-plain"] = plainResume(D.resume.md);
  const bullets = (D.resume.md.match(/^- /gm) || []).length;
  if ($("resume-meta")) $("resume-meta").textContent = `Source: profile/primary-resume.md · last edited ${D.resume.updated} · ${bullets} bullets. This is the full primary resume; tailored resumes pick and reorder from it. Ask your agent to change a line here and every future resume follows.`;
}

// Bio page: cards with counts and copy buttons
const card = (b, key) => { COPY[key] = b.text; const words = b.text.trim().split(/\s+/).length;
  return `<div class="card"><div><div class="ct">${esc(b.title)}</div>${b.note ? `<div class="cn">${esc(b.note)}</div>` : ""}</div><div class="tx">${esc(b.text)}</div><div class="ft"><span>${b.text.length} chars · ${words} words · ${esc(b.src)}</span><button type="button" class="copy" data-copy="${key}">Copy</button></div></div>`; };
if ($("bios")) $("bios").innerHTML = (D.bios || []).map((b, i) => card(b, "bio" + i)).join("");
if ($("intake")) $("intake").innerHTML = (D.intake || []).map((b, i) => card(b, "intake" + i)).join("");
document.addEventListener("click", e => {
  const b = e.target.closest && e.target.closest("button.copy[data-copy]"); if (!b) return;
  const text = COPY[b.dataset.copy] || ""; const old = b.textContent;
  const done = ok => { b.textContent = ok ? "Copied" : "Copy failed"; setTimeout(() => { b.textContent = old; }, 1500); };
  try { navigator.clipboard.writeText(text).then(() => done(true), () => done(false)); } catch (err) { done(false); }
});

// Holds: two per company (holds.html; its own page next to Roles)
if ($("holds")) {
  const H = D.holds || [];
  const f = d => new Date(d + "T12:00:00").toLocaleDateString("en-US", {month: "short", day: "numeric"});
  const slot = s => !s ? `<div class="hslot open">Open</div>` :
    `<div class="hslot ${esc(s.kind)}">${esc(s.id)} ${esc(s.role)}${s.kind === "queued" ? "<small>queued</small>" : `<small>${s.kind === "counted" ? "counts until" : s.stage === "applied" ? "frees" : esc(s.stage) + " · frees"} ${f(s.frees)}</small>`}</div>`;
  $("holds").innerHTML = H.length ? H.map(c => {
    const extra = c.slots.length > 2 ? `<small>+${c.slots.length - 2} more in play</small>` : "";
    const when = c.eligible === "now" ? `<b class="now">Eligible now</b>` : c.eligible === "queue" ? `<b>When a queued role is sent or dropped</b>` : `<b>Opens ${f(c.eligible)}</b>`;
    const rl = h => `<a href="roles.html#r-${esc(h.id)}">${esc(h.id)}</a>`;
    const held = c.held.length > 2 ? `${c.held.length} held: ${c.held.map(rl).join(", ")}` : c.held.map(h => `${rl(h)} ${esc(h.role)}`).join("<br>");
    return `<div class="hrow"><div class="hco">${esc(c.company)}${extra}</div>${slot(c.slots[0])}${slot(c.slots[1])}<div class="harrow" aria-hidden="true">→</div><div class="hwhen">${when}<span>${held}</span></div></div>`;
  }).join("") : `<p class="sub">No roles on hold.</p>`;
  if ($("holds-sum")) {
    const now = H.filter(c => c.eligible === "now"), q = H.filter(c => c.eligible === "queue"), soon = H.filter(c => /^\d{4}-/.test(c.eligible));
    const wk = soon.filter(c => c.eligible <= new Date(Date.parse(TODAY + "T12:00:00") + 7 * 864e5).toISOString().slice(0, 10));
    const n = L => L.reduce((s, c) => s + c.held.length, 0);
    const tile = (v, l, d, cls) => `<div class="hstile${cls ? " " + cls : ""}"><b>${v}</b><span>${l}</span><small>${d}</small></div>`;
    $("holds-sum").innerHTML = tile(n(now), "roles ready", `${now.length} employer${now.length === 1 ? "" : "s"} with an open slot`, "good") +
      tile(n(wk), "opening this week", wk.map(c => esc(c.company)).join(", ") || "none") +
      tile(n(soon) - n(wk), "opening later", soon.filter(c => !wk.includes(c)).map(c => `${esc(c.company)} ${f(c.eligible)}`).join(", ") || "none") +
      tile(n(q), "behind queued roles", q.map(c => esc(c.company)).join(", ") || "none");
  }
}

// Nav counts
if ($("nav-holds")) { const hn = (D.holds || []).filter(c => c.eligible === "now").reduce((s, c) => s + c.held.length, 0); $("nav-holds").textContent = `Holds (${hn} ready)`; }
if ($("nav-roles")) $("nav-roles").textContent = `Roles (${roles.filter(r => !r.closed && r.stage !== "sourced").length} open)`;
if ($("nav-network")) $("nav-network").textContent = `Network (${agencies.length} agencies)`;

// Step pages: 1 Prepare (prepare.html) › 2 Apply (apply.html) › 3 Follow-ups (followups.html). Data: DATA.work from
// scripts/apply_data.py. Clicks save to two db collections, one doc per role: `prepare-log` (review: approved | changes
// + note | notapplying) and `apply-log` (status applied | notapplying, pending pushes). scripts/apply_sync.py applies
// both to the records. Shared settings in `prefs`: apply-sla {days}, step-sort {mode}. Without db: this browser only.
// Review is recommended, never required: unreviewed kits show on both Prepare and Apply.
if ($("ap-cur") || $("pp-review") || $("fu-groups")) {
  const W = D.work || {kits: [], build: [], done: [], followups: [], sla_days: 5, backlog_days: 14};
  const PAGE = $("ap-cur") ? "apply" : $("pp-review") ? "prepare" : "follow";
  const todayISO = (() => { const d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); })();
  const days = (a, b) => Math.round((new Date(b + "T12:00:00") - new Date(a + "T12:00:00")) / 864e5);
  W.kits.concat(W.build).forEach(r => { r.age = Math.max(0, days(r.found, todayISO)); });
  const fmtd = d => d ? new Date(d.slice(0, 10) + "T12:00:00").toLocaleDateString("en-US", {month: "short", day: "numeric"}) : "";
  const LKEY = "steps-v1";
  let st = {alog: {}, plog: {}, flog: {}, sla: null, sort: "priority", said: {}, sel: {}};
  try { Object.assign(st, JSON.parse(localStorage.getItem(LKEY) || "{}")); } catch (e) {}
  const saveLocal = () => { try { localStorage.setItem(LKEY, JSON.stringify(st)); } catch (e) {} };
  let acoll = null, pcoll = null, dcoll = null, prefs = null, cur = null, slaEditing = false, changing = null;
  const note = (t, bad) => { const n = $("ap-note"); if (!n) return; n.textContent = t || ""; n.className = "apnote" + (bad ? " bad" : ""); };
  const sla = () => st.sla || W.sla_days;
  const aStat = id => (st.alog[id] && st.alog[id].status) || "";
  const pStat = id => (st.plog[id] && st.plog[id].status) || "";
  const pushesOf = r => (r.pushes || 0) + ((st.alog[r.id] && st.alog[r.id].push) || 0);
  const reviewOf = k => pStat(k.id) === "approved" || pStat(k.id) === "changes" ? pStat(k.id) : (k.reviewed || "");
  const dropped = r => aStat(r.id) === "notapplying" || pStat(r.id) === "notapplying";
  const ageCls = r => r.age > sla() ? "over" : r.age >= sla() - 1 ? "due" : "";
  const ageOld = r => r.age === 1 ? "1 day old" : `${r.age} days old`;
  const ageTxt = r => { const l = sla() - r.age; return l < 0 ? `${-l}d over` : l === 0 ? "due today" : `${l}d left`; };
  // Priority: days left on the SLA, with a 2-day head start per fit point above 3.
  const prio = r => (sla() - r.age) - 2 * ((r.fit || 3) - 3);
  const sorted = list => st.sort === "oldest" ? list.slice().sort((a, b) => a.found.localeCompare(b.found) || a.id.localeCompare(b.id))
    : list.slice().sort((a, b) => prio(a) - prio(b) || b.fit - a.fit || b.age - a.age || a.id.localeCompare(b.id));
  const sortName = () => st.sort === "oldest" ? "oldest first" : "by priority";
  const safeLink = u => /^https:\/\//i.test(u || "") ? u : "";
  const pl = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const LABEL = {applied: "applied", notapplying: "not applying", approved: "approved", changes: "changes requested"};

  const write = async (kind, r, patch) => {
    const logm = kind === "prepare" ? st.plog : st.alog, coll = kind === "prepare" ? pcoll : acoll;
    const prev = logm[r.id] || {};
    const next = Object.assign({status: "", push: 0, note: ""}, prev, patch, {id: r.id, kind, company: r.company, role: r.role, kit: r.kit || "", at: new Date().toISOString(), day: todayISO});
    const empty = !next.status && !next.push;
    if (empty) delete logm[r.id]; else logm[r.id] = next;
    saveLocal(); draw();
    if (coll) {
      try { empty ? await coll.doc(r.id).delete() : await coll.doc(r.id).set(next); note(""); }
      catch (e) { note("Couldn't save that click to the dashboard. It's kept in this browser for now; try again in a moment.", true); }
    }
  };
  const ageHTML = r => `<div class="age ${ageCls(r)}"><b>${ageTxt(r)}</b>${ageOld(r)}<br>found ${fmtd(r.found)}</div>`;
  const idTag = r => `<span class="num" style="color:var(--muted);font-weight:400">${esc(r.id)}</span>`;
  const stamp = (s, r, kind) => `<li class="rc done"><div class="age"><span class="stamp2 st-${s}">${esc(LABEL[s] || s)}</span></div><div><span class="co">${esc(r.company)}</span> <span class="ro">· ${esc(r.role)}</span>${s === "changes" && st.plog[r.id] && st.plog[r.id].note ? `<span class="dnote">Your note: “${esc(st.plog[r.id].note)}”</span>` : ""}</div><div class="side"><button type="button" class="act" data-undo="${kind}:${r.id}">Undo</button></div></li>`;

  // Shared header: tiles, SLA line, sort switch
  const header = (tiles) => {
    $("ap-today").innerHTML = tiles.map(([n, label, cls]) => `<div class="${cls || ""}"><b>${n}</b><span>${esc(label)}</span></div>`).join("");
    $("ap-sla").innerHTML = slaEditing
      ? `<label for="sla-days">SLA: apply within</label> <input id="sla-days" type="number" min="1" max="21" value="${sla()}"> <span>days of discovery</span> <button type="button" class="ask slabtn" data-sla="save">Save</button> <button type="button" class="slalink" data-sla="cancel">Cancel</button>`
      : `SLA: apply within <b>${sla()} days</b> of discovery, across Prepare and Apply. <button type="button" class="slalink" data-sla="edit">Change</button>`;
    document.querySelectorAll("[data-ap-sort]").forEach(b => { const on = b.dataset.apSort === st.sort; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
    if ($("ap-sortwhy")) $("ap-sortwhy").textContent = st.sort === "oldest" ? "" : "Days left on the SLA, with a 2-day head start per fit point above 3.";
  };

  // ---------- Apply ----------
  const reviewTag = k => {
    const s = reviewOf(k);
    if (s === "approved") return `<span class="tag fit4">Reviewed ✓</span>`;
    if (s === "changes") return `<a class="tag rvtag" href="prepare.html#k-${esc(k.id)}">Changes requested</a>`;
    return `<a class="tag rvtag" href="prepare.html#k-${esc(k.id)}">Not reviewed · review first</a>`;
  };
  const applyCard = (r, first) => {
    const s = aStat(r.id);
    if (s) return stamp(s, r, "apply");
    const pain = /portal|workday|account/i.test(r.platform + " " + r.portal), link = safeLink(r.link);
    return `<li class="rc${first ? " next" : ""}">${ageHTML(r)}
      <div>
        <div class="co">${esc(r.company)} ${idTag(r)}</div>
        <div class="ro">${esc(r.role)}</div>
        <div class="tags"><span class="tag ${pain ? "pain" : "plat"}">${esc(r.platform)}</span><span class="tag${r.fit >= 4 ? " fit4" : ""}">Fit ${esc(r.fit)}</span>${r.pay ? `<span class="tag">${esc(r.pay)}</span>` : ""}${r.location ? `<span class="tag">${esc(r.location)}</span>` : ""}${reviewTag(r)}</div>
        <div class="btns">${link ? `<a class="go" href="${esc(link)}" target="_blank" rel="noopener">Open application ↗<span class="sr"> (opens a new tab)</span></a>` : ""}<button type="button" class="copy" data-ask="Open kit ${esc(r.id)}">Open kit folder</button>${r.salary ? `<button type="button" class="copy" data-copy="${esc(r.salary.replace(/\s*\(.*$/, "").replace(/\.$/, ""))}">Copy salary</button>` : ""}<span class="copied" aria-live="polite"></span></div>
      </div>
      <div class="side">
        <button type="button" class="act applied" data-a-set="${r.id}:applied">Mark as done</button>
        <button type="button" class="act punt" data-a-push="${r.id}">Push to a later batch</button>
        <button type="button" class="act" data-a-set="${r.id}:notapplying">Do not apply</button>
      </div>
      <details class="more"><summary>Kit details</summary><dl>
        <dt>Upload</dt><dd>${(r.files || []).map(esc).join(", ") || "—"}</dd>
        <dt>Salary if asked</dt><dd>${esc(r.salary) || "—"}</dd>
        <dt>Portal</dt><dd>${esc(r.portal) || "—"}</dd>
        <dt>Gaps to know</dt><dd>${esc(r.gaps) || "—"}</dd>
        <dt>Kit folder</dt><dd class="num">${esc(r.kit)}</dd>
      </dl></details>
    </li>`;
  };
  const batches = () => {
    const base = sorted(W.kits.filter(k => pStat(k.id) !== "notapplying"));
    const n = Math.max(1, Math.ceil(base.length / 12)), size = Math.max(1, Math.ceil(base.length / n));
    const out = []; base.forEach((r, i) => { const k = Math.floor(i / size) + pushesOf(r); (out[k] = out[k] || []).push(r); });
    return out.filter(x => x && x.length);
  };
  const drawApply = () => {
    const all = batches(), live = W.kits.filter(k => !dropped(k) && !aStat(k.id));
    if (!all.length) { cur = 0; $("ap-h-cur").textContent = "Nothing to apply to"; $("ap-cur").innerHTML = `<li class="tbd">No kits waiting. Build some on the Prepare page.</li>`; $("ap-next").innerHTML = ""; $("ap-prog").innerHTML = ""; }
    else {
      if (cur === null || cur >= all.length) { const i = all.findIndex(b => b.some(r => !aStat(r.id))); cur = i < 0 ? 0 : i; }
      const b = all[cur], firstOpen = b.find(r => !aStat(r.id));
      $("ap-h-cur").textContent = `Batch ${cur + 1} of ${all.length}`;
      $("ap-cur-meta").textContent = `${pl(b.length, "role")} · ${sortName()}`;
      $("ap-cur").innerHTML = b.map(r => applyCard(r, r === firstOpen)).join("");
      $("ap-prog").innerHTML = b.map(r => `<i class="${aStat(r.id)}"></i>`).join("");
      $("ap-next").innerHTML = all.map((s, i) => i === cur ? "" : `<details class="sp"${i === cur + 1 ? " open" : ""}><summary><b>Batch ${i + 1}</b><span>${pl(s.length, "role")} · ${s.filter(r => reviewOf(r) === "approved").length} reviewed</span></summary><ul class="mini">${s.map(r => `<li><span class="mage ${ageCls(r)}">${aStat(r.id) ? esc(LABEL[aStat(r.id)]) : ageTxt(r)}</span><b>${esc(r.company)}</b><span class="mrole">${esc(r.role)}</span><span class="mmeta">${esc(r.platform)} · Fit ${esc(r.fit)}${reviewOf(r) === "approved" ? " · reviewed" : " · not reviewed"}${pushesOf(r) ? " · pushed" : ""}</span></li>`).join("")}</ul><button type="button" class="ask startbtn" data-start="${i}">Start this batch</button></details>`).join("") || `<p class="note">Nothing queued after this batch.</p>`;
    }
    const appliedToday = Object.values(st.alog).filter(v => v.status === "applied" && v.day === todayISO).length;
    const over = live.filter(r => r.age > sla()).length, due = live.filter(r => r.age === sla()).length;
    const unrev = live.filter(k => reviewOf(k) !== "approved").length;
    header([[appliedToday, "applied today", "good"], [all[cur] ? all[cur].filter(r => !aStat(r.id)).length : 0, "left in this batch"],
      [over, `past the ${sla()}-day SLA`, over ? "bad" : ""], [due, "due today"], [unrev, "not reviewed yet"]]);
    const nb = W.build.filter(r => r.recent && !dropped(r)).length;
    $("ap-prepnote").innerHTML = (nb || unrev) ? `On <a href="prepare.html">Prepare</a>: ${unrev ? pl(unrev, "kit") + " to review" : ""}${nb && unrev ? ", " : ""}${nb ? pl(nb, "role") + " waiting for a kit" : ""}.` : "";
    $("ap-done").innerHTML = (W.done || []).map(s => `<details class="sp donecard"><summary><b>${fmtd(s.date)}</b><span>${s.items.length} applied</span></summary><ol>${s.items.map(x => `<li><b>${esc(x.company)}</b> <small>· ${esc(x.role)} · now ${esc(x.stage)}</small></li>`).join("")}</ol></details>`).join("") || `<p class="note">No applications yet.</p>`;
  };

  // ---------- Prepare ----------
  const short = t => t;
  const reviewPacket = k => {
    const c = k.changes, v = k.review || {say: [], stories: []}, said = st.said[k.id] || {};
    const nsaid = v.say.filter((_, i) => said[i]).length;
    const changes = c ? `<div class="rsec"><h4>1. What changed <small>${pl(c.items.length, "change")} from the primary resume</small></h4><ul>${c.items.map(i => `<li><b>${esc(short(i.what))}</b>${i.now ? `: “${esc(i.now)}”` : ""}<span class="why">${esc(i.why)}</span></li>`).join("")}</ul></div>` : "";
    const say = `<div class="rsec"><h4>2. Say it out loud <small>${nsaid} of ${v.say.length} read</small></h4><ul class="say">${v.say.map((s, i) => `<li><label><input type="checkbox" data-say="${esc(k.id)}:${i}"${said[i] ? " checked" : ""}><span><span class="k">${esc(s.k)}:</span> ${esc(s.v)}${s.flag ? ` <span class="flag">resume-speak</span>` : ""}</span></label></li>`).join("")}</ul></div>`;
    let last = "";
    const stories = `<div class="rsec"><h4>3. Stories behind the top bullets <small>${v.stories.filter(s => s.story).length} of ${v.stories.length} have one · recommended, not required</small></h4><ul class="st">${v.stories.map(s => {
      const head = s.role !== last ? `<li class="rl">${esc(short(s.role))}</li>` : ""; last = s.role;
      return head + `<li><span class="dot ${s.story ? "y" : "n"}" aria-hidden="true">${s.story ? "✓" : "!"}</span><span>${esc(s.bullet)}<span class="s ${s.story ? "" : "n"}">${s.story ? "Story: " + esc(s.story) : "No story yet: be ready to talk it through"}</span></span></li>`; }).join("")}</ul></div>`;
    const ck = k.checks;
    const checks = ck ? `<div class="rsec"><h4>4. Resume checks <small>${esc(ck.summary)} · recommendations, nothing changed</small></h4>${ck.groups.map(g => `<p class="ckh"><b>${esc(g.title)}</b></p><ul class="ck">${g.items.map(i => `<li${i.sub ? ' class="sub"' : ""}>${esc(i.t)}</li>`).join("")}</ul>`).join("")}</div>` : "";
    if (!v.say.length && !v.stories.length) return changes + `<div class="rsec"><p class="note">Built before agentCV 0.9.7, so this kit has no read-aloud list or stories. Every new kit has them (or ask your agent to rebuild this kit's changelog).</p></div>` + checks;
    return changes + say + stories + checks;
  };
  const reviewCard = (k, first) => {
    const s = pStat(k.id) === "changes" || pStat(k.id) === "approved" || pStat(k.id) === "notapplying" ? pStat(k.id) : "";
    if (s) return stamp(s, k, "prepare");
    const c = k.changes || {}, v = k.review || {say: [], stories: []};
    const nsaid = v.say.filter((_, i) => (st.said[k.id] || {})[i]).length;
    const checks = [
      c.missing ? `<span class="chk bad">${pl(c.missing, "missing reason")}</span>` : `<span class="chk ok">every change has a reason</span>`,
      `<span class="chk ${nsaid >= v.say.length ? "ok" : "warn"}" data-saychip="${esc(k.id)}">read aloud ${nsaid}/${v.say.length}</span>`,
      c.nostory ? `<span class="chk warn">${pl(c.nostory, "bullet")} without a story</span>` : `<span class="chk ok">stories for all top bullets</span>`];
    if (k.checks) checks.push(k.checks.look ? `<span class="chk warn">${pl(k.checks.look, "resume check")} to look at</span>` : `<span class="chk ok">resume checks clean</span>`);
    const link = safeLink(k.link);
    const form = changing === k.id ? `<div class="chgform"><label for="note-${esc(k.id)}">What should change? Your agent picks this up on the next sync.</label><textarea id="note-${esc(k.id)}"></textarea><div><button type="button" class="act punt" data-p-sendchg="${esc(k.id)}">Send to Claude</button><button type="button" class="pill" data-p-cancelchg="1">Cancel</button></div></div>` : "";
    const was = k.reviewed === "changes" ? `<span class="chk warn">changes requested${k.review_note ? ": " + esc(k.review_note) : ""}</span>` : "";
    return `<li class="rc" id="k-${esc(k.id)}">${ageHTML(k)}
      <div>
        <div class="co">${esc(k.company)} ${idTag(k)}</div>
        <div class="ro">${esc(k.role)}</div>
        <div class="tags"><span class="tag plat">${esc(k.platform)}</span><span class="tag${k.fit >= 4 ? " fit4" : ""}">Fit ${esc(k.fit)}</span>${k.pay ? `<span class="tag">${esc(k.pay)}</span>` : ""}</div>
        ${k.gaps ? `<div class="gaps"><b>Gaps to know</b> ${esc(k.gaps)}</div>` : ""}
        <div class="btns">${was}${checks.join("")}</div>
        <div class="btns"><button type="button" class="copy" data-ask="Open kit ${esc(k.id)}">Open kit folder</button>${link ? `<a class="pill" href="${esc(link)}" target="_blank" rel="noopener">Posting ↗<span class="sr"> (opens a new tab)</span></a>` : ""}<span class="copied" aria-live="polite"></span></div>
      </div>
      <div class="side">
        <button type="button" class="act applied" data-p-set="${esc(k.id)}:approved">Approve</button>
        <button type="button" class="act punt" data-p-chg="${esc(k.id)}">Needs changes</button>
        <button type="button" class="act" data-p-set="${esc(k.id)}:notapplying">Do not apply</button>
      </div>
      ${form}
      <details class="rvw"${first ? " open" : ""}><summary>Review this kit</summary>${reviewPacket(k)}</details>
    </li>`;
  };
  const buildCard = r => {
    const s = pStat(r.id);
    if (s === "notapplying") return `<li><span class="mage">not applying</span><b>${esc(r.company)} <span class="num">${esc(r.id)}</span></b><span class="mrole">${esc(r.role)}</span><span class="wbtns"><button type="button" class="pill" data-undo="prepare:${esc(r.id)}">Undo</button></span></li>`;
    const on = !!st.sel[r.id];
    return `<li class="${on ? "sel" : ""}"><span class="mage ${ageCls(r)}">${ageTxt(r)}</span><b>${esc(r.company)} <span class="num">${esc(r.id)}</span></b><span class="mrole">${esc(r.role)}</span><span class="mmeta">Fit ${esc(r.fit)} · found ${fmtd(r.found)}${r.pay ? " · " + esc(r.pay) : ""}</span>${r.note ? `<span class="mnote">${esc(r.note)}</span>` : ""}<span class="gaps small"><b>Gaps to know</b> ${r.gaps ? esc(r.gaps) : "None noted at screening. Your agent adds them when it builds the kit."}</span>${r.screen ? `<details class="scr"><summary>Screening notes</summary><p>${esc(r.screen)}</p></details>` : ""}<span class="wbtns"><button type="button" class="pill${on ? " on" : ""}" aria-pressed="${on}" data-p-pick="${esc(r.id)}">${on ? "Selected ✓" : "Build this kit"}</button><button type="button" class="pill" data-p-set="${esc(r.id)}:notapplying">Do not apply</button></span></li>`;
  };
  const drawPrepare = () => {
    const rev = sorted(W.kits.filter(k => k.reviewed !== "approved" && !aStat(k.id) && aStat(k.id) !== "notapplying"));
    const openRev = rev.filter(k => !pStat(k.id));
    const first = openRev[0];
    $("pp-review-meta").textContent = `${pl(openRev.length, "kit")} · ${sortName()}`;
    $("pp-review").innerHTML = rev.map(k => reviewCard(k, k === first)).join("") || `<li class="tbd">Every kit is reviewed.</li>`;
    const recent = sorted(W.build.filter(r => r.recent)), back = sorted(W.build.filter(r => !r.recent));
    const nsel = W.build.filter(r => st.sel[r.id] && !pStat(r.id)).length;
    $("pp-build-meta").textContent = `${pl(recent.filter(r => !pStat(r.id)).length, "role")} · ${sortName()} · ${nsel} selected`;
    $("pp-build").innerHTML = recent.map(buildCard).join("") || `<li class="tbd">Nothing new to build.</li>`;
    $("pp-backlog-wrap").hidden = !back.length;
    $("pp-backlog-sum").textContent = `Backlog: ${pl(back.filter(r => !pStat(r.id)).length, "role")} shortlisted more than ${W.backlog_days} days ago`;
    $("pp-backlog").innerHTML = back.map(buildCard).join("");
    const liveB = recent.filter(r => !pStat(r.id)), over = liveB.concat(openRev).filter(r => r.age > sla()).length;
    const approvedToday = Object.values(st.plog).filter(v => v.status === "approved" && v.day === todayISO).length;
    header([[liveB.length, "to build"], [openRev.length, "to review"], [approvedToday, "approved today", "good"], [over, `past the ${sla()}-day SLA`, over ? "bad" : ""]]);
  };

  // ---------- Follow-ups ----------
  // Follow-up Dismiss (the user won't chase every employer that doesn't reply): writes to the `dismissed` collection
  // as {id: fu_<role>_<due>, rows, followup: true}; scripts/apply_dismissals.py then sets next_action "No follow-up"
  // so the role leaves this page. The due date in the id means a new follow-up for the same role shows again.
  const fuKey = r => `fu_${r.id}_${r.due}`;
  const fuGone = r => !!st.flog[fuKey(r)];
  const fuWrite = async (list, on) => {
    list.forEach(r => { const k = fuKey(r); if (on) st.flog[k] = {id: k, title: `Follow up: ${r.company} (${r.id})`, kind: "Follow-up", rows: [r.id], followup: true, later: false, at: new Date().toISOString(), by: "user: Follow-ups page"}; else delete st.flog[k]; });
    saveLocal(); draw();
    if (dcoll) {
      try { await Promise.all(list.map(r => on ? dcoll.doc(fuKey(r)).set(st.flog[fuKey(r)]) : dcoll.doc(fuKey(r)).delete())); note(""); }
      catch (e) { note("Couldn't save that to the dashboard. It's kept in this browser for now; try again in a moment.", true); }
    }
  };
  const drawFollow = () => {
    const add = n => { const d = new Date(todayISO + "T12:00:00"); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
    const g = [["Overdue", r => r.due < todayISO], ["Due this week", r => r.due >= todayISO && r.due <= add(7)], ["Next week", r => r.due > add(7) && r.due <= add(14)], ["Later", r => r.due > add(14)]];
    const groups = g.map(([t, f]) => [t, W.followups.filter(f)]);
    const live = l => l.filter(r => !fuGone(r));
    const nGone = W.followups.filter(fuGone).length;
    $("fu-today").innerHTML = groups.map(([t, l], i) => `<div class="${i === 0 && live(l).length ? "bad" : ""}"><b>${live(l).length}</b><span>${esc(t.toLowerCase())}</span></div>`).join("") + `<div><b>${nGone}</b><span>dismissed</span></div>`;
    $("fu-groups").innerHTML = groups.filter(([, l]) => l.length).map(([t, l], gi) => {
      const lv = live(l), gone = l.filter(fuGone);
      const bulk = lv.length > 1 ? `<button type="button" class="act" data-fu-all="${gi}">Dismiss all ${lv.length}</button>` : "";
      return `<section><div class="fuhead"><h2>${esc(t)} <small class="meta">${lv.length}${l.length > lv.length ? ` · ${l.length - lv.length} dismissed` : ""}</small></h2>${bulk}</div><ul class="fu">${lv.map(r => { const link = safeLink(r.link);
      return `<li><div class="fdue${r.due < todayISO ? " over" : ""}"><b>${fmtd(r.due)}</b>${r.silent != null ? `${r.silent}d since contact` : ""}</div><div><div class="co">${esc(r.company)} ${idTag(r)} <span class="tag">${esc(r.stage)}</span></div><div class="ro">${esc(r.role)}</div><div class="fnext">${esc(r.next)}</div><div class="btns"><button type="button" class="copy" data-ask="Outline a follow-up for ${esc(r.id)} (${esc(r.company)})">Ask for an outline</button>${link ? `<a class="pill" href="${esc(link)}" target="_blank" rel="noopener">Posting ↗<span class="sr"> (opens a new tab)</span></a>` : ""}${calBtn(r.cal)}<button type="button" class="act fdis" data-fu-dis="${esc(r.id)}">Dismiss<span class="sr"> follow-up for ${esc(r.company)}</span></button><span class="copied" aria-live="polite"></span></div></div></li>`; }).join("")}</ul>${gone.length ? `<details class="fugone"><summary>${gone.length} dismissed</summary><ul class="fu">${gone.map(r => `<li class="fgone"><div class="fdue"><span class="stamp2">dismissed</span></div><div><span class="co">${esc(r.company)}</span> <span class="ro">· ${esc(r.role)}</span></div><div><button type="button" class="act" data-fu-undo="${esc(r.id)}">Undo<span class="sr"> dismiss for ${esc(r.company)}</span></button></div></li>`).join("")}</ul></details>` : ""}</section>`; }).join("") || `<p class="note">No follow-ups due.</p>`;
    W._groups = groups;
  };

  const draw = () => { if (PAGE === "apply") drawApply(); else if (PAGE === "prepare") drawPrepare(); else drawFollow(); };
  const byId = id => W.kits.find(r => r.id === id) || W.build.find(r => r.id === id);

  document.addEventListener("change", e => {
    const d = e.target.dataset && e.target.dataset.say; if (!d) return;
    const [id, i] = d.split(":"); (st.said[id] = st.said[id] || {})[i] = e.target.checked; saveLocal();
    const k = byId(id), n = k.review.say.filter((_, j) => st.said[id][j]).length;
    const h = e.target.closest(".rsec").querySelector("small"); h.textContent = `${n} of ${k.review.say.length} read`;
    const chip = document.querySelector(`[data-saychip="${id}"]`); if (chip) { chip.textContent = `read aloud ${n}/${k.review.say.length}`; chip.className = "chk " + (n >= k.review.say.length ? "ok" : "warn"); }
  });
  document.addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b || !b.closest(".ap")) return;
    const d = b.dataset;
    const flash = (el, t) => { if (el) { el.textContent = t; setTimeout(() => { el.textContent = ""; }, 4000); } };
    const copy = (t, ask) => { try { navigator.clipboard.writeText(t); } catch (x) {} flash(b.parentElement.querySelector(".copied"), ask ? `Copied “${t}”. Paste it into the chat.` : `Copied ${t}`); };
    if (d.ask) copy(d.ask, true);
    else if (d.copy) copy(d.copy, false);
    else if (d.aSet) { const [id, s] = d.aSet.split(":"); const r = byId(id); if (r) write("apply", r, {status: s}); }
    else if (d.aPush) { const r = byId(d.aPush); if (r) write("apply", r, {push: ((st.alog[r.id] && st.alog[r.id].push) || 0) + 1}); }
    else if (d.pSet) { const [id, s] = d.pSet.split(":"); const r = byId(id); if (r) { changing = null; write("prepare", r, {status: s}); } }
    else if (d.pChg) { changing = d.pChg; draw(); const t = $("note-" + d.pChg); if (t) t.focus(); }
    else if (d.pCancelchg) { changing = null; draw(); }
    else if (d.pSendchg) { const t = $("note-" + d.pSendchg).value.trim(); if (!t) { $("note-" + d.pSendchg).focus(); return; } const r = byId(d.pSendchg); changing = null; write("prepare", r, {status: "changes", note: t}); }
    else if (d.fuDis) { const r = W.followups.find(x => x.id === d.fuDis); if (r) fuWrite([r], true); }
    else if (d.fuUndo) { const r = W.followups.find(x => x.id === d.fuUndo); if (r) fuWrite([r], false); }
    else if (d.fuAll) { const l = W._groups[+d.fuAll][1].filter(r => !fuGone(r)); if (l.length) fuWrite(l, true); }
    else if (d.undo) { const [kind, id] = d.undo.split(":"); const r = byId(id); if (r) write(kind, r, {status: "", note: ""}); }
    else if (d.pPick) { st.sel[d.pPick] = !st.sel[d.pPick]; saveLocal(); draw(); }
    else if (d.ppSel) { st.sel = {}; if (d.ppSel === "due") W.build.filter(r => r.recent && !pStat(r.id) && r.age >= sla() - 1).forEach(r => { st.sel[r.id] = true; }); saveLocal(); draw(); }
    else if (d.ppBuildsel) {
      const ids = sorted(W.build.filter(r => st.sel[r.id] && !pStat(r.id))).map(r => r.id);
      if (!ids.length) { flash($("pp-buildmsg"), "Select at least one role first."); return; }
      const t = `Build kits for ${ids.join(", ")}`; try { navigator.clipboard.writeText(t); } catch (x) {}
      flash($("pp-buildmsg"), `Copied “${t}”. Paste it into the chat.`);
    }
    else if (d.start) { cur = +d.start; draw(); window.scrollTo({top: 0, behavior: "smooth"}); }
    else if (d.apSort) { st.sort = d.apSort; saveLocal(); draw(); if (prefs) prefs.doc("step-sort").set({mode: st.sort, at: new Date().toISOString()}).catch(() => {}); }
    else if (d.sla === "edit") { slaEditing = true; draw(); const f = $("sla-days"); f.focus(); f.select(); }
    else if (d.sla === "cancel") { slaEditing = false; draw(); }
    else if (d.sla === "save") {
      const v = Math.round(+$("sla-days").value); slaEditing = false;
      if (v >= 1 && v <= 21) { st.sla = v; saveLocal(); if (prefs) prefs.doc("apply-sla").set({days: v, at: new Date().toISOString()}).catch(() => note("Couldn't save the SLA to the dashboard.", true)); }
      draw();
    }
  });
  document.addEventListener("keydown", e => {
    if (!e.target || e.target.id !== "sla-days") return;
    if (e.key === "Enter") document.querySelector('[data-sla="save"]').click();
    if (e.key === "Escape") document.querySelector('[data-sla="cancel"]').click();
  });
  const jump = () => { const h = location.hash; if (!/^#k-\d{3}$/.test(h)) return; const el = document.querySelector(h); if (el) { const det = el.querySelector("details.rvw"); if (det) det.open = true; el.scrollIntoView({block: "start"}); } };
  draw(); if (PAGE === "prepare") jump();
  if (window.claude && window.claude.use) window.claude.use("db").then(db => {
    if (!db) { note("Saving in this browser only (the dashboard database isn't available here)."); return; }
    acoll = db.collection("apply-log"); pcoll = db.collection("prepare-log"); prefs = db.collection("prefs");
    const known = id => W.kits.some(r => r.id === id) || W.build.some(r => r.id === id);
    const listen = (coll, key) => coll.onSnapshot(snap => {
      const next = {}; snap.docs.forEach(x => { const v = x.data(); if (v && v.id && known(v.id)) next[v.id] = v; });
      st[key] = next; saveLocal(); draw();
    }, () => note("Couldn't load your saved clicks from the dashboard; showing this browser's copy.", true));
    listen(acoll, "alog"); listen(pcoll, "plog");
    if (PAGE === "follow") { dcoll = db.collection("dismissed");
      dcoll.onSnapshot(snap => { const next = {}; snap.docs.forEach(x => { const v = x.data(); if (v && typeof v.id === "string" && v.id.startsWith("fu_")) next[v.id] = v; }); st.flog = next; saveLocal(); draw(); }, () => {}); }
    prefs.doc("apply-sla").onSnapshot(x => { const v = x && x.exists !== false && x.data ? x.data() : null; if (v && v.days >= 1 && v.days <= 21 && !slaEditing) { st.sla = v.days; draw(); } }, () => {});
    prefs.doc("step-sort").onSnapshot(x => { const v = x && x.exists !== false && x.data ? x.data() : null; if (v && (v.mode === "priority" || v.mode === "oldest") && v.mode !== st.sort) { st.sort = v.mode; draw(); } }, () => {});
  }).catch(() => {});
}
})();

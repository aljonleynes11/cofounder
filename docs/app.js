(function () {
  "use strict";

  var KEY = "cofounder-feed";
  var MARKS = ["saved", "applied", "hidden", "seen", "contacted"];
  var MAIL_KEY = "cofounder-mail";
  var CONTACT_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  var TEMPLATES = {
    founding: {
      subject: "Founding engineer: {title}",
      body: "Hi, I saw your post for {title} at {company}. I am a full-stack mobile and AI developer (Flutter, Laravel, n8n, LLM integrations) with 6+ years of experience, I have led a team of 3 developers, and I am based in the Philippines. I would like to talk about joining early as a founding engineer or cofounder. Portfolio: https://aljonleynes11.github.io/me. Thanks, Aljon"
    },
    tech: {
      subject: "Application: {title}",
      body: "Hi, I am applying for {title} at {company}. I am a full-stack mobile and AI developer (Flutter, Laravel, n8n, LLM integrations) with 6+ years of experience, I have led a team of 3 developers, and I am based in the Philippines. Could you tell me more about the role and the working hours? Portfolio: https://aljonleynes11.github.io/me. Thanks, Aljon"
    },
    lead: {
      subject: "Re: {title}",
      body: "Hi, I saw your post: {title}. I work with reSolvr Digital, where we build chatbots, workflow automation, CRM integrations, booking systems and mobile apps for small businesses. I can send a short plan and a fixed price after a quick call. Portfolio: https://aljonleynes11.github.io/me. Thanks, Aljon"
    },
    other: {
      subject: "Interested: {title}",
      body: "Hi, I am interested in {title} at {company}.\nI am a full-stack mobile and AI developer. Portfolio: https://aljonleynes11.github.io/me. Thanks, Aljon"
    }
  };
  var ROLE_LABELS = {
    founding: "Founding", lead: "Client leads", tech: "Tech", annotation: "Annotation",
    playtest: "Play testing", trading: "Trading", gov: "Gov jobs", other: "Other"
  };
  var EMP_LABELS = { "part-time": "Part-time", "contract": "Contract", "freelance": "Freelance" };

  var feed = document.getElementById("feed");
  var store = { saved: [], applied: [], hidden: [], seen: [], contacted: [] };
  var mailSettings = { zoho: "", gmail: "", sender: "gmail" };
  var existed = false;
  var data = null;
  var sample = false;
  var newIds = {};
  var sourceByName = {};
  var filters = { roles: [], emps: [], hours: [], sources: [], q: "", view: "all", sort: "best" };

  // ---------- localStorage (blocked storage must not break the page) ----------

  function readStore() {
    var raw = null;
    try { raw = localStorage.getItem(KEY); } catch (e) { return false; }
    if (raw === null) return false;
    try {
      var o = JSON.parse(raw);
      MARKS.forEach(function (k) {
        if (o && Array.isArray(o[k])) store[k] = o[k];
      });
    } catch (e) { /* corrupt value: keep empty marks */ }
    return true;
  }

  function writeStore() {
    try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) { /* storage blocked */ }
  }

  function readMail() {
    try {
      var o = JSON.parse(localStorage.getItem(MAIL_KEY));
      if (o && typeof o === "object") {
        ["zoho", "gmail", "sender"].forEach(function (k) {
          if (typeof o[k] === "string") mailSettings[k] = o[k];
        });
      }
    } catch (e) { /* blocked or corrupt: keep defaults */ }
  }

  function writeMail() {
    try { localStorage.setItem(MAIL_KEY, JSON.stringify(mailSettings)); } catch (e) { /* storage blocked */ }
  }

  function marked(list, id) {
    return store[list].indexOf(id) >= 0;
  }

  function toggleMark(list, id) {
    var i = store[list].indexOf(id);
    if (i >= 0) store[list].splice(i, 1); else store[list].push(id);
    writeStore();
  }

  // ---------- helpers that build DOM only with textContent / createElement ----------

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function safeHref(u) {
    return typeof u === "string" && (u.indexOf("https://") === 0 || u.indexOf("http://") === 0) ? u : null;
  }

  function extLink(text, href, cls) {
    var a = el("a", cls, text);
    var h = safeHref(href);
    if (h) {
      a.href = h;
      a.target = "_blank";
      a.rel = "noopener";
    }
    return a;
  }

  function setStatus(text) {
    document.getElementById("status").textContent = text;
  }

  function formatDate(iso) {
    var d = new Date(iso);
    return isNaN(d.getTime()) ? String(iso) : d.toLocaleString();
  }

  function ageText(iso) {
    var t = Date.parse(iso);
    if (isNaN(t)) return "";
    var days = Math.floor((Date.now() - t) / 86400000);
    if (days <= 0) return "today";
    return days === 1 ? "1 day ago" : days + " days ago";
  }

  function money(n) {
    return Math.round(n).toLocaleString("en-US");
  }

  function formatSalary(s) {
    if (!s) return "Salary not stated";
    var lo = s.min != null;
    var hi = s.max != null;
    if (lo && hi) {
      return s.min === s.max
        ? "~PHP " + money(s.min) + "/mo"
        : "~PHP " + money(s.min) + "–" + money(s.max) + "/mo";
    }
    if (lo) return "from ~PHP " + money(s.min) + "/mo";
    if (hi) return "~PHP " + money(s.max) + "/mo";
    return "Salary not stated";
  }

  // ---------- filtering ----------

  function matches(job, words) {
    var f = filters;
    if ((f.view === "all" || f.view === "new") && marked("hidden", job.id)) return false;
    if (f.view === "new" && !newIds[job.id]) return false;
    if (f.view === "saved" && !marked("saved", job.id)) return false;
    if (f.view === "applied" && !marked("applied", job.id)) return false;
    if (f.view === "hidden" && !marked("hidden", job.id)) return false;
    if (f.view === "contacted" && !marked("contacted", job.id)) return false;

    if (f.hours.length ? f.hours.indexOf(job.hours_fit) < 0 : (job.hours_fit === "bad" && (f.view === "all" || f.view === "new"))) return false;
    if (f.roles.length && f.roles.indexOf(job.role_type) < 0) return false;
    if (f.emps.length && !(job.employment || []).some(function (e) { return f.emps.indexOf(e) >= 0; })) return false;
    if (f.sources.length && f.sources.indexOf(job.source) < 0) return false;

    if (words.length) {
      var hay = [job.title, job.company, job.excerpt, job.location,
        (job.tags || []).join(" "), (job.stack || []).join(" ")].join(" ").toLowerCase();
      for (var i = 0; i < words.length; i++) {
        if (hay.indexOf(words[i]) < 0) return false;
      }
    }
    return true;
  }

  // ---------- rendering ----------

  function badge(parent, text, cls) {
    parent.appendChild(el("span", "badge " + cls, text));
  }

  function actionButton(id, list, label) {
    var b = el("button", "btn", label);
    b.type = "button";
    b.setAttribute("data-id", id);
    b.setAttribute("data-action", list);
    b.setAttribute("aria-pressed", marked(list, id) ? "true" : "false");
    b.addEventListener("click", function () {
      toggleMark(list, id);
      render();
      var all = feed.querySelectorAll("button[data-action]");
      for (var i = 0; i < all.length; i++) {
        if (all[i].getAttribute("data-id") === id && all[i].getAttribute("data-action") === list) {
          all[i].focus();
        }
      }
    });
    return b;
  }

  function card(job) {
    var li = el("li", "card");

    var head = el("div", "card-head");
    var h = el("h2", "title");
    h.appendChild(extLink(job.title, job.url));
    head.appendChild(h);
    if (newIds[job.id]) head.appendChild(el("span", "badge new", "New"));
    li.appendChild(head);

    var meta = el("p", "meta");
    var age = ageText(job.posted_at);
    if (job.source === "govasti" && age) age = "first seen " + age;
    var closes = job.role_type === "gov" && job.expires_at ? "Closes " + new Date(job.expires_at).toLocaleDateString() : "";
    [job.company, job.location, age, closes].forEach(function (t) {
      if (!t) return;
      if (meta.childNodes.length) meta.appendChild(document.createTextNode(" · "));
      meta.appendChild(el("span", "", t));
    });
    if (meta.childNodes.length) li.appendChild(meta);

    var src = sourceByName[job.source] || { label: job.source, homepage: null };
    var via = el("p", "via");
    via.appendChild(document.createTextNode("via "));
    via.appendChild(extLink(src.label || job.source, src.homepage));
    li.appendChild(via);

    var badges = el("div", "badges");
    badge(badges, ROLE_LABELS[job.role_type] || job.role_type, "role");
    (job.employment || []).forEach(function (e) {
      badge(badges, EMP_LABELS[e] || e, "emp");
    });
    badge(badges, "Hours " + job.hours_fit, "hours");
    li.appendChild(badges);

    li.appendChild(el("p", "salary", formatSalary(job.salary_php)));
    li.appendChild(el("p", "excerpt", job.excerpt || ""));

    if (job.reasons && job.reasons.length) {
      var why = el("div", "why");
      why.appendChild(el("p", "", "Why this fits you"));
      var ul = el("ul");
      job.reasons.forEach(function (r) { ul.appendChild(el("li", "", r)); });
      why.appendChild(ul);
      li.appendChild(why);
    }

    var actions = el("div", "actions");
    actions.appendChild(actionButton(job.id, "saved", "Save"));
    actions.appendChild(actionButton(job.id, "applied", "Applied"));
    actions.appendChild(actionButton(job.id, "contacted", "Contacted"));
    actions.appendChild(actionButton(job.id, "hidden", "Hide"));
    var send = el("button", "btn", "Send email");
    send.type = "button";
    send.setAttribute("data-id", job.id);
    send.setAttribute("data-action", "mail");
    send.addEventListener("click", function () { openMail(job); });
    actions.appendChild(send);
    li.appendChild(actions);

    return li;
  }

  function render() {
    if (!data) return;
    var words = filters.q.toLowerCase().split(/\s+/).filter(Boolean);
    var jobs = data.jobs.filter(function (j) { return matches(j, words); });
    if (filters.sort === "newest") {
      jobs = jobs.slice().sort(function (a, b) {
        return (Date.parse(b.posted_at) || 0) - (Date.parse(a.posted_at) || 0);
      });
    }
    feed.replaceChildren(...jobs.map(card));
    document.getElementById("count").textContent =
      jobs.length + " of " + data.jobs.length + " jobs shown";
  }

  function bindChip(btn) {
    btn.addEventListener("click", function () {
      var list = filters[btn.getAttribute("data-group")];
      var v = btn.getAttribute("data-value");
      var i = list.indexOf(v);
      if (i >= 0) list.splice(i, 1); else list.push(v);
      btn.setAttribute("aria-pressed", i < 0 ? "true" : "false");
      updateFilterSummary();
      render();
    });
  }

  function buildSourceChips() {
    var box = document.getElementById("source-chips");
    data.sources.forEach(function (s) {
      var b = el("button", "chip", s.label || s.name);
      b.type = "button";
      b.setAttribute("data-group", "sources");
      b.setAttribute("data-value", s.name);
      b.setAttribute("aria-pressed", "false");
      bindChip(b);
      box.appendChild(b);
    });
  }

  function renderLastRun() {
    var p = document.getElementById("lastrun");
    p.textContent = "Last run: " + formatDate(data.generated_at);
    data.sources.forEach(function (s) {
      p.appendChild(document.createTextNode(" · "));
      if (s.ok) {
        p.appendChild(document.createTextNode(s.label + " " + s.kept));
      } else {
        var sp = el("span", "", s.label + " failed");
        sp.title = s.error || "";
        p.appendChild(sp);
      }
    });
  }

  // ---------- filter summary ----------

  function updateFilterSummary() {
    var n = filters.roles.length + filters.emps.length + filters.hours.length + filters.sources.length;
    document.querySelector("details.filters > summary").textContent = n ? "Filters (" + n + " on)" : "Filters";
  }

  // ---------- send email panel (stores nothing but the two addresses and the sender) ----------

  var mail = document.getElementById("mail");
  var mailBackdrop = document.getElementById("mail-backdrop");
  var mailJob = null;

  function enc(s) { return encodeURIComponent(s); }

  function fill(s, job) {
    return s.split("{title}").join(job.title).split("{company}").join(job.company || "your team");
  }

  function showMailFrom() {
    var gmail = document.getElementById("mail-from").value === "gmail";
    document.getElementById("mail-open").textContent = gmail ? "Open in Gmail" : "Open in Zoho Mail";
    document.getElementById("mail-hint").textContent = gmail ? "" :
      "Works when Zoho Mail is your browser's mail handler (Zoho: Settings > System > Mail To Handlers). Otherwise use Copy and paste into Zoho.";
  }

  function markContacted() {
    if (!mailJob) return;
    if (!marked("contacted", mailJob.id)) toggleMark("contacted", mailJob.id);
    render();
  }

  function openMail(job) {
    mailJob = job;
    var tpl = TEMPLATES[job.role_type] || TEMPLATES.other;
    var ok = typeof job.contact === "string" && CONTACT_RE.test(job.contact);
    document.getElementById("mail-to").value = ok ? job.contact : "";
    document.getElementById("mail-subject").value = fill(tpl.subject, job);
    document.getElementById("mail-body").value = fill(tpl.body, job);
    document.getElementById("mail-status").textContent = "";
    showMailFrom();
    mailBackdrop.hidden = false;
    mail.hidden = false;
    void mail.offsetWidth;
    mail.classList.add("open");
    document.getElementById("mail-to").focus();
  }

  function closeMail() {
    if (mail.hidden) return;
    var id = mailJob ? mailJob.id : null;
    mail.classList.remove("open");
    mail.hidden = true;
    mailBackdrop.hidden = true;
    mailJob = null;
    var b = id ? feed.querySelector('button[data-action="mail"][data-id="' + id + '"]') : null;
    if (b) b.focus();
  }

  function openInMail() {
    if (!mailJob) return;
    var to = document.getElementById("mail-to").value;
    var subject = document.getElementById("mail-subject").value;
    var body = document.getElementById("mail-body").value;
    if (document.getElementById("mail-from").value === "gmail") {
      var gmailAddress = document.getElementById("mail-gmail-addr").value.trim();
      window.open("https://mail.google.com/mail/?view=cm&fs=1&to=" + enc(to) + "&su=" + enc(subject) +
        "&body=" + enc(body) + (gmailAddress ? "&authuser=" + enc(gmailAddress) : ""), "_blank", "noopener");
    } else {
      window.location.href = "mailto:" + enc(to) + "?subject=" + enc(subject) + "&body=" + enc(body);
    }
    markContacted();
  }

  function copyMail() {
    var to = document.getElementById("mail-to").value;
    var subject = document.getElementById("mail-subject").value;
    var body = document.getElementById("mail-body").value;
    var text = "To: " + to + "\nSubject: " + subject + "\n\n" + body;
    var status = document.getElementById("mail-status");

    function copied() {
      status.textContent = "Copied";
      setTimeout(function () { status.textContent = ""; }, 2000);
      markContacted();
    }

    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      mail.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      mail.removeChild(ta);
      if (ok) copied(); else status.textContent = "Copy failed: select the text and copy it by hand.";
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(copied, fallback);
    } else {
      fallback();
    }
  }

  // ---------- startup ----------

  function getJSON(url) {
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error(url + " " + r.status);
      return r.json();
    });
  }

  function loadData() {
    return getJSON("jobs.json").then(
      function (d) { return { data: d, sample: false }; },
      function () {
        return getJSON("jobs.sample.json").then(function (d) { return { data: d, sample: true }; });
      }
    );
  }

  function start(res) {
    data = res.data;
    sample = res.sample;

    data.sources.forEach(function (s) { sourceByName[s.name] = s; });

    var seen = {};
    store.seen.forEach(function (id) { seen[id] = true; });
    newIds = {};
    if (existed) {
      data.jobs.forEach(function (j) { if (!seen[j.id]) newIds[j.id] = true; });
    }
    store.seen = data.jobs.map(function (j) { return j.id; });
    writeStore();

    buildSourceChips();
    renderLastRun();
    setStatus(sample ? "Showing sample data" : "");
    render();
  }

  function init() {
    existed = readStore();

    readMail();
    document.getElementById("mail-from").value = mailSettings.sender === "zoho" ? "zoho" : "gmail";
    document.getElementById("mail-zoho-addr").value = mailSettings.zoho;
    document.getElementById("mail-gmail-addr").value = mailSettings.gmail;
    showMailFrom();
    document.getElementById("mail-from").addEventListener("change", function (e) {
      mailSettings.sender = e.target.value;
      writeMail();
      showMailFrom();
    });
    document.getElementById("mail-zoho-addr").addEventListener("input", function (e) {
      mailSettings.zoho = e.target.value;
      writeMail();
    });
    document.getElementById("mail-gmail-addr").addEventListener("input", function (e) {
      mailSettings.gmail = e.target.value;
      writeMail();
    });
    document.getElementById("mail-open").addEventListener("click", openInMail);
    document.getElementById("mail-copy").addEventListener("click", copyMail);
    document.getElementById("mail-close").addEventListener("click", closeMail);
    mailBackdrop.addEventListener("click", closeMail);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeMail(); });

    document.querySelectorAll("button.chip[data-group]").forEach(bindChip);

    document.getElementById("q").addEventListener("input", function (e) {
      filters.q = e.target.value;
      render();
    });
    document.getElementById("view").addEventListener("change", function (e) {
      filters.view = e.target.value;
      render();
    });
    document.getElementById("sort").addEventListener("change", function (e) {
      filters.sort = e.target.value;
      render();
    });
    document.getElementById("clear").addEventListener("click", function () {
      filters.roles = [];
      filters.emps = [];
      filters.hours = [];
      filters.sources = [];
      filters.q = "";
      filters.view = "all";
      document.getElementById("q").value = "";
      document.getElementById("view").value = "all";
      document.querySelectorAll("button.chip[data-group]").forEach(function (b) {
        b.setAttribute("aria-pressed", "false");
      });
      updateFilterSummary();
      render();
    });

    loadData().then(start, function () {
      setStatus("Could not load jobs.json or the sample data.");
    });
  }

  init();
})();

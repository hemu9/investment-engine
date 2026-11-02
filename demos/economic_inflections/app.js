/* Economic Inflections: illustrative concept demo.
   Read-only rendering of the authored fixtures in fixtures.js. No network, no storage, no computation of
   investment conclusions: every relationship, status and number shown is pre-authored fixture content. */
(function () {
  "use strict";
  var F = window.INFLECTION_FIXTURES;
  var main = document.getElementById("main");
  var dialog = document.getElementById("evidence-dialog");
  var lastOpener = null;

  var ROLE_COLUMNS = [
    ["exposed", "Exposed to the change"],
    ["operational", "Might benefit operationally"],
    ["retained", "Might retain value for shareholders"],
    ["absorbs", "Absorbs the cost"]
  ];
  var STAGES = ["Economic change", "Transmission mechanism", "Value-capture position", "Financial consequences", "Expectations and payoff"];
  var COMPARISON = {
    UNAVAILABLE: "Comparison unavailable",
    NOT_ASSESSED: "Not assessed",
    MODEL_INAPPLICABLE: "Reverse valuation inapplicable",
    ILLUSTRATIVE_SOLVE: "Illustrative conditional solve"
  };

  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;"}[c];
    });
  }
  function fmtDate(iso) {
    var d = new Date(iso + "T00:00:00Z");
    return d.toLocaleDateString("en-GB", {day: "numeric", month: "long", year: "numeric", timeZone: "UTC"});
  }
  function inflection(id) { return F.inflections.filter(function (x) { return x.id === id; })[0]; }
  function companiesOf(inf) { return inf.candidates.map(function (c) { return c.company_id; }); }

  /* A status mark: a short line drawn in the status's line style, then its label. */
  function mark(status, extraClass) {
    if (!status) return '<span class="mark mark-none"><span class="sr">Not applicable</span><span aria-hidden="true">—</span></span>';
    var s = F.statuses[status];
    return '<span class="mark ' + (extraClass || "") + '" data-status="' + status + '" title="' + esc(s.meaning) + '">' +
      '<svg class="mark-line" viewBox="0 0 28 8" aria-hidden="true" focusable="false"><line x1="1" y1="4" x2="27" y2="4"/></svg>' +
      '<span class="mark-label">' + esc(s.label) + '</span></span>';
  }
  function evButtons(ids) {
    if (!ids || !ids.length) return "";
    return '<span class="ev-list">' + ids.map(function (id) {
      var e = F.evidence[id];
      return '<button type="button" class="ev" data-ev="' + esc(id) + '" aria-label="Open evidence ' + esc(id) + ': ' + esc(e.title) + '">' + esc(id) + '</button>';
    }).join("") + '</span>';
  }

  /* ---------- rail, crumbs, legend ---------- */
  function renderRail(route) {
    var activeInf = route.inflection;
    document.getElementById("rail-list").innerHTML = F.inflections.map(function (inf) {
      var on = inf.id === activeInf;
      var sub = on ? '<ul class="rail-sub">' + companiesOf(inf).map(function (cid) {
        var c = F.companies[cid];
        var cur = route.company === cid ? ' aria-current="page"' : "";
        return '<li><a href="#/company/' + cid + '"' + cur + '>' + esc(c.name) + '</a></li>';
      }).join("") + '</ul>' : "";
      var cur = on && !route.company ? ' aria-current="page"' : "";
      return '<li class="' + (on ? "on" : "") + '"><a class="rail-link" href="#/inflection/' + inf.id + '"' + cur + '>' +
        '<span class="rail-name">' + esc(inf.title) + '</span><span class="rail-date">As of ' + fmtDate(inf.as_of) + '</span></a>' + sub + '</li>';
    }).join("");
  }
  function renderCrumbs(route) {
    var parts = ['<li><a href="#/">All inflections</a></li>'];
    if (route.inflection) {
      var inf = inflection(route.inflection);
      parts.push('<li><a href="#/inflection/' + inf.id + '"' + (route.company ? "" : ' aria-current="page"') + '>' + esc(inf.short_title) + '</a></li>');
    }
    if (route.company) parts.push('<li><a href="#/company/' + route.company + '" aria-current="page">' + esc(F.companies[route.company].name) + '</a></li>');
    document.getElementById("crumbs").innerHTML = parts.join("");
  }
  function renderLegend() {
    document.getElementById("legend").innerHTML = Object.keys(F.statuses).map(function (k) {
      return '<li>' + mark(k) + '<span class="legend-meaning">' + esc(F.statuses[k].meaning) + '</span></li>';
    }).join("");
  }

  /* ---------- overview ---------- */
  function viewOverview() {
    var cols = F.inflections.map(function (inf) {
      var cands = inf.candidates.map(function (c) { return esc(F.companies[c.company_id].name); }).join(", ");
      return '<article class="sheet inf-col" aria-labelledby="ov-' + inf.id + '">' +
        '<p class="asof">Illustrative, as of ' + fmtDate(inf.as_of) + '</p>' +
        '<h2 id="ov-' + inf.id + '" class="inf-col-title"><a href="#/inflection/' + inf.id + '">' + esc(inf.title) + '</a></h2>' +
        miniChain(inf) +
        '<dl class="facts">' +
        '<dt>What changed</dt><dd>' + esc(inf.what_changed) + '</dd>' +
        '<dt>Before</dt><dd>' + esc(inf.baseline) + '</dd>' +
        '<dt>Mechanism</dt><dd>' + esc(inf.mechanism) + '</dd>' +
        '<dt>Time horizon</dt><dd>' + esc(inf.horizon) + '</dd>' +
        '<dt>Supporting evidence</dt><dd>' + evButtons(inf.evidence_ids) + '</dd>' +
        '<dt>Main uncertainty</dt><dd>' + esc(inf.main_uncertainty) + '</dd>' +
        '</dl>' +
        '<p class="inf-col-cands"><span class="muted">Companies in this fixture:</span> ' + cands + '</p>' +
        '<a class="action" href="#/inflection/' + inf.id + '">Open the value-capture map</a>' +
        '</article>';
    }).join("");
    return '<div class="view view-overview">' +
      '<header class="view-head"><h1 tabindex="-1">What is changing, who might capture the value, and what would make it asymmetric?</h1>' +
      '<p class="lede">Three synthetic economic inflections. Each traces a business-state change through the mechanism that transmits it, the companies positioned to capture or lose value, their financial consequences, and what the market may already expect.</p></header>' +
      '<div class="inf-cols">' + cols + '</div></div>';
  }
  function miniChain(inf) {
    var ch = inf.chain;
    var n = inf.candidates.length;
    return '<div class="mini" aria-label="Chain status: change ' + F.statuses[ch.change.status].label + ', mechanism ' + F.statuses[ch.mechanism.status].label + ', ' + n + ' company candidates">' +
      '<span class="mini-node" data-status="' + ch.change.status + '">Change</span>' +
      '<span class="mini-link" data-status="' + ch.mechanism.link_status + '" aria-hidden="true"></span>' +
      '<span class="mini-node" data-status="' + ch.mechanism.status + '">Mechanism</span>' +
      '<span class="mini-link" data-status="SOURCED" aria-hidden="true"></span>' +
      '<span class="mini-node mini-count">' + n + ' companies</span></div>';
  }

  /* ---------- inflection ---------- */
  function node(content, status, extra) {
    return '<div class="node ' + (extra || "") + '" data-status="' + status + '">' + content + '</div>';
  }
  function linkCell(status, cls) {
    var s = F.statuses[status];
    return '<div class="conn ' + (cls || "") + '" data-status="' + status + '"><span class="sr">Link: ' + esc(s.label) + '</span></div>';
  }
  function schematic(inf) {
    var rows = inf.candidates.length;
    var ch = inf.chain;
    var head = STAGES.map(function (s, i) { return '<div class="sch-h" style="grid-column:' + (i * 2 + 1) + '">' + esc(s) + '</div>'; }).join("");
    var left =
      '<div class="sch-change" style="grid-row:2 / span ' + rows + '">' +
      node('<p class="node-stage">Economic change</p><p class="node-text">' + esc(ch.change.text) + '</p>' + mark(ch.change.status) + evButtons(ch.change.evidence_ids), ch.change.status) + '</div>' +
      '<div class="sch-c1" style="grid-row:2 / span ' + rows + '">' + linkCell(ch.mechanism.link_status) + '</div>' +
      '<div class="sch-mech" style="grid-row:2 / span ' + rows + '">' +
      node('<p class="node-stage">Transmission mechanism</p><p class="node-text">' + esc(ch.mechanism.text) + '</p>' + mark(ch.mechanism.status) + evButtons(ch.mechanism.evidence_ids), ch.mechanism.status) + '</div>';
    var body = inf.candidates.map(function (c, i) {
      var co = F.companies[c.company_id];
      var r = i + 2;
      var pos = rows === 1 ? "only" : i === 0 ? "first" : i === rows - 1 ? "last" : "mid";
      return '<div class="sch-row" role="group" aria-label="' + esc(co.name) + '">' +
        '<div class="sch-fan fan-' + pos + '" style="grid-row:' + r + '">' + linkCell(c.link_to_position) + '</div>' +
        '<div class="sch-cell" style="grid-row:' + r + ';grid-column:5">' + node(
          '<p class="node-stage">Value-capture position</p><a class="node-co" href="#/company/' + c.company_id + '">' + esc(co.name) + '</a>' +
          '<p class="node-text">' + esc(c.position.text) + '</p>' + mark(c.position.status) + evButtons(c.position.evidence_ids), c.position.status, "node-co-wrap") + '</div>' +
        '<div class="sch-link" style="grid-row:' + r + ';grid-column:6">' + linkCell(c.link_to_financials) + '</div>' +
        '<div class="sch-cell" style="grid-row:' + r + ';grid-column:7">' + node(
          '<p class="node-stage">Financial consequences</p><p class="node-text">' + esc(c.financials.text) + '</p>' + mark(c.financials.status) + evButtons(c.financials.evidence_ids), c.financials.status) + '</div>' +
        '<div class="sch-link" style="grid-row:' + r + ';grid-column:8">' + linkCell(c.link_to_expectations) + '</div>' +
        '<div class="sch-cell" style="grid-row:' + r + ';grid-column:9">' + node(
          '<p class="node-stage">Expectations and payoff</p><p class="node-text">' + esc(c.expectations.text) + '</p>' + mark(c.expectations.status), c.expectations.status) + '</div></div>';
    }).join("");
    return '<div class="schematic" style="--rows:' + rows + '">' + head + left + body + '</div>';
  }
  function roleCell(r) {
    if (!r || !r.status) return '<td class="role-empty">' + mark(null) + '</td>';
    return '<td>' + mark(r.status) + (r.note ? '<p class="role-note">' + esc(r.note) + '</p>' : "") + evButtons(r.evidence_ids) + '</td>';
  }
  function matrix(inf) {
    var head = '<tr><th scope="col">Party</th>' + ROLE_COLUMNS.map(function (c) { return '<th scope="col">' + esc(c[1]) + '</th>'; }).join("") + '</tr>';
    var body = inf.parties.map(function (p) {
      var name = p.company_id ? '<a href="#/company/' + p.company_id + '">' + esc(p.name) + '</a>' : esc(p.name);
      return '<tr><th scope="row"><span class="party-name">' + name + '</span><span class="party-kind">' + esc(p.kind) + '</span></th>' +
        ROLE_COLUMNS.map(function (c) { return roleCell(p.roles[c[0]]); }).join("") + '</tr>';
    }).join("");
    return '<div class="table-wrap" role="region" aria-label="Value-capture map" tabindex="0"><table class="matrix"><caption class="sr">Value-capture map for ' + esc(inf.title) + '</caption><thead>' + head + '</thead><tbody>' + body + '</tbody></table></div>';
  }
  function comparable(inf) {
    var rows = inf.candidates.map(function (c) {
      var co = F.companies[c.company_id];
      var a = co.assessments;
      return '<tr><th scope="row"><a href="#/company/' + c.company_id + '">' + esc(co.name) + '</a><span class="party-kind">' + esc(co.contrast) + '</span></th>' +
        '<td>' + survivalTag(co.survival.status) + '</td>' +
        '<td>' + esc(COMPARISON[co.expectations.comparison]) + '</td>' +
        '<td>' + esc(a.evidence_confidence.level) + '</td><td>' + esc(a.payoff_asymmetry.level) + '</td><td>' + esc(a.action_urgency.level) + '</td>' +
        '<td>' + esc(co.classification.plain) + '</td></tr>';
    }).join("");
    return '<div class="table-wrap" role="region" aria-label="Companies side by side" tabindex="0"><table class="compare"><thead><tr><th scope="col">Company (fixture order)</th><th scope="col">Survival</th><th scope="col">Expectations</th><th scope="col">Evidence confidence</th><th scope="col">Payoff asymmetry</th><th scope="col">Action urgency</th><th scope="col">Classification</th></tr></thead><tbody>' + rows + '</tbody></table></div>';
  }
  function survivalTag(s) { return '<span class="surv" data-surv="' + s + '">' + esc({PASS: "Pass", WATCH: "Watch", FAIL: "Fail", UNKNOWN: "Unknown"}[s]) + '</span>'; }

  function viewInflection(inf) {
    var unsupported = inf.unsupported_links.map(function (u) {
      return '<li>' + mark(u.status) + '<p class="u-text">' + esc(u.text) + '</p><p class="u-why">' + esc(u.why) + '</p></li>';
    }).join("");
    var searches = inf.searches.map(function (s) {
      return '<li>' + mark(s.status) + '<p class="u-text">' + esc(s.question) + '</p><p class="u-why"><span class="muted">Declared scope:</span> ' + esc(s.scope) + '. <span class="muted">Outcome:</span> ' + esc(s.outcome) + '</p></li>';
    }).join("");
    var corr = inf.correlation_notes.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join("");
    return '<div class="view view-inflection">' +
      '<header class="view-head"><p class="asof">Synthetic inflection, illustrative as of ' + fmtDate(inf.as_of) + '</p><h1 tabindex="-1">' + esc(inf.title) + '</h1>' +
      '<dl class="facts facts-wide">' +
      '<dt>What changed</dt><dd>' + esc(inf.what_changed) + ' ' + evButtons(inf.evidence_ids) + '</dd>' +
      '<dt>Before</dt><dd>' + esc(inf.baseline) + '</dd>' +
      '<dt>Mechanism</dt><dd>' + esc(inf.mechanism) + '</dd>' +
      '<dt>Time horizon</dt><dd>' + esc(inf.horizon) + '</dd>' +
      '<dt>Main uncertainty</dt><dd>' + esc(inf.main_uncertainty) + '</dd></dl>' +
      '<p class="aside-note">' + esc(inf.price_note) + '</p></header>' +
      '<section class="block" aria-labelledby="sch-title"><h2 id="sch-title">From change to payoff</h2>' +
      '<p class="block-intro">Each line shows how well its link is supported. Select a company to open its research view.</p>' + schematic(inf) + '</section>' +
      '<section class="block" aria-labelledby="map-title"><h2 id="map-title">Who gains, who keeps it, who pays</h2>' +
      '<p class="block-intro">Being exposed to a growing market is not the same as capturing value. The columns are kept separate.</p>' + matrix(inf) + '</section>' +
      '<section class="block block-split" aria-labelledby="gaps-title"><h2 id="gaps-title">Unsupported links and unidentified parties</h2>' +
      '<div class="split"><div><h3>Links the evidence does not support</h3><ul class="u-list">' + unsupported + '</ul></div>' +
      '<div><h3>Declared searches</h3><ul class="u-list">' + searches + '</ul><h3>Evidence counted once</h3><ul class="plain-list">' + corr + '</ul></div></div></section>' +
      '<section class="block" aria-labelledby="cmp-title"><h2 id="cmp-title">Companies side by side</h2>' +
      '<p class="block-intro">Same fields for each company, in fixture order. Nothing here is combined into a score or a ranking.</p>' +
      comparable(inf) + '<p class="candidate-note">' + esc(inf.candidate_note) + '</p></section></div>';
  }

  /* ---------- company ---------- */
  function section(id, title, inner) {
    return '<section class="block co-block" id="' + id + '" aria-labelledby="' + id + '-h"><h2 id="' + id + '-h" tabindex="-1">' + esc(title) + '</h2>' + inner + '</section>';
  }
  function notDeveloped(what) { return '<p class="empty">' + esc(what) + '</p>'; }
  function expectationsBlock(x) {
    var head = '<p class="cmp-state" data-cmp="' + x.comparison + '">' + esc(COMPARISON[x.comparison]) + '</p>';
    var price = x.illustrative_price ? '<p><span class="muted">Illustrative price:</span> ' + esc(x.illustrative_price) + '</p>' : "";
    var out = head + price + '<p>' + esc(x.explanation) + '</p>';
    if (x.missing_inputs && x.missing_inputs.length) out += '<ul class="missing">' + x.missing_inputs.map(function (m) { return '<li>' + esc(m) + '</li>'; }).join("") + '</ul>';
    if (x.solve) {
      out += '<div class="table-wrap" role="region" aria-label="Conditional solve" tabindex="0"><table class="solve"><thead><tr><th scope="col">Synthetic price</th><th scope="col">Solved for</th><th scope="col">Held fixed</th><th scope="col">Result</th></tr></thead><tbody>' +
        x.solve.map(function (s) { return '<tr><td>' + esc(s.price) + '</td><td>' + esc(s.solved_for) + '</td><td>' + esc(s.held) + '</td><td class="num">' + esc(s.result) + '</td></tr>'; }).join("") + '</tbody></table></div>' +
        '<dl class="facts"><dt>Sensitivity</dt><dd>' + esc(x.sensitivity) + '</dd><dt>Identifiability</dt><dd>' + esc(x.identifiability) + '</dd><dt>Reading</dt><dd>' + esc(x.reading) + '</dd><dt>Where the numbers come from</dt><dd>' + esc(x.provenance) + '</dd></dl>';
    }
    if (x.note) out += '<p class="aside-note">' + esc(x.note) + '</p>';
    return out;
  }
  function scenariosBlock(s) {
    if (!s) return notDeveloped("No scenarios are authored for this company. Payoff cannot be assessed without them.");
    var rows = [["assumptions", "Key assumptions"], ["revenue", "Revenue"], ["margin", "Margin"], ["fcf", "Free cash flow"], ["capital", "Capital needs"], ["value", "Value range (synthetic)"]];
    return '<dl class="facts facts-inline"><dt>Horizon</dt><dd>' + esc(s.horizon) + '</dd><dt>Probabilities</dt><dd>' + esc(s.probabilities) + '</dd><dt>Completeness</dt><dd>' + esc(s.completeness) + '</dd><dt>Valuation</dt><dd>' + esc(s.valuation_basis) + '</dd></dl>' +
      '<div class="table-wrap" role="region" aria-label="Scenarios" tabindex="0"><table class="scen"><thead><tr><th scope="col"><span class="sr">Field</span></th>' + s.items.map(function (i) { return '<th scope="col">' + esc(i.name) + '</th>'; }).join("") + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr><th scope="row">' + esc(r[1]) + '</th>' + s.items.map(function (i) { return '<td' + (r[0] === "value" ? ' class="num"' : "") + '>' + esc(i[r[0]]) + '</td>'; }).join("") + '</tr>'; }).join("") +
      '</tbody></table></div>';
  }
  function viewCompany(cid) {
    var c = F.companies[cid];
    var inf = inflection(c.inflection_id);
    var a = c.assessments;
    var nav = [["connection", "Connection"], ["position", "Position"], ["transmission", "Transmission"], ["assumptions", "Assumptions"], ["survival", "Survival"], ["validation", "Validation"], ["expectations", "Expectations"], ["scenarios", "Scenarios"], ["against", "Against the thesis"], ["next", "Evidence needed"]];
    var dims = c.survival.dimensions.length ? '<ul class="dims">' + c.survival.dimensions.map(function (d) {
      return '<li>' + survivalTag(d.status) + '<span class="dim-name">' + esc(d.name) + '</span><span class="dim-text">' + esc(d.text) + '</span>' + evButtons(d.evidence_ids) + '</li>';
    }).join("") + '</ul>' : "";
    var validators = c.validation.validators.length ? '<div class="table-wrap" role="region" aria-label="Validators" tabindex="0"><table class="valid"><thead><tr><th scope="col">Counterparty</th><th scope="col">What they committed</th><th scope="col">Strength</th><th scope="col">Economic exposure</th><th scope="col">Independence group</th><th scope="col">Evidence</th></tr></thead><tbody>' +
      c.validation.validators.map(function (v) {
        return '<tr><th scope="row">' + esc(v.name) + '<span class="party-kind">' + esc(v.note) + '</span></th><td>' + esc(v.relationship) + '</td><td>' + esc(v.strength) + '</td><td>' + esc(v.exposure) + '</td><td>' + esc(v.independence) + '</td><td>' + mark(v.status) + evButtons(v.evidence_ids) + '</td></tr>';
      }).join("") + '</tbody></table></div>' : notDeveloped("No validator relationships in the fixture.");
    var assumptions = c.assumptions.length ? '<ul class="assume">' + c.assumptions.map(function (x) {
      return '<li>' + mark(x.status) + '<p class="u-text">' + esc(x.text) + '</p><p class="u-why"><span class="muted">Would be falsified by:</span> ' + esc(x.falsifier) + '</p>' + evButtons(x.evidence_ids) + '</li>';
    }).join("") + '</ul>' : notDeveloped("Not developed in this fixture.");
    var against = '<div class="split3">' +
      '<div><h3>Negative evidence</h3>' + (c.negative_evidence.length ? '<ul class="plain-list">' + c.negative_evidence.map(function (n) { return '<li>' + esc(n.text) + ' ' + evButtons(n.evidence_ids) + '</li>'; }).join("") + '</ul>' : notDeveloped("None recorded in the fixture.")) + '</div>' +
      '<div><h3>Alternative explanations</h3>' + (c.alternatives.length ? '<ul class="plain-list">' + c.alternatives.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join("") + '</ul>' : notDeveloped("None recorded in the fixture.")) + '</div>' +
      '<div><h3>Falsification conditions</h3>' + (c.falsifiers.length ? '<ul class="plain-list">' + c.falsifiers.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join("") + '</ul>' : notDeveloped("None recorded in the fixture.")) + '</div></div>';
    var next = c.next_evidence.length ? '<div class="table-wrap" role="region" aria-label="Evidence a human would need" tabindex="0"><table class="next"><thead><tr><th scope="col">Question</th><th scope="col">Why it matters</th><th scope="col">Where to look</th><th scope="col">Cost</th><th scope="col">Decision impact</th></tr></thead><tbody>' +
      c.next_evidence.map(function (q) { return '<tr><th scope="row">' + esc(q.question) + '</th><td>' + esc(q.why) + '</td><td>' + esc(q.source) + '</td><td>' + esc(q.cost) + '</td><td>' + esc(q.impact) + '</td></tr>'; }).join("") + '</tbody></table></div>' : notDeveloped("No further questions recorded for this party.");
    var cls = c.classification;
    var thin = c.depth === "thin" ? '<p class="aside-note">This company is only lightly developed in the fixture. Empty sections are left empty rather than filled in.</p>' : "";
    return '<div class="view view-company">' +
      '<header class="view-head co-head"><p class="asof">Fictional company ' + esc(c.fictional_id) + ', illustrative as of ' + fmtDate(c.as_of) + '. Part of <a href="#/inflection/' + inf.id + '">' + esc(inf.title) + '</a>.</p>' +
      '<h1 tabindex="-1">' + esc(c.name) + '</h1><p class="lede">' + esc(c.one_line) + '</p><p class="contrast">' + esc(c.contrast) + '</p>' + thin + '</header>' +
      '<div class="assess" role="group" aria-label="Three separate assessments">' +
      ['evidence_confidence', 'payoff_asymmetry', 'action_urgency'].map(function (k, i) {
        var t = ["Evidence confidence", "Payoff asymmetry", "Action urgency"][i];
        return '<div class="assess-item"><h2 class="assess-name">' + t + '</h2><p class="assess-level">' + esc(a[k].level) + '</p><p class="assess-why">' + esc(a[k].why) + '</p></div>';
      }).join("") +
      '<p class="assess-note">These three are kept apart and never combined into one number.</p></div>' +
      '<div class="classif"><p><span class="muted">Classification:</span> <strong>' + esc(cls.plain) + '</strong>' + (cls.label ? ' <span class="term">' + esc(cls.label) + '</span>' : "") + '</p><p class="classif-why">' + esc(cls.why) + '</p></div>' +
      '<div class="co-layout"><nav class="co-nav" aria-label="Sections"><ul>' + nav.map(function (n) { return '<li><a href="#/company/' + cid + '/' + n[0] + '">' + esc(n[1]) + '</a></li>'; }).join("") + '</ul></nav><div class="co-body">' +
      section("connection", "Why it is connected to the inflection", '<p class="reading">' + esc(c.connection) + '</p>' + evButtons(c.connection_evidence)) +
      section("position", "Value-capture position", '<ul class="determinants">' + c.determinants.map(function (d) {
        return '<li>' + mark(d.status) + '<p class="u-text"><strong>' + esc(d.name) + '.</strong> ' + esc(d.text) + '</p>' + evButtons(d.evidence_ids) + '</li>';
      }).join("") + '</ul>') +
      section("transmission", "How demand could reach per-share value", '<ol class="trans">' + c.transmission.map(function (t) {
        return '<li data-status="' + t.status + '"><p class="trans-stage">' + esc(t.stage) + '</p>' + mark(t.status) + '<p class="u-text">' + esc(t.text) + '</p>' + evButtons(t.evidence_ids) + '</li>';
      }).join("") + '</ol>') +
      section("assumptions", "What must hold", assumptions) +
      section("survival", "Survival and financing", '<p>' + survivalTag(c.survival.status) + ' ' + esc(c.survival.summary) + '</p>' + dims) +
      section("validation", "Independent validation", '<p class="reading">' + esc(c.validation.summary) + '</p>' + validators) +
      section("expectations", "Market expectations", expectationsBlock(c.expectations)) +
      section("scenarios", "Bull, base and bear (illustrative)", scenariosBlock(c.scenarios)) +
      section("against", "Against the thesis", against) +
      section("next", "What a human would need next", next) +
      '</div></div></div>';
  }

  /* ---------- evidence dialog ---------- */
  function openEvidence(id, opener) {
    var e = F.evidence[id];
    if (!e) return;
    lastOpener = opener || document.activeElement;
    document.getElementById("ev-title").textContent = id + ": " + e.title;
    document.getElementById("ev-meta").innerHTML =
      '<dt>Source type</dt><dd>' + esc(e.source_type) + '</dd><dt>Publisher</dt><dd>' + esc(e.publisher) + '</dd>' +
      '<dt>Illustrative public date</dt><dd>' + fmtDate(e.public_date) + '</dd><dt>How direct</dt><dd>' + esc(e.directness) + '</dd>' +
      '<dt>Evidence family</dt><dd>' + esc(e.family) + '</dd>';
    document.getElementById("ev-excerpt").textContent = e.excerpt;
    var same = Object.keys(F.evidence).filter(function (k) { return k !== id && F.evidence[k].family === e.family; });
    document.getElementById("ev-family").innerHTML = same.length ?
      '<p class="ev-same">Same evidence family, so not independent corroboration: ' + same.map(function (k) { return '<button type="button" class="ev" data-ev="' + k + '">' + k + '</button>'; }).join(" ") + '</p>' : "";
    if (!dialog.open) dialog.showModal();
    document.getElementById("ev-close").focus();
  }
  document.getElementById("ev-close").addEventListener("click", function () { dialog.close(); });
  dialog.addEventListener("click", function (ev) { if (ev.target === dialog) dialog.close(); });
  dialog.addEventListener("close", function () {
    if (lastOpener && document.body.contains(lastOpener)) lastOpener.focus();
  });
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("button.ev");
    if (b) { ev.preventDefault(); openEvidence(b.getAttribute("data-ev"), dialog.open ? lastOpener : b); }
  });

  /* ---------- routing ---------- */
  function parse() {
    var h = (location.hash || "#/").replace(/^#\/?/, "");
    var parts = h.split("?")[0].split("/").filter(Boolean);
    var q = (h.split("?")[1] || "");
    var evidence = (q.match(/(?:^|&)evidence=([^&]+)/) || [])[1];
    if (parts[0] === "inflection" && inflection(parts[1])) return {view: "inflection", inflection: parts[1], evidence: evidence};
    if (parts[0] === "company" && F.companies[parts[1]]) return {view: "company", company: parts[1], inflection: F.companies[parts[1]].inflection_id, section: parts[2], evidence: evidence};
    return {view: "overview", evidence: evidence, unknown: parts.length > 0};
  }
  var lastKey = null;
  function render() {
    var r = parse();
    var key = r.view + "|" + (r.inflection || "") + "|" + (r.company || "");
    if (key !== lastKey) {
      main.innerHTML = r.view === "inflection" ? viewInflection(inflection(r.inflection)) :
        r.view === "company" ? viewCompany(r.company) : viewOverview();
      if (r.unknown) main.insertAdjacentHTML("afterbegin", '<p class="notice" role="status">That address does not match a fixture, so the overview is shown.</p>');
      main.querySelectorAll("table").forEach(function (t) {
        var heads = Array.prototype.map.call(t.querySelectorAll("thead th"), function (th) { return th.textContent; });
        t.querySelectorAll("tbody tr").forEach(function (tr) {
          Array.prototype.forEach.call(tr.children, function (cell, i) { if (heads[i]) cell.setAttribute("data-label", heads[i]); });
        });
      });
      renderRail(r);
      renderCrumbs(r);
      document.title = (r.company ? F.companies[r.company].name + " | " : r.inflection ? inflection(r.inflection).short_title + " | " : "") + "Economic Inflections (illustrative)";
      if (lastKey !== null) {
        var h1 = main.querySelector("h1");
        if (h1 && !r.section) h1.focus({preventScroll: true});
        if (!r.section) window.scrollTo(0, 0);
      }
      lastKey = key;
    }
    if (r.section) {
      var target = document.getElementById(r.section + "-h");
      if (target) { target.scrollIntoView({block: "start"}); target.focus({preventScroll: true}); }
    }
    if (r.evidence && F.evidence[r.evidence]) openEvidence(r.evidence, null);
  }
  window.addEventListener("hashchange", render);
  renderLegend();
  render();
})();

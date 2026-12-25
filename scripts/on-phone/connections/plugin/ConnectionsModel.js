// SPDX-License-Identifier: MIT
// The Connections page's pure parts: phone-connections' status in, what the page shows out. No QML in here.

var SPEEDS = [[256, "256 kbit/s"], [1000, "1 Mbit/s"], [3000, "3 Mbit/s"], [10000, "10 Mbit/s"], [0, "No limit"]]
var AMOUNTS = [[100, "100 MB"], [500, "500 MB"], [1000, "1 GB"], [1500, "1.5 GB"], [0, "No limit"]]

function parse(text) {
  try { var v = JSON.parse(String(text || "")); return v && typeof v === "object" ? v : null } catch (e) { return null }
}

function argv(verb, value) { return ["phone-connections", verb, String(value)] }

function mobileText(m) {
  if (!m || !m.installed) return "No modem software"
  if (!m.running) return "Off"
  if (m.sim && m.sim.state !== "ready") return "Waiting for the SIM"
  if (m.registration !== "home" && m.registration !== "roaming") return "Looking for a network"
  return (m.registration === "roaming" ? "Roaming" : "Connected") + (m.tech ? " · " + m.tech : "")
    + (m.signal >= 0 ? " · signal " + m.signal + "%" : "")
}

function dataText(m, limit) {
  if (!m || !m.running) return "Needs the modem"
  if (limit && limit.over) return "Off: this month's amount is used up"
  return m.data && m.data.enabled ? "On" : "Off"
}

function megabytes(bytes) { var mb = (bytes || 0) / 1000000; return mb < 10 ? mb.toFixed(1) : String(Math.round(mb)) }

function usedText(limit) {
  if (!limit || limit.used_bytes === undefined) return ""
  return megabytes(limit.used_bytes) + " MB used" + (limit.cap_mb > 0 ? " of " + limit.cap_mb + " MB" : "")
    + ", counted from day " + limit.reset_day + " of the month"
}

function usedPart(limit) {
  return limit && limit.cap_mb > 0 ? Math.min(1, limit.used_bytes / (limit.cap_mb * 1000000)) : 0
}

// one line that says whether anything needs attention
function headline(s) {
  if (!s) return { ok: true, text: "Reading the connections..." }
  var down = (s.services || []).filter(function(x) { return x.state === "failed" })
  if (!down.length) return { ok: true, text: "Everything that is on is working" }
  return { ok: false, text: down.map(function(x) { return x.title }).join(", ") + (down.length > 1 ? " need" : " needs") + " attention" }
}

if (typeof module !== "undefined")
  module.exports = { SPEEDS: SPEEDS, AMOUNTS: AMOUNTS, parse: parse, argv: argv, mobileText: mobileText, dataText: dataText,
                     usedText: usedText, usedPart: usedPart, headline: headline }

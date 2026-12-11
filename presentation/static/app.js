// Live updates for the restaurant order board: beep and refresh when a new order arrives
// or when anything about an order changes (e.g. a rider picked it up).
(function () {
  var marker = document.querySelector("[data-live-url]");
  if (!marker) return;
  var url = marker.getAttribute("data-live-url");
  var pending = parseInt(marker.getAttribute("data-pending") || "0", 10);
  var version = marker.getAttribute("data-version");

  function beep() {
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      var ctx = new Ctx();
      var osc = ctx.createOscillator();
      var gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.frequency.value = 880;
      gain.gain.value = 0.2;
      osc.start();
      setTimeout(function () { osc.stop(); ctx.close(); }, 500);
    } catch (e) { /* sound is optional */ }
  }

  setInterval(function () {
    fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data) return;
        if (data.pending > pending) beep();
        if (data.version !== version) location.reload();
      })
      .catch(function () { /* offline: try again next time */ });
  }, 8000);
})();

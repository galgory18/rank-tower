/* RANK TOWER — Web Audio synth. No audio files: every sound is built here. */
(function () {
  var ctx = null, master = null, muted = false;
  var STORE_KEY = "rt_mute_v1";

  try { muted = localStorage.getItem(STORE_KEY) === "1"; } catch (e) {}

  function ensure() {
    if (ctx) return ctx;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try {
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = muted ? 0 : 0.55;
      master.connect(ctx.destination);
    } catch (e) { ctx = null; }
    return ctx;
  }

  function now() { return ctx ? ctx.currentTime : 0; }

  function tone(opt) {
    if (!ensure() || muted) return;
    var t0 = now() + (opt.delay || 0);
    var osc = ctx.createOscillator();
    var g = ctx.createGain();
    osc.type = opt.type || "sine";
    osc.frequency.setValueAtTime(opt.freq, t0);
    if (opt.to) osc.frequency.exponentialRampToValueAtTime(Math.max(20, opt.to), t0 + opt.dur);
    var peak = (opt.gain === undefined ? 0.2 : opt.gain);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(peak, t0 + (opt.attack || 0.008));
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + opt.dur);
    osc.connect(g); g.connect(master);
    osc.start(t0); osc.stop(t0 + opt.dur + 0.02);
  }

  var noiseBuf = null;
  function noise(opt) {
    if (!ensure() || muted) return;
    if (!noiseBuf) {
      var len = Math.floor(ctx.sampleRate * 1.2);
      noiseBuf = ctx.createBuffer(1, len, ctx.sampleRate);
      var d = noiseBuf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    }
    var t0 = now() + (opt.delay || 0);
    var src = ctx.createBufferSource(); src.buffer = noiseBuf;
    var f = ctx.createBiquadFilter(); f.type = opt.filter || "lowpass"; f.frequency.setValueAtTime(opt.freq || 800, t0);
    if (opt.to) f.frequency.exponentialRampToValueAtTime(Math.max(40, opt.to), t0 + opt.dur);
    var g = ctx.createGain();
    var peak = (opt.gain === undefined ? 0.2 : opt.gain);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(peak, t0 + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + opt.dur);
    src.connect(f); f.connect(g); g.connect(master);
    src.start(t0); src.stop(t0 + opt.dur + 0.02);
  }

  function thunk(gain) {
    tone({ freq: 150, to: 62, dur: 0.16, type: "sine", gain: gain || 0.32 });
    noise({ freq: 620, to: 220, dur: 0.07, gain: 0.12 });
  }

  var S = {
    resume: function () { if (ensure() && ctx.state === "suspended") ctx.resume(); },
    isMuted: function () { return muted; },
    setMuted: function (m) {
      muted = !!m;
      try { localStorage.setItem(STORE_KEY, muted ? "1" : "0"); } catch (e) {}
      if (master) master.gain.value = muted ? 0 : 0.55;
    },
    click: function () { tone({ freq: 760, dur: 0.045, type: "triangle", gain: 0.1 }); },
    start: function () {
      [392, 523.25, 659.25].forEach(function (f, i) { tone({ freq: f, dur: 0.16, type: "triangle", gain: 0.16, delay: i * 0.07 }); });
    },
    drop: function () { tone({ freq: 420, to: 240, dur: 0.09, type: "triangle", gain: 0.08 }); },
    land: function (kind, combo) {
      thunk(0.3);
      if (kind === "perfect") {
        var base = 783.99 * Math.pow(1.0595, Math.min(combo || 0, 10));
        tone({ freq: base, dur: 0.2, type: "triangle", gain: 0.17, delay: 0.02 });
        tone({ freq: base * 1.5, dur: 0.22, type: "sine", gain: 0.1, delay: 0.07 });
      } else if (kind === "good") {
        tone({ freq: 587.33, dur: 0.14, type: "triangle", gain: 0.12, delay: 0.02 });
      }
    },
    stamp: function () { noise({ freq: 1400, to: 300, dur: 0.09, gain: 0.22 }); tone({ freq: 110, to: 70, dur: 0.1, type: "sine", gain: 0.24 }); },
    miss: function () {
      tone({ freq: 330, to: 110, dur: 0.28, type: "sawtooth", gain: 0.12 });
      noise({ freq: 500, to: 120, dur: 0.25, gain: 0.15 });
    },
    topple: function () {
      noise({ freq: 900, to: 90, dur: 0.8, gain: 0.3, filter: "lowpass" });
      tone({ freq: 90, to: 40, dur: 0.7, type: "sawtooth", gain: 0.14 });
      for (var i = 0; i < 5; i++) S.land("ok", 0);
    },
    clear: function () {
      var seq = [523.25, 659.25, 783.99, 1046.5];
      seq.forEach(function (f, i) { tone({ freq: f, dur: 0.22, type: "triangle", gain: 0.18, delay: i * 0.09 }); });
      tone({ freq: 1046.5, dur: 0.5, type: "sine", gain: 0.1, delay: 0.38 });
    },
    fanfare: function () {
      var seq = [523.25, 659.25, 783.99, 1046.5, 1318.5, 1567.98];
      seq.forEach(function (f, i) { tone({ freq: f, dur: 0.24, type: "triangle", gain: 0.17, delay: i * 0.1 }); });
      [523.25, 659.25, 783.99].forEach(function (f) { tone({ freq: f, dur: 0.9, type: "sine", gain: 0.08, delay: 0.64 }); });
    },
    over: function () {
      [392, 329.63, 261.63, 196].forEach(function (f, i) { tone({ freq: f, dur: 0.3, type: "triangle", gain: 0.16, delay: i * 0.13 }); });
    }
  };

  window.RT_AUDIO = S;
})();

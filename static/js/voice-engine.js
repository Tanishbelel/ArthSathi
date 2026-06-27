/**
 * ArthSaathi Voice Engine
 * Shared across all pages. Persists via sessionStorage.
 * Set sessionStorage.voiceMode = 'true' to activate on any page.
 */

const VE = (() => {
  let _recognition = null;
  let _active = false;

  // ── TTS ──────────────────────────────────────────────────
  function speak(text, onEnd) {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'en-IN';
    u.rate = 0.88;
    u.pitch = 1.0;
    if (onEnd) u.onend = onEnd;
    u.onerror = () => onEnd && onEnd();

    const go = () => {
      const voices = speechSynthesis.getVoices();
      const v = voices.find(v => v.lang === 'en-IN')
             || voices.find(v => v.lang.startsWith('en'))
             || voices[0];
      if (v) u.voice = v;
      speechSynthesis.speak(u);
    };

    if (speechSynthesis.getVoices().length === 0) {
      speechSynthesis.onvoiceschanged = () => {
        speechSynthesis.onvoiceschanged = null;
        go();
      };
    } else {
      go();
    }
  }

  // ── STT ──────────────────────────────────────────────────
  function listen(onResult, onError, lang) {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { onError && onError('no_support'); return; }

    _recognition = new SR();
    _recognition.lang = lang || 'en-IN';
    _recognition.interimResults = false;
    _recognition.continuous = false;
    _recognition.maxAlternatives = 3;

    _recognition.onresult = e => {
      const transcript = e.results[0][0].transcript.trim().toLowerCase();
      onResult(transcript);
    };
    _recognition.onerror = e => { onError && onError(e.error); };
    _recognition.onend = () => {};
    _recognition.start();
  }

  function stopListening() {
    if (_recognition) { try { _recognition.stop(); } catch(e) {} }
  }

  // ── Session flag ─────────────────────────────────────────
  function isVoiceMode() {
    return sessionStorage.getItem('voiceMode') === 'true';
  }

  function setVoiceMode(val) {
    sessionStorage.setItem('voiceMode', val ? 'true' : 'false');
  }

  // ── Status bar ───────────────────────────────────────────
  let _bar = null;

  function bar(text, color) {
    if (!_bar) {
      _bar = document.createElement('div');
      _bar.id = 've-bar';
      _bar.style.cssText = `
        position: fixed; bottom: 0; left: 0; right: 0;
        padding: 14px 24px; font-size: 0.85rem;
        text-align: center; z-index: 9999;
        font-family: 'Inter', sans-serif;
        transition: background 0.3s;
        line-height: 1.5;
      `;
      document.body.appendChild(_bar);
    }
    _bar.style.background = color || '#1a1a1a';
    _bar.style.color = '#fff';
    _bar.textContent = text;
  }

  function barGreen(text)  { bar(text, '#2d6a4f'); }
  function barAmber(text)  { bar(text, '#b5560a'); }
  function barPurple(text) { bar(text, '#3b2d8a'); }
  function barHide()       { if (_bar) _bar.style.display = 'none'; }

  return { speak, listen, stopListening, isVoiceMode, setVoiceMode, bar, barGreen, barAmber, barPurple };
})();

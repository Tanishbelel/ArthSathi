'use strict';

const state = {
  history: [],
  isListening: false,
  isProcessing: false,
  isSpeaking: false,
  recognition: null,
  currentAudio: null,
};

const orb         = document.getElementById('orb');
const orbLabel    = document.getElementById('orbLabel');
const orbWrapper  = document.getElementById('orbWrapper');
const transcriptUser = document.getElementById('transcriptUser');
const transcriptBot  = document.getElementById('transcriptBot');
const historyList = document.getElementById('historyList');
const stopBtn     = document.getElementById('stopBtn');

// Quick chips
document.querySelectorAll('.chip').forEach(chip => {
  chip.addEventListener('click', () => sendMessage(chip.dataset.prompt));
});

// Orb click
orbWrapper.addEventListener('click', () => {
  if (state.isSpeaking)    { stopAll(); return; }
  if (state.isListening)   { stopListening(); return; }
  if (state.isProcessing)  return;
  startListening();
});

// ── Orb state ──────────────────────────────────────────────
function setOrbState(s) {
  orb.className = 'orb ' + (s !== 'idle' ? s : '');
  const labels = {
    idle:      'Press to speak',
    listening: 'Listening…',
    thinking:  'Thinking…',
    speaking:  'Speaking…',
  };
  orbLabel.textContent = labels[s] || 'Press to speak';
  stopBtn.classList.toggle('visible', s === 'speaking');
}

function setBot(text) {
  transcriptBot.textContent = text;
  transcriptBot.classList.remove('loading');
}

// ── Speech recognition ────────────────────────────────────
function startListening() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { setBot('Speech recognition not supported. Please use Chrome or Edge.'); return; }

  stopAll();
  state.recognition = new SR();
  const langMap = {
  'en': 'en-IN', 'hi': 'hi-IN', 'mr': 'mr-IN',
  'kn': 'kn-IN', 'ta': 'ta-IN', 'te': 'te-IN', 'bn': 'bn-IN'
};
const userLang = document.body.dataset.lang || 'en';
state.recognition.lang = langMap[userLang] || 'en-IN';
  state.recognition.interimResults = true;
  state.recognition.continuous = false;

  state.recognition.onstart = () => {
    state.isListening = true;
    setOrbState('listening');
    transcriptUser.textContent = '';
  };

  state.recognition.onresult = (e) => {
    let interim = '', final = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      if (e.results[i].isFinal) final += e.results[i][0].transcript;
      else interim += e.results[i][0].transcript;
    }
    transcriptUser.textContent = '"' + (final || interim) + '"';
    if (final) { stopListening(); sendMessage(final); }
  };

  state.recognition.onerror = () => {
    stopListening();
    setBot('Could not hear you. Please try again.');
    setOrbState('idle');
  };

  state.recognition.onend = () => { if (state.isListening) stopListening(); };
  state.recognition.start();
}

function stopListening() {
  state.isListening = false;
  if (state.recognition) { try { state.recognition.stop(); } catch(e) {} }
}

// ── Chat API ──────────────────────────────────────────────
async function sendMessage(text) {
  if (!text.trim() || state.isProcessing) return;
  state.isProcessing = true;
  transcriptUser.textContent = '"' + text + '"';
  transcriptBot.textContent = '…';
  transcriptBot.classList.add('loading');
  setOrbState('thinking');

  try {
    const res = await fetch('/api/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
      },
      body: JSON.stringify({ message: text, history: state.history }),
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Server error');

    const reply = data.reply;
    state.history.push({ role: 'user',      content: text  });
    state.history.push({ role: 'assistant', content: reply });
    if (state.history.length > 12) state.history = state.history.slice(-12);

    setBot(reply);
    addHistoryItem(text, reply);
    await speakText(reply);

  } catch (e) {
    setBot('Something went wrong: ' + e.message);
    setOrbState('idle');
  } finally {
    state.isProcessing = false;
  }
}

// ── TTS via Django proxy ──────────────────────────────────
async function speakText(text) {
  setOrbState('speaking');
  state.isSpeaking = true;

  const userLang = document.body.dataset.lang || 'en';

  try {
    const res = await fetch('/api/speak/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
      },
      body: JSON.stringify({ text, lang: userLang }),  // ← send lang
    });

    const contentType = res.headers.get('content-type');

    // If backend says use browser TTS (non-English)
    if (contentType.includes('application/json')) {
      const data = await res.json();
      if (data.use_browser_tts) {
        useBrowserTTS(text, userLang);  // ← handle in browser
        return;
      }
    }

    // English — ElevenLabs audio blob
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    state.currentAudio = new Audio(url);
    state.currentAudio.play();
    state.currentAudio.onended = () => {
      state.isSpeaking = false;
      setOrbState('idle');
      URL.revokeObjectURL(url);
    };

  } catch {
    useBrowserTTS(text, userLang);
  }
}

// New helper function
function useBrowserTTS(text, lang) {
  const langMap = {
    'hi': 'hi-IN', 'mr': 'mr-IN', 'kn': 'kn-IN',
    'ta': 'ta-IN', 'te': 'te-IN', 'bn': 'bn-IN', 'en': 'en-IN'
  };

  const u = new SpeechSynthesisUtterance(text);
  u.lang = langMap[lang] || 'hi-IN';
  u.rate = 0.9;

  u.onend = () => { state.isSpeaking = false; setOrbState('idle'); };
  u.onerror = () => { state.isSpeaking = false; setOrbState('idle'); };

  const trySpeak = () => {
  const voices = speechSynthesis.getVoices();
  console.log('Available voices:', voices.map(v => v.lang + ' - ' + v.name));

  // Marathi & Hindi both use Devanagari — hi-IN reads mr text fine
  const devanagariLangs = ['mr', 'hi'];
  const searchLang = devanagariLangs.includes(lang) ? 'hi' : lang;
  const searchCode = langMap[searchLang] || u.lang;

  const match = voices.find(v => v.lang === searchCode) ||
                voices.find(v => v.lang.startsWith(searchLang)) ||
                voices.find(v => v.lang.startsWith('hi')) ||  // hi-IN fallback
                voices[0];

  if (match) {
    u.voice = match;
    u.lang = match.lang;  // force lang to match voice
    console.log('Using voice:', match.name, match.lang);
  }
  speechSynthesis.speak(u);
};

  // Chrome loads voices async — must wait
  if (speechSynthesis.getVoices().length === 0) {
    speechSynthesis.onvoiceschanged = () => {
      speechSynthesis.onvoiceschanged = null;  // fire once only
      trySpeak();
    };
  } else {
    trySpeak();
  }
}

// ── Stop everything ───────────────────────────────────────
function stopAll() {
  if (state.currentAudio) { state.currentAudio.pause(); state.currentAudio = null; }
  speechSynthesis.cancel();
  if (state.recognition) { try { state.recognition.stop(); } catch(e) {} }
  state.isListening = false;
  state.isSpeaking  = false;
  setOrbState('idle');
}

// ── History ───────────────────────────────────────────────
function addHistoryItem(userText, botText) {
  const div = document.createElement('div');
  div.className = 'history-item';
  div.innerHTML = `
    <p class="history-user">"${userText}"</p>
    <p class="history-bot">${botText}</p>`;
  historyList.prepend(div);
}

// ── CSRF helper ───────────────────────────────────────────
function getCookie(name) {
  const v = document.cookie.match('(^|;) ?' + name + '=([^;]*)(;|$)');
  return v ? v[2] : '';
}

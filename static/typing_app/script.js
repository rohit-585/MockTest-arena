let allPassages = [];
let currentPassageIndex = 0;
let currentDifficulty = 'easy';
let passagesByDifficulty = { easy: [], medium: [], hard: [] };
let testTime = 60;
let currentTime = 60;
let timer = null;
let started = false;
let paused = false;
let currentIndex = 0;
let errors = 0;
let totalTyped = 0;
let correctChars = 0;
let cumulativeErrors = 0;
let cumulativeTyped = 0;
let cumulativeCorrect = 0;
let passageText = '';
let history = [];
let sortMode = 'date';

const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const FALLBACK_PASSAGES = {
  easy: ['The quick brown fox jumps over the lazy dog. Practice daily to improve speed and accuracy.'],
  medium: ['Typing with steady rhythm helps you stay accurate while your speed grows naturally over time.'],
  hard: ['Competitive typing requires attention, consistency, punctuation control, and calm recovery after mistakes.']
};

async function loadPassages() {
  document.getElementById('loading-bar').style.display = 'block';
  document.getElementById('test-panel').style.display = 'none';

  try {
    const res = await fetch('passages.json');
    if (!res.ok) throw new Error('Passage file not found');
    const data = await res.json();

    if (Array.isArray(data.passages)) {
      passagesByDifficulty = {
        easy: data.passages,
        medium: data.passages,
        hard: data.passages
      };
    } else {
      passagesByDifficulty = {
        easy: data.passages?.easy || [],
        medium: data.passages?.medium || [],
        hard: data.passages?.hard || []
      };
    }

    for (const level of ['easy', 'medium', 'hard']) {
      if (!passagesByDifficulty[level].length) {
        passagesByDifficulty[level] = FALLBACK_PASSAGES[level];
      }
      shuffle(passagesByDifficulty[level]);
    }

    allPassages = passagesByDifficulty[currentDifficulty];
    document.getElementById('db-status').textContent = 'Loaded';
    updateDbCount();
  } catch (e) {
    document.getElementById('db-status').textContent = 'Using fallback passages';
    document.getElementById('db-count').textContent = 'Could not load passages.json';
    passagesByDifficulty = { ...FALLBACK_PASSAGES };
    allPassages = passagesByDifficulty[currentDifficulty];
  }

  document.getElementById('loading-bar').style.display = 'none';
  document.getElementById('test-panel').style.display = 'block';
  currentPassageIndex = 0;
  buildPassage();
  focusInput();
}

function updateDbCount() {
  const e = passagesByDifficulty.easy.length;
  const m = passagesByDifficulty.medium.length;
  const h = passagesByDifficulty.hard.length;
  document.getElementById('db-count').textContent = `Easy: ${e} | Medium: ${m} | Hard: ${h}`;
}

function setDifficulty(level, el) {
  currentDifficulty = level;
  document.querySelectorAll('.btn-diff-inline').forEach((button) => button.classList.remove('active'));
  el.classList.add('active');
  allPassages = passagesByDifficulty[level] || FALLBACK_PASSAGES[level];
  shuffle(allPassages);
  currentPassageIndex = 0;
  resetTest();
}

function shuffle(arr) {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
}

function getNextPassage() {
  if (!allPassages.length) {
    allPassages = FALLBACK_PASSAGES[currentDifficulty];
  }
  if (currentPassageIndex >= allPassages.length) {
    currentPassageIndex = 0;
    shuffle(allPassages);
  }
  const text = allPassages[currentPassageIndex];
  currentPassageIndex++;
  return { text, num: currentPassageIndex, total: allPassages.length };
}

function formatTime(s) {
  return Math.floor(s / 60) + ':' + (s % 60 < 10 ? '0' : '') + (s % 60);
}

function focusInput() {
  document.getElementById('hidden-input').focus();
}

function selectTest(el, time) {
  document.querySelectorAll('.test-item').forEach((item) => item.classList.remove('active'));
  el.classList.add('active');
  testTime = time;
  currentTime = time;
  resetTest();
}

function startTest(e) {
  e.stopPropagation();
  const li = e.target.closest('.test-item');
  if (li) {
    const onclickAttr = li.getAttribute('onclick');
    const match = onclickAttr && onclickAttr.match(/selectTest\(this,\s*(\d+)\)/);
    if (match) selectTest(li, parseInt(match[1], 10));
  } else {
    resetTest();
  }
  focusInput();
}

function nextPassage() {
  resetTest();
}

function buildPassage() {
  const p = getNextPassage();
  passageText = p.text;
  document.getElementById('passage-meta').textContent = 'Passage #' + p.num + ' of ' + p.total;

  const container = document.getElementById('chars-container');
  container.innerHTML = '';

  for (let i = 0; i < passageText.length; i++) {
    const span = document.createElement('span');
    span.className = 'char ' + (i === 0 ? 'current' : 'pending');
    span.id = 'c' + i;
    span.textContent = passageText[i];
    container.appendChild(span);
  }
}

function updateStats() {
  const elapsed = testTime - currentTime;
  const mins = elapsed / 60 || 0.001;
  const totalCorrect = cumulativeCorrect + correctChars;
  const totalAll = cumulativeTyped + totalTyped;
  const totalErr = cumulativeErrors + errors;
  const wpm = Math.round((totalCorrect / 5) / mins);
  const acc = totalAll > 0 ? Math.round(((totalAll - totalErr) / totalAll) * 100) : 100;

  document.getElementById('live-wpm').textContent = wpm;
  document.getElementById('live-acc').textContent = acc + '%';
  document.getElementById('live-chars').textContent = totalCorrect;
  document.getElementById('live-errors').textContent = totalErr;
}

function resetTest() {
  clearInterval(timer);
  started = false;
  paused = false;
  currentIndex = 0;
  errors = 0;
  totalTyped = 0;
  correctChars = 0;
  cumulativeErrors = 0;
  cumulativeTyped = 0;
  cumulativeCorrect = 0;
  currentTime = testTime;

  document.getElementById('timer-display').textContent = formatTime(currentTime);
  document.getElementById('live-wpm').textContent = '0';
  document.getElementById('live-acc').textContent = '100%';
  document.getElementById('live-chars').textContent = '0';
  document.getElementById('live-errors').textContent = '0';
  document.getElementById('hidden-input').value = '';
  document.getElementById('test-panel').style.display = 'block';
  document.getElementById('results-panel').classList.remove('show');
  document.getElementById('pause-msg').style.display = 'block';
  document.getElementById('pause-msg').textContent = 'Start typing';
  buildPassage();
}

function saveResult(payload) {
  const config = window.TYPING_CONFIG || {};
  if (!config.isAuthenticated || !config.saveUrl) return;

  fetch(config.saveUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': config.csrfToken || ''
    },
    body: JSON.stringify(payload)
  }).catch((err) => console.error('Typing result save failed:', err));
}

function finishTest() {
  clearInterval(timer);
  const elapsed = testTime - currentTime;
  const mins = elapsed / 60 || 0.001;
  const totalCorrect = cumulativeCorrect + correctChars;
  const totalAll = cumulativeTyped + totalTyped;
  const totalErr = cumulativeErrors + errors;
  const wpm = Math.round((totalCorrect / 5) / mins);
  const acc = totalAll > 0 ? Math.round((totalCorrect / totalAll) * 100) : 100;

  document.getElementById('test-panel').style.display = 'none';
  document.getElementById('results-panel').classList.add('show');
  document.getElementById('res-wpm').textContent = wpm;
  document.getElementById('res-acc').textContent = acc + '%';
  document.getElementById('res-chars').textContent = totalCorrect;
  document.getElementById('res-errors').textContent = totalErr;

  history.push({ wpm, acc, errors: totalErr, date: new Date(), duration: testTime });
  renderHistory();
  saveResult({
    wpm,
    accuracy: acc,
    errors: totalErr,
    correct_chars: totalCorrect,
    duration: testTime,
    difficulty: currentDifficulty
  });
}

function buildCertHTML(h) {
  return `<html><head><title>Typing Certificate</title>
  <style>
    body { font-family: Arial, sans-serif; text-align: center; padding: 60px; background: #0f1115; color: #eef1f6; }
    h1 { font-size: 36px; color: #f6b745; margin-bottom: 8px; }
    .wpm { font-size: 72px; font-weight: bold; color: #f6b745; }
    .sub { font-size: 18px; color: #9aa3b2; margin: 8px 0; }
    .box { border: 4px double #f6b745; padding: 40px; display: inline-block; margin-top: 20px; }
  </style></head><body>
  <div class="box">
    <h1>Typing Certificate</h1>
    <div class="sub">This certifies that you typed at</div>
    <div class="wpm">${h.wpm} WPM</div>
    <div class="sub">with ${h.acc}% accuracy</div>
    <div class="sub" style="margin-top:20px;font-size:14px">
      ${h.date.toLocaleDateString('en-IN', { year: 'numeric', month: 'long', day: 'numeric' })}
    </div>
  </div></body></html>`;
}

function printCert() {
  const last = history[history.length - 1];
  if (!last) {
    alert('Complete one test first.');
    return;
  }
  const win = window.open('', '_blank');
  win.document.write(buildCertHTML(last));
  win.document.close();
  win.print();
}

function printCertFromHistory(idx) {
  const h = history[idx];
  const win = window.open('', '_blank');
  win.document.write(buildCertHTML(h));
  win.document.close();
  win.print();
}

function sortHistory(mode, el) {
  sortMode = mode;
  document.querySelectorAll('.sort-link').forEach((link) => link.classList.remove('active-sort'));
  el.classList.add('active-sort');
  renderHistory();
}

function renderHistory() {
  const list = document.getElementById('history-list');
  const noH = document.getElementById('no-history');

  if (!history.length) {
    noH.style.display = 'block';
    list.innerHTML = '';
    return;
  }

  noH.style.display = 'none';
  let sorted = [...history];
  if (sortMode === 'wpm') sorted.sort((a, b) => b.wpm - a.wpm);
  else if (sortMode === 'acc') sorted.sort((a, b) => b.acc - a.acc);
  else sorted.sort((a, b) => b.date - a.date);

  list.innerHTML = sorted.slice(0, 30).map((h) => `
    <div class="history-item">
      <div class="date-box">
        <div class="date-month">${MONTHS[h.date.getMonth()]}</div>
        <div class="date-day">${h.date.getDate()}</div>
        <div class="date-year">${h.date.getFullYear()}</div>
      </div>
      <div class="hist-stats">
        <div><div class="hist-val">${h.wpm} WPM</div><div class="hist-label">Speed</div></div>
        <div><div class="hist-val">${h.acc}%</div><div class="hist-label">Accuracy</div></div>
        <div><div class="hist-val">${h.errors}</div><div class="hist-label">Errors</div></div>
        <div><div class="hist-val">${h.duration}s</div><div class="hist-label">Duration</div></div>
      </div>
      <button class="btn-cert-sm" onclick="printCertFromHistory(${history.indexOf(h)})">Certificate</button>
    </div>`).join('');
}

document.getElementById('hidden-input').addEventListener('keydown', function (e) {
  if (e.key === 'Tab') {
    e.preventDefault();
    return;
  }

  if (e.key === 'Escape') {
    resetTest();
    return;
  }

  if (currentIndex >= passageText.length) return;

  if (!started) {
    started = true;
    document.getElementById('pause-msg').style.display = 'none';
    timer = setInterval(() => {
      currentTime--;
      document.getElementById('timer-display').textContent = formatTime(currentTime);
      updateStats();
      if (currentTime <= 0) finishTest();
    }, 1000);
  }

  if (e.key === 'Backspace') {
    e.preventDefault();
    if (currentIndex > 0) {
      currentIndex--;
      const prevEl = document.getElementById('c' + currentIndex);
      if (prevEl.classList.contains('wrong')) {
        errors = Math.max(0, errors - 1);
        totalTyped = Math.max(0, totalTyped - 1);
      } else if (prevEl.classList.contains('correct')) {
        correctChars = Math.max(0, correctChars - 1);
        totalTyped = Math.max(0, totalTyped - 1);
      }
      prevEl.className = 'char current';

      const nextEl = document.getElementById('c' + (currentIndex + 1));
      if (nextEl && nextEl.classList.contains('current')) {
        nextEl.className = 'char pending';
      }
    }
    updateStats();
    return;
  }

  if (e.key.length !== 1) return;

  totalTyped++;
  const charEl = document.getElementById('c' + currentIndex);
  const nextEl = document.getElementById('c' + (currentIndex + 1));

  if (e.key === passageText[currentIndex]) {
    charEl.className = 'char correct';
    correctChars++;
  } else {
    charEl.className = 'char wrong';
    errors++;
  }

  currentIndex++;
  if (nextEl) {
    nextEl.className = 'char current';
  } else {
    cumulativeErrors += errors;
    cumulativeTyped += totalTyped;
    cumulativeCorrect += correctChars;
    errors = 0;
    totalTyped = 0;
    correctChars = 0;
    currentIndex = 0;
    buildPassage();
  }
  updateStats();
});

document.getElementById('hidden-input').addEventListener('blur', function () {
  if (started && !paused) {
    paused = true;
    clearInterval(timer);
    document.getElementById('pause-msg').style.display = 'block';
    document.getElementById('pause-msg').textContent = 'Timer paused. Click here to resume.';
  }
});

document.getElementById('hidden-input').addEventListener('focus', function () {
  if (started && paused) {
    paused = false;
    document.getElementById('pause-msg').style.display = 'none';
    timer = setInterval(() => {
      currentTime--;
      document.getElementById('timer-display').textContent = formatTime(currentTime);
      updateStats();
      if (currentTime <= 0) finishTest();
    }, 1000);
  }
});

loadPassages();

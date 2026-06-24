// static/js/chatbot.js
// Floating chat widget for MockTest Arena
// Drop one line in base.html: <script src="{% static 'js/chatbot.js' %}"></script>

(function () {
  'use strict';

  // ── Chat history (kept in memory, sent to server for context) ──
  let history = [];

  // ── Detect page context automatically ──────────────────────────
  function getPageContext() {
    const ctx = {};

    // On quiz/test live page — grab attempt question data
    const qEl = document.getElementById('chatbot-question-data');
    if (qEl && qEl.dataset) {
      if (qEl.dataset.attemptQuestionId) ctx.attempt_question_id = qEl.dataset.attemptQuestionId;
      if (qEl.dataset.questionText)      ctx.question_text       = qEl.dataset.questionText;
      if (qEl.dataset.subject)           ctx.subject             = qEl.dataset.subject;
      if (qEl.dataset.topic)             ctx.topic               = qEl.dataset.topic;
      if (qEl.dataset.difficulty)        ctx.difficulty          = qEl.dataset.difficulty;
      if (qEl.dataset.correctOption)     ctx.correct_option      = qEl.dataset.correctOption;
      if (qEl.dataset.explanation)       ctx.explanation         = qEl.dataset.explanation;
    }

    // On study/subject pages
    const subEl = document.getElementById('chatbot-subject-data');
    if (subEl && subEl.dataset.subject) {
      ctx.subject = subEl.dataset.subject;
    }

    return ctx;
  }

  // ── Get CSRF token ──────────────────────────────────────────────
  function getCsrf() {
    const cookies = document.cookie.split(';');
    for (const c of cookies) {
      const [k, v] = c.trim().split('=');
      if (k === 'csrftoken') return decodeURIComponent(v);
    }
    return '';
  }

  // ── Send message to Django endpoint ────────────────────────────
  async function sendToServer(userText) {
    const res = await fetch('/api/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrf(),
      },
      body: JSON.stringify({
        message: userText,
        history: history.slice(-6),
        context: getPageContext(),
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || 'Server error');
    }
    return res.json();
  }

  // ── Build the widget HTML ───────────────────────────────────────
  function buildWidget() {
    const widget = document.createElement('div');
    widget.id = 'mt-chatbot';
    widget.innerHTML = `
      <div id="mt-chat-bubble" title="Chat with us" aria-label="Open chat assistant">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
        </svg>
      </div>

      <div id="mt-chat-window" role="dialog" aria-label="MockTest Arena chat assistant" hidden>
        <div id="mt-chat-header">
          <span>MockTest Assistant</span>
          <button id="mt-chat-close" aria-label="Close chat">✕</button>
        </div>
        <div id="mt-chat-msgs" role="log" aria-live="polite" aria-label="Chat messages"></div>
        <div id="mt-chat-input-row">
          <input id="mt-chat-input" type="text" placeholder="Ask anything…" autocomplete="off" maxlength="500" aria-label="Chat message input">
          <button id="mt-chat-send" aria-label="Send message">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
            </svg>
          </button>
        </div>
      </div>
    `;
    document.body.appendChild(widget);
    injectStyles();
    bindEvents(widget);
    addBotMessage('Hi! I\'m your MockTest Arena assistant. Ask me about questions, study plans, or any platform help.');
  }

  // ── Bind UI events ──────────────────────────────────────────────
  function bindEvents(widget) {
    const bubble  = widget.querySelector('#mt-chat-bubble');
    const window_ = widget.querySelector('#mt-chat-window');
    const closeBtn = widget.querySelector('#mt-chat-close');
    const input   = widget.querySelector('#mt-chat-input');
    const sendBtn = widget.querySelector('#mt-chat-send');

    const forceInputTheme = () => {
      input.style.setProperty('color', '#000000', 'important');
      input.style.setProperty('background-color', '#ffffff', 'important');
      input.style.setProperty('-webkit-text-fill-color', '#000000', 'important');
      input.style.setProperty('caret-color', '#000000', 'important');
      input.style.setProperty('text-shadow', 'none', 'important');
      input.style.setProperty('appearance', 'none', 'important');
      input.style.setProperty('-webkit-appearance', 'none', 'important');
    };

    forceInputTheme();
    input.addEventListener('focus', forceInputTheme);
    input.addEventListener('input', forceInputTheme);

    bubble.addEventListener('click', () => {
      window_.hidden = false;
      bubble.style.display = 'none';
      forceInputTheme();
      input.focus();
    });

    closeBtn.addEventListener('click', () => {
      window_.hidden = true;
      bubble.style.display = 'flex';
    });

    sendBtn.addEventListener('click', handleSend);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
    });
  }

  // ── Handle send ─────────────────────────────────────────────────
  async function handleSend() {
    const input = document.getElementById('mt-chat-input');
    const text  = input.value.trim();
    if (!text) return;

    input.value = '';
    addUserMessage(text);
    history.push({ role: 'user', content: text });

    const typingId = addTypingIndicator();

    try {
      const data = await sendToServer(text);
      removeTypingIndicator(typingId);
      addBotMessage(data.reply, data.intent);
      history.push({ role: 'assistant', content: data.reply });
    } catch (err) {
      removeTypingIndicator(typingId);
      addBotMessage('Sorry, something went wrong. Please try again.');
    }
  }

  // ── Message rendering ───────────────────────────────────────────
  const INTENT_LABELS = {
    quiz:    '📝 Quiz helper',
    study:   '📚 Study assistant',
    general: '💬 Support',
    payment: '💳 Payment',
    typing:  '⌨️ Typing',
  };

  function addUserMessage(text) {
    const msgs = document.getElementById('mt-chat-msgs');
    const row  = document.createElement('div');
    row.className = 'mt-msg-row mt-user';
    row.innerHTML = `<div class="mt-bubble mt-bubble-user">${escHtml(text)}</div>`;
    msgs.appendChild(row);
    scrollBottom();
  }

  function addBotMessage(text, intent) {
    const msgs  = document.getElementById('mt-chat-msgs');
    const row   = document.createElement('div');
    row.className = 'mt-msg-row mt-bot';
    const label  = intent ? `<span class="mt-intent-badge">${INTENT_LABELS[intent] || intent}</span>` : '';
    row.innerHTML = `<div class="mt-bubble mt-bubble-bot">${label}${escHtml(text).replace(/\n/g, '<br>')}</div>`;
    msgs.appendChild(row);
    scrollBottom();
  }

  function addTypingIndicator() {
    const msgs = document.getElementById('mt-chat-msgs');
    const id   = 'mt-typing-' + Date.now();
    const row  = document.createElement('div');
    row.className = 'mt-msg-row mt-bot';
    row.id = id;
    row.innerHTML = `<div class="mt-bubble mt-bubble-bot mt-typing"><span></span><span></span><span></span></div>`;
    msgs.appendChild(row);
    scrollBottom();
    return id;
  }

  function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }

  function scrollBottom() {
    const msgs = document.getElementById('mt-chat-msgs');
    if (msgs) msgs.scrollTop = msgs.scrollHeight;
  }

  function escHtml(str) {
    return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
              .replace(/"/g,'&quot;').replace(/'/g,'&#39;');
  }

  // ── Widget CSS injected at runtime ──────────────────────────────
  function injectStyles() {
    const style = document.createElement('style');
    style.textContent = `
      #mt-chatbot { position: fixed; bottom: 24px; right: 24px; z-index: 9999; font-family: 'Manrope', sans-serif; }

      #mt-chat-bubble {
        width: 54px; height: 54px; border-radius: 50%;
        background: #1a56db; color: #fff;
        display: flex; align-items: center; justify-content: center;
        cursor: pointer; box-shadow: 0 4px 16px rgba(26,86,219,.4);
        transition: transform .15s, box-shadow .15s;
      }
      #mt-chat-bubble:hover { transform: scale(1.08); box-shadow: 0 6px 20px rgba(26,86,219,.5); }

      #mt-chat-window {
        width: 340px; height: 480px;
        background: #ffffff; border-radius: 14px;
        box-shadow: 0 8px 40px rgba(0,0,0,.18);
        display: flex; flex-direction: column;
        overflow: hidden; border: 1px solid #e5e7eb;
      }
      #mt-chat-window[hidden] { display: none; }

      #mt-chat-header {
        background: #1a56db; color: #fff;
        padding: 12px 16px; display: flex;
        justify-content: space-between; align-items: center;
        font-size: 14px; font-weight: 600;
      }
      #mt-chat-close {
        background: none; border: none; color: #fff;
        font-size: 16px; cursor: pointer; padding: 2px 6px; border-radius: 4px;
      }
      #mt-chat-close:hover { background: rgba(255,255,255,.2); }

      #mt-chat-msgs {
        flex: 1; overflow-y: auto; padding: 14px 12px;
        display: flex; flex-direction: column; gap: 10px;
        background: #f9fafb;
      }

      .mt-msg-row { display: flex; }
      .mt-user     { justify-content: flex-end; }
      .mt-bot      { justify-content: flex-start; }

      .mt-bubble {
        max-width: 82%; padding: 9px 13px; border-radius: 14px;
        font-size: 13px; line-height: 1.55;
      }
      .mt-bubble-user {
        background: #1a56db; color: #fff;
        border-radius: 14px 14px 4px 14px;
      }
      .mt-bubble-bot {
        background: #fff; color: #111827;
        border: 1px solid #e5e7eb;
        border-radius: 14px 14px 14px 4px;
      }

      .mt-intent-badge {
        display: block; font-size: 10px; font-weight: 600;
        color: #6b7280; margin-bottom: 4px; letter-spacing: .3px;
      }

      .mt-typing { display: flex; align-items: center; gap: 4px; padding: 12px 16px; }
      .mt-typing span {
        width: 6px; height: 6px; border-radius: 50%;
        background: #9ca3af; display: inline-block;
        animation: mt-blink 1.2s infinite;
      }
      .mt-typing span:nth-child(2) { animation-delay: .2s; }
      .mt-typing span:nth-child(3) { animation-delay: .4s; }
      @keyframes mt-blink { 0%,80%,100%{opacity:.25} 40%{opacity:1} }

      #mt-chat-input-row {
        display: flex; gap: 6px; padding: 10px 12px;
        border-top: 1px solid #e5e7eb; background: #fff;
      }
      #mt-chat-input {
        flex: 1; border: 1px solid #d1d5db; border-radius: 8px;
        padding: 8px 12px; font-size: 13px; outline: none;
        font-family: 'Manrope', sans-serif;
        color: #111827 !important;
        background-color: #ffffff !important;
        -webkit-text-fill-color: #111827 !important;
        background-clip: padding-box;
      }
      #mt-chat-input:focus { border-color: #1a56db; }
      #mt-chat-input, #mt-chat-input::placeholder { color: #111827 !important; }
      #mt-chat-input { -webkit-text-fill-color: #111827 !important; caret-color: #111827 !important; }
      #mt-chat-input:-webkit-autofill,
      #mt-chat-input:-webkit-autofill:hover,
      #mt-chat-input:-webkit-autofill:focus {
        -webkit-text-fill-color: #111827 !important;
        box-shadow: 0 0 0 1000px #ffffff inset !important;
        caret-color: #111827 !important;
        transition: background-color 9999s ease-out 0s;
      }
      #mt-chat-send {
        background: #1a56db; border: none; border-radius: 8px;
        color: #fff; padding: 8px 12px; cursor: pointer;
        display: flex; align-items: center; justify-content: center;
        transition: background .15s;
      }
      #mt-chat-send:hover { background: #1e429f; }

      @media (max-width: 400px) {
        #mt-chat-window { width: calc(100vw - 24px); height: 420px; }
        #mt-chatbot { bottom: 16px; right: 12px; }
      }
    `;
    document.head.appendChild(style);
  }

  // ── Init ────────────────────────────────────────────────────────
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', buildWidget);
  } else {
    buildWidget();
  }

})();

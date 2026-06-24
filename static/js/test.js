function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
    return '';
}

const payload = JSON.parse(document.getElementById("payload").textContent);
const csrfToken = getCookie("csrftoken");

let currentIndex = 0;
let questions = payload.questions;
let sections = payload.sections || [];
let timeLeft = payload.timeLeft || 0;
let overallTimer = null;
let sectionTimer = null;
let sectionSeconds = {};
let sectionSpent = {};
let sectionTotal = {};

sections.forEach(sec => {
    sectionTotal[sec.subject] = sec.timeSeconds;
    sectionSpent[sec.subject] = sec.timeSpent;
    sectionSeconds[sec.subject] = sec.timeSeconds - sec.timeSpent;
});

const questionText = document.getElementById("question-text");
const questionIndex = document.getElementById("question-index");
const questionSubject = document.getElementById("question-subject");
const optionsList = document.getElementById("options-list");
const palette = document.getElementById("palette");

function formatTime(seconds) {
    const m = Math.floor(seconds / 60).toString().padStart(2, "0");
    const s = Math.max(seconds % 60, 0).toString().padStart(2, "0");
    return `${m}:${s}`;
}

function renderPalette() {
    palette.innerHTML = "";
    questions.forEach((q, idx) => {
        const btn = document.createElement("button");
        btn.className = "palette-btn";
        if (q.selected) btn.classList.add("attempted");
        if (q.marked) btn.classList.add("marked");
        if (idx === currentIndex) btn.classList.add("active");
        btn.textContent = idx + 1;
        btn.addEventListener("click", () => {
            currentIndex = idx;
            renderQuestion();
        });
        palette.appendChild(btn);
    });
}

function renderQuestion() {
    const q = questions[currentIndex];
    questionText.textContent = q.text;
    questionIndex.textContent = `Q${currentIndex + 1}`;
    questionSubject.textContent = q.subject;
    if (payload.isMock && sectionSeconds[q.subject] !== undefined) {
        document.getElementById("section-timer").textContent = formatTime(sectionSeconds[q.subject]);
    }
    optionsList.innerHTML = "";
    q.choices.forEach(choice => {
        const btn = document.createElement("button");
        btn.className = "option-btn";
        if (q.selected === choice.label) btn.classList.add("active");
        btn.innerHTML = `<strong>${choice.label}.</strong> ${choice.text}`;
        btn.addEventListener("click", () => {
            q.selected = choice.label;
            saveAnswer(q);
            renderPalette();
            renderQuestion();
        });
        optionsList.appendChild(btn);
    });

    // ── Ask AI button — only for practice mode, only after answering ────
    const askAiBtn = document.getElementById("ask-ai-btn");
    const aiAnswerBox = document.getElementById("ai-answer-box");
    aiAnswerBox.style.display = "none";
    aiAnswerBox.textContent = "";

    if (!payload.isMock && q.selected) {
        askAiBtn.style.display = "inline-block";
        askAiBtn.onclick = function () {
            aiAnswerBox.style.display = "block";
            aiAnswerBox.textContent = "Thinking...";

            fetch("/api/chat/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrfToken,
                },
                body: JSON.stringify({
                    message: "explain this question",
                    history: [],
                    context: {
                        attempt_question_id: q.attemptQuestionId,
                        attempt_id: payload.attemptId,
                    },
                }),
            })
            .then(res => res.json())
            .then(data => {
                aiAnswerBox.textContent = data.reply || data.error || "Something went wrong.";
            })
            .catch(() => {
                aiAnswerBox.textContent = "Could not reach the assistant.";
            });
        };
    } else {
        askAiBtn.style.display = "none";
    }
}

function saveAnswer(question) {
    const section = sections.find(sec => sec.subject === question.subject);
    const sectionId = section ? section.id : "";
    const sectionTime = section ? Math.max(sectionSpent[question.subject] || 0, 0) : "";

    fetch(`/quiz/attempt/${payload.attemptId}/save/`, {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded",
            "X-CSRFToken": csrfToken,
        },
        body: new URLSearchParams({
            question_id: question.id,
            selected_option: question.selected,
            time_left_seconds: timeLeft,
            section_id: sectionId,
            section_time_spent: sectionTime,
        }),
    });
}

function toggleMark() {
    const q = questions[currentIndex];
    q.marked = !q.marked;
    fetch(`/quiz/attempt/${payload.attemptId}/mark/`, {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded",
            "X-CSRFToken": csrfToken,
        },
        body: new URLSearchParams({
            question_id: q.id,
            is_marked: q.marked,
        }),
    });
    renderPalette();
}

function submitTest() {
    if (!confirm("Submit test now? You cannot change answers after submit.")) return;
    fetch(`/quiz/attempt/${payload.attemptId}/submit/`, {
        method: "POST",
        headers: {
            "X-CSRFToken": csrfToken,
        },
    })
        .then(res => res.json())
        .then(data => {
            window.location.href = data.result_url;
        });
}

function tickTimers() {
    if (!payload.isMock) {
        document.getElementById("overall-timer").textContent = "--:--";
        document.getElementById("section-timer").textContent = "--:--";
        return;
    }

    document.getElementById("overall-timer").textContent = formatTime(timeLeft);
    const currentSubject = questions[currentIndex].subject;
    if (sectionSeconds[currentSubject] !== undefined) {
        document.getElementById("section-timer").textContent = formatTime(sectionSeconds[currentSubject]);
    }

    overallTimer = setInterval(() => {
        if (timeLeft <= 0) {
            clearInterval(overallTimer);
            submitTest();
            return;
        }
        timeLeft -= 1;
        document.getElementById("overall-timer").textContent = formatTime(timeLeft);

        const currentSubject = questions[currentIndex].subject;
        if (sectionSeconds[currentSubject] !== undefined) {
            sectionSeconds[currentSubject] = Math.max(sectionSeconds[currentSubject] - 1, 0);
            sectionSpent[currentSubject] = Math.min((sectionSpent[currentSubject] || 0) + 1, sectionTotal[currentSubject]);
            document.getElementById("section-timer").textContent = formatTime(sectionSeconds[currentSubject]);
        }
    }, 1000);
}

function logIntegrity(eventType, details) {
    fetch(`/quiz/attempt/${payload.attemptId}/integrity/`, {
        method: "POST",
        body: new URLSearchParams({
            event_type: eventType,
            details: details || "",
        }),
    });
}

document.getElementById("next-question").addEventListener("click", () => {
    if (currentIndex < questions.length - 1) {
        currentIndex += 1;
        renderQuestion();
        renderPalette();
    }
});

document.getElementById("prev-question").addEventListener("click", () => {
    if (currentIndex > 0) {
        currentIndex -= 1;
        renderQuestion();
        renderPalette();
    }
});

document.getElementById("mark-review").addEventListener("click", toggleMark);
document.getElementById("clear-answer").addEventListener("click", () => {
    const q = questions[currentIndex];
    q.selected = "";
    saveAnswer(q);
    renderPalette();
    renderQuestion();
});
document.getElementById("submit-test").addEventListener("click", submitTest);

document.addEventListener("visibilitychange", () => {
    logIntegrity("visibility", document.visibilityState);
});

window.addEventListener("blur", () => logIntegrity("tab_blur", "Window blur"));
window.addEventListener("focus", () => logIntegrity("tab_focus", "Window focus"));
window.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    logIntegrity("right_click", "Right click disabled");
});
window.addEventListener("copy", (e) => {
    e.preventDefault();
    logIntegrity("copy_blocked", "Copy blocked");
});

renderPalette();
renderQuestion();
tickTimers();

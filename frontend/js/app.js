const API = "https://nlp-reader.onrender.com/api/v1";
let token = localStorage.getItem("token") || "";

// ── INIT ──
window.onload = function () {
    if (token) {
        showDashboard();
    } else {
        window.location.href = "login.html";
    }
};

// ── AUTH ──
function showAuth() {
    window.location.href = "login.html";
}

function showDashboard() {
    const dashboard = document.getElementById("dashboard");

    if (!dashboard) {
        console.error("Dashboard element not found.");
        return;
    }

    dashboard.style.display = "flex";
    checkUserPlan();
}

function showLogin() {
    document.getElementById("loginBox").style.display = "block";
    document.getElementById("registerBox").style.display = "none";
}

function showRegister() {
    document.getElementById("registerBox").style.display = "block";
    document.getElementById("loginBox").style.display = "none";
}

function logout() {
    token = "";
    localStorage.removeItem("token");
    location.reload();
}

async function register() {
    const name     = document.getElementById("regName").value;
    const email    = document.getElementById("regEmail").value;
    const password = document.getElementById("regPassword").value;
    const errorEl  = document.getElementById("registerError");

    if (!email || !password) {
        errorEl.textContent = "Email and password required!";
        return;
    }

    try {
        const res = await fetch(`${API}/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password, full_name: name })
        });
        const data = await res.json();

        if (data.success) {
            token = data.token;
            localStorage.setItem("token", token);
            showDashboard();
        } else {
            errorEl.textContent = data.detail || "Registration failed!";
        }
    } catch (err) {
        errorEl.textContent = "Server error!";
    }
}

async function login() {
    const email    = document.getElementById("loginEmail").value;
    const password = document.getElementById("loginPassword").value;
    const errorEl  = document.getElementById("loginError");

    if (!email || !password) {
        errorEl.textContent = "Email and password required!";
        return;
    }

    try {
        const res = await fetch(`${API}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password })
        });
        const data = await res.json();

        if (data.success) {
            token = data.token;
            localStorage.setItem("token", token);
            showDashboard();
        } else {
            errorEl.textContent = "Invalid email or password!";
        }
    } catch (err) {
        errorEl.textContent = "Server error!";
    }
}

// ── PLAN CHECK ──
async function checkUserPlan() {

    // Stats load karo
    document.getElementById("statTexts").textContent = 
        localStorage.getItem("statTexts") || 0;
    document.getElementById("statWords").textContent = 
        localStorage.getItem("statWords") || 0;
    document.getElementById("statPron").textContent = 
        localStorage.getItem("statPron") || 0;
    document.getElementById("overallScore").textContent = 
        localStorage.getItem("statTexts") || 0;
        
    try {
        const res = await fetch(`${API}/billing/status`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const data = await res.json();

        const email = data.data.email;
        const isPaid = data.data.is_paid;

        // Sidebar email
        document.getElementById("sidebarEmail").textContent = email;

        // Avatar
        document.querySelector(".user-avatar").textContent =
            email.charAt(0).toUpperCase();

        if (isPaid) {
            // Pro user
            document.getElementById("upgradeCard").style.display = "none";
            document.getElementById("premiumBadge").style.display = "block";
            document.getElementById("sidebarPlan").textContent = "⭐ Pro";
            document.getElementById("sidebarPlan").className = "plan-badge paid";
        } else {
            // Free user
            document.getElementById("upgradeCard").style.display = "block";
            document.getElementById("premiumBadge").style.display = "none";
            document.getElementById("sidebarPlan").textContent = "Free";
            document.getElementById("sidebarPlan").className = "plan-badge free";
        }
    } catch (err) {
        console.log("Plan check error:", err);
    }
}

// ── NAVIGATION ──
function showPage(page) {
    // All pages hide karo
    document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
    document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));

    // Selected page show karo
    document.getElementById(`page-${page}`).classList.add("active");

    // Nav item active karo
    document.querySelectorAll(".nav-item").forEach(n => {
        if (n.getAttribute("onclick")?.includes(page)) {
            n.classList.add("active");
        }
    });

    // Page title update karo
    const titles = {
        dashboard:     ["Dashboard", "Continue your language learning journey."],
        analyzer:      ["Text Analyzer", "Analyze text in 5 languages."],
        grammar:       ["Grammar Checker", "Check your English grammar instantly."],
        pdf:           ["PDF Analyzer", "Upload and analyze PDF documents."],
        vocabulary:    ["Vocabulary Builder", "Explore word frequency and richness."],
        pronunciation: ["Pronunciation Guide", "Learn how to pronounce any word."],
        colortext:     ["Color Coded Text", "Visualize parts of speech with colors."],
        image:         ["Image → Novel Scene", "Generate novel-style descriptions from images."],
    };

    if (titles[page]) {
        document.getElementById("pageTitle").textContent = titles[page][0];
        document.getElementById("pageSubtitle").textContent = titles[page][1];
    }
}

// ── ANALYZE ──
async function analyze() {
    const text     = document.getElementById("inputText").value;
    const language = document.getElementById("languageSelect").value;

    if (!text.trim()) {
        alert("Please enter some text!");
        return;
    }

    try {
        const body = { text };
        if (language) body.language = language;

        const res = await fetch(`${API}/analyze`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify(body)
        });

        const data = await res.json();

        if (data.success) {
            showResults(data.data);
        } else {
            alert("Analysis failed! Please login again.");
        }
    } catch (err) {
        alert("Server error: " + err.message);
    }
}

function showResults(data) {

    // Stats update karo
    let texts = parseInt(localStorage.getItem("statTexts") || 0) + 1;
    let words = parseInt(localStorage.getItem("statWords") || 0) + data.vocabulary.total_words;

    localStorage.setItem("statTexts", texts);
    localStorage.setItem("statWords", words);

    document.getElementById("statTexts").textContent = texts;
    document.getElementById("statWords").textContent = words;
    document.getElementById("overallScore").textContent = texts;

    document.getElementById("resultsCard").style.display = "block";

    document.getElementById("resultLanguage").textContent =
        `${data.language.name} (${data.language.code})`;

    document.getElementById("resultCEFR").textContent =
        `${data.difficulty.cefr_level} — ${data.difficulty.cefr_name}`;

    document.getElementById("resultVocab").textContent =
        `${data.vocabulary.total_words} words`;

    document.getElementById("resultRichness").textContent =
        `${data.vocabulary.vocabulary_richness}`;

    const tokenContainer = document.getElementById("resultTokens");
    tokenContainer.innerHTML = "";

    const div = document.createElement("div");
    div.className = "token-container";

    data.tokens.forEach(token => {
        const span = document.createElement("span");
        span.className = `token ${token.type}`;
        span.textContent = token.text;
        span.style.cursor = "pointer";
        span.onclick = function () {
            getDefinition(token.text, token.type);
        };
        div.appendChild(span);
    });

    tokenContainer.appendChild(div);
}

// ── WORD DEFINITION ──
async function getDefinition(word, type) {
    if (type === "punctuation" || type === "number") return;

    const res = await fetch(
        `https://api.dictionaryapi.dev/api/v2/entries/en/${word.toLowerCase()}`
    );

    if (!res.ok) {
        alert(`No definition found for "${word}"`);
        return;
    }

    const data = await res.json();
    const entry = data[0];
    const meaning = entry.meanings[0];
    const definition = meaning.definitions[0];

    document.getElementById("defWord").textContent = entry.word;
    document.getElementById("defType").textContent = meaning.partOfSpeech;
    document.getElementById("defMeaning").textContent = definition.definition;
    document.getElementById("defExample").textContent =
        definition.example ? `"${definition.example}"` : "";

    document.getElementById("definitionCard").style.display = "block";
}

function closeDefinition() {
    document.getElementById("definitionCard").style.display = "none";
}

// ── GRAMMAR ──
async function checkGrammar() {
    const text = document.getElementById("grammarInput").value;
    const btn  = document.querySelector("#page-grammar .btn-primary");

    if (!text.trim()) {
        alert("Please enter some text!");
        return;
    }

    btn.textContent = "⏳ Checking...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API}/grammar/check`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ text })
        });

        const data = await res.json();
        if (data.success) showGrammarResults(data.data);

    } catch (err) {
        alert("Server error: " + err.message);
    }

    btn.textContent = "✅ Check Grammar";
    btn.disabled = false;
}

function showGrammarResults(data) {
    document.getElementById("grammarResults").style.display = "block";

    const scoreEl = document.getElementById("grammarScore");
    if (data.is_correct) {
        scoreEl.className = "score-perfect";
        scoreEl.textContent = "✅ Perfect! No grammar errors found!";
    } else {
        scoreEl.className = "score-errors";
        scoreEl.textContent = `❌ Found ${data.error_count} grammar error(s)`;
    }

    const errorsEl = document.getElementById("grammarErrors");
    errorsEl.innerHTML = "";

    data.errors.forEach(error => {
        const card = document.createElement("div");
        card.className = "error-card";
        const suggestions = error.suggestions.length > 0
            ? error.suggestions.map(s => `<span class="suggestion-chip">✓ ${s}</span>`).join("")
            : "<span>No suggestions</span>";

        card.innerHTML = `
            <div class="error-text">❌ "${error.bad_text}"</div>
            <div class="error-message">${error.message}</div>
            <div class="suggestions">${suggestions}</div>
        `;
        errorsEl.appendChild(card);
    });

    const correctedEl = document.getElementById("grammarCorrected");
    if (!data.is_correct) {
        correctedEl.style.display = "block";
        correctedEl.innerHTML = `
            <h3>✅ Corrected Text:</h3>
            <p>${data.corrected_text}</p>
        `;
    } else {
        correctedEl.style.display = "none";
    }
}

// ── PDF ──
let extractedPDFText = "";

async function uploadPDF() {
    const input = document.getElementById("pdfInput");
    const file  = input.files[0];
    const btn   = document.querySelector("#page-pdf .btn-primary");

    if (!file) { alert("Please select a PDF!"); return; }

    btn.textContent = "⏳ Extracting...";
    btn.disabled = true;

    const reader = new FileReader();
    reader.onload = async function (e) {
        const base64 = e.target.result.split(",")[1];

        try {
            const res = await fetch(`${API}/pdf/extract`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ pdf_base64: base64 })
            });

            const data = await res.json();
            if (data.success) showPDFResults(data.data);

        } catch (err) {
            alert("Server error: " + err.message);
        }

        btn.textContent = "📄 Extract & Analyze";
        btn.disabled = false;
    };
    reader.readAsDataURL(file);
}

function showPDFResults(data) {
    extractedPDFText = data.total_text;
    document.getElementById("pdfResults").style.display = "block";
    document.getElementById("pdfInfo").innerHTML =
        `📄 Pages: <strong>${data.total_pages}</strong> | Words: <strong>${data.word_count}</strong>`;
    document.getElementById("pdfPreview").textContent = data.preview;
}

async function analyzePDFText() {
    if (!extractedPDFText) { alert("No PDF text!"); return; }
    document.getElementById("inputText").value = extractedPDFText.substring(0, 5000);
    showPage("dashboard");
    await analyze();
}

// ── PRONUNCIATION ──
async function getPronunciation() {
    const word = document.getElementById("pronunciationWord").value.trim();
    const btn  = document.querySelector("#page-pronunciation .btn-primary");

    if (!word) { alert("Please enter a word!"); return; }

    btn.textContent = "⏳ Loading...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API}/pronunciation/get`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ word })
        });

        const data = await res.json();
        if (data.success) showPronunciationResult(data.data);

    } catch (err) {
        alert("Server error: " + err.message);
    }

    btn.textContent = "🔊 Get Pronunciation";
    btn.disabled = false;
}

function showPronunciationResult(data) {

    // Pronunciation stat update karo
    let pron = parseInt(localStorage.getItem("statPron") || 0) + 1;
    localStorage.setItem("statPron", pron);
    document.getElementById("statPron").textContent = pron;

    document.getElementById("pronunciationResult").style.display = "block";

    document.getElementById("pronWord").innerHTML = `
        ${data.word.toUpperCase()}
        <button onclick="speakWord('${data.word}')"
            style="background:#7c3aed; color:white; border:none;
                   padding:6px 14px; border-radius:6px; cursor:pointer;
                   font-size:13px; margin-left:12px;">
            🔊 Listen
        </button>
    `;

    if (!data.found) {
        document.getElementById("pronPhones").textContent = "Word not found!";
        return;
    }

    document.getElementById("pronPhones").innerHTML = `
        <div class="pron-item">
            <span class="pron-label">📢 Phones:</span>
            <span class="pron-value">${data.phones}</span>
        </div>`;

    document.getElementById("pronSyllables").innerHTML = `
        <div class="pron-item">
            <span class="pron-label">📝 Syllables:</span>
            <span class="pron-value">${data.syllable_count}</span>
        </div>`;

    document.getElementById("pronStress").innerHTML = `
        <div class="pron-item">
            <span class="pron-label">🎵 Stress:</span>
            <span class="pron-value">${data.stress_pattern}</span>
        </div>`;

    if (data.rhymes.length > 0) {
        const rhymesHtml = data.rhymes.map(r =>
            `<span class="rhyme-chip">${r}</span>`).join("");
        document.getElementById("pronRhymes").innerHTML = `
            <div class="pron-item">
                <span class="pron-label">🎶 Rhymes:</span>
                <div class="rhyme-container">${rhymesHtml}</div>
            </div>`;
    }
}

function speakWord(word) {
    const utterance = new SpeechSynthesisUtterance(word);
    utterance.lang = "en-US";
    utterance.rate = 0.8;
    window.speechSynthesis.speak(utterance);
}

// ── POS TAGGER ──
async function tagPOS() {
    const text = document.getElementById("posInput").value;
    const btn  = document.querySelector("#page-colortext .btn-primary");

    if (!text.trim()) { alert("Please enter some text!"); return; }

    btn.textContent = "⏳ Processing...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API}/pos/tag`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ text })
        });

        const data = await res.json();
        if (data.success) showPOSResults(data.data);

    } catch (err) {
        alert("Server error: " + err.message);
    }

    btn.textContent = "🎨 Color Code Text";
    btn.disabled = false;
}

function showPOSResults(data) {
    document.getElementById("posLegend").style.display = "block";
    document.getElementById("posOutput").style.display = "block";
    document.getElementById("posStats").style.display = "block";

    const container = document.getElementById("posColoredText");
    container.innerHTML = "";

    const sentenceMap = {};
    data.sentences.forEach(sent => {
        for (let i = sent.start; i < sent.end; i++) {
            sentenceMap[i] = sent.tense;
        }
    });

    data.words.forEach((word, index) => {
        if (word.is_space || word.text === " ") {
            container.appendChild(document.createTextNode(" "));
            return;
        }

        const span = document.createElement("span");
        span.className = "pos-word";
        span.textContent = word.text;
        span.style.backgroundColor = word.color;

        const tense = word.tense || sentenceMap[index] || "Unknown";

        span.addEventListener("mouseenter", function () {
            const tooltip = document.getElementById("tenseTooltip");
            tooltip.textContent = `${word.label} | Tense: ${tense}`;
            tooltip.style.display = "block";
        });

        span.addEventListener("mousemove", function (e) {
            const tooltip = document.getElementById("tenseTooltip");
            tooltip.style.left = (e.clientX + 15) + "px";
            tooltip.style.top  = (e.clientY - 35) + "px";
        });

        span.addEventListener("mouseleave", function () {
            document.getElementById("tenseTooltip").style.display = "none";
        });

        container.appendChild(span);
        container.appendChild(document.createTextNode(" "));
    });

    const statsEl = document.getElementById("posStatsContent");
    statsEl.innerHTML = "<div class='stats-grid'>";
    Object.entries(data.pos_counts).forEach(([label, count]) => {
        statsEl.innerHTML += `
            <div class="stat-item">
                <div class="stat-count">${count}</div>
                <div class="stat-label">${label}</div>
            </div>`;
    });
    statsEl.innerHTML += "</div>";

    // Export button
    const oldBtn = document.getElementById("exportPDFBtn");
    if (oldBtn) oldBtn.remove();
    const exportBtn = document.createElement("button");
    exportBtn.id = "exportPDFBtn";
    exportBtn.className = "btn-primary";
    exportBtn.onclick = exportPDF;
    exportBtn.style.marginTop = "16px";
    exportBtn.textContent = "📥 Export as PDF";
    document.getElementById("posStats").appendChild(exportBtn);
}

// ── EXPORT PDF ──
function exportPDF() {
    const style = document.createElement("style");
    style.id = "printStyle";
    style.textContent = `
        @media print {
            body * { visibility: hidden; }
            #posOutput, #posOutput * { visibility: visible; }
            #posOutput {
                position: absolute;
                left: 0; top: 0;
                width: 100%;
                padding: 20px;
                background: white !important;
            }
            .pos-word {
                -webkit-print-color-adjust: exact !important;
                print-color-adjust: exact !important;
                color: #1a202c !important;
            }
        }
    `;
    document.head.appendChild(style);
    document.title = "NLP Reader — Color Coded Text";
    window.print();
    setTimeout(() => document.head.removeChild(style), 1000);
}

// ── IMAGE ──
function analyzeImage() {
    const input = document.getElementById("imageInput");
    const file  = input.files[0];

    if (!file) { alert("Please select an image!"); return; }

    const reader = new FileReader();
    reader.onload = async function (e) {
        const base64  = e.target.result.split(",")[1];
        const mimeType = file.type;

        document.getElementById("imagePreview").innerHTML =
            `<img src="${e.target.result}" alt="Uploaded">`;

        await generateNovelScene(base64, mimeType);
    };
    reader.readAsDataURL(file);
}

async function generateNovelScene(base64, mimeType) {
    const btn = document.querySelector("#page-image .btn-primary");
    btn.textContent = "✨ Generating...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API}/image/novel`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ image_base64: base64, mime_type: mimeType })
        });

        const data = await res.json();
        if (data.success) {
            document.getElementById("novelText").textContent = data.novel_text;
            document.getElementById("novelOutput").style.display = "block";
        } else {
            alert("Error: " + data.detail);
        }
    } catch (err) {
        alert("Server error: " + err.message);
    }

    btn.textContent = "✨ Generate Novel Scene";
    btn.disabled = false;
}
// ── VOCABULARY ──
async function analyzeVocab() {
    const text = document.getElementById("vocabInput").value;
    const language = document.getElementById("languageSelect").value;
    const btn = document.querySelector("#page-vocabulary .btn-primary");

    if (!text.trim()) {
        alert("Please enter some text!");
        return;
    }

    btn.textContent = "⏳ Analyzing...";
    btn.disabled = true;

    try {
        const body = { text };

        if (language) {
            body.language = language;
        }

        const res = await fetch(`${API}/analyze`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify(body)
        });

        const data = await res.json();

        if (data.success) {
            showVocabularyResults(data.data.vocabulary);
        } else {
            alert(data.detail || data.error || "Vocabulary analysis failed!");
        }

    } catch (err) {
        alert("Server error: " + err.message);
    }

    btn.textContent = "📖 Analyze Vocabulary";
    btn.disabled = false;
}


function showVocabularyResults(data) {
    const results = document.getElementById("vocabResults");

    results.style.display = "block";

    results.innerHTML = `
        <div class="results-grid">

            <div class="result-item">
                <label>Total Words</label>
                <p>${data.total_words}</p>
            </div>

            <div class="result-item">
                <label>Unique Words</label>
                <p>${data.unique_word_count}</p>
            </div>

            <div class="result-item">
                <label>Vocabulary Richness</label>
                <p>${data.vocabulary_richness}</p>
            </div>

        </div>

        <div class="result-item" style="margin-top:20px;">
            <label>Most Common Words</label>
            <div>
                ${
                    data.most_common.length > 0
                    ? data.most_common.map(item =>
                        `<span class="suggestion-chip">
                            ${item.word} (${item.count})
                        </span>`
                    ).join("")
                    : "<p>No data</p>"
                }
            </div>
        </div>

        <div class="result-item" style="margin-top:20px;">
            <label>Least Common Words</label>
            <div>
                ${
                    data.least_common.length > 0
                    ? data.least_common.map(item =>
                        `<span class="suggestion-chip">
                            ${item.word} (${item.count})
                        </span>`
                    ).join("")
                    : "<p>No data</p>"
                }
            </div>
        </div>

        <div class="result-item" style="margin-top:20px;">
            <label>Unique Words</label>
            <p>
                ${data.unique_words.join(", ")}
            </p>
        </div>
    `;
}
// ── BILLING ──
function upgradePlan() {
    window.location.href = "payment.html";
}
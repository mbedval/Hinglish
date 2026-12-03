(() => {
  const statusPill = document.getElementById("status-pill");
  const statusText = document.getElementById("status-text");
  const romanizedBox = document.getElementById("romanized-box");
  const romanizedOutput = document.getElementById("romanized-output");
  const romanizedToggle = document.getElementById("romanized-toggle");
  const historyList = document.getElementById("history-list");
  const clearHistoryBtn = document.getElementById("clear-history-btn");

  const HISTORY_KEY = "en_hi_translation_history_v1";
  const MAX_HISTORY = 10;

  let currentRomanized = "";

  function showError(bannerEl, message) {
    bannerEl.textContent = message;
    bannerEl.hidden = false;
  }

  function clearError(bannerEl) {
    bannerEl.hidden = true;
    bannerEl.textContent = "";
  }

  function updateCharCount(inputEl, countEl) {
    countEl.textContent = `${inputEl.value.length} / 5000`;
  }

  function updateRomanizedVisibility() {
    romanizedBox.hidden = !(romanizedToggle.checked && currentRomanized);
  }

  function speakText(text, lang = "hi-IN") {
    if (!text || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = 0.95;
    window.speechSynthesis.speak(utterance);
  }

  async function copyWithFeedback(text, buttonEl, errorBannerEl) {
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      const prev = buttonEl.textContent;
      buttonEl.textContent = "Copied!";
      setTimeout(() => {
        buttonEl.textContent = prev;
      }, 1500);
    } catch {
      showError(errorBannerEl, "Clipboard copy was blocked by the browser.");
    }
  }

  function createConverterSection(config) {
    const {
      inputEl,
      outputEl,
      actionBtn,
      spinnerEl,
      clearBtn,
      copyBtn,
      speakBtn,
      charCountEl,
      timingInfoEl,
      errorBannerEl,
      autoToggleEl,
      sampleChips,
      endpoint,
      placeholderText,
      getPlaceholder,
      getPayloadExtra,
      getSpeechLang,
      loadingLabel,
      doneVerb,
      errorFallback,
      onResult,
      onClear,
    } = config;

    let currentOutput = "";
    let debounceTimer = null;
    let activeController = null;

    function resolvePlaceholder() {
      return getPlaceholder ? getPlaceholder() : placeholderText;
    }

    function setLoading(loading) {
      actionBtn.disabled = loading;
      spinnerEl.hidden = !loading;
      if (loading) {
        timingInfoEl.textContent = loadingLabel;
      }
    }

    function renderOutput(converted, durationMs, statusOverride = "") {
      currentOutput = converted || "";
      if (!currentOutput) {
        outputEl.innerHTML = `<span class="placeholder-text">${resolvePlaceholder()}</span>`;
        copyBtn.disabled = true;
        speakBtn.disabled = true;
        timingInfoEl.textContent = statusOverride || "Ready";
      } else {
        outputEl.textContent = currentOutput;
        copyBtn.disabled = false;
        speakBtn.disabled = !("speechSynthesis" in window);
        timingInfoEl.textContent = statusOverride || `${doneVerb} in ${durationMs} ms`;
      }
    }

    async function runRequest({ saveHistoryEntry = true } = {}) {
      const text = inputEl.value;
      if (!text.trim()) {
        clearError(errorBannerEl);
        renderOutput("", 0);
        if (onClear) onClear();
        return;
      }

      if (activeController) {
        activeController.abort();
      }
      activeController = new AbortController();

      clearError(errorBannerEl);
      setLoading(true);

      try {
        const extra = getPayloadExtra ? getPayloadExtra() : {};
        const response = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, ...extra }),
          signal: activeController.signal,
        });

        if (!response.ok) {
          const errData = await response.json().catch(() => ({}));
          throw new Error(errData.detail || `Request failed (${response.status})`);
        }

        const data = await response.json();
        renderOutput(data.converted || data.hindi, data.duration_ms);
        if (onResult) {
          onResult(data, { saveHistoryEntry });
        }
      } catch (err) {
        if (err.name === "AbortError") return;
        showError(errorBannerEl, err.message || errorFallback);
        timingInfoEl.textContent = "Error";
      } finally {
        setLoading(false);
      }
    }

    inputEl.addEventListener("input", () => {
      updateCharCount(inputEl, charCountEl);
      clearTimeout(debounceTimer);

      if (!inputEl.value.trim()) {
        clearError(errorBannerEl);
        renderOutput("", 0);
        if (onClear) onClear();
        return;
      }

      if (autoToggleEl.checked) {
        debounceTimer = setTimeout(() => {
          runRequest({ saveHistoryEntry: false });
        }, 450);
      }
    });

    inputEl.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        clearTimeout(debounceTimer);
        runRequest({ saveHistoryEntry: true });
      }
    });

    actionBtn.addEventListener("click", () => {
      clearTimeout(debounceTimer);
      runRequest({ saveHistoryEntry: true });
    });

    clearBtn.addEventListener("click", () => {
      clearTimeout(debounceTimer);
      inputEl.value = "";
      updateCharCount(inputEl, charCountEl);
      clearError(errorBannerEl);
      renderOutput("", 0);
      if (onClear) onClear();
      inputEl.focus();
    });

    copyBtn.addEventListener("click", () => {
      copyWithFeedback(currentOutput, copyBtn, errorBannerEl);
    });

    speakBtn.addEventListener("click", () => {
      speakText(currentOutput, getSpeechLang ? getSpeechLang() : "hi-IN");
    });

    sampleChips.forEach((chip) => {
      chip.addEventListener("click", () => {
        inputEl.value = chip.dataset.text || "";
        updateCharCount(inputEl, charCountEl);
        clearTimeout(debounceTimer);
        runRequest({ saveHistoryEntry: true });
      });
    });

    updateCharCount(inputEl, charCountEl);

    return {
      loadEntry(source, hindi) {
        inputEl.value = source;
        updateCharCount(inputEl, charCountEl);
        clearError(errorBannerEl);
        renderOutput(hindi, 0, "Loaded from history");
      },
      refresh() {
        clearTimeout(debounceTimer);
        if (inputEl.value.trim()) {
          runRequest({ saveHistoryEntry: false });
        } else {
          renderOutput("", 0);
        }
      },
    };
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  function saveHistory(items) {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, MAX_HISTORY)));
    } catch {
      // Ignore storage quota issues.
    }
  }

  function addToHistory(source, hindi, romanized) {
    const cleanSource = source.trim();
    if (!cleanSource || !hindi) return;
    const items = loadHistory().filter((item) => item.source !== cleanSource);
    items.unshift({ source: cleanSource, hindi, romanized });
    saveHistory(items);
    renderHistory();
  }

  const translatorSection = createConverterSection({
    inputEl: document.getElementById("english-input"),
    outputEl: document.getElementById("hindi-output"),
    actionBtn: document.getElementById("translate-btn"),
    spinnerEl: document.getElementById("btn-spinner"),
    clearBtn: document.getElementById("clear-btn"),
    copyBtn: document.getElementById("copy-btn"),
    speakBtn: document.getElementById("speak-btn"),
    charCountEl: document.getElementById("char-count"),
    timingInfoEl: document.getElementById("timing-info"),
    errorBannerEl: document.getElementById("error-banner"),
    autoToggleEl: document.getElementById("auto-translate-toggle"),
    sampleChips: document.querySelectorAll("#panel-translator .sample-chip"),
    endpoint: "/api/translate",
    placeholderText: "Your Hindi translation will appear here...",
    loadingLabel: "Translating...",
    doneVerb: "Translated",
    errorFallback: "Could not translate message.",
    onResult(data, { saveHistoryEntry }) {
      currentRomanized = data.romanized || "";
      romanizedOutput.textContent = currentRomanized;
      updateRomanizedVisibility();
      if (saveHistoryEntry) {
        addToHistory(data.source, data.hindi, data.romanized);
      }
    },
    onClear() {
      currentRomanized = "";
      romanizedOutput.textContent = "";
      updateRomanizedVisibility();
    },
  });

  const SCRIPT_PROFILES = {
    hi: {
      badge: "क",
      inputLabel: "English-Written Text (Hinglish)",
      inputPlaceholder:
        "Type Hindi words using English letters...\nExample: Namaste doston, aaj mausam bahut achha hai.",
      btnLabel: "Convert to Hindi Script",
      outputCode: "हिन्दी",
      outputLabel: "Hindi Script (Devanagari)",
      outputPlaceholder: "Your Hindi script (Devanagari) will appear here...",
      scriptHint: "Phonetic Hinglish → देवनागरी",
      speechLang: "hi-IN",
      samples: [
        "Namaste doston, aap kaise ho?",
        "Mera naam Rahul hai aur main Bharat mein rehta hoon.",
        "Aaj mausam bahut achha hai, chalo chai peete hain.",
        "Shukriya bhai, aapka din shubh ho!",
      ],
    },
    gu: {
      badge: "ક",
      inputLabel: "English-Written Text (Gujlish)",
      inputPlaceholder:
        "Type Gujarati words using English letters...\nExample: Kem cho? Hu majama chu ane Gujarat ma rahu chu.",
      btnLabel: "Convert to Gujarati Script",
      outputCode: "ગુજરાતી",
      outputLabel: "Gujarati Script (ગુજરાતી)",
      outputPlaceholder: "Your Gujarati script (ગુજરાતી) will appear here...",
      scriptHint: "Phonetic Gujlish → ગુજરાતી",
      speechLang: "gu-IN",
      samples: [
        "Kem cho? Hu majama chu.",
        "Maru naam Rahul che ane hu Gujarat ma rahu chu.",
        "Aaje mausam bahu saras che, chalo cha piye.",
        "Aabhar bhai, tamaro divas shubh rahe!",
      ],
    },
  };

  const langSelect = document.getElementById("hinglish-lang-select");
  const hinglishSectionBadge = document.getElementById("hinglish-section-badge");
  const hinglishInput = document.getElementById("hinglish-input");
  const hinglishInputLabel = document.getElementById("hinglish-input-label");
  const hinglishBtnLabel = document.getElementById("hinglish-btn-label");
  const hinglishOutputCode = document.getElementById("hinglish-output-code");
  const hinglishOutputLabel = document.getElementById("hinglish-output-label");
  const hinglishScriptHint = document.getElementById("hinglish-script-hint");
  const hinglishSampleChips = document.querySelectorAll(".hinglish-sample-chip");

  function getSelectedProfile() {
    return SCRIPT_PROFILES[langSelect.value] || SCRIPT_PROFILES.hi;
  }

  const transliteratorSection = createConverterSection({
    inputEl: hinglishInput,
    outputEl: document.getElementById("hinglish-output"),
    actionBtn: document.getElementById("hinglish-convert-btn"),
    spinnerEl: document.getElementById("hinglish-spinner"),
    clearBtn: document.getElementById("hinglish-clear-btn"),
    copyBtn: document.getElementById("hinglish-copy-btn"),
    speakBtn: document.getElementById("hinglish-speak-btn"),
    charCountEl: document.getElementById("hinglish-char-count"),
    timingInfoEl: document.getElementById("hinglish-timing-info"),
    errorBannerEl: document.getElementById("hinglish-error-banner"),
    autoToggleEl: document.getElementById("hinglish-auto-toggle"),
    sampleChips: hinglishSampleChips,
    endpoint: "/api/transliterate",
    getPlaceholder: () => getSelectedProfile().outputPlaceholder,
    getPayloadExtra: () => ({ language: langSelect.value }),
    getSpeechLang: () => getSelectedProfile().speechLang,
    loadingLabel: "Converting...",
    doneVerb: "Converted",
    errorFallback: "Could not convert text to target script.",
  });

  function applyLanguageProfile() {
    const profile = getSelectedProfile();
    hinglishSectionBadge.textContent = profile.badge;
    hinglishInputLabel.textContent = profile.inputLabel;
    hinglishInput.placeholder = profile.inputPlaceholder;
    hinglishBtnLabel.textContent = profile.btnLabel;
    hinglishOutputCode.textContent = profile.outputCode;
    hinglishOutputLabel.textContent = profile.outputLabel;
    hinglishScriptHint.textContent = profile.scriptHint;
    hinglishSampleChips.forEach((chip, idx) => {
      if (profile.samples[idx]) {
        chip.dataset.text = profile.samples[idx];
      }
    });
    transliteratorSection.refresh();
  }

  langSelect.addEventListener("change", applyLanguageProfile);
  applyLanguageProfile();

  function renderHistory() {
    const items = loadHistory();
    historyList.innerHTML = "";

    if (!items.length) {
      clearHistoryBtn.hidden = true;
      const p = document.createElement("p");
      p.className = "empty-history";
      p.textContent = "No translations yet. Type an English message above to get started.";
      historyList.appendChild(p);
      return;
    }

    clearHistoryBtn.hidden = false;
    items.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "history-item";

      const enDiv = document.createElement("div");
      enDiv.className = "history-en";
      enDiv.textContent = item.source;

      const hiDiv = document.createElement("div");
      hiDiv.className = "history-hi";
      hiDiv.textContent = item.hindi;

      btn.appendChild(enDiv);
      btn.appendChild(hiDiv);
      btn.addEventListener("click", () => {
        currentRomanized = item.romanized || "";
        romanizedOutput.textContent = currentRomanized;
        updateRomanizedVisibility();
        translatorSection.loadEntry(item.source, item.hindi);
      });

      historyList.appendChild(btn);
    });
  }

  async function checkHealth() {
    try {
      const res = await fetch("/health");
      if (!res.ok) throw new Error("Health check failed");
      const data = await res.json();
      if (data.model_loaded) {
        statusPill.classList.add("ready");
        statusPill.classList.remove("offline");
        statusText.textContent = "Offline AI Model Ready";
      } else {
        statusText.textContent = "Model Warming Up";
      }
    } catch {
      statusPill.classList.add("offline");
      statusPill.classList.remove("ready");
      statusText.textContent = "Server Offline";
    }
  }

  romanizedToggle.addEventListener("change", updateRomanizedVisibility);

  clearHistoryBtn.addEventListener("click", () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });

  const TAB_STORAGE_KEY = "active_tool_tab_v1";
  const tabButtons = Array.from(document.querySelectorAll(".tab-btn"));
  const tabPanels = Array.from(document.querySelectorAll(".tab-panel"));
  const themeIndicatorText = document.getElementById("theme-indicator-text");

  function activateTab(tabName, { focusInput = false } = {}) {
    const isConverter = tabName === "converter";
    document.body.classList.toggle("theme-translator", !isConverter);
    document.body.classList.toggle("theme-converter", isConverter);

    if (themeIndicatorText) {
      themeIndicatorText.textContent = isConverter
        ? "Script Converter Theme • Cyan Emerald"
        : "Translator Theme • Magenta";
    }

    tabButtons.forEach((btn) => {
      const isActive = btn.dataset.tab === tabName;
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-selected", String(isActive));
      btn.tabIndex = isActive ? 0 : -1;
    });

    tabPanels.forEach((panel) => {
      const isActive = panel.id === `panel-${tabName}`;
      panel.hidden = !isActive;
    });

    try {
      localStorage.setItem(TAB_STORAGE_KEY, tabName);
    } catch {
      // Ignore storage errors.
    }

    if (focusInput) {
      const activeInput = document.getElementById(
        tabName === "converter" ? "hinglish-input" : "english-input"
      );
      if (activeInput) activeInput.focus();
    }
  }

  tabButtons.forEach((btn, idx) => {
    btn.addEventListener("click", () => {
      activateTab(btn.dataset.tab, { focusInput: true });
    });

    btn.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      event.preventDefault();
      const step = event.key === "ArrowRight" ? 1 : -1;
      const nextBtn = tabButtons[(idx + step + tabButtons.length) % tabButtons.length];
      nextBtn.focus();
      activateTab(nextBtn.dataset.tab);
    });
  });

  let initialTab = "translator";
  try {
    const savedTab = localStorage.getItem(TAB_STORAGE_KEY);
    if (savedTab === "translator" || savedTab === "converter") {
      initialTab = savedTab;
    }
  } catch {
    // Ignore storage errors.
  }
  activateTab(initialTab);

  renderHistory();
  checkHealth();
})();

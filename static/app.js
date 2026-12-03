(() => {
  const englishInput = document.getElementById("english-input");
  const hindiOutput = document.getElementById("hindi-output");
  const romanizedBox = document.getElementById("romanized-box");
  const romanizedOutput = document.getElementById("romanized-output");
  const translateBtn = document.getElementById("translate-btn");
  const btnSpinner = document.getElementById("btn-spinner");
  const clearBtn = document.getElementById("clear-btn");
  const copyBtn = document.getElementById("copy-btn");
  const speakBtn = document.getElementById("speak-btn");
  const charCount = document.getElementById("char-count");
  const timingInfo = document.getElementById("timing-info");
  const errorBanner = document.getElementById("error-banner");
  const autoToggle = document.getElementById("auto-translate-toggle");
  const romanizedToggle = document.getElementById("romanized-toggle");
  const statusPill = document.getElementById("status-pill");
  const statusText = document.getElementById("status-text");
  const historyList = document.getElementById("history-list");
  const clearHistoryBtn = document.getElementById("clear-history-btn");
  const sampleChips = document.querySelectorAll(".sample-chip");

  const HISTORY_KEY = "en_hi_translation_history_v1";
  const MAX_HISTORY = 10;

  let currentHindi = "";
  let currentRomanized = "";
  let debounceTimer = null;
  let activeController = null;

  function showError(message) {
    errorBanner.textContent = message;
    errorBanner.hidden = false;
  }

  function clearError() {
    errorBanner.hidden = true;
    errorBanner.textContent = "";
  }

  function updateCharCount() {
    charCount.textContent = `${englishInput.value.length} / 5000`;
  }

  function updateRomanizedVisibility() {
    romanizedBox.hidden = !(romanizedToggle.checked && currentRomanized);
  }

  function setLoading(loading) {
    translateBtn.disabled = loading;
    btnSpinner.hidden = !loading;
    if (loading) {
      timingInfo.textContent = "Translating...";
    }
  }

  function renderOutput(hindi, romanized, durationMs) {
    currentHindi = hindi;
    currentRomanized = romanized;

    if (!hindi) {
      hindiOutput.innerHTML = '<span class="placeholder-text">Your Hindi translation will appear here...</span>';
      copyBtn.disabled = true;
      speakBtn.disabled = true;
      timingInfo.textContent = "Ready";
    } else {
      hindiOutput.textContent = hindi;
      romanizedOutput.textContent = romanized;
      copyBtn.disabled = false;
      speakBtn.disabled = !("speechSynthesis" in window);
      timingInfo.textContent = `Translated in ${durationMs} ms`;
    }
    updateRomanizedVisibility();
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
        englishInput.value = item.source;
        updateCharCount();
        clearError();
        renderOutput(item.hindi, item.romanized || "", 0);
        timingInfo.textContent = "Loaded from history";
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

  async function translateMessage({ saveHistoryEntry = true } = {}) {
    const text = englishInput.value;
    if (!text.trim()) {
      clearError();
      renderOutput("", "", 0);
      return;
    }

    if (activeController) {
      activeController.abort();
    }
    activeController = new AbortController();

    clearError();
    setLoading(true);

    try {
      const response = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
        signal: activeController.signal,
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Translation failed (${response.status})`);
      }

      const data = await response.json();
      renderOutput(data.hindi, data.romanized, data.duration_ms);
      if (saveHistoryEntry) {
        addToHistory(data.source, data.hindi, data.romanized);
      }
    } catch (err) {
      if (err.name === "AbortError") return;
      showError(err.message || "Could not translate message.");
      timingInfo.textContent = "Error";
    } finally {
      setLoading(false);
    }
  }

  englishInput.addEventListener("input", () => {
    updateCharCount();
    clearTimeout(debounceTimer);

    if (!englishInput.value.trim()) {
      clearError();
      renderOutput("", "", 0);
      return;
    }

    if (autoToggle.checked) {
      debounceTimer = setTimeout(() => {
        translateMessage({ saveHistoryEntry: false });
      }, 450);
    }
  });

  englishInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      clearTimeout(debounceTimer);
      translateMessage({ saveHistoryEntry: true });
    }
  });

  translateBtn.addEventListener("click", () => {
    clearTimeout(debounceTimer);
    translateMessage({ saveHistoryEntry: true });
  });

  clearBtn.addEventListener("click", () => {
    clearTimeout(debounceTimer);
    englishInput.value = "";
    updateCharCount();
    clearError();
    renderOutput("", "", 0);
    englishInput.focus();
  });

  copyBtn.addEventListener("click", async () => {
    if (!currentHindi) return;
    try {
      await navigator.clipboard.writeText(currentHindi);
      const prev = copyBtn.textContent;
      copyBtn.textContent = "Copied!";
      setTimeout(() => {
        copyBtn.textContent = prev;
      }, 1500);
    } catch {
      showError("Clipboard copy was blocked by the browser.");
    }
  });

  speakBtn.addEventListener("click", () => {
    if (!currentHindi || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(currentHindi);
    utterance.lang = "hi-IN";
    utterance.rate = 0.95;
    window.speechSynthesis.speak(utterance);
  });

  romanizedToggle.addEventListener("change", updateRomanizedVisibility);

  sampleChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      englishInput.value = chip.dataset.text || "";
      updateCharCount();
      clearTimeout(debounceTimer);
      translateMessage({ saveHistoryEntry: true });
    });
  });

  clearHistoryBtn.addEventListener("click", () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });

  updateCharCount();
  renderHistory();
  checkHealth();
})();

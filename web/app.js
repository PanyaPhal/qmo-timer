/**
 * Main QMO 2026 Web Application Controller (Organizer, Poster, Minimalist Timer & Dual-Window Sync).
 */

(function () {
  "use strict";

  const {
    TEST_DURATION_SECONDS,
    CHANNEL_NAME,
    CATEGORIES,
    resolveCategory,
    formatTime,
    getDisplayedWholeSeconds,
    enhanceAllLogos,
    renderTimerView,
    toggleFullscreen,
  } = window.QMOShared;

  /**
   * Accurate monotonic-clock countdown engine backed by performance.now().
   * Immune to browser tab throttling, frame drops, and system clock shifts.
   */
  class CountdownEngine {
    constructor(totalSeconds) {
      this.totalSeconds = Math.max(0, Number(totalSeconds) || 0);
      this.remainingSeconds = this.totalSeconds;
      this.state = "IDLE"; // IDLE | RUNNING | PAUSED | FINISHED
      this._endPerfMs = null;
      this._endWallMs = null;
    }

    sync() {
      if (this.state === "RUNNING" && this._endPerfMs !== null) {
        const rem = (this._endPerfMs - performance.now()) / 1000;
        if (rem <= 0) {
          this.remainingSeconds = 0;
          this._endPerfMs = null;
          this._endWallMs = null;
          this.state = "FINISHED";
        } else {
          this.remainingSeconds = rem;
        }
      }
      return this.remainingSeconds;
    }

    setDuration(totalSeconds) {
      this.totalSeconds = Math.max(0, Number(totalSeconds) || 0);
      this.reset();
    }

    start() {
      this.sync();
      if (this.state === "RUNNING") return false;
      if (this.state === "FINISHED") {
        this.remainingSeconds = this.totalSeconds;
      }
      const deltaMs = this.remainingSeconds * 1000;
      this._endPerfMs = performance.now() + deltaMs;
      this._endWallMs = Date.now() + deltaMs;
      this.state = "RUNNING";
      return true;
    }

    pause() {
      this.sync();
      if (this.state !== "RUNNING") return false;
      this._endPerfMs = null;
      this._endWallMs = null;
      this.state = "PAUSED";
      return true;
    }

    resume() {
      this.sync();
      if (this.state !== "PAUSED") return false;
      const deltaMs = this.remainingSeconds * 1000;
      this._endPerfMs = performance.now() + deltaMs;
      this._endWallMs = Date.now() + deltaMs;
      this.state = "RUNNING";
      return true;
    }

    reset() {
      this.remainingSeconds = this.totalSeconds;
      this._endPerfMs = null;
      this._endWallMs = null;
      this.state = "IDLE";
    }

    snapshot() {
      this.sync();
      return {
        state: this.state,
        totalSeconds: this.totalSeconds,
        remainingSeconds: this.remainingSeconds,
        endWallMs: this._endWallMs,
      };
    }
  }

  // ---- Application State ----
  let selectedCategory = resolveCategory("A");
  const competitionEngine = new CountdownEngine(selectedCategory.durationMinutes * 60);
  const testEngine = new CountdownEngine(TEST_DURATION_SECONDS);
  let isTestMode = false;
  let currentPage = "organizer"; // organizer | poster | timer
  let projectorPage = "poster";  // poster | timer
  let projectorWindow = null;
  let modalResolver = null;

  const channel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel(CHANNEL_NAME) : null;

  function activeEngine() {
    return isTestMode ? testEngine : competitionEngine;
  }

  function isCompetitionActive() {
    competitionEngine.sync();
    return !isTestMode && (competitionEngine.state === "RUNNING" || competitionEngine.state === "PAUSED");
  }

  function isProjectorOpen() {
    return projectorWindow !== null && !projectorWindow.closed;
  }

  // ---- DOM References ----
  const pageOrganizer = document.getElementById("page-organizer");
  const pagePoster = document.getElementById("page-poster");
  const pageTimer = document.getElementById("page-timer");

  const feedbackBanner = document.getElementById("feedback-banner");
  const categoryGrid = document.getElementById("category-grid");
  const customCatInput = document.getElementById("custom-cat-input");
  const customCatBtn = document.getElementById("custom-cat-btn");
  const continuePosterBtn = document.getElementById("continue-poster-btn");
  const testTimerBtn = document.getElementById("test-timer-btn");
  const exitTestBtn = document.getElementById("exit-test-btn");

  const openProjectorBtn = document.getElementById("open-projector-btn");
  const fullscreenBtn = document.getElementById("fullscreen-btn");

  const mirrorModeEl = document.getElementById("mirror-mode");
  const mirrorPillEl = document.getElementById("mirror-pill");
  const mirrorCategoryEl = document.getElementById("mirror-category");
  const mirrorDigitsEl = document.getElementById("mirror-digits");
  const mirrorProgressFill = document.getElementById("mirror-progress-fill");
  const mirrorStatusSub = document.getElementById("mirror-status-sub");

  const playBtn = document.getElementById("play-btn");
  const pauseBtn = document.getElementById("pause-btn");
  const resumeBtn = document.getElementById("resume-btn");
  const resetBtn = document.getElementById("reset-btn");
  const showPosterBtn = document.getElementById("show-poster-btn");
  const showTimerBtn = document.getElementById("show-timer-btn");

  const posterCategoryEl = document.getElementById("poster-category");
  const posterDurationEl = document.getElementById("poster-duration");

  const timerElements = {
    digitsEl: document.getElementById("timer-digits"),
    progressFillEl: document.getElementById("timer-progress-fill"),
    pausedEl: document.getElementById("timer-paused"),
  };

  // Confirmation modal elements
  const modalBackdrop = document.getElementById("confirm-modal");
  const modalTitleEl = document.getElementById("modal-title");
  const modalMessageEl = document.getElementById("modal-message");
  const modalCancelBtn = document.getElementById("modal-cancel-btn");
  const modalConfirmBtn = document.getElementById("modal-confirm-btn");

  // ---- Feedback & Confirmation Modal ----
  function setFeedback(message, isWarning = false) {
    feedbackBanner.textContent = message;
    feedbackBanner.classList.toggle("warning", Boolean(isWarning));
  }

  function showConfirm(title, message, confirmLabel = "Confirm") {
    return new Promise((resolve) => {
      modalResolver = resolve;
      modalTitleEl.textContent = title;
      modalMessageEl.textContent = message;
      modalConfirmBtn.textContent = confirmLabel;
      modalBackdrop.classList.add("open");
      modalCancelBtn.focus();
    });
  }

  function closeModal(result) {
    modalBackdrop.classList.remove("open");
    if (modalResolver) {
      const fn = modalResolver;
      modalResolver = null;
      fn(result);
    }
  }

  modalCancelBtn.addEventListener("click", () => closeModal(false));
  modalConfirmBtn.addEventListener("click", () => closeModal(true));
  modalBackdrop.addEventListener("click", (e) => {
    if (e.target === modalBackdrop) closeModal(false);
  });

  // ---- Build Category Buttons ----
  const categoryButtons = new Map();
  CATEGORIES.forEach((cat) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cat-btn";
    btn.textContent = `${cat.shortLabel}  —  ${cat.durationMinutes} min`;
    btn.addEventListener("click", () => selectCategory(cat));
    categoryGrid.appendChild(btn);
    categoryButtons.set(cat.code, btn);
  });

  // ---- Page Navigation (NEVER auto-starts countdown!) ----
  function setLocalPage(page) {
    currentPage = page;
    pageOrganizer.classList.toggle("active", page === "organizer");
    pagePoster.classList.toggle("active", page === "poster");
    pageTimer.classList.toggle("active", page === "timer");
    syncUI();
  }

  function updatePosterLabels() {
    posterCategoryEl.textContent = selectedCategory.displayLabel;
    posterDurationEl.textContent = `TIME LIMIT: ${selectedCategory.durationMinutes} MINUTES`;
  }

  function broadcastState() {
    if (!channel) return;
    const snap = activeEngine().snapshot();
    channel.postMessage({
      type: "STATE_SYNC",
      payload: {
        projectorPage,
        category: selectedCategory,
        isTestMode,
        engine: snap,
      },
    });
  }

  // ---- Organizer Actions ----
  async function selectCategory(codeOrObj) {
    const resolved = resolveCategory(codeOrObj);
    if (resolved.code === selectedCategory.code && !isTestMode) {
      setFeedback(`${resolved.displayLabel} is selected (${resolved.durationMinutes} minutes).`);
      return;
    }

    if (isCompetitionActive()) {
      const ok = await showConfirm(
        "Confirm Category Switch",
        `An active examination timer for ${selectedCategory.displayLabel} is in progress.\n\nSwitch to ${resolved.displayLabel} (${resolved.durationMinutes} minutes) and reset the timer?`,
        "Switch & Reset"
      );
      if (!ok) {
        setFeedback(`Category switch cancelled — ${selectedCategory.displayLabel} unchanged.`, true);
        return;
      }
    }

    selectedCategory = resolved;
    competitionEngine.setDuration(resolved.durationMinutes * 60);
    updatePosterLabels();
    const formatted = formatTime(
      competitionEngine.remainingSeconds,
      competitionEngine.totalSeconds,
      competitionEngine.state
    );
    setFeedback(
      `Selected ${resolved.displayLabel} — automatically assigned ${resolved.durationMinutes} minutes (${formatted}).`
    );
    syncUI();
    broadcastState();
  }

  function goToPoster() {
    if (isTestMode) {
      testEngine.reset();
      isTestMode = false;
    }
    updatePosterLabels();
    if (isProjectorOpen()) {
      projectorPage = "poster";
      setFeedback(
        `Projector now displaying Poster for ${selectedCategory.displayLabel} (${selectedCategory.durationMinutes} minutes).`
      );
      syncUI();
      broadcastState();
    } else {
      setLocalPage("poster");
    }
  }

  function openTimerFromPoster() {
    // Manual start: NEVER start countdown automatically; preserve current state.
    if (isTestMode) {
      testEngine.reset();
      isTestMode = false;
    }
    const snap = competitionEngine.snapshot();
    const formatted = formatTime(snap.remainingSeconds, snap.totalSeconds, snap.state);

    if (isProjectorOpen()) {
      projectorPage = "timer";
      setFeedback(
        `Timer ready on Projector — ${selectedCategory.displayLabel} (${formatted}). Press Play (Start) to begin.`
      );
      syncUI();
      broadcastState();
    } else {
      setLocalPage("timer");
      setFeedback(
        `Timer ready — ${selectedCategory.displayLabel} (${formatted}). Press Play (Start) or Space to begin.`
      );
    }
  }

  function showTimerScreen() {
    // Manual start: preserve exact current state without starting/restarting
    if (isProjectorOpen()) {
      projectorPage = "timer";
      setFeedback("Projector switched to Countdown Timer screen.");
      syncUI();
      broadcastState();
    } else {
      setLocalPage("timer");
    }
  }

  function goToOrganizer() {
    if (isTestMode) {
      testEngine.reset();
      isTestMode = false;
      setFeedback(
        `Exited Test Mode — ${selectedCategory.displayLabel} (${selectedCategory.durationMinutes} min) remains selected.`
      );
    }
    setLocalPage("organizer");
    broadcastState();
  }

  function openTestTimer() {
    // Manual start: isolated 10-second timer starts at 00:10 (100%, IDLE)
    isTestMode = true;
    testEngine.setDuration(TEST_DURATION_SECONDS);
    if (isProjectorOpen()) {
      projectorPage = "timer";
    } else {
      setLocalPage("timer");
    }
    setFeedback(
      `Test Timer ready (00:10, 100%) — press Play (Start) to begin. Saved ${selectedCategory.displayLabel} (${selectedCategory.durationMinutes} min) is unaffected.`,
      true
    );
    syncUI();
    broadcastState();
  }

  function exitTestMode() {
    if (!isTestMode) return;
    testEngine.reset();
    isTestMode = false;
    if (isProjectorOpen()) {
      projectorPage = "poster";
    } else {
      setLocalPage("organizer");
    }
    setFeedback(
      `Test Mode closed — ${selectedCategory.displayLabel} (${selectedCategory.durationMinutes} min) restored untouched.`
    );
    syncUI();
    broadcastState();
  }

  function playTimer() {
    const eng = activeEngine();
    if (eng.start()) {
      const label = isTestMode ? "Test Timer (10s)" : selectedCategory.displayLabel;
      const snap = eng.snapshot();
      setFeedback(
        `Countdown started for ${label} (${formatTime(snap.remainingSeconds, snap.totalSeconds, snap.state)}).`
      );
      if (isProjectorOpen()) {
        projectorPage = "timer";
      }
      syncUI();
      broadcastState();
    }
  }

  function pauseTimer() {
    const eng = activeEngine();
    if (eng.pause()) {
      const snap = eng.snapshot();
      setFeedback(
        `Countdown paused at ${formatTime(snap.remainingSeconds, snap.totalSeconds, snap.state)}.`,
        true
      );
      syncUI();
      broadcastState();
    }
  }

  function resumeTimer() {
    const eng = activeEngine();
    if (eng.resume()) {
      const snap = eng.snapshot();
      setFeedback(
        `Countdown resumed from ${formatTime(snap.remainingSeconds, snap.totalSeconds, snap.state)}.`
      );
      syncUI();
      broadcastState();
    }
  }

  function togglePlayPauseResume() {
    const eng = activeEngine();
    eng.sync();
    if (eng.state === "RUNNING") {
      pauseTimer();
    } else if (eng.state === "PAUSED") {
      resumeTimer();
    } else {
      playTimer();
    }
  }

  async function resetTimer() {
    const eng = activeEngine();
    eng.sync();
    if (eng.state === "IDLE") {
      syncUI();
      broadcastState();
      return;
    }

    if (isCompetitionActive()) {
      const fullStr = formatTime(eng.totalSeconds, eng.totalSeconds, "IDLE");
      const ok = await showConfirm(
        "Confirm Timer Reset",
        `Are you sure you want to reset the active timer for ${selectedCategory.displayLabel} back to ${fullStr}?\n\nElapsed time will be cleared.`,
        "Reset Timer"
      );
      if (!ok) {
        setFeedback("Reset cancelled — countdown continues.", true);
        return;
      }
    }

    eng.reset();
    const label = isTestMode ? "Test Timer" : selectedCategory.displayLabel;
    const fullStr = formatTime(eng.totalSeconds, eng.totalSeconds, "IDLE");
    setFeedback(`Reset ${label} back to ${fullStr} (100% — ready to start).`);
    // Strictly stays on the current Timer screen — NEVER navigates back to Organizer!
    syncUI();
    broadcastState();
  }

  // ---- Dual-Window Projector Management ----
  function toggleProjectorWindow() {
    if (isProjectorOpen()) {
      projectorWindow.close();
      projectorWindow = null;
      setFeedback("Projector Window closed — returned to Single-Screen mode.");
      syncUI();
      return;
    }

    const win = window.open(
      "projector.html",
      "qmo_2026_projector",
      "popup=yes,width=1280,height=720,menubar=no,toolbar=no,location=no,status=no"
    );
    if (!win) {
      setFeedback(
        "Popup was blocked by your browser — allow popups for this site to open the Projector Window.",
        true
      );
      return;
    }

    projectorWindow = win;
    projectorPage = currentPage === "timer" ? "timer" : "poster";
    setLocalPage("organizer");
    setFeedback(
      "Projector Window opened! Drag it to your projector display and press F for fullscreen."
    );
    syncUI();
    setTimeout(broadcastState, 250);
  }

  if (channel) {
    channel.addEventListener("message", (event) => {
      const msg = event.data;
      if (!msg || !msg.type) return;
      if (msg.type === "PROJECTOR_READY") {
        broadcastState();
        syncUI();
      } else if (msg.type === "PROJECTOR_POSTER_CLICKED") {
        openTimerFromPoster();
      } else if (msg.type === "PROJECTOR_CLOSED") {
        projectorWindow = null;
        setFeedback("Projector Window closed — returned to Single-Screen mode.");
        syncUI();
      } else if (msg.type === "PROJECTOR_SHORTCUT_PLAY_PAUSE") {
        togglePlayPauseResume();
      }
    });
  }

  // ---- UI Synchronization & 60 FPS Render Loop ----
  function syncUI() {
    const projOpen = isProjectorOpen();
    openProjectorBtn.textContent = projOpen ? "Close Projector Window" : "Open Projector Window";
    continuePosterBtn.textContent = projOpen
      ? "Send Poster to Projector  →"
      : "Continue to Poster  →";

    // Highlight active category button
    categoryButtons.forEach((btn, code) => {
      btn.classList.toggle("selected", code === selectedCategory.code);
    });

    const eng = activeEngine();
    const snap = eng.snapshot();
    const { state, remainingSeconds, totalSeconds } = snap;

    // Update minimalist participant Timer Page
    renderTimerView(timerElements, snap);

    // Update Organizer Control Deck live mirror
    mirrorModeEl.textContent = isTestMode
      ? "TEST MODE  (COMPETITION SAFE)"
      : "OFFICIAL COMPETITION";
    mirrorModeEl.classList.toggle("test", isTestMode);

    mirrorCategoryEl.textContent = isTestMode
      ? `10-SECOND TEST  ·  Saved: ${selectedCategory.displayLabel} (${selectedCategory.durationMinutes}m)`
      : `${selectedCategory.displayLabel}  ·  ${selectedCategory.durationMinutes} MINUTES`;

    const pillLabels = {
      IDLE: "READY",
      RUNNING: "RUNNING",
      PAUSED: "PAUSED",
      FINISHED: "Times Up!",
    };
    mirrorPillEl.textContent = pillLabels[state] || state;
    mirrorPillEl.className = "mirror-pill";
    if (state === "RUNNING") mirrorPillEl.classList.add("running");
    else if (state === "PAUSED") mirrorPillEl.classList.add("paused");
    else if (state === "FINISHED") mirrorPillEl.classList.add("finished");

    if (state === "FINISHED") {
      mirrorDigitsEl.textContent = "Times Up!";
      mirrorDigitsEl.className = "mirror-digits times-up";
    } else {
      const txt = formatTime(remainingSeconds, totalSeconds, state);
      mirrorDigitsEl.textContent = txt;
      const whole = getDisplayedWholeSeconds(remainingSeconds, totalSeconds, state);
      const isAlert = state !== "IDLE" && whole <= 10;
      mirrorDigitsEl.className = isAlert ? "mirror-digits alert" : "mirror-digits";
    }

    const progress = totalSeconds > 0 ? Math.max(0, Math.min(1, remainingSeconds / totalSeconds)) : 0;
    mirrorProgressFill.style.width = `${(progress * 100).toFixed(3)}%`;
    mirrorProgressFill.classList.toggle("test", isTestMode);

    if (projOpen) {
      const viewLabel =
        projectorPage === "poster"
          ? `Poster (${selectedCategory.displayLabel})`
          : isTestMode
          ? "Timer (10s Test Mode)"
          : `Timer (${selectedCategory.displayLabel})`;
      mirrorStatusSub.textContent = `Projector Window: ${viewLabel}`;
    } else {
      const pageMap = {
        organizer: "Organizer Setup",
        poster: `Poster (${selectedCategory.displayLabel})`,
        timer: isTestMode
          ? "Timer (10s Test Mode)"
          : `Timer (${selectedCategory.displayLabel})`,
      };
      mirrorStatusSub.textContent = `Single-Screen Mode  ·  ${pageMap[currentPage]}`;
    }

    // Button enabled states
    playBtn.disabled = !(state === "IDLE" || state === "FINISHED");
    pauseBtn.disabled = state !== "RUNNING";
    resumeBtn.disabled = state !== "PAUSED";
    resetBtn.disabled = state === "IDLE";
    exitTestBtn.classList.toggle("hidden", !isTestMode);
  }

  let lastStateForBroadcast = "IDLE";
  function frameLoop() {
    const eng = activeEngine();
    const prev = eng.state;
    eng.sync();
    syncUI();
    if (eng.state !== prev || eng.state !== lastStateForBroadcast) {
      lastStateForBroadcast = eng.state;
      broadcastState();
    }
    requestAnimationFrame(frameLoop);
  }

  // ---- Event Wiring ----
  customCatBtn.addEventListener("click", () => {
    const raw = customCatInput.value.trim();
    if (!raw) return;
    selectCategory(raw);
    customCatInput.value = "";
  });

  customCatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      customCatBtn.click();
    }
  });

  continuePosterBtn.addEventListener("click", goToPoster);
  showPosterBtn.addEventListener("click", goToPoster);
  showTimerBtn.addEventListener("click", showTimerScreen);
  testTimerBtn.addEventListener("click", openTestTimer);
  exitTestBtn.addEventListener("click", exitTestMode);

  playBtn.addEventListener("click", playTimer);
  pauseBtn.addEventListener("click", pauseTimer);
  resumeBtn.addEventListener("click", resumeTimer);
  resetBtn.addEventListener("click", resetTimer);

  openProjectorBtn.addEventListener("click", toggleProjectorWindow);
  fullscreenBtn.addEventListener("click", toggleFullscreen);

  pagePoster.addEventListener("click", openTimerFromPoster);

  // Keyboard shortcuts (work smoothly across all pages)
  window.addEventListener("keydown", (e) => {
    if (modalBackdrop.classList.contains("open")) {
      if (e.key === "Escape") {
        e.preventDefault();
        closeModal(false);
      }
      return;
    }

    const activeTag = document.activeElement ? document.activeElement.tagName : "";
    const isTyping = activeTag === "INPUT" || activeTag === "TEXTAREA";
    if (isTyping) return;

    if (e.key === "f" || e.key === "F") {
      e.preventDefault();
      toggleFullscreen();
      return;
    }

    if (e.key === "Escape") {
      if (document.fullscreenElement) {
        return; // Browser exits fullscreen natively
      }
      if (currentPage !== "organizer") {
        e.preventDefault();
        goToOrganizer();
      }
      return;
    }

    if (currentPage === "poster") {
      if (e.key === " " || e.key === "Enter") {
        e.preventDefault();
        openTimerFromPoster();
      } else if (e.key === "Backspace") {
        e.preventDefault();
        goToOrganizer();
      }
      return;
    }

    if (e.key === " ") {
      e.preventDefault();
      togglePlayPauseResume();
    } else if (e.key === "r" || e.key === "R") {
      e.preventDefault();
      resetTimer();
    } else if (e.key === "Backspace" && currentPage === "timer") {
      e.preventDefault();
      goToOrganizer();
    }
  });

  window.addEventListener("beforeunload", () => {
    if (isProjectorOpen()) {
      projectorWindow.close();
    }
  });

  // ---- Init ----
  enhanceAllLogos();
  updatePosterLabels();
  setLocalPage("organizer");
  requestAnimationFrame(frameLoop);
})();

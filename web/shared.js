/**
 * Shared competition rules, dynamic time formatting, and lossless original-logo canvas loader.
 */

(function (global) {
  "use strict";

  const TEST_DURATION_SECONDS = 10;
  const CHANNEL_NAME = "qmo-2026-countdown-sync";

  const CATEGORIES = [
    { code: "A", shortLabel: "Category A", gradeLabel: "Grade 1–2", displayLabel: "CATEGORY A", durationMinutes: 75 },
    { code: "B", shortLabel: "Category B", gradeLabel: "Grade 3–4", displayLabel: "CATEGORY B", durationMinutes: 90 },
    { code: "C", shortLabel: "Category C", gradeLabel: "Grade 5–6", displayLabel: "CATEGORY C", durationMinutes: 90 },
    { code: "D", shortLabel: "Category D", gradeLabel: "Grade 7–8", displayLabel: "CATEGORY D", durationMinutes: 90 },
    { code: "E", shortLabel: "Category E", gradeLabel: "Grade 9–10", displayLabel: "CATEGORY E", durationMinutes: 90 },
    { code: "F", shortLabel: "Category F", gradeLabel: "Grade 11–12", displayLabel: "CATEGORY F", durationMinutes: 90 },
    { code: "B-F", shortLabel: "Category B–F", gradeLabel: "Grade 3–12", displayLabel: "CATEGORY B–F", durationMinutes: 90 },
  ];

  function resolveCategory(codeOrObj) {
    if (codeOrObj && typeof codeOrObj === "object" && codeOrObj.code) {
      return codeOrObj;
    }
    let cleaned = String(codeOrObj || "A")
      .trim()
      .toUpperCase()
      .replace(/–/g, "-");
    if (cleaned.startsWith("CATEGORY ")) {
      cleaned = cleaned.slice("CATEGORY ".length).trim();
    }
    if (!cleaned) cleaned = "A";

    const match = CATEGORIES.find((c) => c.code.toUpperCase() === cleaned);
    if (match) return match;

    // Rule: Category A = 75 minutes; all remaining categories automatically receive 90 minutes.
    const durationMinutes = cleaned === "A" ? 75 : 90;
    return {
      code: cleaned,
      shortLabel: `Category ${cleaned}`,
      gradeLabel: "",
      displayLabel: `CATEGORY ${cleaned}`,
      durationMinutes,
    };
  }

  /**
   * Format remaining seconds dynamically:
   * - >= 60 minutes (3600s) -> HH:MM:SS (e.g., 01:30:00, 01:15:00, 01:00:00)
   * - <  60 minutes (<3600s) -> MM:SS    (e.g., 59:59, 30:00, 00:10, 00:00)
   */
  function formatTime(remainingSeconds, totalSeconds, state) {
    let whole;
    if (remainingSeconds <= 0) {
      whole = 0;
    } else if (state === "IDLE") {
      whole = Math.round(totalSeconds);
    } else {
      whole = Math.min(Math.round(totalSeconds), Math.ceil(remainingSeconds));
    }

    if (whole >= 3600) {
      const h = Math.floor(whole / 3600);
      const m = Math.floor((whole % 3600) / 60);
      const s = whole % 60;
      return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    }

    const m = Math.floor(whole / 60);
    const s = whole % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function getDisplayedWholeSeconds(remainingSeconds, totalSeconds, state) {
    if (remainingSeconds <= 0) return 0;
    if (state === "IDLE") return Math.round(totalSeconds);
    return Math.min(Math.round(totalSeconds), Math.ceil(remainingSeconds));
  }

  /**
   * Trims only blank outer canvas padding and seamlessly blends uniform near-white
   * canvas pixels (#FBFCFC / #FEFCFD) onto pure #FFFFFF without modifying any logo
   * stroke, proportion, or original color. Falls back gracefully if opened via file://.
   */
  function enhanceOriginalLogo(imgEl) {
    if (!imgEl || imgEl.dataset.enhanced === "1") return;
    const process = () => {
      if (!imgEl.naturalWidth || !imgEl.naturalHeight) return;
      try {
        const w = imgEl.naturalWidth;
        const h = imgEl.naturalHeight;
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        ctx.drawImage(imgEl, 0, 0);
        const imageData = ctx.getImageData(0, 0, w, h);
        const data = imageData.data;

        const cr = data[0];
        const cg = data[1];
        const cb = data[2];
        const ca = data[3];
        const hasNearWhiteBg = ca > 240 && Math.min(cr, cg, cb) >= 245;
        const bgFloor = Math.min(cr, cg, cb);
        const isJpeg = /\.jpe?g(\?|$)/i.test(imgEl.src);
        const bgTol = isJpeg ? 9 : 3;

        let minX = w;
        let minY = h;
        let maxX = 0;
        let maxY = 0;

        for (let y = 0; y < h; y++) {
          for (let x = 0; x < w; x++) {
            const idx = (y * w + x) * 4;
            const r = data[idx];
            const g = data[idx + 1];
            const b = data[idx + 2];
            const a = data[idx + 3];
            const isBg =
              a < 15 ||
              (hasNearWhiteBg &&
                r >= bgFloor - bgTol &&
                g >= bgFloor - bgTol &&
                b >= bgFloor - bgTol);
            if (!isBg) {
              if (x < minX) minX = x;
              if (x > maxX) maxX = x;
              if (y < minY) minY = y;
              if (y > maxY) maxY = y;
            }
          }
        }

        if (maxX <= minX || maxY <= minY) return;

        const pad = 8;
        const left = Math.max(0, minX - pad);
        const top = Math.max(0, minY - pad);
        const right = Math.min(w, maxX + 1 + pad);
        const bottom = Math.min(h, maxY + 1 + pad);
        const cw = right - left;
        const ch = bottom - top;

        const outCanvas = document.createElement("canvas");
        outCanvas.width = cw;
        outCanvas.height = ch;
        const outCtx = outCanvas.getContext("2d", { willReadFrequently: true });
        outCtx.drawImage(canvas, left, top, cw, ch, 0, 0, cw, ch);

        if (hasNearWhiteBg) {
          const outData = outCtx.getImageData(0, 0, cw, ch);
          const od = outData.data;
          const low = 236;
          const threshold = Math.max(low + 2, bgFloor - bgTol);
          const span = Math.max(1, threshold - low);
          for (let i = 0; i < od.length; i += 4) {
            const r = od[i];
            const g = od[i + 1];
            const b = od[i + 2];
            if (r >= threshold && g >= threshold && b >= threshold) {
              od[i + 3] = 0;
            } else if (r >= low && g >= low && b >= low) {
              od[i] = Math.min(255, low + Math.round(((r - low) * (255 - low)) / span));
              od[i + 1] = Math.min(255, low + Math.round(((g - low) * (255 - low)) / span));
              od[i + 2] = Math.min(255, low + Math.round(((b - low) * (255 - low)) / span));
            }
          }
          outCtx.putImageData(outData, 0, 0);
        }

        imgEl.dataset.enhanced = "1";
        imgEl.src = outCanvas.toDataURL("image/png");
      } catch (_err) {
        // Fallback: keep raw original <img> untouched (e.g., if opened via local file://)
        imgEl.dataset.enhanced = "1";
      }
    };

    if (imgEl.complete && imgEl.naturalWidth > 0) {
      process();
    } else {
      imgEl.addEventListener("load", process, { once: true });
    }
  }

  function enhanceAllLogos() {
    document.querySelectorAll("img[data-enhance-logo]").forEach(enhanceOriginalLogo);
  }

  /**
   * Render the minimalist participant timer UI elements cleanly.
   */
  function renderTimerView(elements, snapshot) {
    const { digitsEl, progressFillEl, pausedEl } = elements;
    const { state, remainingSeconds, totalSeconds } = snapshot;

    let text;
    let isTimesUp = false;
    let isAlertRed = false;

    if (state === "FINISHED") {
      text = "Times Up!";
      isTimesUp = true;
      isAlertRed = true;
    } else {
      text = formatTime(remainingSeconds, totalSeconds, state);
      const whole = getDisplayedWholeSeconds(remainingSeconds, totalSeconds, state);
      if (state !== "IDLE" && whole <= 10) {
        isAlertRed = true;
      }
    }

    if (digitsEl.textContent !== text) {
      digitsEl.textContent = text;
    }

    digitsEl.classList.toggle("times-up", isTimesUp);
    digitsEl.classList.toggle("alert-red", isAlertRed && !isTimesUp);
    digitsEl.classList.toggle("format-mmss", !isTimesUp && text.length <= 5);

    const progress = totalSeconds > 0 ? Math.max(0, Math.min(1, remainingSeconds / totalSeconds)) : 0;
    progressFillEl.style.width = `${(progress * 100).toFixed(4)}%`;

    const pausedText = state === "PAUSED" ? "Paused" : "";
    if (pausedEl.textContent !== pausedText) {
      pausedEl.textContent = pausedText;
    }
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      const req = document.documentElement.requestFullscreen;
      if (req) req.call(document.documentElement).catch(() => {});
    } else if (document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  }

  global.QMOShared = {
    TEST_DURATION_SECONDS,
    CHANNEL_NAME,
    CATEGORIES,
    resolveCategory,
    formatTime,
    getDisplayedWholeSeconds,
    enhanceAllLogos,
    renderTimerView,
    toggleFullscreen,
  };
})(window);

/* Progressive enhancement for /datasets: source-mode toggle + live upload/import progress polling.
   Both intake forms work completely without JavaScript via normal POST + redirect. */
(function () {
  "use strict";

  // 1. Toggle agency folder path vs DBF ZIP input panels based on selected radio.
  var radios = document.querySelectorAll("[data-source-mode-radio]");
  var folderPanel = document.querySelector('[data-source-panel="folder"]');
  var zipPanel = document.querySelector('[data-source-panel="zip"]');
  var folderInput = document.getElementById("agency-source-folder");
  var zipInput = document.getElementById("agency-dbf-zip");

  function syncSourceMode() {
    var checked = document.querySelector("[data-source-mode-radio]:checked");
    var mode = checked ? checked.value : "folder";
    if (folderPanel) folderPanel.hidden = mode !== "folder";
    if (zipPanel) zipPanel.hidden = mode !== "zip";
    if (folderInput) folderInput.required = mode === "folder";
    if (zipInput) zipInput.required = mode === "zip";
  }

  if (radios.length > 0) {
    for (var i = 0; i < radios.length; i++) {
      radios[i].addEventListener("change", syncSourceMode);
    }
    syncSourceMode();
  }

  // 1b. DBF wizard: show the policy panel only for the masked-policy mode (all fields stay visible without JS).
  var modeRadios = document.querySelectorAll("[data-import-mode-radio]");
  var policyPanel = document.querySelector('[data-import-mode-panel="masked_policy"]');
  var policySelect = document.getElementById("dbf-policy");

  function syncImportMode() {
    var checked = document.querySelector("[data-import-mode-radio]:checked");
    var masked = !!checked && checked.value === "masked_policy";
    if (policyPanel) policyPanel.hidden = !masked;
    if (policySelect && !policySelect.disabled) policySelect.required = masked;
  }

  if (modeRadios.length > 0) {
    for (var m = 0; m < modeRadios.length; m++) {
      modeRadios[m].addEventListener("change", syncImportMode);
    }
    syncImportMode();
  }

  // 2. Live progress submission + job status polling.
  var panel = document.getElementById("intake-progress-panel");
  if (!panel || typeof FormData === "undefined" || typeof XMLHttpRequest === "undefined") {
    return;
  }

  var titleEl = document.getElementById("intake-progress-title");
  var pctBadge = panel.querySelector("[data-intake-percent]");
  var barEl = panel.querySelector("[data-intake-bar]");
  var labelEl = panel.querySelector("[data-intake-label]");
  var stepsEl = panel.querySelector("[data-intake-steps]");
  var errorEl = panel.querySelector("[data-intake-error]");
  var forms = document.querySelectorAll("[data-intake-form]");
  var activePoll = null;

  function setBusy(disabled) {
    for (var j = 0; j < forms.length; j++) {
      var buttons = forms[j].querySelectorAll('button[type="submit"]');
      for (var k = 0; k < buttons.length; k++) {
        buttons[k].disabled = disabled;
      }
    }
  }

  function renderProgress(pct, label, steps, errorText) {
    panel.hidden = false;
    var safePct = Math.max(0, Math.min(100, Number(pct) || 0));
    if (pctBadge) pctBadge.textContent = safePct + "%";
    if (barEl) barEl.value = safePct;
    if (labelEl) labelEl.textContent = label || "";
    if (stepsEl && Array.isArray(steps)) {
      stepsEl.textContent = "";
      for (var s = 0; s < steps.length; s++) {
        var li = document.createElement("li");
        li.textContent = steps[s];
        stepsEl.appendChild(li);
      }
    }
    if (errorEl) {
      if (errorText) {
        errorEl.textContent = errorText;
        errorEl.hidden = false;
      } else {
        errorEl.textContent = "";
        errorEl.hidden = true;
      }
    }
  }

  function pollJob(statusUrl, jobId) {
    if (activePoll) window.clearTimeout(activePoll);
    fetch(statusUrl, { headers: { Accept: "application/json", "X-Requested-With": "fetch" } })
      .then(function (resp) {
        return resp.json().then(function (data) {
          return { ok: resp.ok, data: data };
        });
      })
      .then(function (res) {
        var data = res.data || {};
        if (data.status === "completed") {
          renderProgress(100, data.step_label || "เสร็จสิ้น กำลังโหลดผลตรวจรับ…", data.steps || [], null);
          window.location.assign("/datasets?job=" + encodeURIComponent(jobId) + "#intake-result");
          return;
        }
        if (data.status === "failed" || !res.ok) {
          renderProgress(data.percent || 0, "ดำเนินการไม่สำเร็จ", data.steps || [], data.error || "ดำเนินการไม่สำเร็จ");
          setBusy(false);
          return;
        }
        renderProgress(data.percent || 10, data.step_label || "กำลังดำเนินการ…", data.steps || [], null);
        activePoll = window.setTimeout(function () {
          pollJob(statusUrl, jobId);
        }, 350);
      })
      .catch(function () {
        renderProgress(0, "ไม่สามารถตรวจสอบสถานะงานได้", [], "ขาดการเชื่อมต่อกับเซิร์ฟเวอร์ในเครื่อง กรุณาโหลดหน้าใหม่");
        setBusy(false);
      });
  }

  function attachForm(form) {
    form.addEventListener("submit", function (event) {
      if (typeof form.reportValidity === "function" && !form.reportValidity()) {
        return;
      }
      event.preventDefault();
      var kind = form.getAttribute("data-intake-form");
      if (titleEl) {
        titleEl.textContent = kind === "training"
          ? "กำลังรับและตรวจสอบชุดข้อมูลอบรม"
          : kind === "dbf"
            ? "ขั้นที่ 4 · กำลังนำเข้า DBF/FPT และตรวจหลังนำเข้า"
            : "กำลังนำเข้าข้อมูลหน่วยงานและตรวจโครงสร้าง";
      }
      setBusy(true);
      renderProgress(2, "กำลังส่งคำขอไปยังแอปในเครื่อง…", ["เริ่มส่งคำขอ"], null);
      var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      panel.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "nearest" });

      var xhr = new XMLHttpRequest();
      xhr.open("POST", form.action, true);
      xhr.setRequestHeader("X-Requested-With", "fetch");
      xhr.setRequestHeader("Accept", "application/json");
      var csrfInput = form.querySelector('input[name="csrf_token"]');
      if (csrfInput && csrfInput.value) {
        xhr.setRequestHeader("X-CSRF-Token", csrfInput.value);
      }

      if (xhr.upload) {
        xhr.upload.addEventListener("progress", function (e) {
          if (e.lengthComputable && e.total > 0) {
            var upPct = Math.max(2, Math.min(20, Math.round((e.loaded / e.total) * 20)));
            renderProgress(upPct, "กำลังส่งไฟล์ไปยังแอปในเครื่อง (" + Math.round((e.loaded / e.total) * 100) + "%)", ["กำลังรับไฟล์ในเครื่อง"], null);
          }
        });
      }

      xhr.onreadystatechange = function () {
        if (xhr.readyState !== 4) return;
        var payload = {};
        try {
          payload = JSON.parse(xhr.responseText || "{}");
        } catch (_err) {
          payload = {};
        }
        if (xhr.status === 202 && payload.status_url && payload.job_id) {
          renderProgress(20, "รับคำขอแล้ว กำลังตรวจไฟล์และดำเนินการ…", ["รับคำขอแล้ว"], null);
          pollJob(payload.status_url, payload.job_id);
        } else {
          renderProgress(0, "ดำเนินการไม่สำเร็จ", payload.steps || [], payload.error || "ดำเนินการไม่สำเร็จ");
          setBusy(false);
        }
      };

      xhr.onerror = function () {
        renderProgress(0, "ดำเนินการไม่สำเร็จ", [], "ไม่สามารถติดต่อเซิร์ฟเวอร์ในเครื่องได้");
        setBusy(false);
      };

      xhr.send(new FormData(form));
    });
  }

  for (var f = 0; f < forms.length; f++) {
    attachForm(forms[f]);
  }
})();

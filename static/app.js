let activeDraftId = null;
let pendingMultiText = "";
let pendingProblems = [];
let busy = false;
let currentLang = "en";

const STAGES_ORDER = ["New", "Details Needed", "Ready to Submit", "Submitted", "In Progress", "Escalated", "Resolved", "Closed"];

const I18N = {
  en: {
    heroTitle: "Speak your problem once",
    tagline: "We file it and follow it up",
    nextDeadline: "Next deadline",
    safety: "Dummy names and data only. Never enter Aadhaar or bank details.",
    navSpeak: "Speak",
    navConfirm: "Confirm",
    navCases: "My Cases",
    navOfficer: "Officer",
    navLog: "Agent Log",
    langLabel: "Language / ભાષા",
    tapToSpeak: "Tap to speak",
    tapToStop: "Tap to stop",
    speakLabel: "Describe your problem (name, village, ward, problem):",
    speakPlaceholder: "Example: My name is Ramesh, village Rampur, ward 3. No water for 2 days.",
    send: "Send",
    sending: "Working...",
    newProblem: "New Problem",
    agentAsks: "Agent asks:",
    confirmTitle: "Review & Confirm",
    confirmEmpty: "No draft ready yet. Start in the Speak tab.",
    goToSpeak: "Go to Speak",
    name: "Name",
    village: "Village",
    ward: "Ward",
    problem: "Problem",
    department: "Department",
    confirmSubmit: "Confirm & Submit",
    casesTitle: "My Cases",
    skip3Days: "Skip 3 days",
    noCases: "No cases yet.",
    open: "Open",
    escalated: "Escalated",
    resolved: "Resolved",
    nextStep: "Next step",
    seeTimeline: "See timeline",
    continueBtn: "Continue",
    copyLetter: "Copy complaint letter",
    copied: "Copied",
    draftLabel: "Draft for SWAGAT / CPGRAMS - not submitted",
    rateLabel: "Rate resolution (Poor reopens one level higher):",
    ratingPlaceholder: "-- Rating --",
    fixed: "Fixed",
    notFixed: "Not fixed",
    officerTitle: "Officer Portal",
    mockPortal: "Mock portal",
    resetDemo: "Reset demo data",
    resetConfirm: "Clear all demo cases, logs, and reset the clock to Day +0?",
    noOfficerCases: "No submitted cases for officer review.",
    accept: "Accept",
    resolve: "Resolve",
    logTitle: "Agent Log",
    noLogs: "No agent decisions logged yet.",
    accepted: "Accepted",
    priority: "Priority",
    escalation: "Escalation",
    deptShort: "Dept",
    due: "Due",
    newLbl: "New",
    closedLbl: "Closed",
    ratingLbl: "Rating",
    good: "Good",
    average: "Average",
    poor: "Poor",
    noneLbl: "None",
    levelLbl: "Level",
    chips: [
      { label: "💧 Water", text: "My name is Ramesh, village Rampur, ward 3. No water for 2 days." },
      { label: "🛣️ Road", text: "My name is Meena, village Anand, ward 2. Big pothole on the main road." },
      { label: "💡 Electricity", text: "My name is Kiran, village Kheda, ward 4. Street light is not working." },
    ],
  },
  gu: {
    heroTitle: "તમારી સમસ્યા એકવાર કહો",
    tagline: "અમે નોંધીએ છીએ અને ફોલો-અપ કરીએ છીએ",
    nextDeadline: "આગલી અંતિમ તારીખ",
    safety: "માત્ર ડમી નામ અને ડેટા વાપરો. આધાર કે બેંક વિગતો ક્યારેય નાખશો નહીં.",
    navSpeak: "બોલો",
    navConfirm: "ખાતરી",
    navCases: "મારા કેસ",
    navOfficer: "અધિકારી",
    navLog: "એજન્ટ લોગ",
    langLabel: "ભાષા / Language",
    tapToSpeak: "બોલવા દબાવો",
    tapToStop: "બંધ કરવા દબાવો",
    speakLabel: "તમારી સમસ્યા જણાવો (નામ, ગામ, વોર્ડ, સમસ્યા):",
    speakPlaceholder: "દા.ત.: મારું નામ રમેશ, ગામ રામપુર, વોર્ડ ૩. ૨ દિવસથી પાણી નથી.",
    send: "મોકલો",
    sending: "પ્રક્રિયા...",
    newProblem: "નવી સમસ્યા",
    agentAsks: "એજન્ટ પૂછે છે:",
    confirmTitle: "તપાસો અને ખાતરી કરો",
    confirmEmpty: "હજી કોઈ ડ્રાફ્ટ તૈયાર નથી. 'બોલો' ટૅબથી શરૂ કરો.",
    goToSpeak: "બોલો પર જાઓ",
    name: "નામ",
    village: "ગામ",
    ward: "વોર્ડ",
    problem: "સમસ્યા",
    department: "વિભાગ",
    confirmSubmit: "ખાતરી કરો અને સબમિટ કરો",
    casesTitle: "મારા કેસ",
    skip3Days: "૩ દિવસ આગળ વધો",
    noCases: "હજી કોઈ કેસ નથી.",
    open: "ચાલુ",
    escalated: "એસ્કેલેટેડ",
    resolved: "ઉકેલાયેલ",
    nextStep: "આગળનું પગલું",
    seeTimeline: "ટાઈમલાઈન જુઓ",
    continueBtn: "ચાલુ રાખો",
    copyLetter: "ફરિયાદ પત્ર કોપી કરો",
    copied: "કોપી થયું",
    draftLabel: "Draft for SWAGAT / CPGRAMS - not submitted",
    rateLabel: "ઉકેલને રેટ કરો (Poor થી એક સ્તર ઉપર ફરી ખૂલશે):",
    ratingPlaceholder: "-- રેટિંગ --",
    fixed: "ઉકેલાઈ ગયું",
    notFixed: "ઉકેલાયું નથી",
    officerTitle: "અધિકારી પોર્ટલ",
    mockPortal: "Mock portal",
    resetDemo: "ડેમો ડેટા રીસેટ કરો",
    resetConfirm: "બધા ડેમો કેસ, લોગ અને ઘડિયાળ Day +0 પર રીસેટ કરવા છે?",
    noOfficerCases: "અધિકારીની તપાસ માટે કોઈ સબમિટ થયેલ કેસ નથી.",
    accept: "સ્વીકારો",
    resolve: "ઉકેલ માર્ક કરો",
    logTitle: "એજન્ટ લોગ",
    noLogs: "હજી કોઈ એજન્ટ નિર્ણય નોંધાયો નથી.",
    accepted: "સ્વીકારેલ",
    priority: "પ્રાથમિકતા",
    escalation: "એસ્કેલેશન",
    deptShort: "વિભાગ",
    due: "અંતિમ તારીખ",
    newLbl: "નવું",
    closedLbl: "બંધ",
    ratingLbl: "રેટિંગ",
    good: "સારું",
    average: "સામાન્ય",
    poor: "ખરાબ",
    noneLbl: "નથી",
    levelLbl: "સ્તર",
    chips: [
      { label: "💧 પાણી", text: "મારું નામ રમેશ, ગામ રામપુર, વોર્ડ ૩. ૨ દિવસથી પાણી નથી." },
      { label: "🛣️ રસ્તો", text: "મારું નામ મીના, ગામ આણંદ, વોર્ડ ૨. મુખ્ય રસ્તા પર મોટો ખાડો છે." },
      { label: "💡 વીજળી", text: "મારું નામ કિરણ, ગામ ખેડા, વોર્ડ ૪. સ્ટ્રીટ લાઈટ બંધ છે." },
    ],
  },
};

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
}

function applyLang() {
  currentLang = document.getElementById("lang-select").value === "gu" ? "gu" : "en";
  document.documentElement.lang = currentLang;
  const heroTitleEl = document.getElementById("ui-hero-title");
  if (heroTitleEl) heroTitleEl.textContent = t("heroTitle");
  document.getElementById("ui-tagline").textContent = t("tagline");
  document.getElementById("ui-safety-banner").textContent = t("safety");
  document.getElementById("nav-speak").textContent = t("navSpeak");
  document.getElementById("nav-confirm").textContent = t("navConfirm");
  document.getElementById("nav-cases").textContent = t("navCases");
  document.getElementById("nav-officer").textContent = t("navOfficer");
  document.getElementById("nav-log").textContent = t("navLog");
  document.getElementById("ui-lang-label").textContent = t("langLabel");
  document.getElementById("mic-label").textContent = isRecording ? t("tapToStop") : t("tapToSpeak");
  document.getElementById("ui-speak-label").textContent = t("speakLabel");
  document.getElementById("speak-input").placeholder = t("speakPlaceholder");
  document.getElementById("send-text").textContent = busy ? t("sending") : t("send");
  document.getElementById("new-draft-btn").textContent = t("newProblem");
  document.getElementById("ui-agent-asks").textContent = t("agentAsks");
  document.getElementById("ui-confirm-title").textContent = t("confirmTitle");
  document.getElementById("ui-confirm-empty-text").textContent = t("confirmEmpty");
  document.getElementById("go-to-speak-btn").textContent = t("goToSpeak");
  document.getElementById("ui-cf-name-lbl").textContent = t("name");
  document.getElementById("ui-cf-village-lbl").textContent = t("village");
  document.getElementById("ui-cf-ward-lbl").textContent = t("ward");
  document.getElementById("ui-cf-problem-lbl").textContent = t("problem");
  document.getElementById("ui-cf-dept-lbl").textContent = t("department");
  document.getElementById("confirm-submit-btn").textContent = t("confirmSubmit");
  document.getElementById("ui-cases-title").textContent = t("casesTitle");
  document.getElementById("skip-days-btn").textContent = t("skip3Days");
  document.getElementById("ui-officer-title").textContent = t("officerTitle");
  document.getElementById("ui-mock-badge").textContent = t("mockPortal");
  document.getElementById("reset-demo-btn").textContent = t("resetDemo");
  document.getElementById("ui-log-title").textContent = t("logTitle");
  const sOpenLbl = document.getElementById("stat-open-lbl");
  if (sOpenLbl) {
    sOpenLbl.textContent = t("open");
    document.getElementById("stat-esc-lbl").textContent = t("escalated");
    document.getElementById("stat-res-lbl").textContent = t("resolved");
    document.getElementById("stat-next-dl-lbl").textContent = t("nextDeadline");
  }

  const chipsEl = document.getElementById("example-chips");
  chipsEl.innerHTML = I18N[currentLang].chips
    .map((c, idx) => `<button type="button" class="chip" data-idx="${idx}">${c.label}</button>`)
    .join("");
  chipsEl.querySelectorAll(".chip").forEach((b) => {
    b.addEventListener("click", () => {
      document.getElementById("speak-input").value = I18N[currentLang].chips[Number(b.dataset.idx)].text;
    });
  });

  if (document.getElementById("tab-cases").classList.contains("active")) loadCases();
  if (document.getElementById("tab-officer").classList.contains("active")) loadOfficer();
  if (document.getElementById("tab-log").classList.contains("active")) loadAgentLog();
}

function setBusy(state) {
  busy = state;
  document.getElementById("send-speak-btn").disabled = state;
  document.getElementById("mic-btn").disabled = state;
  document.getElementById("send-spinner").classList.toggle("hidden", !state);
  document.getElementById("send-text").textContent = state ? t("sending") : t("send");
}

function showError(msg) {
  const box = document.getElementById("error-box");
  if (!msg) {
    box.classList.add("hidden");
    box.textContent = "";
    return;
  }
  box.textContent = msg;
  box.classList.remove("hidden");
}

function setOfflineBadge(isOffline) {
  document.getElementById("offline-badge").classList.toggle("hidden", !isOffline);
}

async function api(url, options = {}) {
  showError("");
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

function switchTab(name) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === name);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${name}`);
  });
  if (name === "speak") refreshSpeakStats();
  if (name === "cases") loadCases();
  if (name === "officer") loadOfficer();
  if (name === "log") loadAgentLog();
}

async function refreshSpeakStats() {
  const openEl = document.getElementById("stat-open");
  if (!openEl) return;
  try {
    const data = await api("/api/cases");
    const cases = data.cases || [];
    const openCnt = cases.filter((c) => !["Resolved", "Closed", "Escalated"].includes(c.status)).length;
    const escCnt = cases.filter((c) => c.status === "Escalated").length;
    const resCnt = cases.filter((c) => ["Resolved", "Closed"].includes(c.status)).length;
    openEl.textContent = String(openCnt);
    document.getElementById("stat-esc").textContent = String(escCnt);
    document.getElementById("stat-res").textContent = String(resCnt);

    const activeWithDl = cases
      .filter((c) => c.deadline && ["Submitted", "In Progress", "Escalated"].includes(c.status))
      .sort((a, b) => new Date(a.deadline) - new Date(b.deadline));
    const dlEl = document.getElementById("stat-next-dl");
    if (activeWithDl.length) {
      const first = activeWithDl[0];
      dlEl.textContent = first.deadline_label === "Overdue"
        ? `Overdue (${first.id})`
        : `${first.deadline_ist || first.deadline_label} (${first.id})`;
    } else {
      dlEl.textContent = t("noneLbl");
    }
  } catch (e) {
    // leave existing values untouched on transient error
  }
}

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

document.getElementById("lang-select").addEventListener("change", applyLang);
document.getElementById("go-to-speak-btn").addEventListener("click", () => switchTab("speak"));

async function refreshHealth() {
  try {
    const h = await api("/api/health");
    setOfflineBadge(h.offline_mode);
    document.getElementById("clock-badge").textContent = `Day +${h.day_offset}`;
  } catch (e) {
    showError(e.message);
  }
}

function populateConfirm(c) {
  document.getElementById("confirm-empty").classList.add("hidden");
  document.getElementById("confirm-form").classList.remove("hidden");
  document.getElementById("confirm-success").classList.add("hidden");
  document.getElementById("next-problem-box").classList.add("hidden");
  document.getElementById("confirm-case-id").value = c.id;
  document.getElementById("cf-name").value = c.name || "";
  document.getElementById("cf-village").value = c.village || "";
  document.getElementById("cf-ward").value = c.ward || "";
  document.getElementById("cf-problem").value = c.problem || "";
  document.getElementById("cf-department").value = c.department || "General";
}

async function sendSpeakPayload(text, chosenDept = null) {
  if (busy) return;
  setBusy(true);
  try {
    const payload = { text, lang: currentLang, case_id: activeDraftId };
    if (chosenDept) payload.chosen_department = chosenDept;
    const data = await api("/api/speak", { method: "POST", body: JSON.stringify(payload) });
    setOfflineBadge(data.offline_mode);

    const qBox = document.getElementById("agent-question-box");
    const qText = document.getElementById("agent-question-text");
    const multiWrap = document.getElementById("multi-problem-btns");
    multiWrap.innerHTML = "";
    multiWrap.classList.add("hidden");

    if (data.blocked) {
      qBox.classList.add("hidden");
      showError(data.message);
      return;
    }

    if (data.multiple_problems && data.multiple_problems.length > 1) {
      pendingMultiText = data.original_text || text;
      pendingProblems = data.multiple_problems.slice();
      qText.textContent = data.question;
      qBox.classList.remove("hidden");
      multiWrap.classList.remove("hidden");
      data.multiple_problems.forEach((p) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn btn-green";
        b.textContent = p.label;
        b.addEventListener("click", () => {
          pendingProblems = pendingProblems.filter((x) => x.department !== p.department);
          sendSpeakPayload(pendingMultiText, p.department);
        });
        multiWrap.appendChild(b);
      });
      return;
    }

    activeDraftId = data.case.id;
    document.getElementById("speak-input").value = "";
    if (data.question) {
      qText.textContent = data.question;
      qBox.classList.remove("hidden");
    } else {
      qBox.classList.add("hidden");
      populateConfirm(data.case);
      switchTab("confirm");
    }
  } catch (e) {
    showError(e.message);
  } finally {
    setBusy(false);
  }
}

document.getElementById("send-speak-btn").addEventListener("click", () => {
  const text = document.getElementById("speak-input").value.trim();
  if (!text) {
    showError(currentLang === "gu" ? "કૃપા કરીને પહેલા તમારી સમસ્યા લખો." : "Please enter your problem first.");
    return;
  }
  sendSpeakPayload(text);
});

document.getElementById("new-draft-btn").addEventListener("click", () => {
  activeDraftId = null;
  pendingProblems = [];
  pendingMultiText = "";
  document.getElementById("speak-input").value = "";
  document.getElementById("agent-question-box").classList.add("hidden");
  document.getElementById("multi-problem-btns").classList.add("hidden");
  document.getElementById("mic-status").textContent = "";
  showError("");
});

// Voice recording (16 kHz mono WAV -> /api/transcribe)
let isRecording = false;
let mediaStream = null;
let audioCtx = null;
let scriptNode = null;
let recordedChunks = [];

function mergeBuffers(chunks) {
  const totalLen = chunks.reduce((acc, c) => acc + c.length, 0);
  const res = new Float32Array(totalLen);
  let offset = 0;
  for (const c of chunks) {
    res.set(c, offset);
    offset += c.length;
  }
  return res;
}

async function downsampleTo16kMonoWav(samples, srcRate) {
  const targetRate = 16000;
  const duration = samples.length / srcRate;
  const frameCount = Math.max(1, Math.round(duration * targetRate));
  const offlineCtx = new OfflineAudioContext(1, frameCount, targetRate);
  const buf = offlineCtx.createBuffer(1, samples.length, srcRate);
  buf.copyToChannel(samples, 0);
  const src = offlineCtx.createBufferSource();
  src.buffer = buf;
  src.connect(offlineCtx.destination);
  src.start();
  const rendered = await offlineCtx.startRendering();
  const pcmData = rendered.getChannelData(0);

  const wavBuffer = new ArrayBuffer(44 + pcmData.length * 2);
  const view = new DataView(wavBuffer);
  const writeStr = (off, s) => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
  };
  writeStr(0, "RIFF");
  view.setUint32(4, 36 + pcmData.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, targetRate, true);
  view.setUint32(28, targetRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, pcmData.length * 2, true);

  let idx = 44;
  for (let i = 0; i < pcmData.length; i++, idx += 2) {
    const s = Math.max(-1, Math.min(1, pcmData[i]));
    view.setInt16(idx, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([view], { type: "audio/wav" });
}

document.getElementById("mic-btn").addEventListener("click", async () => {
  if (busy) return;
  const micBtn = document.getElementById("mic-btn");
  const micLabel = document.getElementById("mic-label");
  const micStatus = document.getElementById("mic-status");
  if (!isRecording) {
    try {
      showError("");
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const source = audioCtx.createMediaStreamSource(mediaStream);
      scriptNode = audioCtx.createScriptProcessor(4096, 1, 1);
      recordedChunks = [];
      scriptNode.onaudioprocess = (e) => {
        recordedChunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
      };
      source.connect(scriptNode);
      scriptNode.connect(audioCtx.destination);
      isRecording = true;
      micBtn.classList.add("recording");
      micLabel.textContent = t("tapToStop");
      micStatus.textContent = currentLang === "gu" ? "રેકોર્ડિંગ ચાલુ છે..." : "Recording... Speak now, then tap to stop.";
    } catch (err) {
      showError("Microphone unavailable: " + err.message + ". You can still type below.");
    }
  } else {
    isRecording = false;
    micBtn.classList.remove("recording");
    micLabel.textContent = t("tapToSpeak");
    micStatus.textContent = currentLang === "gu" ? "રૂપાંતર અને ટ્રાન્સક્રિપ્શન..." : "Converting & transcribing...";
    setBusy(true);
    try {
      const srcRate = audioCtx.sampleRate;
      scriptNode.disconnect();
      audioCtx.close();
      mediaStream.getTracks().forEach((t2) => t2.stop());

      const merged = mergeBuffers(recordedChunks);
      const wavBlob = await downsampleTo16kMonoWav(merged, srcRate);
      const form = new FormData();
      form.append("file", wavBlob, "recording.wav");
      form.append("lang", currentLang);

      const res = await fetch("/api/transcribe", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Transcription failed");
      setOfflineBadge(data.offline_mode);
      if (data.text) {
        document.getElementById("speak-input").value = data.text;
        micStatus.textContent = currentLang === "gu" ? "લખાણ તપાસો અને 'મોકલો' દબાવો." : "Transcribed. Review or edit above, then tap Send.";
      } else {
        micStatus.textContent = currentLang === "gu" ? "ઓફલાઈન મોડ: કૃપા કરીને ઉપર ટાઈપ કરો." : "Offline mode or empty audio: please type above.";
      }
    } catch (err) {
      micStatus.textContent = "";
      showError("Voice transcription failed: " + err.message + ". Typing still works.");
    } finally {
      setBusy(false);
    }
  }
});

document.getElementById("confirm-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const cid = document.getElementById("confirm-case-id").value;
  try {
    const data = await api(`/api/cases/${cid}/confirm`, {
      method: "POST",
      body: JSON.stringify({
        confirm: true,
        name: document.getElementById("cf-name").value,
        village: document.getElementById("cf-village").value,
        ward: document.getElementById("cf-ward").value,
        problem: document.getElementById("cf-problem").value,
        department: document.getElementById("cf-department").value,
      }),
    });
    const box = document.getElementById("confirm-success");
    box.textContent =
      currentLang === "gu"
        ? `સબમિટ થયું! તમારો કેસ નંબર ${data.case.id} (${data.case.department}).`
        : `Submitted! Your Case ID is ${data.case.id} (${data.case.department}).`;
    box.classList.remove("hidden");
    document.getElementById("confirm-form").classList.add("hidden");
    activeDraftId = null;
    refreshSpeakStats();

    if (pendingProblems.length > 0) {
      const nextP = pendingProblems[0];
      document.getElementById("next-problem-prompt").textContent =
        currentLang === "gu" ? `બીજી સમસ્યા નોંધાવવી છે: ${nextP.label}?` : `File the next problem: ${nextP.label}?`;
      const btn = document.getElementById("file-next-problem-btn");
      btn.textContent = nextP.label;
      document.getElementById("next-problem-box").classList.remove("hidden");
    }
  } catch (e2) {
    showError(e2.message);
  }
});

document.getElementById("file-next-problem-btn").addEventListener("click", () => {
  if (!pendingProblems.length) return;
  const nextP = pendingProblems.shift();
  activeDraftId = null;
  switchTab("speak");
  sendSpeakPayload(pendingMultiText, nextP.department);
});

function deptSelectHtml(c, actor) {
  const depts = ["Water", "Electricity", "Roads", "Sanitation", "General"];
  const opts = depts
    .map((d) => `<option value="${d}" ${c.department === d ? "selected" : ""}>${d}</option>`)
    .join("");
  return `<select class="dept-select" data-id="${c.id}" data-actor="${actor}">${opts}</select>`;
}

function statusBadgeClass(status) {
  if (status === "Submitted") return "badge-submitted";
  if (status === "In Progress") return "badge-in-progress";
  if (status === "Escalated") return "badge-escalated";
  if (status === "Resolved") return "badge-resolved";
  if (status === "Closed") return "badge-closed";
  return "badge-status";
}

function renderStageBar(status) {
  const idx = STAGES_ORDER.indexOf(status);
  const segs = STAGES_ORDER.map((st, i) => {
    let cls = "stage-seg";
    if (i <= idx) cls += status === "Escalated" && i === idx ? " esc" : " done";
    return `<div class="${cls}" title="${st}"></div>`;
  }).join("");
  return `<div class="stage-bar">${segs}</div><div class="stage-caption"><span>${t("newLbl")}</span><span>${status}</span><span>${t("closedLbl")}</span></div>`;
}

function renderTimeline(history) {
  if (!history || !history.length) return "";
  const items = history
    .map(
      (h) =>
        `<div class="timeline-item"><strong>${h.to_status}</strong> (${h.actor}) — <span class="muted">${h.at_ist || h.at}</span><br/>${h.note}</div>`
    )
    .join("");
  return `<details class="timeline-details"><summary>${t("seeTimeline")}</summary><div class="timeline">${items}</div></details>`;
}

function renderStatusDonutHtml(cases) {
  if (!cases.length) {
    return `<div class="chart-card"><h3 class="chart-title">Cases by status</h3><p class="muted no-margin">${t("noCases")}</p></div>`;
  }
  const buckets = [
    { key: "Escalated", label: "Escalated", color: "#DC2626", count: 0 },
    { key: "Resolved", label: "Resolved", color: "#16A34A", count: 0 },
    { key: "In Progress", label: "In Progress", color: "#F59E0B", count: 0 },
    { key: "Submitted", label: "Submitted", color: "#111111", count: 0 },
    { key: "Closed", label: "Closed", color: "#9CA3AF", count: 0 },
    { key: "Draft", label: "Draft / Details Needed", color: "#F26A1B", count: 0 },
  ];
  for (const c of cases) {
    const match = buckets.find((b) => b.key === c.status);
    if (match) match.count += 1;
    else buckets[5].count += 1;
  }
  const total = cases.length;
  const r = 52;
  const circ = 2 * Math.PI * r;
  let offset = 0;
  const slices = buckets
    .filter((b) => b.count > 0)
    .map((b) => {
      const len = (b.count / total) * circ;
      const seg = `<circle cx="72" cy="72" r="${r}" fill="none" stroke="${b.color}" stroke-width="20" stroke-dasharray="${len.toFixed(2)} ${(circ - len).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 72 72)" />`;
      offset += len;
      return seg;
    })
    .join("");

  const legend = buckets
    .filter((b) => b.count > 0)
    .map(
      (b) => `<li class="legend-item"><span class="legend-left"><span class="legend-dot" style="background:${b.color}"></span>${b.label}</span><strong>${b.count}</strong></li>`
    )
    .join("");

  return `<div class="chart-card">
    <h3 class="chart-title">Cases by status</h3>
    <div class="donut-wrap">
      <svg class="donut-svg" viewBox="0 0 144 144" role="img" aria-label="Cases by status donut chart">
        <circle cx="72" cy="72" r="${r}" fill="none" stroke="#E5E5E0" stroke-width="20" />
        ${slices}
        <text x="72" y="68" text-anchor="middle" font-size="24" font-weight="800" fill="#111111">${total}</text>
        <text x="72" y="88" text-anchor="middle" font-size="12" font-weight="600" fill="#5C5C58">Total</text>
      </svg>
      <ul class="donut-legend">${legend}</ul>
    </div>
  </div>`;
}

function renderDeptBarHtml(cases) {
  if (!cases.length) {
    return `<div class="chart-card"><h3 class="chart-title">Cases by department</h3><p class="muted no-margin">${t("noCases")}</p></div>`;
  }
  const counts = {};
  for (const c of cases) {
    const d = c.department || "General";
    counts[d] = (counts[d] || 0) + 1;
  }
  const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const max = Math.max(...entries.map((e) => e[1]), 1);
  const rows = entries
    .map(([dept, cnt]) => {
      const pct = Math.max(12, Math.round((cnt / max) * 100));
      return `<div class="bar-row">
        <span class="bar-label">${dept}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%">${cnt}</div></div>
      </div>`;
    })
    .join("");
  return `<div class="chart-card">
    <h3 class="chart-title">Cases by department</h3>
    <div class="bar-chart">${rows}</div>
  </div>`;
}

function renderOfficerRingHtml(cases) {
  const submitted = cases.filter((c) =>
    ["Submitted", "In Progress", "Escalated", "Resolved", "Closed"].includes(c.status)
  );
  if (!submitted.length) {
    return `<h3 class="chart-title">Resolution rate</h3><p class="muted no-margin">${t("noCases")}</p>`;
  }
  const done = submitted.filter((c) => ["Resolved", "Closed"].includes(c.status)).length;
  const pct = Math.round((done / submitted.length) * 100);
  const r = 42;
  const circ = 2 * Math.PI * r;
  const filled = (pct / 100) * circ;
  return `<div class="ring-card">
    <svg class="ring-svg" viewBox="0 0 112 112" role="img" aria-label="Officer resolution progress ring">
      <circle cx="56" cy="56" r="${r}" fill="none" stroke="#E5E5E0" stroke-width="12" />
      <circle cx="56" cy="56" r="${r}" fill="none" stroke="#16A34A" stroke-width="12" stroke-linecap="round" stroke-dasharray="${filled.toFixed(2)} ${(circ - filled).toFixed(2)}" transform="rotate(-90 56 56)" />
      <text x="56" y="61" text-anchor="middle" font-size="20" font-weight="800" fill="#111111">${pct}%</text>
    </svg>
    <div class="ring-meta">
      <h3>Resolution rate</h3>
      <p><strong>${done}</strong> of <strong>${submitted.length}</strong> submitted cases resolved or closed</p>
    </div>
  </div>`;
}

async function loadCases() {
  try {
    const data = await api("/api/cases");
    const cases = data.cases;
    const openCnt = cases.filter((c) => !["Resolved", "Closed", "Escalated"].includes(c.status)).length;
    const escCnt = cases.filter((c) => c.status === "Escalated").length;
    const resCnt = cases.filter((c) => ["Resolved", "Closed"].includes(c.status)).length;

    document.getElementById("cases-summary").innerHTML = `
      <div class="summary-card"><div class="summary-num">${openCnt}</div><div class="summary-lbl">${t("open")}</div></div>
      <div class="summary-card"><div class="summary-num esc">${escCnt}</div><div class="summary-lbl">${t("escalated")}</div></div>
      <div class="summary-card"><div class="summary-num">${resCnt}</div><div class="summary-lbl">${t("resolved")}</div></div>
    `;
    const chartsEl = document.getElementById("cases-charts");
    if (chartsEl) {
      chartsEl.innerHTML = renderStatusDonutHtml(cases) + renderDeptBarHtml(cases);
    }

    const el = document.getElementById("cases-list");
    if (!cases.length) {
      el.innerHTML = `<div class="card muted empty-span">${t("noCases")}</div>`;
      return;
    }

    el.innerHTML = cases
      .map((c) => {
        const badgeCls = statusBadgeClass(c.status);
        const escLabel =
          c.escalation_level > 0
            ? `${t("levelLbl")} ${c.escalation_level} (${c.escalation_target || ""})`
            : `0 (${t("noneLbl")})`;
        const dlBadge = c.deadline_label
          ? `<span class="badge ${c.deadline_label === "Overdue" ? "badge-overdue" : "badge-deadline"}">${c.deadline_label}</span>`
          : "";
        const ratingLine = c.rating ? ` | ${t("ratingLbl")}: <strong>${c.rating}</strong>` : "";
        const continueBtn =
          c.status === "Details Needed"
            ? `<button class="btn btn-saffron mt continue-btn" data-id="${c.id}">${t("continueBtn")}</button>`
            : "";
        const feedbackBtns =
          c.status === "Resolved"
            ? `<div class="mt">
                <label>${t("rateLabel")}</label>
                <div class="btn-row mt-sm">
                  <select class="rating-select input-lang" data-id="${c.id}">
                    <option value="">${t("ratingPlaceholder")}</option>
                    <option value="Good">${t("good")}</option>
                    <option value="Average">${t("average")}</option>
                    <option value="Poor">${t("poor")}</option>
                  </select>
                  <button class="btn btn-success feedback-btn" data-id="${c.id}" data-fixed="true">${t("fixed")}</button>
                  <button class="btn btn-danger feedback-btn" data-id="${c.id}" data-fixed="false">${t("notFixed")}</button>
                </div>
               </div>`
            : "";
        return `<div class="card ${c.is_overdue ? "overdue-card" : ""}">
          <div class="row-between">
            <strong>${c.id} — ${c.name || "?"} (${c.village || "?"}, Ward ${c.ward || "?"})</strong>
            <div class="btn-row">
              ${dlBadge}
              <span class="badge ${badgeCls}">${c.status}</span>
            </div>
          </div>
          <p class="small-note">${c.created_at_ist || ""}${c.deadline_ist ? ` • ${t("due")}: ${c.deadline_ist}` : ""}</p>
          <p class="mt-sm">${c.problem}</p>
          ${renderStageBar(c.status)}
          <div class="row-between mt-sm">
            <span>${t("priority")}: <strong>${c.priority}</strong> | ${t("escalation")}: <strong>${escLabel}</strong>${ratingLine}</span>
            <span>${t("deptShort")}: ${deptSelectHtml(c, "user")}</span>
          </div>
          <div class="next-step-box"><strong>${t("nextStep")}:</strong> ${c.next_action}</div>
          ${continueBtn}
          ${feedbackBtns}
          <div class="copy-wrap">
            <button class="btn btn-secondary copy-letter-btn" data-id="${c.id}">${t("copyLetter")}</button>
            <div class="small-note">${t("draftLabel")}</div>
          </div>
          ${renderTimeline(c.history)}
        </div>`;
      })
      .join("");

    const caseMap = Object.fromEntries(cases.map((c) => [c.id, c]));
    el.querySelectorAll(".continue-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const c = caseMap[btn.dataset.id];
        activeDraftId = c.id;
        switchTab("speak");
        const qBox = document.getElementById("agent-question-box");
        document.getElementById("agent-question-text").textContent = c.question || t("speakLabel");
        document.getElementById("multi-problem-btns").classList.add("hidden");
        qBox.classList.remove("hidden");
      });
    });

    el.querySelectorAll(".copy-letter-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const text = (caseMap[btn.dataset.id] && caseMap[btn.dataset.id].complaint_letter) || "";
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(text);
          } else {
            const ta = document.createElement("textarea");
            ta.value = text;
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            document.body.removeChild(ta);
          }
          btn.textContent = t("copied");
          setTimeout(() => { btn.textContent = t("copyLetter"); }, 1800);
        } catch (err) {
          showError("Could not copy letter: " + err.message);
        }
      });
    });

    el.querySelectorAll(".feedback-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          const sel = el.querySelector(`.rating-select[data-id="${btn.dataset.id}"]`);
          const rating = sel ? sel.value : "";
          await api(`/api/cases/${btn.dataset.id}/feedback`, {
            method: "POST",
            body: JSON.stringify({
              fixed: btn.dataset.fixed === "true",
              rating: rating || null,
            }),
          });
          loadCases();
        } catch (err) {
          showError(err.message);
        }
      });
    });

    el.querySelectorAll(".dept-select").forEach((sel) => {
      sel.addEventListener("change", async () => {
        try {
          await api(`/api/cases/${sel.dataset.id}/department`, {
            method: "POST",
            body: JSON.stringify({ department: sel.value, actor: sel.dataset.actor }),
          });
          loadCases();
        } catch (err) {
          showError(err.message);
        }
      });
    });
  } catch (e) {
    showError(e.message);
  }
}

document.getElementById("skip-days-btn").addEventListener("click", async () => {
  try {
    const data = await api("/api/clock/skip", {
      method: "POST",
      body: JSON.stringify({ days: 3 }),
    });
    document.getElementById("clock-badge").textContent = `Day +${data.day_offset}`;
    loadCases();
  } catch (e) {
    showError(e.message);
  }
});

async function loadOfficer() {
  try {
    const data = await api("/api/cases");
    const ringEl = document.getElementById("officer-ring");
    if (ringEl) ringEl.innerHTML = renderOfficerRingHtml(data.cases || []);
    const el = document.getElementById("officer-list");
    const active = data.cases
      .filter((c) => ["Submitted", "In Progress", "Escalated"].includes(c.status))
      .sort((a, b) => Number(b.is_overdue) - Number(a.is_overdue));
    if (!active.length) {
      el.innerHTML = `<div class="card muted empty-span">${t("noOfficerCases")}</div>`;
      return;
    }
    el.innerHTML = active
      .map((c) => {
        const canAccept = c.status === "Submitted" || c.status === "Escalated";
        const canResolve = ["Submitted", "In Progress", "Escalated"].includes(c.status);
        const dlBadge = c.deadline_label
          ? `<span class="badge ${c.deadline_label === "Overdue" ? "badge-overdue" : "badge-deadline"}">${c.deadline_label}</span>`
          : "";
        return `<div class="card ${c.is_overdue ? "overdue-card" : ""}">
          <div class="row-between">
            <strong>${c.id} — ${c.name} (${c.village}, Ward ${c.ward})</strong>
            <div class="btn-row">
              ${dlBadge}
              <span class="badge ${statusBadgeClass(c.status)}">${c.status}</span>
            </div>
          </div>
          <p class="small-note">${c.created_at_ist || ""}${c.deadline_ist ? ` • ${t("due")}: ${c.deadline_ist}` : ""}</p>
          <p class="mt-sm">${c.problem}</p>
          <div class="row-between">
            <span>${t("priority")}: <strong>${c.priority}</strong> | ${t("escalation")}: <strong>${c.escalation_level > 0 ? `${t("levelLbl")} ${c.escalation_level} (${c.escalation_target || ""})` : `0 (${t("noneLbl")})`}</strong></span>
            <span>${t("deptShort")}: ${deptSelectHtml(c, "officer")}</span>
          </div>
          <div class="btn-row mt">
            ${canAccept ? `<button class="btn btn-saffron officer-accept" data-id="${c.id}">${t("accept")}</button>` : ""}
            ${canResolve ? `<button class="btn btn-green officer-resolve" data-id="${c.id}">${t("resolve")}</button>` : ""}
          </div>
        </div>`;
      })
      .join("");

    el.querySelectorAll(".officer-accept").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await api(`/api/cases/${b.dataset.id}/officer/accept`, { method: "POST" });
          loadOfficer();
        } catch (err) {
          showError(err.message);
        }
      });
    });

    el.querySelectorAll(".officer-resolve").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await api(`/api/cases/${b.dataset.id}/officer/resolve`, { method: "POST" });
          loadOfficer();
        } catch (err) {
          showError(err.message);
        }
      });
    });

    el.querySelectorAll(".dept-select").forEach((sel) => {
      sel.addEventListener("change", async () => {
        try {
          await api(`/api/cases/${sel.dataset.id}/department`, {
            method: "POST",
            body: JSON.stringify({ department: sel.value, actor: "officer" }),
          });
          loadOfficer();
        } catch (err) {
          showError(err.message);
        }
      });
    });
  } catch (e) {
    showError(e.message);
  }
}

document.getElementById("reset-demo-btn").addEventListener("click", async () => {
  if (!window.confirm(t("resetConfirm"))) return;
  try {
    await api("/api/reset", { method: "POST" });
    activeDraftId = null;
    pendingProblems = [];
    pendingMultiText = "";
    document.getElementById("speak-input").value = "";
    document.getElementById("agent-question-box").classList.add("hidden");
    document.getElementById("confirm-form").classList.add("hidden");
    document.getElementById("confirm-success").classList.add("hidden");
    document.getElementById("next-problem-box").classList.add("hidden");
    document.getElementById("confirm-empty").classList.remove("hidden");
    document.getElementById("mic-status").textContent = "";
    await refreshHealth();
    refreshSpeakStats();
    loadCases();
    loadOfficer();
    loadAgentLog();
  } catch (e) {
    showError(e.message);
  }
});

async function loadAgentLog() {
  try {
    const data = await api("/api/agent-log");
    const el = document.getElementById("agent-log-list");
    if (!data.logs.length) {
      el.innerHTML = `<div class="card muted">${t("noLogs")}</div>`;
      return;
    }
    const groups = {};
    for (const l of data.logs) {
      const k = l.case_id || "General";
      if (!groups[k]) groups[k] = [];
      groups[k].push(l);
    }
    el.innerHTML = Object.entries(groups)
      .map(
        ([cid, entries]) => `<div class="card">
          <strong class="no-margin">${cid}</strong>
          <div class="vtimeline">
            ${entries
              .map(
                (l) => `<div class="vtimeline-item"><span class="vtimeline-dot" aria-hidden="true"></span><div>${l.reason}</div><div class="vtimeline-time">${l.at_ist || l.at}</div></div>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");
  } catch (e) {
    showError(e.message);
  }
}

applyLang();
refreshHealth();
refreshSpeakStats();

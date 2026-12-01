const pads = [...document.querySelectorAll(".pad")];
const scoreDisplay = document.querySelector("#score");
const streakDisplay = document.querySelector("#streak");
const livesDisplay = document.querySelector("#lives");
const livesLabel = document.querySelector("#lives-label");
const bestDisplay = document.querySelector("#best-score");
const roundDisplay = document.querySelector("#round-tag");
const messageDisplay = document.querySelector("#message");
const startButton = document.querySelector("#start-button");
const startLabel = document.querySelector("#start-label");
const soundButton = document.querySelector("#sound-button");
const partyStage = document.querySelector("#party-stage");
const confettiLayer = document.querySelector("#confetti-layer");

const padFrequencies = [392, 494, 587, 740];
const bestScoreKey = "party-panic-best-score";
let pattern = [];
let inputPosition = 0;
let score = 0;
let round = 1;
let lives = 3;
let mode = "idle";
let playbackToken = 0;
let soundEnabled = true;
let audioContext = null;
let bestScore = loadBestScore();

bestDisplay.textContent = bestScore;

function loadBestScore() {
  try {
    const savedScore = Number(localStorage.getItem(bestScoreKey));
    return Number.isFinite(savedScore) && savedScore > 0 ? savedScore : 0;
  } catch {
    return 0;
  }
}

function updateStats() {
  scoreDisplay.textContent = String(score).padStart(3, "0");
  streakDisplay.textContent = Math.max(0, round - 1);
  roundDisplay.textContent = `ROUND ${String(round).padStart(2, "0")}`;
  [...livesDisplay.children].forEach((life, index) => life.classList.toggle("spent", index >= lives));
  livesLabel.textContent = `${lives} ${lives === 1 ? "life" : "lives"} remaining`;
}

function wait(milliseconds) {
  return new Promise((resolve) => window.setTimeout(resolve, milliseconds));
}

function playTone(padIndex, duration = 180) {
  if (!soundEnabled) return;
  try {
    audioContext ??= new window.AudioContext();
    if (audioContext.state === "suspended") audioContext.resume();
    const oscillator = audioContext.createOscillator();
    const volume = audioContext.createGain();
    const now = audioContext.currentTime;
    oscillator.type = "triangle";
    oscillator.frequency.value = padFrequencies[padIndex];
    volume.gain.setValueAtTime(0.0001, now);
    volume.gain.exponentialRampToValueAtTime(0.11, now + 0.015);
    volume.gain.exponentialRampToValueAtTime(0.0001, now + duration / 1000);
    oscillator.connect(volume);
    volume.connect(audioContext.destination);
    oscillator.start(now);
    oscillator.stop(now + duration / 1000);
  } catch {
    soundEnabled = false;
  }
}

function lightPad(padIndex, duration) {
  const pad = pads[padIndex];
  pad.classList.add("is-lit");
  playTone(padIndex, duration);
  window.setTimeout(() => pad.classList.remove("is-lit"), duration);
}

function setPadsDisabled(disabled) {
  pads.forEach((pad) => { pad.disabled = disabled; });
}

function randomPad(previousPad = -1) {
  let nextPad = Math.floor(Math.random() * pads.length);
  while (pads.length > 1 && nextPad === previousPad) nextPad = Math.floor(Math.random() * pads.length);
  return nextPad;
}

async function playPattern() {
  const token = ++playbackToken;
  mode = "watch";
  setPadsDisabled(true);
  messageDisplay.textContent = "Watch the colors... here comes the party!";
  await wait(500);
  const flashDuration = Math.max(220, 520 - round * 17);
  for (const padIndex of pattern) {
    if (token !== playbackToken || mode !== "watch") return;
    lightPad(padIndex, flashDuration);
    await wait(flashDuration + 100);
  }
  if (token !== playbackToken || mode !== "watch") return;
  inputPosition = 0;
  mode = "input";
  setPadsDisabled(false);
  messageDisplay.textContent = `Your turn! Repeat all ${pattern.length} colors.`;
}

function celebrate() {
  const confettiColors = ["8", "42", "151", "190", "286", "340"];
  for (let index = 0; index < 18; index += 1) {
    const piece = document.createElement("span");
    piece.className = "confetti-bit";
    piece.style.left = `${Math.random() * 100}%`;
    piece.style.setProperty("--hue", confettiColors[index % confettiColors.length]);
    piece.style.animationDelay = `${Math.random() * 150}ms`;
    confettiLayer.append(piece);
    window.setTimeout(() => piece.remove(), 1100);
  }
}

function updateBestScore() {
  if (score <= bestScore) return;
  bestScore = score;
  bestDisplay.textContent = bestScore;
  try {
    localStorage.setItem(bestScoreKey, String(bestScore));
  } catch {
    messageDisplay.textContent = "New best! This browser could not save it.";
  }
}

function endGame() {
  mode = "over";
  playbackToken += 1;
  setPadsDisabled(true);
  updateBestScore();
  startLabel.textContent = "Go again!";
  messageDisplay.textContent = `Party over! You made it to round ${round} with ${score} points.`;
  roundDisplay.textContent = "PARTY OVER";
  partyStage.classList.add("shake");
  window.setTimeout(() => partyStage.classList.remove("shake"), 300);
}

function scheduleReplay(delay) {
  const token = playbackToken;
  window.setTimeout(() => {
    if (token === playbackToken && mode === "pause") playPattern();
  }, delay);
}

function completeRound() {
  mode = "pause";
  score += round * 100;
  round += 1;
  updateStats();
  updateBestScore();
  celebrate();
  messageDisplay.textContent = "Round cleared! The next pattern gets wilder.";
  pattern.push(randomPad(pattern[pattern.length - 1]));
  scheduleReplay(850);
}

function loseLife() {
  lives -= 1;
  mode = "pause";
  updateStats();
  partyStage.classList.add("shake");
  window.setTimeout(() => partyStage.classList.remove("shake"), 300);
  if (lives <= 0) {
    endGame();
    return;
  }
  messageDisplay.textContent = `Wrong color! ${lives} ${lives === 1 ? "life" : "lives"} left. Watch again!`;
  scheduleReplay(750);
}

function pressPad(padIndex) {
  if (mode !== "input") return;
  lightPad(padIndex, 150);
  if (padIndex !== pattern[inputPosition]) {
    loseLife();
    return;
  }
  inputPosition += 1;
  if (inputPosition === pattern.length) completeRound();
}

function startGame() {
  playbackToken += 1;
  score = 0;
  round = 1;
  lives = 3;
  inputPosition = 0;
  pattern = [randomPad(), randomPad()];
  updateStats();
  startLabel.textContent = "Restart party";
  playPattern();
}

pads.forEach((pad) => {
  pad.addEventListener("click", () => pressPad(Number(pad.dataset.pad)));
});

startButton.addEventListener("click", startGame);
soundButton.addEventListener("click", () => {
  soundEnabled = !soundEnabled;
  soundButton.setAttribute("aria-pressed", String(soundEnabled));
  soundButton.setAttribute("aria-label", soundEnabled ? "Turn sound off" : "Turn sound on");
  soundButton.textContent = soundEnabled ? "SOUND ON" : "SOUND OFF";
  if (soundEnabled && mode !== "watch") playTone(3, 120);
});

document.addEventListener("keydown", (event) => {
  if (/^[1-4]$/.test(event.key)) pressPad(Number(event.key) - 1);
  else if (event.code === "Space" && (mode === "idle" || mode === "over")) {
    event.preventDefault();
    startGame();
  }
});

updateStats();

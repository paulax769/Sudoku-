from flask import Flask, render_template_string, request, jsonify
import random
import os
from datetime import datetime

app = Flask(__name__)

# ==============================
# GEMEINSAME STATISTIK (SERVER-SPEICHER)
# ==============================

SERVER_SPIELE = []

STUFE_LABELS = {
    "sehr_leicht": "Sehr leicht",
    "leicht": "Leicht",
    "mittel": "Mittel",
    "schwer": "Schwer",
    "eigenes": "Eigenes Sudoku"
}

def formatiere_dauer(sekunden):
    sekunden = max(0, int(sekunden or 0))
    m = sekunden // 60
    s = sekunden % 60
    return f"{m:02d}:{s:02d}"

# ==============================
# SUDOKU-LOGIK & BACKTRACKING
# ==============================

def ist_gueltige_platzierung(brett, zeile, spalte, zahl):
    for c in range(9):
        if c != spalte and brett[zeile][c] == zahl:
            return False

    for r in range(9):
        if r != zeile and brett[r][spalte] == zahl:
            return False

    start_r = (zeile // 3) * 3
    start_c = (spalte // 3) * 3
    for r in range(start_r, start_r + 3):
        for c in range(start_c, start_c + 3):
            if (r != zeile or c != spalte) and brett[r][c] == zahl:
                return False

    return True

def hat_startkonflikte(brett):
    for r in range(9):
        for c in range(9):
            zahl = brett[r][c]
            if zahl != 0:
                if not (1 <= zahl <= 9):
                    return True, f"Ungültige Zahl in Zeile {r + 1}, Spalte {c + 1}."
                if not ist_gueltige_platzierung(brett, r, c, zahl):
                    return True, f"Regelkonflikt mit der Zahl {zahl} in Zeile {r + 1}, Spalte {c + 1}."
    return False, ""

def finde_leeres_feld(brett):
    beste_pos = None
    beste_kandidaten = None

    for r in range(9):
        for c in range(9):
            if brett[r][c] == 0:
                kandidaten = [
                    z for z in range(1, 10)
                    if ist_gueltige_platzierung(brett, r, c, z)
                ]
                if len(kandidaten) == 0:
                    return (r, c), []
                if beste_kandidaten is None or len(kandidaten) < len(beste_kandidaten):
                    beste_pos = (r, c)
                    beste_kandidaten = kandidaten
                    if len(beste_kandidaten) == 1:
                        return beste_pos, beste_kandidaten

    return beste_pos, beste_kandidaten

def loese_rekursiv(brett, zufaellig=False):
    pos, kandidaten = finde_leeres_feld(brett)
    if pos is None:
        return True

    r, c = pos
    if not kandidaten:
        return False

    auswahl = kandidaten[:]
    if zufaellig:
        random.shuffle(auswahl)

    for zahl in auswahl:
        brett[r][c] = zahl
        if loese_rekursiv(brett, zufaellig=zufaellig):
            return True
        brett[r][c] = 0

    return False

def loese_sudoku(startbrett):
    hat_fehler, fehler_text = hat_startkonflikte(startbrett)
    if hat_fehler:
        return False, None, fehler_text

    kopie = [zeile[:] for zeile in startbrett]
    if loese_rekursiv(kopie, zufaellig=False):
        return True, kopie, "Sudoku vollständig und fehlerfrei gelöst."
    return False, None, "Für dieses Sudoku gibt es keine gültige Lösung."

def generiere_sudoku(schwierigkeit="leicht"):
    """Erzeugt ein gültiges Sudoku mit garantierter Lösung."""
    volles_brett = [[0 for _ in range(9)] for _ in range(9)]
    loese_rekursiv(volles_brett, zufaellig=True)

    loesch_anzahl = {
        "sehr_leicht": 28,
        "leicht": 36,
        "mittel": 46,
        "schwer": 54
    }.get(schwierigkeit, 36)

    aufgabe = [zeile[:] for zeile in volles_brett]
    positionen = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(positionen)

    entfernt = 0
    for r, c in positionen:
        if entfernt >= loesch_anzahl:
            break
        aufgabe[r][c] = 0
        entfernt += 1

    return aufgabe, volles_brett

# ==============================
# HTML + CSS + JAVASCRIPT
# ==============================

HTML_PAGE = """
<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sudoku-Studio – Spielen, Notizen &amp; Bestenliste</title>
<style>
  :root {
    --bg: #f5f4f0;
    --card: #ffffff;
    --subtle: #eceae4;
    --text: #1b1c1e;
    --muted: #595d62;
    --line: #dad6ce;
    --strong: #1b1c1e;
    --primary: #1d4ed8;
    --primary-soft: #eef2ff;
    --given-bg: #f3f2ee;
    --solved-bg: #eaf6ee;
    --solved-text: #165b33;
    --hint-bg: #fef9c3;
    --hint-text: #854d0e;
    --err-bg: #fbeaea;
    --err-text: #9e2a2b;
  }

  * {
    box-sizing: border-box;
  }

  body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.5;
  }

  header {
    background: var(--card);
    border-bottom: 1px solid var(--line);
    padding: 20px 6%;
  }

  header h1 {
    margin: 0;
    font-size: 22px;
    font-weight: 700;
  }

  header p {
    margin: 4px 0 0 0;
    color: var(--muted);
    font-size: 14px;
  }

  main {
    max-width: 900px;
    margin: 28px auto;
    padding: 0 20px 60px;
  }

  .panel {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 24px;
    margin-bottom: 20px;
  }

  .login-row {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 16px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--line);
  }

  .login-row label {
    font-weight: 600;
    font-size: 14px;
  }

  .login-row input {
    padding: 9px 12px;
    font-size: 14px;
    border-radius: 7px;
    border: 1px solid var(--line);
    min-width: 190px;
    background: #fff;
    color: var(--text);
  }

  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 14px;
  }

  .toolbar.secondary {
    margin-bottom: 16px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--line);
  }

  .meta-bar {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 14px;
    font-size: 14px;
    color: var(--muted);
  }

  .timer-box {
    font-family: "SFMono-Regular", Consolas, monospace;
    font-weight: 700;
    font-size: 15px;
    color: var(--text);
    background: var(--subtle);
    padding: 6px 12px;
    border-radius: 7px;
  }

  select, button {
    padding: 10px 14px;
    font-size: 14px;
    font-weight: 600;
    border-radius: 7px;
    border: 1px solid var(--line);
    background: var(--subtle);
    color: var(--text);
    cursor: pointer;
  }

  select {
    background: #fff;
  }

  button:hover {
    opacity: 0.92;
  }

  button.primary {
    background: var(--primary);
    border-color: var(--primary);
    color: #fff;
  }

  button.hint {
    background: var(--hint-bg);
    border-color: #eab308;
    color: var(--hint-text);
  }

  button.active-mode {
    background: var(--strong);
    border-color: var(--strong);
    color: #fff;
  }

  .board-wrap {
    display: flex;
    justify-content: center;
    margin: 8px 0 18px 0;
  }

  .sudoku-grid {
    display: grid;
    grid-template-columns: repeat(9, 48px);
    grid-template-rows: repeat(9, 48px);
    border: 2px solid var(--strong);
    background: var(--strong);
  }

  .cell {
    position: relative;
    width: 48px;
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    font-weight: 600;
    font-family: "SFMono-Regular", Consolas, monospace;
    border: 1px solid #c8c4bc;
    background: #fff;
    color: var(--text);
    cursor: pointer;
    user-select: none;
  }

  .cell.selected {
    background: var(--primary-soft);
    box-shadow: inset 0 0 0 2px var(--primary);
    z-index: 2;
  }

  .cell.border-right {
    border-right: 2px solid var(--strong);
  }

  .cell.border-bottom {
    border-bottom: 2px solid var(--strong);
  }

  .cell.given {
    background: var(--given-bg);
    font-weight: 700;
  }

  .cell.solved {
    background: var(--solved-bg);
    color: var(--solved-text);
  }

  .cell.hinted {
    background: var(--hint-bg);
    color: var(--hint-text);
    font-weight: 700;
  }

  .cell.conflict {
    background: var(--err-bg);
    color: var(--err-text);
  }

  .notes-grid {
    width: 100%;
    height: 100%;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    grid-template-rows: repeat(3, 1fr);
    padding: 2px;
    pointer-events: none;
  }

  .note-item {
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 9.5px;
    line-height: 1;
    font-weight: 600;
    color: var(--muted);
  }

  .keypad {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    margin-bottom: 18px;
  }

  .keypad button {
    min-width: 42px;
    padding: 8px 11px;
    font-family: "SFMono-Regular", Consolas, monospace;
  }

  .status {
    padding: 13px 16px;
    border-radius: 8px;
    font-size: 14.5px;
    font-weight: 500;
    background: var(--subtle);
    color: var(--text);
  }

  .status.ok {
    background: var(--solved-bg);
    color: var(--solved-text);
  }

  .status.warn {
    background: var(--hint-bg);
    color: var(--hint-text);
  }

  .status.err {
    background: var(--err-bg);
    color: var(--err-text);
  }

  .stats-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 14px;
  }

  .stats-header h2 {
    margin: 0;
    font-size: 18px;
  }

  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }

  .kpi-card {
    background: var(--bg);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 12px;
  }

  .kpi-label {
    font-size: 12px;
    color: var(--muted);
  }

  .kpi-value {
    font-size: 20px;
    font-weight: 700;
    margin-top: 2px;
  }

  .feed-list {
    list-style: none;
    padding: 0;
    margin: 0 0 18px 0;
  }

  .feed-list li {
    padding: 8px 12px;
    background: var(--bg);
    border: 1px solid var(--line);
    border-radius: 7px;
    margin-bottom: 8px;
    font-size: 14px;
  }

  .table-wrap {
    overflow-x: auto;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
  }

  th, td {
    text-align: left;
    padding: 9px 10px;
    border-bottom: 1px solid var(--line);
  }

  th {
    color: var(--muted);
    font-weight: 600;
  }

  .badge-win {
    color: var(--solved-text);
    background: var(--solved-bg);
    padding: 2px 8px;
    border-radius: 999px;
    font-weight: 600;
    font-size: 12px;
  }

  .badge-loss {
    color: var(--err-text);
    background: var(--err-bg);
    padding: 2px 8px;
    border-radius: 999px;
    font-weight: 600;
    font-size: 12px;
  }

  @media (max-width: 540px) {
    .sudoku-grid {
      grid-template-columns: repeat(9, 35px);
      grid-template-rows: repeat(9, 35px);
    }
    .cell {
      width: 35px;
      height: 35px;
      font-size: 16px;
    }
    .note-item {
      font-size: 8px;
    }
  }
</style>
</head>
<body>

<header>
  <h1>Sudoku-Studio</h1>
  <p>Spielen, kleine Notizen setzen, Zeit stoppen &amp; gemeinsam im Team vergleichen</p>
</header>

<main>
  <section class="panel">
    <div class="login-row">
      <label for="spielerNameInput">Dein Name:</label>
      <input type="text" id="spielerNameInput" placeholder="z. B. Paula" maxlength="30">
      <button onclick="nameSpeichern()">Name übernehmen</button>
      <span id="aktiverSpielerText" style="font-size: 13.5px; color: var(--muted);">Angemeldet als: Gast</span>
    </div>

    <div class="toolbar">
      <select id="stufe">
        <option value="sehr_leicht">Sehr leicht</option>
        <option value="leicht" selected>Leicht</option>
        <option value="mittel">Mittel</option>
        <option value="schwer">Schwer</option>
      </select>
      <button class="primary" onclick="neuesSudoku()">Neues Sudoku erstellen</button>
      <button onclick="eigenesSudokuStarten()">Eigenes Sudoku eingeben</button>
      <button onclick="leeren()">Alles leeren</button>
    </div>

    <div class="toolbar secondary">
      <button id="modeNormalBtn" class="active-mode" onclick="setzeModus('normal')">Modus: Zahl setzen</button>
      <button id="modeNotizBtn" onclick="setzeModus('notiz')">Modus: Kleine Notizen</button>
      <button class="hint" onclick="feldHilfe()">Hilfe: 1 Feld offenbaren</button>
      <button onclick="pruefeFortschritt()">Zwischenstand prüfen</button>
      <button class="primary" onclick="allesLoesen()">Ganzes Sudoku lösen</button>
    </div>

    <div class="meta-bar">
      <span id="modusHinweis">Aktiver Modus: Hauptzahl eintragen (Tastatur 1–9, N für Notiz-Modus, Backspace/Entf zum Löschen)</span>
      <div class="timer-box" id="timerDisplay">Zeit: 00:00</div>
    </div>

    <div class="board-wrap">
      <div class="sudoku-grid" id="grid"></div>
    </div>

    <div class="keypad" aria-label="Schnelleingabe">
      <button onclick="eingabeZahl(1)">1</button>
      <button onclick="eingabeZahl(2)">2</button>
      <button onclick="eingabeZahl(3)">3</button>
      <button onclick="eingabeZahl(4)">4</button>
      <button onclick="eingabeZahl(5)">5</button>
      <button onclick="eingabeZahl(6)">6</button>
      <button onclick="eingabeZahl(7)">7</button>
      <button onclick="eingabeZahl(8)">8</button>
      <button onclick="eingabeZahl(9)">9</button>
      <button onclick="loescheAusgewaehltesFeld()">Löschen</button>
    </div>

    <div class="status" id="status">Lade Sudoku...</div>
  </section>

  <section class="panel">
    <div class="stats-header">
      <h2>Statistik &amp; wer wie schnell war</h2>
      <button onclick="ladeServerStatistik()">Aktualisieren</button>
    </div>

    <div class="kpi-grid" id="kpiGrid"></div>

    <h3 style="margin: 0 0 10px 0; font-size: 16px;">Letzte Meldungen</h3>
    <ul class="feed-list" id="meldungenListe">
      <li>Noch keine Spiele eingetragen.</li>
    </ul>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Spieler</th>
            <th>Level</th>
            <th>Ergebnis</th>
            <th>Zeit</th>
            <th>Uhrzeit</th>
          </tr>
        </thead>
        <tbody id="statsBody"></tbody>
      </table>
    </div>
  </section>
</main>

<script>
  const NAME_STORAGE_KEY = "sudoku_studio_spieler_name_v1";
  const STUFE_LABELS = {
    sehr_leicht: "Sehr leicht",
    leicht: "Leicht",
    mittel: "Mittel",
    schwer: "Schwer",
    eigenes: "Eigenes Sudoku"
  };

  let spielerName = "Gast";
  let musterLoesung = null;
  let vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));
  let werteBrett = Array.from({ length: 9 }, () => Array(9).fill(0));
  let notizenBrett = Array.from({ length: 9 }, () => Array.from({ length: 9 }, () => new Set()));
  let zustandMaske = Array.from({ length: 9 }, () => Array(9).fill(""));

  let ausgewaehlt = { r: 0, c: 0 };
  let eingabeModus = "normal";
  let aktuellesLevel = "leicht";
  let rundeAbgeschlossen = false;

  let sekundenVerstrichen = 0;
  let timerInterval = null;

  function holeAktuellenNamen() {
    const inp = document.getElementById("spielerNameInput");
    const val = (inp && inp.value ? inp.value : spielerName).trim();
    return val || "Gast";
  }

  function nameSpeichern() {
    const name = holeAktuellenNamen();
    spielerName = name;
    document.getElementById("spielerNameInput").value = name;
    document.getElementById("aktiverSpielerText").textContent = "Angemeldet als: " + name;
    try {
      localStorage.setItem(NAME_STORAGE_KEY, name);
    } catch (e) {}
    ladeServerStatistik();
  }

  function initialisiereName() {
    let gespeichert = "";
    try {
      gespeichert = localStorage.getItem(NAME_STORAGE_KEY) || "";
    } catch (e) {}
    spielerName = gespeichert.trim() || "Gast";
    document.getElementById("spielerNameInput").value = gespeichert;
    document.getElementById("aktiverSpielerText").textContent = "Angemeldet als: " + spielerName;
  }

  function formatiereZeit(sek) {
    const m = Math.floor(sek / 60);
    const s = sek % 60;
    return String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
  }

  function starteTimer(reset = false) {
    if (reset) {
      sekundenVerstrichen = 0;
      document.getElementById("timerDisplay").textContent = "Zeit: 00:00";
    }
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(() => {
      if (!rundeAbgeschlossen) {
        sekundenVerstrichen++;
        document.getElementById("timerDisplay").textContent = "Zeit: " + formatiereZeit(sekundenVerstrichen);
      }
    }, 1000);
  }

  function stoppeTimer() {
    if (timerInterval) {
      clearInterval(timerInterval);
      timerInterval = null;
    }
  }

  async function erfasseSpielErgebnis(gewonnen, detailsText) {
    if (rundeAbgeschlossen) return;
    rundeAbgeschlossen = true;
    stoppeTimer();

    const name = holeAktuellenNamen();
    await fetch("/api/statistik", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        spieler: name,
        level: aktuellesLevel,
        gewonnen: Boolean(gewonnen),
        sekunden: sekundenVerstrichen,
        details: detailsText || ""
      })
    });

    await ladeServerStatistik();
  }

  async function ladeServerStatistik() {
    const res = await fetch("/api/statistik");
    const data = await res.json();
    const eintraege = Array.isArray(data.eintraege) ? data.eintraege : [];

    const aktueller = holeAktuellenNamen();
    const meineSpiele = eintraege.filter(x => (x.spieler || "").toLowerCase() === aktueller.toLowerCase());
    const meineSiege = meineSpiele.filter(x => x.gewonnen).length;
    const meineNiederlagen = meineSpiele.length - meineSiege;
    const meineSiegZeiten = meineSpiele.filter(x => x.gewonnen).map(x => x.sekunden);
    const meineBesteZeit = meineSiegZeiten.length > 0 ? formatiereZeit(Math.min(...meineSiegZeiten)) : "–";

    document.getElementById("kpiGrid").innerHTML = `
      <div class="kpi-card">
        <div class="kpi-label">Deine Spiele (${aktueller})</div>
        <div class="kpi-value">${meineSpiele.length}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Deine Siege</div>
        <div class="kpi-value">${meineSiege}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Deine Niederlagen</div>
        <div class="kpi-value">${meineNiederlagen}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Deine Bestzeit</div>
        <div class="kpi-value">${meineBesteZeit}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Spiele gesamt (alle)</div>
        <div class="kpi-value">${eintraege.length}</div>
      </div>
    `;

    const meldungenEl = document.getElementById("meldungenListe");
    if (eintraege.length === 0) {
      meldungenEl.innerHTML = "<li>Noch keine Spiele eingetragen.</li>";
    } else {
      meldungenEl.innerHTML = eintraege.slice(0, 6).map(item => {
        const satz = item.gewonnen
          ? `<strong>${item.spieler}</strong> hat das Sudoku auf Level <strong>${item.level_label}</strong> in <strong>${item.zeit_text}</strong> gelöst.`
          : `<strong>${item.spieler}</strong> hat die Runde auf Level <strong>${item.level_label}</strong> nach <strong>${item.zeit_text}</strong> verloren.`;
        return `<li>${satz}</li>`;
      }).join("");
    }

    const tbody = document.getElementById("statsBody");
    if (eintraege.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5">Noch keine Einträge vorhanden.</td></tr>`;
      return;
    }

    tbody.innerHTML = eintraege.slice(0, 25).map(item => `
      <tr>
        <td><strong>${item.spieler}</strong></td>
        <td>${item.level_label}</td>
        <td><span class="${item.gewonnen ? "badge-win" : "badge-loss"}">${item.gewonnen ? "Gewonnen" : "Verloren"}</span></td>
        <td>${item.zeit_text}</td>
        <td>${item.uhrzeit}</td>
      </tr>
    `).join("");
  }

  function setzeModus(neuerModus) {
    eingabeModus = neuerModus;
    const normalBtn = document.getElementById("modeNormalBtn");
    const notizBtn = document.getElementById("modeNotizBtn");
    const hinweis = document.getElementById("modusHinweis");

    if (neuerModus === "notiz") {
      normalBtn.classList.remove("active-mode");
      notizBtn.classList.add("active-mode");
      hinweis.textContent = "Aktiver Modus: Kleine Notizen (Zahlen 1–9 werden klein am Feldrand ein-/ausgeblendet)";
    } else {
      notizBtn.classList.remove("active-mode");
      normalBtn.classList.add("active-mode");
      hinweis.textContent = "Aktiver Modus: Hauptzahl eintragen (Tastatur 1–9, N für Notiz-Modus, Backspace/Entf zum Löschen)";
    }
  }

  function baueFeld() {
    const grid = document.getElementById("grid");
    grid.innerHTML = "";

    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const cell = document.createElement("div");
        cell.className = "cell";
        cell.tabIndex = 0;
        cell.dataset.r = r;
        cell.dataset.c = c;

        if (c === 2 || c === 5) cell.classList.add("border-right");
        if (r === 2 || r === 5) cell.classList.add("border-bottom");

        cell.addEventListener("click", () => {
          ausgewaehlt = { r, c };
          aktualisiereAuswahl();
        });

        grid.appendChild(cell);
      }
    }
    aktualisiereAuswahl();
  }

  function aktualisiereAuswahl() {
    document.querySelectorAll(".cell").forEach(cell => {
      const r = parseInt(cell.dataset.r, 10);
      const c = parseInt(cell.dataset.c, 10);
      cell.classList.toggle("selected", r === ausgewaehlt.r && c === ausgewaehlt.c);
    });
  }

  function setStatus(text, typ) {
    const el = document.getElementById("status");
    el.textContent = text;
    el.className = "status" + (typ ? " " + typ : "");
  }

  function hatKonfliktAn(brett, r, c) {
    const val = brett[r][c];
    if (!val) return false;

    for (let i = 0; i < 9; i++) {
      if (i !== c && brett[r][i] === val) return true;
      if (i !== r && brett[i][c] === val) return true;
    }

    const sr = Math.floor(r / 3) * 3;
    const sc = Math.floor(c / 3) * 3;
    for (let rr = sr; rr < sr + 3; rr++) {
      for (let cc = sc; cc < sc + 3; cc++) {
        if ((rr !== r || cc !== c) && brett[rr][cc] === val) return true;
      }
    }
    return false;
  }

  function zaehleKonflikte() {
    let anzahl = 0;
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        if (hatKonfliktAn(werteBrett, r, c)) anzahl++;
      }
    }
    return anzahl;
  }

  function rendereBrett() {
    document.querySelectorAll(".cell").forEach(cell => {
      const r = parseInt(cell.dataset.r, 10);
      const c = parseInt(cell.dataset.c, 10);
      const val = werteBrett[r][c];
      const notizen = notizenBrett[r][c];

      cell.classList.remove("given", "solved", "hinted", "conflict");
      if (vorgabeMaske[r][c]) cell.classList.add("given");
      if (zustandMaske[r][c] === "solved") cell.classList.add("solved");
      if (zustandMaske[r][c] === "hinted") cell.classList.add("hinted");
      if (hatKonfliktAn(werteBrett, r, c)) cell.classList.add("conflict");

      if (val !== 0) {
        cell.textContent = String(val);
      } else if (notizen.size > 0) {
        cell.innerHTML = "";
        const ng = document.createElement("div");
        ng.className = "notes-grid";
        for (let n = 1; n <= 9; n++) {
          const item = document.createElement("div");
          item.className = "note-item";
          item.textContent = notizen.has(n) ? String(n) : "";
          ng.appendChild(item);
        }
        cell.appendChild(ng);
      } else {
        cell.textContent = "";
      }
    });
    aktualisiereAuswahl();
  }

  function pruefeObFertig() {
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        if (werteBrett[r][c] === 0 || hatKonfliktAn(werteBrett, r, c)) {
          return false;
        }
      }
    }
    setStatus(`Glückwunsch! Sudoku in ${formatiereZeit(sekundenVerstrichen)} fehlerfrei gelöst.`, "ok");
    erfasseSpielErgebnis(true, "Fehlerfrei gelöst");
    return true;
  }

  function eingabeZahl(zahl) {
    if (zahl < 1 || zahl > 9) return;
    const { r, c } = ausgewaehlt;
    if (vorgabeMaske[r][c]) {
      setStatus("Vorgabezahlen können nicht überschrieben werden.", "warn");
      return;
    }

    if (eingabeModus === "notiz") {
      if (werteBrett[r][c] !== 0) {
        werteBrett[r][c] = 0;
        zustandMaske[r][c] = "";
      }
      if (notizenBrett[r][c].has(zahl)) {
        notizenBrett[r][c].delete(zahl);
      } else {
        notizenBrett[r][c].add(zahl);
      }
    } else {
      notizenBrett[r][c].clear();
      werteBrett[r][c] = (werteBrett[r][c] === zahl) ? 0 : zahl;
      zustandMaske[r][c] = "";
    }

    rendereBrett();

    if (zaehleKonflikte() > 0) {
      setStatus("Achtung: Mindestens eine Zahl steht doppelt in Zeile, Spalte oder 3×3-Block.", "err");
    } else if (!rundeAbgeschlossen) {
      pruefeObFertig();
    }
  }

  function loescheAusgewaehltesFeld() {
    const { r, c } = ausgewaehlt;
    if (vorgabeMaske[r][c]) {
      setStatus("Vorgabezahlen können nicht gelöscht werden.", "warn");
      return;
    }
    werteBrett[r][c] = 0;
    notizenBrett[r][c].clear();
    zustandMaske[r][c] = "";
    rendereBrett();
  }

  document.addEventListener("keydown", (e) => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;

    if (e.key >= "1" && e.key <= "9") {
      e.preventDefault();
      eingabeZahl(parseInt(e.key, 10));
    } else if (e.key === "Backspace" || e.key === "Delete" || e.key === "0") {
      e.preventDefault();
      loescheAusgewaehltesFeld();
    } else if (e.key.toLowerCase() === "n") {
      e.preventDefault();
      setzeModus(eingabeModus === "notiz" ? "normal" : "notiz");
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      ausgewaehlt.r = (ausgewaehlt.r + 8) % 9;
      aktualisiereAuswahl();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      ausgewaehlt.r = (ausgewaehlt.r + 1) % 9;
      aktualisiereAuswahl();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      ausgewaehlt.c = (ausgewaehlt.c + 8) % 9;
      aktualisiereAuswahl();
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      ausgewaehlt.c = (ausgewaehlt.c + 1) % 9;
      aktualisiereAuswahl();
    }
  });

  async function neuesSudoku() {
    const stufe = document.getElementById("stufe").value;
    aktuellesLevel = stufe;
    rundeAbgeschlossen = false;
    setStatus("Erstelle neues Sudoku...", "");

    const res = await fetch("/api/neu?stufe=" + encodeURIComponent(stufe));
    const data = await res.json();

    musterLoesung = data.loesung;
    vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));
    werteBrett = Array.from({ length: 9 }, () => Array(9).fill(0));
    notizenBrett = Array.from({ length: 9 }, () => Array.from({ length: 9 }, () => new Set()));
    zustandMaske = Array.from({ length: 9 }, () => Array(9).fill(""));

    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const val = data.aufgabe[r][c];
        if (val !== 0) {
          werteBrett[r][c] = val;
          vorgabeMaske[r][c] = true;
        }
      }
    }

    starteTimer(true);
    rendereBrett();
    setStatus("Neues Sudoku bereit. Viel Erfolg!", "");
  }

  function eigenesSudokuStarten() {
    aktuellesLevel = "eigenes";
    rundeAbgeschlossen = false;
    musterLoesung = null;
    vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));
    werteBrett = Array.from({ length: 9 }, () => Array(9).fill(0));
    notizenBrett = Array.from({ length: 9 }, () => Array.from({ length: 9 }, () => new Set()));
    zustandMaske = Array.from({ length: 9 }, () => Array(9).fill(""));

    starteTimer(true);
    rendereBrett();
    setStatus("Trage dein eigenes Sudoku ein und klicke danach auf „Ganzes Sudoku lösen“.", "");
  }

  function leeren() {
    rundeAbgeschlossen = false;
    musterLoesung = null;
    vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));
    werteBrett = Array.from({ length: 9 }, () => Array(9).fill(0));
    notizenBrett = Array.from({ length: 9 }, () => Array.from({ length: 9 }, () => new Set()));
    zustandMaske = Array.from({ length: 9 }, () => Array(9).fill(""));

    starteTimer(true);
    rendereBrett();
    setStatus("Spielfeld geleert.", "");
  }

  async function sichereMusterLoesung() {
    if (musterLoesung) return musterLoesung;

    const res = await fetch("/api/loesen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ brett: werteBrett })
    });
    const data = await res.json();
    if (data.ok) {
      musterLoesung = data.loesung;
      return musterLoesung;
    }
    return null;
  }

  async function feldHilfe() {
    if (zaehleKonflikte() > 0) {
      setStatus("Bitte behebe zuerst die Regelkonflikte.", "err");
      return;
    }

    const loesung = await sichereMusterLoesung();
    if (!loesung) {
      setStatus("Für die aktuelle Eingabe konnte keine gültige Lösung gefunden werden.", "err");
      return;
    }

    const offeneFelder = [];
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        if (werteBrett[r][c] !== loesung[r][c]) {
          offeneFelder.push({ r, c, zahl: loesung[r][c] });
        }
      }
    }

    if (offeneFelder.length === 0) {
      pruefeObFertig();
      return;
    }

    const zufallsFeld = offeneFelder[Math.floor(Math.random() * offeneFelder.length)];
    werteBrett[zufallsFeld.r][zufallsFeld.c] = zufallsFeld.zahl;
    notizenBrett[zufallsFeld.r][zufallsFeld.c].clear();
    zustandMaske[zufallsFeld.r][zufallsFeld.c] = "hinted";

    rendereBrett();
    setStatus(`Hilfe: In Zeile ${zufallsFeld.r + 1}, Spalte ${zufallsFeld.c + 1} wurde die ${zufallsFeld.zahl} offenbart.`, "warn");
    pruefeObFertig();
  }

  function pruefeFortschritt() {
    const konflikte = zaehleKonflikte();
    if (konflikte > 0) {
      setStatus(`Runde verloren: Es liegen ${konflikte} Regelkonflikt(e) vor.`, "err");
      erfasseSpielErgebnis(false, `Regelkonflikte (${konflikte})`);
      return;
    }
    if (pruefeObFertig()) return;
    setStatus("Bisher keine Regelkonflikte gefunden – weiter so!", "ok");
  }

  async function allesLoesen() {
    if (zaehleKonflikte() > 0) {
      setStatus("Es liegen Regelkonflikte vor – Runde als verloren gewertet.", "err");
      erfasseSpielErgebnis(false, "Konflikt beim Auflösen");
      return;
    }

    const hatZahlen = werteBrett.some(zeile => zeile.some(z => z !== 0));
    if (!hatZahlen) {
      setStatus("Bitte gib zuerst Zahlen ein oder erstelle ein Sudoku.", "err");
      return;
    }

    setStatus("Berechne Lösung...", "");

    const res = await fetch("/api/loesen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ brett: werteBrett })
    });
    const data = await res.json();

    if (!data.ok) {
      setStatus(data.nachricht, "err");
      return;
    }

    musterLoesung = data.loesung;

    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const vorher = werteBrett[r][c];
        const geloest = data.loesung[r][c];
        werteBrett[r][c] = geloest;
        notizenBrett[r][c].clear();
        if (!vorgabeMaske[r][c] && zustandMaske[r][c] !== "hinted" && vorher !== geloest) {
          zustandMaske[r][c] = "solved";
        }
      }
    }

    rendereBrett();
    setStatus(data.nachricht, "ok");
    if (aktuellesLevel !== "eigenes") {
      erfasseSpielErgebnis(true, "Vollständig gelöst");
    }
  }

  baueFeld();
  initialisiereName();
  ladeServerStatistik();
  neuesSudoku();
</script>

</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/api/neu")
def api_neu():
    stufe = request.args.get("stufe", "leicht")
    aufgabe, loesung = generiere_sudoku(stufe)
    return jsonify({
        "aufgabe": aufgabe,
        "loesung": loesung
    })

@app.route("/api/loesen", methods=["POST"])
def api_loesen():
    daten = request.get_json(silent=True) or {}
    brett = daten.get("brett")

    if not isinstance(brett, list) or len(brett) != 9 or any(not isinstance(z, list) or len(z) != 9 for z in brett):
        return jsonify({"ok": False, "nachricht": "Ungültiges Spielfeldformat."})

    ok, loesung, nachricht = loese_sudoku(brett)
    return jsonify({
        "ok": ok,
        "loesung": loesung,
        "nachricht": nachricht
    })

@app.route("/api/statistik", methods=["GET", "POST"])
def api_statistik():
    if request.method == "POST":
        daten = request.get_json(silent=True) or {}
        spieler = str(daten.get("spieler") or "Gast").strip()[:30] or "Gast"
        level = str(daten.get("level") or "leicht")
        gewonnen = bool(daten.get("gewonnen", False))
        sekunden = max(0, int(daten.get("sekunden") or 0))
        details = str(daten.get("details") or "")[:80]

        eintrag = {
            "spieler": spieler,
            "level": level,
            "level_label": STUFE_LABELS.get(level, level),
            "gewonnen": gewonnen,
            "sekunden": sekunden,
            "zeit_text": formatiere_dauer(sekunden),
            "uhrzeit": datetime.now().strftime("%H:%M"),
            "details": details
        }
        SERVER_SPIELE.insert(0, eintrag)
        del SERVER_SPIELE[200:]
        return jsonify({"ok": True, "eintrag": eintrag})

    return jsonify({"eintraege": SERVER_SPIELE})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Sudoku-Studio läuft unter: http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
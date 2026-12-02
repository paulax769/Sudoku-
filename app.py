from flask import Flask, render_template_string, request, jsonify
import random
import os

app = Flask(__name__)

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
<title>Sudoku-Studio – Spielen, Hilfe holen &amp; Lösen</title>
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
    max-width: 820px;
    margin: 30px auto;
    padding: 0 20px 60px;
  }

  .panel {
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 24px;
  }

  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 14px;
  }

  .toolbar.secondary {
    margin-bottom: 20px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--line);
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

  .board-wrap {
    display: flex;
    justify-content: center;
    margin: 8px 0 20px 0;
  }

  .sudoku-grid {
    display: grid;
    grid-template-columns: repeat(9, 46px);
    grid-template-rows: repeat(9, 46px);
    border: 2px solid var(--strong);
    background: var(--strong);
  }

  .cell {
    width: 46px;
    height: 46px;
    text-align: center;
    font-size: 19px;
    font-weight: 600;
    font-family: "SFMono-Regular", Consolas, monospace;
    border: 1px solid #c8c4bc;
    background: #fff;
    color: var(--text);
    outline: none;
    padding: 0;
  }

  .cell:focus {
    background: var(--primary-soft);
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

  @media (max-width: 520px) {
    .sudoku-grid {
      grid-template-columns: repeat(9, 34px);
      grid-template-rows: repeat(9, 34px);
    }
    .cell {
      width: 34px;
      height: 34px;
      font-size: 15px;
    }
  }
</style>
</head>
<body>

<header>
  <h1>Sudoku-Studio</h1>
  <p>Sudokus selber lösen, ein Feld als Hilfe aufdecken, komplett lösen oder eigene Sudokus eingeben</p>
</header>

<main>
  <section class="panel">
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
      <button class="hint" onclick="feldHilfe()">Hilfe: 1 Feld offenbaren</button>
      <button onclick="pruefeFortschritt()">Zwischenstand prüfen</button>
      <button class="primary" onclick="allesLoesen()">Ganzes Sudoku lösen</button>
    </div>

    <div class="board-wrap">
      <div class="sudoku-grid" id="grid"></div>
    </div>

    <div class="status" id="status">Lade Sudoku...</div>
  </section>
</main>

<script>
  let musterLoesung = null; // Gespeicherte Lösung für generierte Sudokus
  let vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));

  function baueFeld() {
    const grid = document.getElementById("grid");
    grid.innerHTML = "";

    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const input = document.createElement("input");
        input.type = "text";
        input.inputMode = "numeric";
        input.maxLength = 1;
        input.className = "cell";
        input.dataset.r = r;
        input.dataset.c = c;

        if (c === 2 || c === 5) input.classList.add("border-right");
        if (r === 2 || r === 5) input.classList.add("border-bottom");

        input.addEventListener("input", () => {
          const bereinigt = input.value.replace(/[^1-9]/g, "");
          input.value = bereinigt.slice(0, 1);
          input.classList.remove("solved", "hinted", "conflict");
          markiereKonflikte();
          pruefeObFertig();
        });

        grid.appendChild(input);
      }
    }
  }

  function setStatus(text, typ) {
    const el = document.getElementById("status");
    el.textContent = text;
    el.className = "status" + (typ ? " " + typ : "");
  }

  function leseBrett() {
    const brett = Array.from({ length: 9 }, () => Array(9).fill(0));
    document.querySelectorAll(".cell").forEach(inp => {
      const r = parseInt(inp.dataset.r, 10);
      const c = parseInt(inp.dataset.c, 10);
      const val = parseInt(inp.value, 10);
      if (!isNaN(val) && val >= 1 && val <= 9) {
        brett[r][c] = val;
      }
    });
    return brett;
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

  function markiereKonflikte() {
    const brett = leseBrett();
    let anzahlKonflikte = 0;

    document.querySelectorAll(".cell").forEach(inp => {
      const r = parseInt(inp.dataset.r, 10);
      const c = parseInt(inp.dataset.c, 10);
      inp.classList.remove("conflict");
      if (hatKonfliktAn(brett, r, c)) {
        inp.classList.add("conflict");
        anzahlKonflikte++;
      }
    });

    if (anzahlKonflikte > 0) {
      setStatus("Achtung: Mindestens eine Zahl steht doppelt in Zeile, Spalte oder 3×3-Block.", "err");
      return true;
    }
    return false;
  }

  function pruefeObFertig() {
    const brett = leseBrett();
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        if (brett[r][c] === 0 || hatKonfliktAn(brett, r, c)) {
          return false;
        }
      }
    }
    setStatus("Glückwunsch! Das Sudoku ist vollständig und fehlerfrei gelöst.", "ok");
    return true;
  }

  async function neuesSudoku() {
    const stufe = document.getElementById("stufe").value;
    setStatus("Erstelle neues Sudoku...", "");

    const res = await fetch("/api/neu?stufe=" + encodeURIComponent(stufe));
    const data = await res.json();

    musterLoesung = data.loesung;
    vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));

    document.querySelectorAll(".cell").forEach(inp => {
      const r = parseInt(inp.dataset.r, 10);
      const c = parseInt(inp.dataset.c, 10);
      const val = data.aufgabe[r][c];
      inp.classList.remove("given", "solved", "hinted", "conflict");

      if (val !== 0) {
        inp.value = String(val);
        inp.classList.add("given");
        vorgabeMaske[r][c] = true;
      } else {
        inp.value = "";
      }
    });

    setStatus("Neues Sudoku bereit. Du kannst direkt eintippen oder dir Hilfe holen.", "");
  }

  function eigenesSudokuStarten() {
    musterLoesung = null;
    vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));
    document.querySelectorAll(".cell").forEach(inp => {
      inp.value = "";
      inp.classList.remove("given", "solved", "hinted", "conflict");
    });
    setStatus("Trage dein eigenes Sudoku ein und klicke danach auf „Ganzes Sudoku lösen“.", "");
  }

  function leeren() {
    musterLoesung = null;
    vorgabeMaske = Array.from({ length: 9 }, () => Array(9).fill(false));
    document.querySelectorAll(".cell").forEach(inp => {
      inp.value = "";
      inp.classList.remove("given", "solved", "hinted", "conflict");
    });
    setStatus("Spielfeld geleert.", "");
  }

  async function sichereMusterLoesung() {
    if (musterLoesung) return musterLoesung;

    const brett = leseBrett();
    const res = await fetch("/api/loesen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ brett })
    });
    const data = await res.json();
    if (data.ok) {
      musterLoesung = data.loesung;
      return musterLoesung;
    }
    return null;
  }

  async function feldHilfe() {
    if (markiereKonflikte()) return;

    const loesung = await sichereMusterLoesung();
    if (!loesung) {
      setStatus("Für die aktuelle Eingabe konnte keine gültige Lösung gefunden werden.", "err");
      return;
    }

    const brett = leseBrett();
    const offeneFelder = [];

    document.querySelectorAll(".cell").forEach(inp => {
      const r = parseInt(inp.dataset.r, 10);
      const c = parseInt(inp.dataset.c, 10);
      const aktuell = parseInt(inp.value, 10);
      if (isNaN(aktuell) || aktuell !== loesung[r][c]) {
        offeneFelder.push({ inp, r, c, zahl: loesung[r][c] });
      }
    });

    if (offeneFelder.length === 0) {
      pruefeObFertig();
      return;
    }

    const zufallsFeld = offeneFelder[Math.floor(Math.random() * offeneFelder.length)];
    zufallsFeld.inp.value = String(zufallsFeld.zahl);
    zufallsFeld.inp.classList.remove("solved", "conflict");
    zufallsFeld.inp.classList.add("hinted");

    setStatus(`Hilfe: In Zeile ${zufallsFeld.r + 1}, Spalte ${zufallsFeld.c + 1} wurde die ${zufallsFeld.zahl} offenbart.`, "warn");
    pruefeObFertig();
  }

  function pruefeFortschritt() {
    if (markiereKonflikte()) return;
    if (pruefeObFertig()) return;
    setStatus("Bisher keine Regelkonflikte gefunden – weiter so!", "ok");
  }

  async function allesLoesen() {
    if (markiereKonflikte()) return;

    const brett = leseBrett();
    const hatZahlen = brett.some(zeile => zeile.some(z => z !== 0));
    if (!hatZahlen) {
      setStatus("Bitte gib zuerst Zahlen ein oder erstelle ein Sudoku.", "err");
      return;
    }

    setStatus("Berechne Lösung...", "");

    const res = await fetch("/api/loesen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ brett })
    });
    const data = await res.json();

    if (!data.ok) {
      setStatus(data.nachricht, "err");
      return;
    }

    musterLoesung = data.loesung;

    document.querySelectorAll(".cell").forEach(inp => {
      const r = parseInt(inp.dataset.r, 10);
      const c = parseInt(inp.dataset.c, 10);
      const vorher = parseInt(inp.value, 10);
      const geloest = data.loesung[r][c];

      inp.value = String(geloest);
      inp.classList.remove("solved", "conflict");
      if (!vorgabeMaske[r][c] && !inp.classList.contains("hinted") && vorher !== geloest) {
        inp.classList.add("solved");
      }
    });

    setStatus(data.nachricht, "ok");
  }

  baueFeld();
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

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Sudoku-Studio läuft unter: http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
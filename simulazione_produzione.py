import random
from collections import defaultdict
import matplotlib.pyplot as plt
import math
from typing import Dict, Tuple, List, Optional

# === Lista dei prodotti Velocity Engineering S.p.a ===
prodotti = [
    "Telaio auto in fibra di carbonio",
    "Sospensioni regolabili SR",
    "Ala posteriore AP"
]

# === Funzione: genera quantità del lotto (una volta sola) ===
def genera_quantita_lotto(seed: Optional[int] = None) -> Dict[str, int]:
    """
    Genera casualmente le quantità da produrre per ogni prodotto.
    Usa un RNG locale per evitare effetti collaterali.
    """
    rng = random.Random(seed) if seed is not None else random.Random()
    # I range li ho scelti tenendo conto della complessità dei prodotti:
    # Telai con meno pezzi e prodotti più lentamente, Ali prodotte di più e più velocemente
    q = {
        "Telaio auto in fibra di carbonio": rng.randint(10, 20),
        "Sospensioni regolabili SR": rng.randint(30, 60),
        "Ala posteriore AP": rng.randint(40, 70)
    }
    # Controllo base
    assert all(isinstance(v, int) and v >= 0 for v in q.values()), "Quantità non valide"
    return q

# === Funzione: genera tempi unitari fissi per lotto ===
def genera_tempi_unitari(seed: Optional[int] = None) -> Dict[str, int]:
    """
    Genera i tempi unitari (in minuti) per ogni prodotto. Ho scelto range ampi perchè nella realtà i tempi
    variano molto - soprattutto per prodotti come il telaio in fibra di carbonio
    """
    rng = random.Random(None if seed is None else seed + 1)
    t = {
        "Telaio auto in fibra di carbonio": rng.randint(240, 360),  # 4–6 ore
        "Sospensioni regolabili SR": rng.randint(60, 180),
        "Ala posteriore AP": rng.randint(30, 150)
    }
    # Controllo base
    assert all(v > 0 for v in t.values()), "Tempi unitari devono essere > 0"
    return t

# === Funzione: genera capacità giornaliere (vincoli) ===
def genera_capacita(seed: Optional[int] = None) -> Tuple[Dict[str, int], int]:
    """
    Qui imposto le capacità giornaliere. Non mi baso su dati reali 
    ma su proporzioni credibili (pochi telai, tante ali).
    La capacità totale deve essere almeno la più alta capacità specifica,
    altrimenti sarebbe fisicamente impossibile.
    """
    rng = random.Random(None if seed is None else seed + 2)
    cap_prod = {
        "Telaio auto in fibra di carbonio": rng.randint(2, 6),
        "Sospensioni regolabili SR": rng.randint(6, 10),
        "Ala posteriore AP": rng.randint(7, 10)
    }
    cap_tot = rng.randint(16, 25)  # vincolo complessivo 

    # Validazioni e coerenza
    assert all(v > 0 for v in cap_prod.values()), "Capacità per-prodotto deve essere > 0"
    assert cap_tot > 0, "Capacità totale deve essere > 0"
    assert cap_tot >= max(cap_prod.values()), \
        "Capacità totale < capacità massima di una linea: incoerente"
    return cap_prod, cap_tot

# === Simulazione fino all'intero completamento del lotto ===
def simula_lotto(
    quantita_lotto: Dict[str, int],
    tempi_unitari: Dict[str, int],
    cap_prod_giorno: Dict[str, int],
    cap_tot_giorno: int,
    giorno_ridotto: Optional[int] = None,
    fattore_efficienza: float = 0.6,
    seed: Optional[int] = None
) -> Tuple[int, Dict[str, Dict[str, int]], List[Tuple[int, Dict[str, Tuple[int, int, int]]]], int, List[float]]:
    """
    Simula la produzione fino a completamento del lotto.
    Questa è la parte più “viva” del modello: simulo ogni giorno di lavoro.
    L’idea è trattare ogni giorno come una micro-simulazione con le sue
    inefficienze e i suoi imprevisti (fattore casuale).
    """
    rng = random.Random(None if seed is None else seed + 3)
    # mi copio le quantità del lotto
    residui = quantita_lotto.copy()
    # Qui accumulo quante unità produco e quanto tempo spendo realmente
    produzione_totale = defaultdict(lambda: {"quantità": 0, "tempo_totale": 0})
    dettagli_giornalieri: List[Tuple[int, Dict[str, Tuple[int, int, int]]]] = []
    fattori_giornalieri: List[float] = []
    giorni = 0

    # Tempo teorico complessivo del lotto - quanto dovrebbe durare il tempo senza mai fermarsi
    tempo_teorico = sum(quantita_lotto[p] * tempi_unitari[p] for p in prodotti)

    while any(residui[p] > 0 for p in residui):
        giorni += 1

        # Fattore che rappresenta giornate buone o giornate storte
        fattore_giornaliero = rng.uniform(0.9, 1.0)

        # Se è il giorno ridotto, applico anche un malus extra
        if giorno_ridotto is not None and giorni == giorno_ridotto:
            fattore_giornaliero *= fattore_efficienza

        fattori_giornalieri.append(fattore_giornaliero)

        # Adatto la capacità alla giornata: nessuno è al 100% tutti i giorni
        cap_tot_eff = max(1, math.floor(cap_tot_giorno * fattore_giornaliero))

        # Capacità effettiva per prodotto (se ha residuo)
        cap_prod_eff = {
            p: (max(1, math.floor(cap_prod_giorno[p] * fattore_giornaliero)) if residui[p] > 0 else 0)
            for p in prodotti
        }

        capacita_rimanente = cap_tot_eff
        giorno_data: Dict[str, Tuple[int, int, int]] = {}
        totale_giorno = 0  # controllo se si produce qualcosa

        # Ordine casuale dei prodotti per non favore alcun prodotto
        ordine_prodotti = prodotti[:]
        rng.shuffle(ordine_prodotti)

        for p in ordine_prodotti:
            if residui[p] <= 0 or capacita_rimanente <= 0:
                continue

            q_oggi = min(residui[p], cap_prod_eff[p], capacita_rimanente)

            if q_oggi <= 0:
                continue

            residui[p] -= q_oggi
            capacita_rimanente -= q_oggi

            t_tot = q_oggi * tempi_unitari[p]

            produzione_totale[p]["quantità"] += q_oggi
            produzione_totale[p]["tempo_totale"] += t_tot
            giorno_data[p] = (q_oggi, tempi_unitari[p], t_tot)

            totale_giorno += q_oggi

        # Se il giorno è totalmente vuoto, non lo conteggio
        if totale_giorno > 0:
            dettagli_giornalieri.append((giorni, giorno_data))
        else:
            # non conta come giorno di produzione; rimuovo anche l'ultimo fattore per coerenza
            giorni -= 1
            fattori_giornalieri.pop()

    return giorni, produzione_totale, dettagli_giornalieri, tempo_teorico, fattori_giornalieri

# === Grafico riepilogativo ===
def crea_grafico(produzione: Dict[str, Dict[str, int]], seed: Optional[int], cap_tot_giorno: int):
    prods = list(produzione.keys())
    quantita = [produzione[p]["quantità"] for p in prods]
    tempi = [produzione[p]["tempo_totale"] for p in prods]

    x = range(len(prods))
    fig, ax1 = plt.subplots(figsize=(10, 6))

    ax1.bar([i - 0.2 for i in x], quantita, width=0.4, label="Quantità prodotta", color="skyblue")
    ax1.set_ylabel("Quantità (unità)")

    ax2 = ax1.twinx()
    ax2.bar([i + 0.2 for i in x], [t/60 for t in tempi], width=0.4, label="Tempo totale (ore)", color="orange")
    ax2.set_ylabel("Tempo (ore)")

    plt.xticks(list(x), prods, rotation=12, ha="right")
    plt.title(f"Produzione del lotto Velocità Engineering – Quantità vs Tempo (seed={seed}, cap_tot={cap_tot_giorno}/g)")
    fig.tight_layout()

    # Legenda combinata
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

    plt.savefig("lotto_velocity_engineering.png", dpi=150, bbox_inches="tight")
    plt.show()

# === Funzione di test automatico ===
def test_simulazione():
    """
    Test più rigorosi: verifica quantità finali e rispetto delle capacità EFFETTIVE
    (cioè dopo aver applicato il fattore di efficienza di quel giorno).
    """
    base_seed = 1
    q_lotto = genera_quantita_lotto(seed=base_seed)
    t_unit = genera_tempi_unitari(seed=base_seed)
    cap_prod, cap_tot = genera_capacita(seed=base_seed)

    giorni, produzione, dettagli, tempo_teo, fattori = simula_lotto(
        q_lotto, t_unit, cap_prod, cap_tot, seed=base_seed
    )

    # 1) Quantità finali
    for p in prodotti:
        assert produzione[p]["quantità"] == q_lotto[p], f"Errore su {p}"

    # 2) Rispetto capacità effettive giorno per giorno
    for (g, info), fatt in zip(dettagli, fattori):
        tot_giorno = sum(q for q, _, _ in info.values())
        cap_tot_eff = math.floor(cap_tot * fatt)
        assert tot_giorno <= max(1, cap_tot_eff), f"Superata capacità totale nel giorno {g}"

        for p in prodotti:
            q_p = info.get(p, (0, 0, 0))[0]
            cap_p_eff = math.floor(cap_prod[p] * fatt)
            if q_p > 0:
                assert q_p <= max(1, cap_p_eff), f"Superata capacità di {p} nel giorno {g}"

    print("✅ Test automatici superati!")

# === MAIN ===
if __name__ == "__main__":
    # Esegui i test PRIMA di tutto
    print("\n🔎 Avvio test automatico...")
    test_simulazione()
    print("✅ Tutti i test completati con successo!\n")

    seed = 42  # per avere risultati ripetibili (modifica o rimuovi se vuoi variabilità totale)

    q_lotto = genera_quantita_lotto(seed)
    tempi_unit = genera_tempi_unitari(seed)
    cap_prod_giorno, cap_tot_giorno = genera_capacita(seed)

    # Coerenza capacità (già verificata in genera_capacita, qui per chiarezza)
    assert cap_tot_giorno >= max(cap_prod_giorno.values()), "Capacità totale incoerente"

    # Esempio: giorno 3 a efficienza ridotta del 60%
    giorni, produzione_totale, dettagli, tempo_teorico, fattori = simula_lotto(
        q_lotto, tempi_unit, cap_prod_giorno, cap_tot_giorno,
        giorno_ridotto=3, fattore_efficienza=0.6, seed=seed
    )

    # Parametro di calendario per il makespan
    ORE_LAVORO_GIORNALIERE = 8  # ipotesi di turno di lavoro
    tempo_calendario_min = giorni * ORE_LAVORO_GIORNALIERE * 60

    # Output parametri
    print("\n⚙️ Parametri del lotto")
    for p in prodotti:
        print(f"- {p}: quantità da produrre = {q_lotto[p]} unità, tempo unitario = {tempi_unit[p]} min")
    print("\nCapacità giornaliere massime")
    for p, c in cap_prod_giorno.items():
        print(f"- {p}: {c} unità/giorno")
    print(f"Capacità complessiva giornaliera: {cap_tot_giorno} unità\n")

    # Riepilogo a completamento
    print("\n📦 RIEPILOGO PRODUZIONE COMPLETA")
    for p, d in produzione_totale.items():
        print(f"{p}: {d['quantità']} unità prodotte, tempo={d['tempo_totale']} minuti (~{d['tempo_totale']/60:.2f} ore)")
    print(f"\n⏱️ Tempo teorico complessivo (senza vincoli): {tempo_teorico} minuti (~{tempo_teorico/60:.2f} ore)")
    print(f"🗓️ Giorni necessari (con vincoli): {giorni}")
    print(f"⏳ Tempo complessivo di produzione (calendario): ~{tempo_calendario_min/60:.1f} ore "
          f"({giorni} giorni × {ORE_LAVORO_GIORNALIERE} h/g)")

    # Dettaglio per giorno
    for (g, info), fatt in zip(dettagli, fattori):
        print(f"\nGiorno {g} (efficienza ~ {fatt*100:.1f}%)")
        for p, (q, t_unit, t_tot) in info.items():
            if q > 0:
                print(f"  {p}: {q} unità × {t_unit} min = {t_tot} min")

    # Grafico finale
    crea_grafico(produzione_totale, seed=seed, cap_tot_giorno=cap_tot_giorno)












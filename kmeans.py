"""
Laboratorul 2 - Gruparea datelor pe baza similaritatii (algoritmul k-Means)

Citeste punctele generate in Laboratorul 1 (doar x si y, fara zona),
le grupeaza cu k-Means si afiseaza epoca de epoca cum se misca centroizii
si cum trec punctele de la un centroid la altul.
"""
import math
import random
import tkinter as tk
from tkinter import messagebox

FISIER = "puncte.txt"             

X_MIN, X_MAX = -300, 300          
Y_MIN, Y_MAX = -300, 300
LATIME = X_MAX - X_MIN             
INALTIME = Y_MAX - Y_MIN          

PAUZA_MS = 2000                   
EPOCI_STABILE = 2                  
EPS = 1e-6                       

CULORI = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
          "#42d4f4", "#f032e6", "#9a6324", "#808000", "#000075"]
GRI = "#b0b0b0"                    

def citeste_puncte(fisier):
    """Ia din fisier doar coordonatele x si y. Zona (coloana 3) e ignorata."""
    puncte = []
    with open(fisier) as f:
        for linie in f:
            valori = linie.split()
            if len(valori) >= 2:
                puncte.append((float(valori[0]), float(valori[1])))
    return puncte


def euclidiana(p, c):
    return math.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2)


def manhattan(p, c):
    return abs(p[0] - c[0]) + abs(p[1] - c[1])


def cosinus(p, c):
    """1 - cos(unghi): 0 = aceeasi directie (foarte similar), 2 = opuse."""
    produs = p[0] * c[0] + p[1] * c[1]
    norme = math.hypot(p[0], p[1]) * math.hypot(c[0], c[1])
    if norme == 0:
        return 1.0
    return 1 - produs / norme


DISTANTE = {"Euclidiana": euclidiana, "Manhattan": manhattan, "Cosinus": cosinus}


class KMeans:
    def __init__(self, puncte, k, distanta):
        self.puncte = puncte
        self.k = k
        self.distanta = distanta

        self.centroizi = [(random.uniform(X_MIN, X_MAX), random.uniform(Y_MIN, Y_MAX))
                          for _ in range(k)]
        self.traseu = [[c] for c in self.centroizi]  

        self.asignare = [None] * len(puncte)         
        self.epoca = 0
        self.E = None
        self.epoci_stabile = 0
        self.terminat = False

    def cel_mai_apropiat(self, p):
        """Indicele centroidului cel mai similar cu punctul p."""
        best = 0
        dmin = self.distanta(p, self.centroizi[0])
        for i in range(1, self.k):
            d = self.distanta(p, self.centroizi[i])
            if d < dmin:
                best, dmin = i, d
        return best

    def ruleaza_o_epoca(self):
        """O trecere prin tot fisierul: pasii 3, 4, 5 si verificarea de la pasul 6."""
        self.epoca += 1

        vechi = self.asignare
        noua = [self.cel_mai_apropiat(p) for p in self.puncte]
        mutate = [i for i in range(len(noua))
                  if vechi[i] is not None and vechi[i] != noua[i]]
        self.asignare = noua

        E = sum(self.distanta(p, self.centroizi[a]) for p, a in zip(self.puncte, noua))

        noi = []
        for i in range(self.k):
            grup = [p for p, a in zip(self.puncte, noua) if a == i]
            if grup:
                cx = sum(p[0] for p in grup) / len(grup)
                cy = sum(p[1] for p in grup) / len(grup)
                noi.append((cx, cy))
            else:
                noi.append(random.choice(self.puncte))

        deplasare = max(euclidiana(a, b) for a, b in zip(self.centroizi, noi))
        self.centroizi = noi
        for i in range(self.k):
            self.traseu[i].append(noi[i])

        if self.E is not None and abs(E - self.E) < EPS and deplasare < EPS:
            self.epoci_stabile += 1
        else:
            self.epoci_stabile = 0
        if self.epoci_stabile >= EPOCI_STABILE:
            self.terminat = True
        self.E = E

        return mutate, deplasare


def ecran(x, y):
    """Coordonate carteziene -> coordonate ecran (originea in centrul ferestrei)."""
    return x + LATIME / 2, INALTIME / 2 - y


def cartezian(px, py):
    """Coordonate ecran -> coordonate carteziene."""
    return px - LATIME / 2, INALTIME / 2 - py


def nuanta_deschisa(culoare, cat=0.75):
    """Amesteca culoarea cu alb: aceeasi culoare, dar mai deschisa."""
    r, g, b = int(culoare[1:3], 16), int(culoare[3:5], 16), int(culoare[5:7], 16)
    r, g, b = (int(v + (255 - v) * cat) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


class Aplicatie:
    def __init__(self, fereastra, puncte):
        self.fereastra = fereastra
        self.puncte = puncte
        self.km = None
        self.automat = False
        self.imagine_test = None

        fereastra.title("Laboratorul 2 - k-Means")

        bara = tk.Frame(fereastra)
        bara.pack(fill="x", padx=6, pady=4)

        tk.Label(bara, text="k:").pack(side="left")
        self.k = tk.Spinbox(bara, from_=2, to=10, width=3)
        self.k.delete(0, "end")
        self.k.insert(0, "3")
        self.k.pack(side="left", padx=(0, 8))

        tk.Label(bara, text="Distanta:").pack(side="left")
        self.tip_distanta = tk.StringVar(value="Euclidiana")
        tk.OptionMenu(bara, self.tip_distanta, *DISTANTE).pack(side="left", padx=(0, 8))

        tk.Button(bara, text="Centroizi noi", command=self.reset).pack(side="left", padx=2)
        tk.Button(bara, text="O epoca", command=self.o_epoca).pack(side="left", padx=2)
        self.buton_auto = tk.Button(bara, text="Ruleaza automat", command=self.porneste_opreste)
        self.buton_auto.pack(side="left", padx=2)
        tk.Button(bara, text="Testare", command=self.testare).pack(side="left", padx=2)

        self.info = tk.Label(fereastra, font=("Consolas", 10), anchor="w", justify="left")
        self.info.pack(fill="x", padx=6)

        self.canvas = tk.Canvas(fereastra, width=LATIME, height=INALTIME, bg="white")
        self.canvas.pack(padx=6, pady=6)
        self.canvas.create_line(0, INALTIME / 2, LATIME, INALTIME / 2, fill="#999999")
        self.canvas.create_line(LATIME / 2, 0, LATIME / 2, INALTIME, fill="#999999")

        self.id_puncte = []
        for x, y in puncte:
            ex, ey = ecran(x, y)
            self.id_puncte.append(self.canvas.create_oval(
                ex - 1.5, ey - 1.5, ex + 1.5, ey + 1.5, fill=GRI, outline=GRI))

        self.reset()

    def reset(self):
        self.opreste()
        k = int(self.k.get())
        self.km = KMeans(self.puncte, k, DISTANTE[self.tip_distanta.get()])
        self.sterge_test()
        for id_p, p in zip(self.id_puncte, self.puncte):
            self.seteaza_punct(id_p, p, 1.5)
            self.canvas.itemconfig(id_p, fill=GRI, outline=GRI, width=1)
        self.deseneaza_centroizi()
        self.seteaza_info("Centroizi pusi aleator. Apasa 'O epoca' sau 'Ruleaza automat'.")
        print(f"\n--- k = {k}, distanta {self.tip_distanta.get()}, centroizi initiali:")
        for i, c in enumerate(self.km.centroizi):
            print(f"    C{i}: ({c[0]:7.1f}, {c[1]:7.1f})")

    def o_epoca(self):
        if self.km.terminat:
            self.seteaza_info("Algoritmul s-a terminat. Apasa 'Centroizi noi' pentru o rulare noua.")
            return
        self.sterge_test()
        mutate, deplasare = self.km.ruleaza_o_epoca()

        for id_p, p, a in zip(self.id_puncte, self.puncte, self.km.asignare):
            c = CULORI[a]
            self.seteaza_punct(id_p, p, 1.5)
            self.canvas.itemconfig(id_p, fill=c, outline=c, width=1)
        for i in mutate:
            self.seteaza_punct(self.id_puncte[i], self.puncte[i], 3.5)
            self.canvas.itemconfig(self.id_puncte[i], outline="black", width=1)
            self.canvas.tag_raise(self.id_puncte[i])

        self.deseneaza_centroizi()

        dimensiuni = [self.km.asignare.count(i) for i in range(self.km.k)]
        text = (f"Epoca {self.km.epoca}   E = {self.km.E:,.1f}   "
                f"puncte mutate: {len(mutate)}   deplasare maxima centroid: {deplasare:.2f}\n"
                f"Puncte pe centroid: " +
                "  ".join(f"C{i}={n}" for i, n in enumerate(dimensiuni)))
        if self.km.terminat:
            text += f"\nGATA: nimic nu s-a mai schimbat {EPOCI_STABILE} epoci la rand."
            self.opreste()
        self.seteaza_info(text)
        print(f"Epoca {self.km.epoca:3d} | E = {self.km.E:12.2f} | mutate = {len(mutate):4d}"
              f" | deplasare = {deplasare:8.3f}")
        if self.km.terminat:
            print("Convergenta atinsa.")

    def porneste_opreste(self):
        if self.automat:
            self.opreste()
        else:
            self.automat = True
            self.buton_auto.config(text="Stop")
            self.pas_automat()

    def pas_automat(self):
        if not self.automat:
            return
        self.o_epoca()
        if self.automat and not self.km.terminat:
            self.fereastra.after(PAUZA_MS, self.pas_automat)

    def opreste(self):
        self.automat = False
        if hasattr(self, "buton_auto"):
            self.buton_auto.config(text="Ruleaza automat")

    def testare(self):
        self.opreste()
        pas = 2                                  
        w, h = LATIME // pas, INALTIME // pas
        deschise = [nuanta_deschisa(c) for c in CULORI]
        randuri = []
        for j in range(h):
            rand = []
            for i in range(w):
                x, y = cartezian(i * pas + pas / 2, j * pas + pas / 2)
                rand.append(deschise[self.km.cel_mai_apropiat((x, y))])
            randuri.append("{" + " ".join(rand) + "}")
        mica = tk.PhotoImage(width=w, height=h)
        mica.put(" ".join(randuri))
        self.imagine_test = mica.zoom(pas, pas)

        self.sterge_test()
        self.canvas.create_image(0, 0, anchor="nw", image=self.imagine_test, tags="test")
        self.canvas.tag_lower("test")

        for id_p, p in zip(self.id_puncte, self.puncte):
            c = CULORI[self.km.cel_mai_apropiat(p)]
            self.seteaza_punct(id_p, p, 1.5)
            self.canvas.itemconfig(id_p, fill=c, outline=c, width=1)
        self.deseneaza_centroizi()
        self.seteaza_info("Testare: fiecare zona a ecranului are culoarea "
                          "centroidului cel mai similar.")

    def seteaza_punct(self, id_p, p, raza):
        ex, ey = ecran(*p)
        self.canvas.coords(id_p, ex - raza, ey - raza, ex + raza, ey + raza)

    def sterge_test(self):
        self.canvas.delete("test")

    def deseneaza_centroizi(self):
        self.canvas.delete("centroid")
        for i, c in enumerate(self.km.centroizi):
            culoare = CULORI[i]
            traseu = [v for p in self.km.traseu[i] for v in ecran(*p)]
            if len(traseu) >= 4:
                self.canvas.create_line(*traseu, fill="black", width=1,
                                        dash=(3, 2), tags="centroid")
            ex, ey = ecran(*c)
            self.canvas.create_rectangle(ex - 7, ey - 7, ex + 7, ey + 7, fill=culoare,
                                         outline="black", width=2, tags="centroid")
            self.canvas.create_text(ex + 14, ey - 12, text=f"C{i}",
                                    font=("Arial", 10, "bold"), tags="centroid")

    def seteaza_info(self, text):
        self.info.config(text=text)


def main():
    try:
        puncte = citeste_puncte(FISIER)
    except FileNotFoundError:
        tk.Tk().withdraw()
        messagebox.showerror("Lipseste fisierul",
                             f"Nu gasesc '{FISIER}'. Ruleaza intai programul din Laboratorul 1.")
        return
    print(f"Am citit {len(puncte)} puncte din '{FISIER}'.")
    fereastra = tk.Tk()
    Aplicatie(fereastra, puncte)
    fereastra.mainloop()


if __name__ == "__main__":
    main()

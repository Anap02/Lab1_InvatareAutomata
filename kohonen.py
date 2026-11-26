
import math
import os
import tkinter as tk

FISIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "puncte.txt")

X_MIN, X_MAX = -300, 300           
Y_MIN, Y_MAX = -300, 300
LATIME = X_MAX - X_MIN             
INALTIME = Y_MAX - Y_MIN          

DIM = 10                          
N_IMPLICIT = 10                    
ALFA_0 = 0.6                       
VEC_0 = 6.1                       
ALFA_MINIM = 0.001                 
PAUZA_MS = 500                 

def citeste_puncte(fisier):
    puncte = []
    with open(fisier) as f:
        for linie in f:
            valori = linie.split()
            if len(valori) >= 2:
                puncte.append((float(valori[0]), float(valori[1])))
    return puncte


def distanta(p, w):
    return math.sqrt((p[0] - w[0]) ** 2 + (p[1] - w[1]) ** 2)


def ecran(x, y):
    return x + LATIME / 2, INALTIME / 2 - y


class Kohonen:
    def __init__(self, puncte, N):
        self.puncte = puncte
        self.N = N
        self.t = 0                
        self.terminat = False

        pas = LATIME / DIM                                   
        self.w = [[[X_MIN + pas / 2 + j * pas, Y_MAX - pas / 2 - i * pas]
                   for j in range(DIM)]
                  for i in range(DIM)]

    def alfa(self, t):
        return ALFA_0 * math.exp(-t / self.N)

    def vecinatate(self, t):
        return VEC_0 * math.exp(-t / self.N) + 1

    def invingator(self, x):
        m, n = 0, 0
        dmin = distanta(x, self.w[0][0])
        for i in range(DIM):
            for j in range(DIM):
                d = distanta(x, self.w[i][j])
                if d < dmin:
                    m, n, dmin = i, j, d
        return m, n

    def ruleaza_o_epoca(self):
        alfa = self.alfa(self.t)
        v = int(self.vecinatate(self.t))         
        vechi = [[w[:] for w in rand] for rand in self.w]
        castiguri = [[0] * DIM for _ in range(DIM)]

        for x in self.puncte:
            m, n = self.invingator(x)
            castiguri[m][n] += 1
            for i in range(max(0, m - v), min(DIM, m + v + 1)):
                for j in range(max(0, n - v), min(DIM, n + v + 1)):
                    w = self.w[i][j]
                    w[0] += alfa * (x[0] - w[0])
                    w[1] += alfa * (x[1] - w[1])

        deplasari = [distanta(self.w[i][j], vechi[i][j])
                     for i in range(DIM) for j in range(DIM)]
        rezultat = {"t": self.t, "alfa": alfa, "vecinatate": self.vecinatate(self.t), "v": v,
                    "deplasare_medie": sum(deplasari) / len(deplasari),
                    "deplasare_maxima": max(deplasari),
                    "castiguri": castiguri}

        self.t += 1
        if self.alfa(self.t) < ALFA_MINIM:
            self.terminat = True
        return rezultat


class Aplicatie:
    def __init__(self, fereastra, puncte):
        self.fereastra = fereastra
        self.puncte = puncte
        self.som = None
        self.automat = False
        self.programare = None
        self.castiguri = None

        fereastra.title("Laboratorul 3 - Retea Kohonen (SOM)")

        bara = tk.Frame(fereastra)
        bara.pack(pady=(6, 2))
        tk.Label(bara, text="N (epoci propuse):").pack(side="left")
        self.N = tk.Spinbox(bara, from_=1, to=100, width=4)
        self.N.delete(0, "end")
        self.N.insert(0, str(N_IMPLICIT))
        self.N.pack(side="left", padx=(0, 12))
        tk.Button(bara, text="Retea noua", width=12,
                  command=self.retea_noua).pack(side="left", padx=3)
        tk.Button(bara, text="O epoca", width=12,
                  command=self.o_epoca).pack(side="left", padx=3)
        self.buton_auto = tk.Button(bara, text="Ruleaza automat", width=15,
                                    command=self.automat_pauza)
        self.buton_auto.pack(side="left", padx=3)

        self.info = tk.Label(fereastra, font=("Consolas", 10), justify="left", anchor="w")
        self.info.pack(fill="x", padx=8)

        self.canvas = tk.Canvas(fereastra, width=LATIME, height=INALTIME, bg="white")
        self.canvas.pack(padx=6, pady=6)
        self.canvas.create_line(0, INALTIME / 2, LATIME, INALTIME / 2, fill="#cccccc")
        self.canvas.create_line(LATIME / 2, 0, LATIME / 2, INALTIME, fill="#cccccc")

        for x, y in puncte:
            ex, ey = ecran(x, y)
            self.canvas.create_oval(ex - 1.2, ey - 1.2, ex + 1.2, ey + 1.2,
                                    fill="#9db8d9", outline="#9db8d9")

        self.retea_noua()

    def deseneaza_retea(self):
        self.canvas.delete("retea")
        w = self.som.w
        for i in range(DIM):
            for j in range(DIM):
                if i + 1 < DIM:                   
                    self.canvas.create_line(*ecran(*w[i][j]), *ecran(*w[i + 1][j]),
                                            fill="#444444", tags="retea")
                if j + 1 < DIM:                   
                    self.canvas.create_line(*ecran(*w[i][j]), *ecran(*w[i][j + 1]),
                                            fill="#444444", tags="retea")
        for i in range(DIM):
            for j in range(DIM):
                ex, ey = ecran(*w[i][j])
                activ = self.castiguri is None or self.castiguri[i][j] > 0
                culoare = "#d62728" if activ else "white"
                self.canvas.create_oval(ex - 4, ey - 4, ex + 4, ey + 4, fill=culoare,
                                        outline="black", tags="retea")

    def scrie(self, text):
        self.info.config(text=text)

    def retea_noua(self):
        self.opreste_automat()
        N = max(1, int(self.N.get()))
        self.som = Kohonen(self.puncte, N)
        self.castiguri = None
        self.deseneaza_retea()
        self.buton_auto.config(text="Ruleaza automat")
        self.scrie(f"Retea 10x10 asezata uniform pe tot spatiul. N = {N}.\n"
                   f"La epoca 0: alfa = {self.som.alfa(0):.4f}, "
                   f"vecinatate = {self.som.vecinatate(0):.2f}\n"
                   f"Apasa 'O epoca' sau 'Ruleaza automat'.")
        print(f"\n--- Retea noua, N = {N}")

    def o_epoca(self):
        if self.som.terminat:
            self.scrie(self.info.cget("text").split("\nGATA")[0] +
                       "\nGATA: reteaua a invatat. Apasa 'Retea noua' pentru o rulare noua.")
            return
        r = self.som.ruleaza_o_epoca()
        self.castiguri = r["castiguri"]
        self.deseneaza_retea()

        activi = sum(1 for rand in self.castiguri for c in rand if c > 0)
        text = (f"Epoca t = {r['t']}   alfa(t) = {r['alfa']:.4f}   "
                f"Vecinatate(t) = {r['vecinatate']:.2f} -> v = {r['v']}\n"
                f"Deplasare neuroni: medie {r['deplasare_medie']:.2f}, "
                f"maxima {r['deplasare_maxima']:.2f} pixeli   "
                f"Neuroni care au castigat puncte: {activi}/100")
        print(f"t = {r['t']:3d} | alfa = {r['alfa']:.4f} | v = {r['v']} | "
              f"deplasare medie = {r['deplasare_medie']:8.3f} | activi = {activi}")
        if self.som.terminat:
            text += (f"\nGATA: alfa a ajuns sub {ALFA_MINIM} "
                     f"(alfa({self.som.t}) = {self.som.alfa(self.som.t):.5f}). Reteaua a invatat.")
            print("Invatare terminata.")
            self.opreste_automat()
            self.buton_auto.config(text="Ruleaza automat")
        self.scrie(text)

    def automat_pauza(self):
        if self.automat:
            self.opreste_automat()
            self.buton_auto.config(text="Continua")
            self.scrie(self.info.cget("text") + "\nPAUZA")
        else:
            if self.som.terminat:
                self.o_epoca()
                return
            self.automat = True
            self.buton_auto.config(text="Pauza")
            self.pas_automat()

    def pas_automat(self):
        self.programare = None
        if not self.automat:
            return
        self.o_epoca()
        if self.automat and not self.som.terminat:
            self.programare = self.fereastra.after(PAUZA_MS, self.pas_automat)

    def opreste_automat(self):
        self.automat = False
        if self.programare:
            self.fereastra.after_cancel(self.programare)
            self.programare = None


def main():
    puncte = citeste_puncte(FISIER)
    print(f"Am citit {len(puncte)} puncte din '{FISIER}'.")
    fereastra = tk.Tk()
    Aplicatie(fereastra, puncte)
    fereastra.mainloop()


if __name__ == "__main__":
    main()

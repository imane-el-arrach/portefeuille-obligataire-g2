"""Graphiques Quant/Data, a partir des calculs de verif_quant.py."""
import contextlib, io
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

with contextlib.redirect_stdout(io.StringIO()):   # evite de reafficher les tableaux
    import verif_quant as v

dossier = Path(__file__).resolve().parents[1] / "docs" / "quant" / "figures"
dossier.mkdir(parents=True, exist_ok=True)
mat = [1, 2, 3, 4, 5]

def enregistrer(nom, titre, xlabel, ylabel):
    plt.title(titre)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(dossier / nom, dpi=150)
    plt.close()
    print("Cree :", dossier / nom)

# 1. Courbes des taux
plt.plot(mat, [r[4] for r in v.rows], "o-", label="YTM")
plt.plot(mat, [v.z[t] * 100 for t in mat], "s-", label="Zéro-coupon")
plt.plot(mat, [v.fwd[t] * 100 for t in mat], "^-", label="Forward 1 an")
plt.xticks(mat)
enregistrer("courbes_taux.png", "Courbes des taux", "Maturité (années)", "Taux (%)")

# 2. Relation prix / rendement (OBL-5A)
nom, T, c, P = v.OBL[-1]
y = np.linspace(0.01, 0.07, 100)
plt.plot(y * 100, [v.prix(t, c, T) for t in y], label=nom)
plt.plot(v.rows[-1][4], P, "ro", label="Prix observé")
enregistrer("prix_rendement.png", "Relation prix / rendement", "Rendement (%)", "Prix")

# 3. Extrapolation a 6 et 7 ans
x = np.linspace(1, 7, 100)
plt.plot(mat, v.Z, "ko", label="Taux zéro-coupon")
plt.plot(x, np.polyval(v.p2, x), label="Polynôme degré 2")
if hasattr(v, "cs"):
     plt.plot(x, v.cs(x), "--", label="Spline cubique")
plt.axvline(5, color="gray", linestyle=":")
enregistrer("extrapolation.png", "Extrapolation de la courbe", "Maturité (années)", "Taux (%)")
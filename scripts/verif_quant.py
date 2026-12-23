"""Verification independante Quant/Data (Zineb) - S6. Taux en DECIMAL ici."""
import numpy as np

N = 100.0
OBL = [("OBL-1A", 1, 2.0, 99.5), ("OBL-2A", 2, 2.5, 99.0), ("OBL-3A", 3, 3.0, 98.8),
       ("OBL-4A", 4, 3.3, 98.5), ("OBL-5A", 5, 3.5, 98.0)]   # (nom, T, coupon %, prix)

def prix(y, c, T):
    t = np.arange(1, T + 1)
    return (c / (1 + y) ** t).sum() + N / (1 + y) ** T

def ytm(P, c, T):                      # bissection independante
    a, b = 0.0, 1.0
    for _ in range(200):
        m = (a + b) / 2
        a, b = (m, b) if prix(m, c, T) > P else (a, m)
    return (a + b) / 2

rows = []
for nom, T, c, P in OBL:
    y = ytm(P, c, T)
    t = np.arange(1, T + 1)
    cf = np.full(T, c); cf[-1] += N
    pv = cf / (1 + y) ** t
    dmac = (t * pv).sum() / P
    conv = (t * (t + 1) * cf / (1 + y) ** (t + 2)).sum() / P
    rows.append((nom, T, c, P, y * 100, dmac, dmac / (1 + y), conv))

print("%-7s %2s %5s %6s %8s %7s %7s %7s" % ("Oblig", "T", "Cpn%", "Prix", "YTM%", "DMac", "DMod", "Conv"))
for r in rows:
    print("%-7s %2d %5.2f %6.2f %8.4f %7.4f %7.4f %7.2f" % r)

# bootstrap
z = {}
for nom, T, c, P in OBL:
    pv = sum(c / (1 + z[i]) ** i for i in range(1, T))
    z[T] = ((c + N) / (P - pv)) ** (1 / T) - 1
df = {T: 1 / (1 + z[T]) ** T for T in z}
fwd = {1: z[1]}
for T in range(2, 6):
    fwd[T] = df[T - 1] / df[T] - 1
print("\nT  ZC%      DF       Forward%")
for T in range(1, 6):
    print("%d  %.4f  %.5f  %.4f" % (T, z[T] * 100, df[T], fwd[T] * 100))

# reprice
err = max(abs(sum(c / (1 + z[t]) ** t for t in range(1, T + 1)) + N / (1 + z[T]) ** T - P)
          for _, T, c, P in OBL)
print("\nErreur max de reprix :", err)

# portefeuille
tot = sum(r[3] for r in rows)
dm = sum(r[3] * r[5] for r in rows) / tot
print("Valeur totale %.1f | D Mac ptf %.4f | D mod ptf %.4f" % (tot, dm, sum(r[3]*r[6] for r in rows)/tot))

# extrapolation de controle : polynome degre 2 sur les taux ZC observes
T = np.array([1, 2, 3, 4, 5]); Z = np.array([z[t] * 100 for t in T])
p2 = np.polyfit(T, Z, 2)
print("\nControle polynome deg 2 -> 6 ans : %.4f%% | 7 ans : %.4f%%" % (np.polyval(p2, 6), np.polyval(p2, 7)))
try:
    from scipy.interpolate import CubicSpline
    cs = CubicSpline(T, Z)
    print("CubicSpline extrapole -> 6 ans : %.4f%% | 7 ans : %.4f%%" % (cs(6), cs(7)))
except ImportError:
    pass

# Contrat des fonctions Python (src/pricing.py)

Unités : taux en %, maturités en années, montants en monnaie.

## analyser_obligation(nominal, taux_coupon_pct, maturite, prix_marche)
Renvoie {"ytm" (%), "duration" (années), "duration_modifiee", "convexite"}.

## analyser_portefeuille(obligations)
Entrée : liste de dicts {"nominal", "taux_coupon_pct", "maturite", "prix_marche", "quantite" (optionnel)}.
Renvoie {"valeur_totale", "duration", "duration_modifiee"}.

## courbe_zero_coupon(obligations)
Entrée : liste de dicts (une obligation par maturité 1..n, même nominal).
Renvoie une liste de {"maturite", "taux_zc" (%), "facteur_actualisation", "taux_forward" (%)}.

## Cas de test commun
OBL-1A à OBL-5A (voir data/). Attendu : valeur 493,8 ; Macaulay 2,8672 ; modifiée 2,7689.
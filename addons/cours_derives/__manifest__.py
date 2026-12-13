{
    "name": "Cours - Produits derives",
    "version": "17.0.1.3.0",
    "summary": "Forwards, options vanille, portefeuille et obligations (Chapitre 2 + Projet 2)",
    "depends": ["base", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "views/derives_views.xml",
        "views/obligation_views.xml",
        "views/portefeuille_views.xml",
        "data/cron_alerte.xml",
    ],
    "demo": [
        "data/demo.xml",
        "data/obligation_demo.xml",
    ],
    "application": True,
    "license": "LGPL-3",
}

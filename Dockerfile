# Image Odoo 17 + bibliothèques Python utilisées par src/ (numpy pour pricing.py, scipy pour la courbe IA)
FROM odoo:17.0
USER root
# Le 2e essai couvre les images Debian récentes qui protègent le Python système (PEP 668)
RUN pip3 install --no-cache-dir numpy scipy || pip3 install --no-cache-dir --break-system-packages numpy scipy
USER odoo

# Image Odoo 17 + bibliothèques Python utilisées par src/ (pricing.py a besoin de numpy)
FROM odoo:17.0
USER root
# Le 2e essai couvre les images Debian récentes qui protègent le Python système (PEP 668)
RUN pip3 install --no-cache-dir numpy || pip3 install --no-cache-dir --break-system-packages numpy
USER odoo
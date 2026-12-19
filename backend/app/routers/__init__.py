"""Router paketi.

Bu klasöre konan ve modül düzeyinde ``router`` adlı bir ``APIRouter`` tanımlayan
her dosya ``app.main.routerlari_bul`` tarafından kendiliğinden bulunur ve
``/api/v1`` altına eklenir. ``main.py``'ye dokunmaya gerek yoktur. Her router
kendi önekini taşır, örneğin ``APIRouter(prefix="/hesap")``.
"""

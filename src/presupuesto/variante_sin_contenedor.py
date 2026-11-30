from presupuesto_alcance import funcionalidades, informe

# En esta ficha el contenedor es el RNF-05
sin_contenedor = [f for f in funcionalidades if f["id"] != "RNF-05"]
informe(sin_contenedor)

"""Levanta la API en el puerto 5000 con una base SQLite temporal, solo para pruebas."""
import os, sys, pathlib, tempfile
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "api" / "tests"), str(RAIZ / "api")]
import shim
import app as a
a.config.ADMIN_DOCUMENTO = "1000000001"
a.config.ADMIN_PASSWORD = "adminclave1"
a.obtener_conexion = shim.preparar(os.path.join(tempfile.gettempdir(), "ruta_salud_pruebas.db"))
a.app.run(port=5000)

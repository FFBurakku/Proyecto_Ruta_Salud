# Registro de calidad del proyecto

Formatos del Proceso Personal de Software (PSP) para llevar durante el desarrollo.

## Registro de tiempo

| Fecha | Fase | Inicio | Fin | Minutos | Actividad |
|-------|------|--------|-----|---------|-----------|
|       |      |        |     |         |           |

## Registro de defectos

| ID | Fecha | Tipo | Fase de inyección | Fase de remoción | Minutos | Causa raíz y solución |
|----|-------|------|-------------------|------------------|---------|-----------------------|
|    |       |      |                   |                  |         |                       |

## Definición de terminado (cada cambio)

- [ ] Pasan las pruebas de la API (`cd api && python -m pytest`).
- [ ] Pasan las pruebas de interfaz (`python pruebas/suite_e2e.py`).
- [ ] Se actualizó el manual afectado (técnico o de usuario).
- [ ] Se anotó el cambio en la bitácora y, si hubo un error, en el registro de defectos.

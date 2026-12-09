"""Pruebas de interfaz, seguridad y carga de Ruta de la Salud.

Uso: pip install playwright && playwright install chromium
     python pruebas/suite_e2e.py
Levanta la API con una base SQLite de pruebas y la página en local, ejecuta los
casos y guarda el resultado en pruebas/resultados.json.
"""
import subprocess,time,json,urllib.request,urllib.error,statistics,sys,os,pathlib,concurrent.futures as cf
AQUI=pathlib.Path(__file__).resolve().parent
RAIZ=AQUI.parent
from playwright.sync_api import sync_playwright
API="http://127.0.0.1:5000"; WEB="http://127.0.0.1:8000/"
api=subprocess.Popen([sys.executable,str(AQUI/"servir_api_pruebas.py")],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
web=subprocess.Popen([sys.executable,"-m","http.server","8000","-d",str(RAIZ/"web"),"--bind","127.0.0.1"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(2.5)
R=[]
def rec(id,desc,ok,det=""): R.append(dict(id=id,desc=desc,ok=bool(ok),det=str(det))); print(("OK  " if ok else "FAIL"),id,desc,det)
def call(m,path,body=None,tok=None):
    d=json.dumps(body).encode() if body is not None else None
    rq=urllib.request.Request(API+path,data=d,method=m,headers={"Content-Type":"application/json",**({"Authorization":"Bearer "+tok} if tok else {})})
    t=time.perf_counter()
    try:
        r=urllib.request.urlopen(rq,timeout=20); b=r.read(); c=r.status
    except urllib.error.HTTPError as e: b=e.read(); c=e.code
    return c,b,(time.perf_counter()-t)*1000
try:
    c,b,_=call("GET","/api/salud"); rec("API-01","Estado de la API",c==200,c)
    c,b,_=call("POST","/api/login",{"username":"1000000001","password":"adminclave1"}); tok=json.loads(b)["token"]; rec("API-02","Login administrador",c==200 and json.loads(b)["rol"]=="admin",c)
    c,b,_=call("POST","/api/login",{"username":"1000000001","password":"mala"}); rec("API-03","Login con clave errada",c==401,c)
    c,b,_=call("GET","/api/agendamientos"); rec("API-04","Consulta sin token",c==401,c)
    c,b,_=call("POST","/api/usuarios",{"username":"1098765432","password":"clave123","rol":"usuario"},tok); rec("API-05","Admin crea usuario",c in(200,201),c)
    c,b,_=call("POST","/api/login",{"username":"1098765432","password":"clave123"}); utok=json.loads(b)["token"]
    c,b,_=call("GET","/api/usuarios",tok=utok); rec("API-06","Usuario normal no lista usuarios",c==403,c)
    ag=dict(tipo_documento="CC",documento="1000000099",nombre="Paciente",apellidos="Prueba",edad=30,origen="01. USS Simon Bolivar",destino="03. USS Engativa",fecha="2026-12-10",hora="08:00",motivo="Control")
    c,b,_=call("POST","/api/agendamientos",ag,utok); rec("API-07","Crear agendamiento válido",c in(200,201),f"{c} {b[:80]}")
    c,b,_=call("POST","/api/agendamientos",{**ag,"edad":500},utok); rec("API-08","Rechaza edad fuera de rango",c==400,c)
    c,b,_=call("POST","/api/agendamientos",{**ag,"nombre":"<script>alert(1)</script>"},utok); rec("API-09","Entrada con script no rompe la API (se guarda como texto)",c in(200,201,400),c)
    c,b,_=call("GET","/api/agendamientos/csv",tok=utok); rec("API-10","Descarga CSV agendamientos",c==200 and b[:3]==b"\xef\xbb\xbf",f"{c} BOM={b[:3]==b'\xef\xbb\xbf'}")
    c,b,_=call("POST","/api/agendamientos",{**ag,"nombre":"=cmd|calc"},utok); c2,b2,_=call("GET","/api/agendamientos/csv",tok=utok); rec("API-11","CSV neutraliza fórmulas",b"'=cmd" in b2 or b"=cmd" not in b2.replace(b"'=cmd",b""),"")
    # SQL injection
    c,b,_=call("POST","/api/login",{"username":"' OR '1'='1","password":"x"}); rec("SEG-01","Inyección SQL en login",c in(400,401),c)
    c,b,_=call("GET","/api/agendamientos",tok=tok+"x"); rec("SEG-02","Token alterado rechazado",c==401,c)
    # rendimiento
    lat=[call("GET","/api/agendamientos",tok=utok)[2] for _ in range(100)]
    rec("RND-01","100 consultas secuenciales: media ms",statistics.mean(lat)<500,f"media={statistics.mean(lat):.1f} p95={sorted(lat)[94]:.1f} max={max(lat):.1f}")
    def one(_): return call("GET","/api/agendamientos",tok=utok)
    t=time.perf_counter()
    with cf.ThreadPoolExecutor(20) as ex: res=list(ex.map(one,range(200)))
    tt=time.perf_counter()-t; okc=sum(1 for r in res if r[0]==200)
    rec("RND-02","200 peticiones con 20 usuarios simultáneos",okc==200,f"{okc}/200 ok en {tt:.2f}s, {200/tt:.0f} peticiones/s, media {statistics.mean(r[2] for r in res):.0f} ms")
    def wr(i): return call("POST","/api/agendamientos",{**ag,"documento":f"20000{i:05d}"},utok)[0]
    with cf.ThreadPoolExecutor(10) as ex: wc=list(ex.map(wr,range(50)))
    rec("RND-03","50 escrituras simultáneas (10 hilos)",sum(1 for x in wc if x in(200,201))>=45,f"{sum(1 for x in wc if x in(200,201))}/50 ok")
    # UI
    with sync_playwright() as p:
        br=p.chromium.launch(); ctx=br.new_context(accept_downloads=True); pg=ctx.new_page(); errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e))); pg.on("dialog",lambda d:d.accept())
        t=time.perf_counter(); pg.goto(WEB+"01_Login.html"); load=(time.perf_counter()-t)*1000
        rec("UI-01","Carga de la pantalla de login (ms)",load<3000,f"{load:.0f} ms")
        pg.fill("#documento","1098765432"); pg.fill("#password","mala"); pg.click("button[type=submit]"); pg.wait_for_timeout(800)
        rec("UI-02","Login con clave errada no avanza",pg.url.endswith("01_Login.html"),pg.url[-20:])
        pg.fill("#password","clave123"); pg.click("button[type=submit]"); pg.wait_for_url("**/02_menu.html",timeout=5000); rec("UI-03","Login correcto abre el menú",True)
        rec("UI-04","Usuario normal no ve Administrar usuarios",not pg.is_visible("text=ADMINISTRAR USUARIOS"))
        pg.goto(WEB+"03_agendamiento.html"); pg.click("button:has-text('Guardar')"); pg.wait_for_timeout(300)
        rec("UI-05","Agendamiento vacío muestra aviso",pg.inner_text("#mensaje").strip()!="",pg.inner_text("#mensaje")[:50])
        pg.select_option("#tipoDocumento","CC"); pg.fill("#documento","1012345678"); pg.fill("#nombre","Ana"); pg.fill("#apellidos","Gómez"); pg.fill("#edad","41"); pg.fill("#fecha","2026-12-15")
        pg.select_option("#origen",index=1); pg.select_option("#destino",index=2); pg.fill("#hora","09:30"); pg.fill("#motivo","Control")
        pg.click("button:has-text('Guardar')"); pg.wait_for_selector("#mensaje:has-text('correctamente')",timeout=5000); rec("UI-06","Registrar agendamiento por la interfaz",True,pg.inner_text("#mensaje"))
        pg.goto(WEB+"04_traslado.html"); pg.select_option("#tipoDocumentoT","CC"); pg.fill("#documentoT","1012345678"); pg.fill("#nombreT","Ana"); pg.fill("#apellidosT","Gómez"); pg.fill("#fechaT","2026-12-15"); pg.fill("#horaOrigen","08:00"); pg.fill("#horaLlegada","09:00"); pg.fill("#placa","abc123")
        pg.select_option("#origenT",index=1); pg.select_option("#destinoT",index=2); pg.click("button:has-text('Guardar')"); pg.wait_for_selector("#mensajeT:has-text('correctamente')",timeout=5000); rec("UI-07","Registrar traslado por la interfaz",True,pg.inner_text("#mensajeT"))
        pg.goto(WEB+"05_consulta_agendamiento.html"); pg.wait_for_selector("#tablaAgendamientos td"); rec("UI-08","Consulta de agendamientos muestra el registro",pg.is_visible("#tablaAgendamientos td:has-text('1012345678')"))
        rec("UI-08b","Dato con <script> se muestra como texto, sin ejecutarse","<script>alert(1)</script>" in pg.inner_text("#tablaAgendamientos") and "<script>" not in pg.inner_html("#tablaAgendamientos") and not errs,errs)
        pg.goto(WEB+"06_consulta_traslado.html"); pg.wait_for_selector("#tablaTraslados td"); rec("UI-09","Consulta de traslados con placa en mayúsculas",pg.is_visible("#tablaTraslados td:has-text('ABC123')"))
        pg.goto(WEB+"07_descarga.html"); btns=pg.locator("a.boton"); n=btns.count(); got=[]
        for i in range(n):
            try:
                with pg.expect_download(timeout=4000) as d: btns.nth(i).click()
                got.append(d.value.suggested_filename)
            except Exception: pass
        rec("UI-10","Descargas de CSV desde la interfaz",len(got)>=2,got)
        pg.goto(WEB+"08_usuarios.html"); pg.wait_for_timeout(600); rec("UI-11","Usuario normal es sacado de Administrar usuarios",pg.url.endswith("02_menu.html"),pg.url[-16:])
        pg.click(".cerrar-sesion"); pg.wait_for_timeout(400); pg.goto(WEB+"03_agendamiento.html"); pg.wait_for_timeout(600)
        rec("UI-12","Tras cerrar sesión no se puede abrir el formulario",pg.url.endswith("01_Login.html"),pg.url[-18:])
        # móvil
        m=br.new_context(viewport={"width":375,"height":667}); mp=m.new_page(); mp.goto(WEB+"01_Login.html")
        ov=mp.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth")
        rec("UI-13","Vista de celular (375 px): sin desbordamiento horizontal",not ov,"hay desbordamiento" if ov else "sin desbordamiento")
        rec("UI-14","Errores de JavaScript durante la sesión",len(errs)==0,errs)
        br.close()
finally:
    api.terminate(); web.terminate()
json.dump(R,open(AQUI/"resultados.json","w"),ensure_ascii=False,indent=1)
print(sum(r["ok"] for r in R),"/",len(R))

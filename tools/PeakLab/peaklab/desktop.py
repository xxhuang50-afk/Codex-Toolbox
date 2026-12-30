"""Local desktop controller shared by the Windows and macOS distributions."""
import json
import os
import socket
import sys
import threading
import time
import traceback
from pathlib import Path
from http.client import HTTPConnection

from . import __version__

HOST = "127.0.0.1"


def reserve_socket(preferred=8765):
    """Keep the bound socket through startup, including when the usual port is busy."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        try:
            sock.bind((HOST, preferred))
        except OSError:
            sock.bind((HOST, 0))
        return sock
    except BaseException:
        sock.close()
        raise


class LocalService:
    def __init__(self, preferred=8765):
        self.socket = reserve_socket(preferred)
        self.url = f"http://{HOST}:{self.socket.getsockname()[1]}"
        self.server = None
        self.error = ""
        self.worker = threading.Thread(target=self.run, name="PeakLab", daemon=True)

    def run(self):
        try:
            import uvicorn
            from starlette.middleware.trustedhost import TrustedHostMiddleware
            from starlette.responses import PlainTextResponse
            from .server import app

            async def local_only(scope, receive, send):
                # Block cross-site POSTs to the desktop API. Do not change hosted mode.
                if scope["type"] == "http" and scope["method"] == "POST":
                    origin = dict(scope["headers"]).get(b"origin")
                    if origin is not None and origin != self.url.encode("ascii"):
                        await PlainTextResponse("Invalid origin", 403)(scope, receive, send)
                        return
                await app(scope, receive, send)

            protected = TrustedHostMiddleware(local_only, allowed_hosts=[HOST])
            config = uvicorn.Config(protected, log_config=None, access_log=False, loop="asyncio",
                                    http="h11", ws="none", lifespan="off", proxy_headers=False,
                                    timeout_graceful_shutdown=3)
            self.server = uvicorn.Server(config)
            self.server.run(sockets=[self.socket])
        except BaseException:
            self.error = traceback.format_exc()
        finally:
            self.socket.close()

    @property
    def ready(self):
        return bool(self.server and self.server.started and self.worker.is_alive())

    def close(self):
        if self.server:
            self.server.should_exit = True
        if self.worker.ident is not None:
            self.worker.join(timeout=5)
        if not self.worker.is_alive():
            self.socket.close()


def check_bundle(service):
    """Exercise the packaged web app over a real loopback socket, without external requests."""
    def request(path, data=None, headers=None, expected=200):
        print("Check", path, flush=True)
        body = data if isinstance(data, bytes) else json.dumps(data).encode() if data is not None else None
        client = HTTPConnection(HOST, service.socket.getsockname()[1], timeout=60)
        try:
            client.request("POST" if data is not None else "GET", path, body=body,
                           headers={"Content-Type": "application/json", **(headers or {})})
            response = client.getresponse()
            payload = response.read()
            if response.status != expected:
                raise RuntimeError(f"{path} returned {response.status}: {payload[:250]!r}")
            return payload
        finally:
            client.close()

    def check(ok, label):
        if not ok:
            raise RuntimeError(label)

    for route in ("/", "/static/studio.js", "/static/guide.html"):
        check(len(request(route)) > 500, route)
    config = json.loads(request("/api/config"))
    check(config["version"] == __version__, "version")
    request("/api/analyze", {}, {"Origin": "https://example.com"}, expected=403)
    demo = json.loads(request("/api/example?name=Si_Powder_XRD.csv"))
    job = {k: demo[k] for k in ("data", "settings")}
    result = json.loads(request("/api/analyze", job, {"Origin": service.url}))
    check(abs(result["summary"]["a"] - 5.431) < .002, "Si lattice")
    excel = json.loads(request("/api/studio-example?name=Materials_demo.xlsx"))
    check(len(excel["files"]) == 2, "Excel")
    image = json.loads(request("/api/studio-example?name=Raman_trace.png"))
    check(image["files"][0]["image"], "PNG import")
    panel = {"data": excel["files"][0]["data"], "kind": "pca", "ys": [1, 2, 3]}
    for fmt, magic in (("svg", b"<svg"), ("pdf", b"%PDF"), ("png", b"PNG")):
        raw = request("/api/plate", {"panels": [job, panel], "columns": 2,
                                     "design": {"dpi": 300}, "fmt": fmt})
        check(magic in raw[:1024] and len(raw) > 2000, fmt)
    import base64, hashlib
    for route in ['/static/research.html','/static/research.js','/static/research.css','/static/crystal.js','/static/evidence.js','/static/trace.js','/static/knowledge.js']:
        check(len(request(route))>1000,route)
    def source(raw,kind):
        return dict(kind=kind,filename='selftest.json',raw=base64.b64encode(raw).decode(),
                    sha256=hashlib.sha256(raw).hexdigest(),sample='selftest',experiment='synthetic')
    raw_cif=b"""data_check
_cell_length_a 4
_cell_length_b 4
_cell_length_c 4
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_name_H-M_alt 'F m -3 m'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Cu1 Cu 0 0 0
"""
    sha=hashlib.sha256(raw_cif).hexdigest()
    film=dict(cif=dict(name='fcc.cif',raw=base64.b64encode(raw_cif).decode(),sha256=sha))
    substrate=dict(cell=[6,6,6,90,90,90])
    crystal=source(json.dumps(dict(film=film,substrate=substrate,search_limit=5)).encode(),'Crystal')
    items=[dict(key='s1',source=crystal)]
    figure=dict(key='f1',keys=['s1'],caption='Interface',dpi=300)
    data=json.loads(request('/api/research/figure',dict(figure=figure,items=items),{'Origin':service.url}))
    record=data['records']['s1']
    origin=record['sources']['film']
    check(origin['atoms']==4 and origin['sha256']==sha, 'CIF source and equivalent atoms')
    check(record['results']['film']['symmetry']['number']==225,'spglib')
    best=record['results']['periods'][0]
    check((best['m'],best['n'])==(3,2) and abs(best['fx_pct'])<1e-10,'period search')
    three=[dict(key=k,source=crystal) for k in ('a','b','c')]
    trial=dict(key='p',keys=['a','b','c'],height=158,caption='Lead',editable=True,dpi=300)
    plate=json.loads(request('/api/research/figure',dict(figure=trial,items=three)))
    check(plate['layout']['arrangement']=='lead' and len(plate['layout']['rects'])==3,'three panel preview')
    refs=json.loads(request('/api/research/references',dict(text='[{"id":"r","title":"Control"}]',bibliography='')))
    check(len(refs["added"])==1,"CSL")
    import math
    rows=["deg,counts"]
    for i in range(401):
        x=34+i*.005
        rows.append(f"{x},{14+310*math.exp(-.5*((x-35)/.08)**2)}")
    spectrum=source("\n".join(rows).encode("ascii"),'XRD')
    spectrum.update(filename='check.csv',y_unit='counts')
    settings=dict(key='d',keys=['s'],caption='XRD',residuals=True,editable=True,alt='Test peak and residual')
    payload=dict(items=[dict(key='s',source=spectrum)],figure=settings)
    csv=request('/api/research/figure?fmt=csv',payload)
    check(b'signal_minus_fit' in csv and len(csv.splitlines())==402,'window CSV')
    svg=request('/api/research/figure?fmt=svg',payload)
    check(b'plate-description' in svg and b'Test peak and residual' in svg and b'Residual (counts)' in svg,'XRD SVG')
    book=dict(version=1,title='Selftest',items=items,figures=[figure],contents=True,
              chapters=[dict(key='t',title='Test',text='[fig:f1] [@r]')],abstract='[sec:t]',bibliography=refs["added"][0])
    page=request('/api/research/book?fmt=html',book)
    check(b'href="#Chapter1"' in page and b'id="Ref1"' in page,'cross-reference')
    segment=request('/api/research/import?name=transcript.json',b'[{"start":3,"end":5,"text":"thin film"}]',
                    {'Content-Type':'application/octet-stream'})
    packet=json.loads(request('/api/research/knowledge/export',[json.loads(segment)]))
    merged=json.loads(request('/api/research/knowledge/merge',dict(current=[],archive=packet)))
    hits=json.loads(request('/api/research/search',dict(library=merged['added'],query='thin')))
    check(hits['hits'][0]['start']==3,'time-coded retrieval')
    check(request('/api/research/book?fmt=docx',book,{'Origin':service.url}).startswith(b'PK'),'thesis')
    archive=request('/api/research/book?fmt=zip',book,{'Origin':service.url})
    verified=json.loads(request('/api/research/verify',archive,
                                {'Origin':service.url,'Content-Type':'application/octet-stream'}))
    check(len(verified['assets'])==2 and verified['trace']['scope']=='paper','paper trace')
    def matches():
        return json.loads(request('/api/research/compare',dict(trace=verified['trace'],book=book),
                                  {'Origin':service.url}))['matches']
    check(matches(),'project comparison')
    figure['width']=89
    check(not matches(),'changed export settings')
    import docx
    import pdfplumber
    import xlrd
    check(docx.Document() is not None and pdfplumber.open and xlrd.open_workbook, "documents")


def open_page(url):
    import webbrowser
    if sys.platform == "win32":
        os.startfile(url)
        return True
    return webbrowser.open(url, new=2)


def controller(service, testing=False):
    import tkinter as tk
    from tkinter import messagebox, ttk

    root = tk.Tk()
    root.title(f"PeakLab  {__version__}")
    root.resizable(False, False)
    root.configure(background="#f5f7fb")
    if testing:
        root.withdraw()
    font = "Microsoft YaHei UI" if sys.platform == "win32" else "PingFang SC"
    box = tk.Frame(root, background="white", padx=24, pady=20, highlightthickness=1,
                   highlightbackground="#dfe4ef")
    box.pack(fill="both", expand=True, padx=16, pady=16)
    top = tk.Frame(box, bg="white")
    top.pack(fill="x")
    logo = tk.PhotoImage(file=str(Path(__file__).with_name("static") / "desktop.png"))
    if sys.platform != "darwin":  # Finder and the Dock use the app bundle icon.
        root.iconphoto(True, logo)
    tk.Label(top, image=logo, bg="white").pack(side="left")
    tk.Label(top, text="PeakLab", fg="#1b2240", bg="white", font=("Arial", 21, "bold")).pack(
        side="left", padx=8)
    tk.Label(top, text="材料科学工作台", fg="#5343d7", bg="white", font=(font, 11)).pack(side="right")
    state = tk.StringVar(value="正在载入绘图和分析组件，首次启动可能需要一些时间…")
    tk.Label(box, textvariable=state, bg="white", fg="#4233ba", font=(font, 11),
             anchor="w", justify="left", wraplength=420).pack(fill="x", pady=(16, 6))
    address = tk.Entry(box, bg="#f2f4fc", readonlybackground="#f2f4fc", fg="#353b56",
                       width=42, relief="flat", font=("Arial", 12))
    address.insert(0, service.url + "/")
    address.configure(state="readonly")
    address.pack(fill="x", ipady=7)
    tk.Label(box, text="工作台将在默认浏览器中打开，数据在这台电脑上处理。\n"
             "使用时请保留此窗口。退出前请导出结果和参数。",
             fg="#59617a", bg="white", font=(font, 10), justify="left",
             anchor="w").pack(fill="x", pady=14)

    def launch(route=""):
        try:
            if open_page(service.url + "/" + route):
                return
        except (OSError, RuntimeError):
            pass
        messagebox.showinfo("PeakLab", "请将窗口内的本机地址复制到浏览器。", parent=root)

    def quit_app():
        if not service.ready or messagebox.askokcancel(
                "退出 PeakLab", "工作台将停止运行。请先导出需要保留的数据和图形。\n确认退出吗？", parent=root):
            root.quit()

    bar = tk.Frame(box, bg="white")
    bar.pack(fill="x")
    buttons = [ttk.Button(bar, text="打开工作台", command=launch),
               ttk.Button(bar, text="研究与论文", command=lambda: launch("static/research.html")),
               ttk.Button(bar, text="使用指南", command=lambda: launch("static/guide.html"))]
    for button in buttons:
        button.configure(state="disabled")
        button.pack(side="left", padx=(0, 8), ipady=3)
    ttk.Button(bar, text="退出", command=quit_app).pack(side="right", ipady=3)
    root.protocol("WM_DELETE_WINDOW", quit_app)

    failures = []
    deadline = time.monotonic() + 100

    def status():
        if testing and (not service.worker.is_alive() or time.monotonic() > deadline):
            failures.append(service.error or "Server startup timed out")
            root.quit()
            return
        if not service.worker.is_alive():
            state.set("启动失败，请退出后重试。")
            for button in buttons:
                button.configure(state="disabled")
            detail = service.error.strip().splitlines()[-1:] or ["本地服务已停止"]
            messagebox.showerror("PeakLab", detail[0], parent=root)
            return
        if service.ready and buttons[0].instate(["disabled"]):
            state.set("●   本机服务已就绪")
            for button in buttons:
                button.configure(state="normal")
            if testing:
                try:
                    check_bundle(service)
                except Exception:
                    failures.append(traceback.format_exc())
                root.quit()
                return
            launch("static/research.html" if "--research" in sys.argv else "")
        root.after(500, status)

    # Keep all Tk objects alive until the server worker has stopped. In
    # particular, Tcl must never be finalized by a worker during imports.
    try:
        service.worker.start()
        root.after(100, status)
        root.mainloop()
    finally:
        service.close()
        root.destroy()
    if failures:
        raise RuntimeError(failures[0])


def smoke_test(service):
    if sys.platform in ("win32", "darwin"):
        controller(service, testing=True)
    else:
        service.worker.start()
        deadline = time.monotonic() + 100
        while not service.ready:
            if not service.worker.is_alive() or time.monotonic() > deadline:
                raise RuntimeError(service.error or "Server startup timed out")
            time.sleep(.1)
        check_bundle(service)


def verify_session(service, directory):
    """Bounded loopback session for exercising the frozen app without opening the default browser."""
    service.worker.start()
    deadline = time.monotonic() + 90
    while not service.ready:
        if not service.worker.is_alive() or time.monotonic() >= deadline:
            raise RuntimeError(service.error or "Local service did not start")
        time.sleep(.1)
    with (directory / "ready.txt").open("x", encoding="ascii") as stream:
        stream.write(service.url)
    deadline = time.monotonic() + 300
    while not (directory / "stop").is_file():
        if not service.ready or time.monotonic() >= deadline:
            raise RuntimeError("Verification session expired")
        time.sleep(.25)


def main():
    os.environ["MPLBACKEND"] = "Agg"
    report = Path(sys.argv[2]) if len(sys.argv) == 3 and sys.argv[1] == "--self-test" else None
    check_dir = Path(sys.argv[2]) if len(sys.argv) == 3 and sys.argv[1] == "--verify-session" else None
    if check_dir:
        check_dir.mkdir(exist_ok=False)
        report = check_dir / "verification.log"
    if report:
        import faulthandler
        sys.stdout = sys.stderr = report.open("x", encoding="utf-8", buffering=1)
        faulthandler.enable(sys.stderr)
        print("Starting PeakLab desktop check")
    else:
        for stream in ("stdout", "stderr"):
            if getattr(sys, stream) is None:
                setattr(sys, stream, open(os.devnull, "w", encoding="utf-8"))
    try:
        service = LocalService(0 if report else 8765)
        try:
            if check_dir:
                verify_session(service, check_dir)
            elif report:
                smoke_test(service)
            else:
                controller(service)
        finally:
            service.close()
        if report:
            if service.worker.is_alive() or service.error:
                raise RuntimeError(service.error or "Server did not exit")
            print("PeakLab " + __version__ + " OK")
    except Exception:
        if report:
            traceback.print_exc()
            return 1
        from tkinter import messagebox
        messagebox.showerror("PeakLab", "无法启动工作台。\n" + traceback.format_exc().strip().splitlines()[-1])
        return 1
    return 0

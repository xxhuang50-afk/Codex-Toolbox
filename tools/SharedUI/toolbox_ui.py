"""Shared desktop display policy. No dependencies at import time, no global OS changes."""
import sys

VERSION = "1.0"
DPI_STEPS = (96, 120, 144, 168, 192)
LATIN = "Segoe UI"
CJK = "Microsoft YaHei UI"
COLORS = dict(ink="#152B40", surface="#F4F7FA", accent="#17569C", card="#FFFFFF")
def logical(px, dpi):
    if not 48 <= dpi <= 960:
        raise ValueError("invalid DPI")
    return (int(px) * int(dpi) + 48) // 96

def enable_windows():
    """For direct script launches only. A manifest or an already initialized host wins."""
    if sys.platform != 'win32':
        return
    import ctypes as c
    u=c.WinDLL('user32', use_last_error=True)
    try:
        ctx=u.GetThreadDpiAwarenessContext
        ctx.restype=c.c_void_p
        if u.GetAwarenessFromDpiAwarenessContext(c.c_void_p(ctx()))==2:
            return
        if u.SetProcessDpiAwarenessContext(c.c_void_p(-4)) or c.get_last_error()==5:
            return
    except AttributeError:
        pass
    try:
        c.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError,OSError):
        u.SetProcessDPIAware()

def window_info(win):
    if sys.platform!='win32':
        return 96,win.winfo_screenwidth(),win.winfo_screenheight()
    import ctypes as c
    from ctypes import wintypes as w
    u=c.windll.user32
    hwnd=w.HWND(win.winfo_id())
    u.GetAncestor.restype=w.HWND
    hwnd=w.HWND(u.GetAncestor(hwnd,2) or win.winfo_id())
    try:dpi=u.GetDpiForWindow(hwnd)
    except AttributeError:dpi=round(win.winfo_fpixels('1i'))
    class Info(c.Structure):
        _fields_=[('cb',w.DWORD),('monitor',w.RECT),('work',w.RECT),('flags',w.DWORD)]
    info=Info();info.cb=c.sizeof(info)
    u.MonitorFromWindow.restype=w.HANDLE
    mon=w.HANDLE(u.MonitorFromWindow(hwnd,2))
    if u.GetMonitorInfoW(mon,c.byref(info)):
        return dpi or 96,info.work.right-info.work.left,info.work.bottom-info.work.top
    return dpi or 96,win.winfo_screenwidth(),win.winfo_screenheight()

def fit(base,dpi,work):
    return tuple(max(1,min(logical(v,dpi),m-logical(g,dpi))) for v,m,g in zip(base,work,(28,64)))

def tk_root(root, size=None, minimum=(0,0), *, cn=True):
    """Scale Tk 8.x font metrics once per interpreter. Tk Aqua owns backing scale."""
    import tkinter.font as fonts
    from tkinter import ttk
    if hasattr(root,'_toolbox_display'):
        return root._toolbox_display
    family=('PingFang SC' if sys.platform=='darwin' else (CJK if cn else LATIN))
    if family not in fonts.families(root):family=fonts.nametofont('TkDefaultFont',root).actual('family')
    style=ttk.Style(root)
    names=['TkDefaultFont','TkMenuFont','TkTextFont','TkHeadingFont','TkCaptionFont','TkTooltipFont','TkSmallCaptionFont','TkIconFont']
    fonts_by_name={n:fonts.nametofont(n,root) for n in names if n in fonts.names(root)}
    root.option_add('*Font','TkDefaultFont',60)
    state={'dpi':0,'family':family,'last_work':None,'timer':None,'size':size}
    def apply(force=False,probe=None):
        if not root.winfo_exists():return
        dpi,x,y=window_info(root)
        if probe is not None:dpi,x,y=probe,4096,3072
        # The backing-store ratio on Aqua does not multiply logical Tk point sizes.
        if sys.platform!='win32':dpi=96
        if not force and (dpi,x,y)==(state['dpi'],*(state['last_work'] or (0,0))):return
        old=state['dpi']
        state.update(dpi=dpi,last_work=(x,y))
        if sys.platform=='win32' and int(root.tk.call('info','patchlevel').split('.')[0])<9:
            root.tk.call('tk','scaling','-displayof',root._w,dpi/72)
        for n,f in fonts_by_name.items():
            f.configure(family=family,size=9 if n in ('TkTooltipFont','TkSmallCaptionFont') else 10)
        style.configure('.',font='TkDefaultFont')
        style.configure('Treeview',rowheight=fonts_by_name['TkDefaultFont'].metrics('linespace')+logical(8,dpi))
        style.configure('Treeview.Heading',font='TkHeadingFont')
        if minimum!=(0,0):root.minsize(*fit(minimum,dpi,(x,y)))
        if size and (not old or old!=dpi) and root.state()!='zoomed':
            root.geometry('%dx%d'%fit(size,dpi,(x,y)))
        if state.get('changed'):state['changed'](dpi)
    def queue(e):
        if e.widget is not root or state['timer'] is not None:return
        def refresh():
            state['timer']=None
            apply()
        state['timer']=root.after(65,refresh)
    root._toolbox_display=state
    state['apply']=apply
    state['px']=lambda x:logical(x,state['dpi'])
    if len(sys.argv)==3 and sys.argv[1]=='--dpi-report':root.withdraw()
    apply()
    root.bind('<Configure>',queue,add='+')
    root.bind('<Map>',queue,add='+')
    return state

def qt_before(Qt,App):
    """Call before creating QApplication. Never multiply native Qt widget geometry by DPR."""
    if not App.instance():
        App.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

def qt_after(app):
    from PySide6.QtGui import QFont,QPalette,QColor
    font=QFont()
    font.setFamilies([LATIN,CJK] if sys.platform=='win32' else ['PingFang SC','Helvetica Neue','sans-serif'])
    font.setPointSizeF(10.0 if sys.platform=='win32' else 12.0)
    app.setFont(font)
    palette=app.palette()
    if palette.color(QPalette.ColorRole.Window).lightness()>128:
        for role,key in [('Highlight','accent'),('WindowText','ink')]:
            palette.setColor(getattr(QPalette.ColorRole,role),QColor(COLORS[key]))
        app.setPalette(palette)

def pyqtgraph_settings(graph):
    """Optional, no import-time PyQtGraph dependency. Logical coordinates stay in Qt."""
    graph.setConfigOptions(antialias=True)
    # Qt handles high-DPI backing stores. Do not scale point sizes, view ranges or data.

def awareness(hwnd):
    if sys.platform!='win32':return 'native'
    import ctypes as c
    u=c.windll.user32
    try:
        u.GetWindowDpiAwarenessContext.restype=c.c_void_p
        ctx=c.c_void_p(u.GetWindowDpiAwarenessContext(c.c_void_p(hwnd)))
        for level,label in ((-4,'PerMonitorV2'),(-3,'PerMonitor'),(-2,'System'),(-1,'Unaware')):
            if u.AreDpiAwarenessContextsEqual(ctx,c.c_void_p(level)):return label
    except AttributeError:pass
    return 'unavailable'

def report(values):
    import json
    with open(sys.argv[2],'x',encoding='utf8') as f:json.dump(values,f,ensure_ascii=False,indent=2)

def tk_probe(root):
    if len(sys.argv)!=3 or sys.argv[1]!='--dpi-report':return False
    from tkinter import font
    root.withdraw()
    root.update_idletasks()
    state=root._toolbox_display
    result=dict(backend='Tk',native=window_info(root),window=awareness(root.winfo_id()),family=state['family'],samples=[])
    for dpi in (*DPI_STEPS,144,96):
        state['apply'](True,dpi)
        root.update_idletasks()
        f=font.nametofont('TkDefaultFont',root)
        result['samples'].append(dict(dpi=dpi,linespace=f.metrics('linespace'),width=f.measure('PeakLab 材料分析'),
                                      requested=[root.winfo_reqwidth(),root.winfo_reqheight()]))
    report(result)
    return True

def qt_probe(app,win):
    if len(sys.argv)!=3 or sys.argv[1]!='--dpi-report':return False
    from PySide6.QtWidgets import QPushButton
    from PySide6.QtCore import Qt
    win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    win.show();app.processEvents()
    pm=win.grab()
    buttons=win.findChildren(QPushButton)
    report(dict(backend='Qt',window=awareness(int(win.winId())),dpr=win.devicePixelRatioF(),
                logical=[win.width(),win.height()],physical=[pm.width(),pm.height()],
                family=app.font().families(),buttons=len(buttons),clipped=[b.text() for b in buttons if b.isVisible() and b.fontMetrics().horizontalAdvance(b.text())>b.width()]))
    win.close()
    return True

def scroll_body(root):
    """Scroll rather than forcing character columns into an undersized work area."""
    import tkinter as tk
    from tkinter import ttk
    shell=ttk.Frame(root)
    shell.pack(fill='both',expand=True)
    area=tk.Canvas(shell,highlightthickness=0,background=COLORS['surface'])
    v=ttk.Scrollbar(shell,orient='vertical',command=area.yview)
    h=ttk.Scrollbar(shell,orient='horizontal',command=area.xview)
    v.grid(row=0,column=1,sticky='ns')
    h.grid(row=1,column=0,sticky='ew')
    area.grid(row=0,column=0,sticky='nsew')
    shell.rowconfigure(0,weight=1);shell.columnconfigure(0,weight=1)
    content=ttk.Frame(area,padding=16)
    item=area.create_window(0,0,anchor='nw',window=content)
    def layout(event):
        area.itemconfigure(item,width=max(area.winfo_width(),content.winfo_reqwidth()),
                           height=max(area.winfo_height(),content.winfo_reqheight()))
        area.configure(scrollregion=area.bbox('all'))
    area.configure(xscrollcommand=h.set,yscrollcommand=v.set)
    content.bind('<Configure>',layout)
    area.bind('<Configure>',layout)
    return content

"""Full screen with the title bar shown, in a native Wayland window (#116).

GNOME draws no title bars for Wayland windows, so Qt draws its own inside the window. While a window has that
bar, Qt 5 (Qt Wayland, OpenGL windows such as the one Qt WebEngine needs) draws the window's content into an
extra off-screen picture and copies it into the window together with the bar. In full screen Qt takes the bar
away, but its window keeps drawing into that off-screen picture, which is no longer copied anywhere: the window
stays black (only tooltips, separate windows, still show) until the bar comes back. A window started without the
bar (Hide the title bar) never had that picture, so full screen works there.

The fix: whenever the window is in full screen and has changed its size or has to be drawn again, draw it once
and point its drawing back at the window itself (QOpenGLFramebufferObject.bindDefault(), right after drawing,
while its drawing context is still current). Qt doesn't change that again until the bar is back; then it uses
its off-screen picture again, as it should.

Full screen from a maximized window (also #116). pywebview switches with showFullScreen() and back with
showNormal(), and both drop "maximized": on Wayland Qt then asks GNOME to unmaximize and to go full screen at
once, and GNOME answers with a normal size first and the full screen size right after. Back from full screen the
window is no longer maximized, but keeps the size of the screen. The two sizes in a row, while Qt takes its bar
away, are also the likely cause of a full screen smaller than the screen (black bars, shifted once another window
is in front) on the reporter's GNOME; that one wasn't seen here. So on native Wayland full screen is only added to
the window's state and taken away again, and "maximized" stays as it is: GNOME gets a single request each time
and puts a maximized window back maximized itself.

desktop.py calls install() with pywebview's Qt window (`Window.native`, a QMainWindow) before the first switch.
pywebview switches full screen on the Qt thread by calling showFullScreen() and showNormal() of that window,
looked up anew each time: both are wrapped here, so everything happens on the Qt thread. Anywhere else (X11 or
XWayland, another pywebview backend) nothing changes; a window without the title bar (redraw_in_full_screen=False)
only keeps its maximized state.
"""

from __future__ import annotations

INSTALLED = "_flou_fullscreen_redraw"
RETRIES = 5  # the drawing context may not be current yet right after the switch: try again a little later
RETRY_MS = 100


def _platform_name() -> str:
    from qtpy.QtGui import QGuiApplication

    return QGuiApplication.platformName() or ""


def _later(fn, ms: int = 0) -> None:
    from qtpy.QtCore import QTimer

    QTimer.singleShot(ms, fn)


def _is_window_surface(surface, handle) -> bool:
    """Whether the context's surface (a QSurface) is the native window `handle` (a QWindow)."""
    from qtpy import sip
    from qtpy.QtGui import QSurface

    if surface is None or handle is None:
        return False
    return sip.unwrapinstance(surface) == sip.unwrapinstance(sip.cast(handle, QSurface))


def redraw(view) -> bool:
    """Draws the window now and points its drawing at the window itself; False if its context wasn't current."""
    from qtpy.QtGui import QOpenGLContext, QOpenGLFramebufferObject

    view.repaint()  # draws and shows the window now: afterwards its drawing context is still current
    context = QOpenGLContext.currentContext()
    if context is None or not _is_window_surface(context.surface(), view.windowHandle()):
        return False
    QOpenGLFramebufferObject.bindDefault()
    view.update()  # once more, now into the window
    return True


def _watcher(on_change):
    """A QObject that calls on_change() when the native window changes size or has to be drawn again."""
    from qtpy.QtCore import QEvent, QObject

    class Watcher(QObject):
        def eventFilter(self, obj, event):
            if event.type() in (QEvent.Resize, QEvent.Expose):
                on_change()
            return False

    return Watcher()


def install(view, redraw_in_full_screen: bool = True) -> bool:
    """Wraps the full screen switch of `view` (once); False where it can't be done.

    redraw_in_full_screen: the window has Qt's own title bar, so it needs the redraw above in full screen."""
    if view is None or getattr(view, INSTALLED, False):
        return False
    try:
        from qtpy.QtCore import Qt
    except Exception:
        return False
    show_full_screen = getattr(view, "showFullScreen", None)
    show_normal = getattr(view, "showNormal", None)
    if show_full_screen is None or show_normal is None or not hasattr(view, "windowHandle"):
        return False

    watched = {}  # id of each native window followed -> its watcher (kept alive here)
    pending = {"tries": 0}

    def native_wayland():
        try:
            return _platform_name().startswith("wayland")
        except Exception:
            return False

    def full_screen_now():
        handle = view.windowHandle()
        return handle is not None and bool(handle.windowStates() & Qt.WindowFullScreen)

    def attempt():
        if not full_screen_now():
            pending["tries"] = 0
            return
        try:
            done = redraw(view)
        except Exception:
            done = True  # don't keep trying something that fails
        if done or pending["tries"] >= RETRIES:
            pending["tries"] = 0
        else:
            pending["tries"] += 1
            _later(attempt, RETRY_MS)

    def on_change(*_):
        if pending["tries"] == 0 and full_screen_now():
            pending["tries"] = 1
            _later(attempt)  # after Qt has dealt with the change (and drawn the window without the bar)

    def follow():
        """Starts following the native window (on the Qt thread, so that its events and calls arrive there)."""
        handle = view.windowHandle()
        if handle is not None and id(handle) not in watched:
            watcher = _watcher(on_change)
            handle.installEventFilter(watcher)
            handle.windowStateChanged.connect(on_change)
            watched[id(handle)] = watcher

    def set_full_screen(on: bool) -> bool:
        """Adds full screen to the window's state or takes it away, keeping "maximized"; False if it can't."""
        try:
            state = view.windowState()
            view.setWindowState(state | Qt.WindowFullScreen if on else state & ~Qt.WindowFullScreen)
            return True
        except Exception:
            return False

    def full_screen():
        wayland = native_wayland()
        if wayland and redraw_in_full_screen:
            try:
                follow()
            except Exception:
                pass  # rather full screen as before than none at all
        if not (wayland and set_full_screen(True)):
            show_full_screen()

    def normal():
        try:
            leave = native_wayland() and bool(view.windowState() & Qt.WindowFullScreen)
        except Exception:
            leave = False
        if not (leave and set_full_screen(False)):
            show_normal()

    view.showFullScreen = full_screen
    view.showNormal = normal
    setattr(view, INSTALLED, True)
    return True

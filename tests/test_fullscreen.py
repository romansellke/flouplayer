"""Full screen with the title bar shown on native Wayland (app/fullscreen.py, #116), with a stand-in window."""

import pytest

from app import fullscreen

QtCore = pytest.importorskip("qtpy.QtCore")
Qt, QEvent = QtCore.Qt, QtCore.QEvent


class Signal:
    def __init__(self):
        self.slots = []

    def connect(self, slot):
        self.slots.append(slot)

    def emit(self, value):
        for slot in self.slots:
            slot(value)


class Handle:
    """The native window (QWindow): its state, its event filters and the state signal."""

    def __init__(self):
        self.states = Qt.WindowNoState
        self.filters = []
        self.windowStateChanged = Signal()

    def windowStates(self):
        return self.states

    def installEventFilter(self, f):
        self.filters.append(f)

    def send(self, event_type):
        for f in self.filters:
            f.eventFilter(self, QEvent(event_type))


class View:
    """pywebview's Qt window: what its on_fullscreen calls. Like Qt, showFullScreen() and showNormal() drop
    "maximized"; setWindowState() sets exactly the state given."""

    def __init__(self, states=Qt.WindowNoState):
        self.handle = Handle()
        self.handle.states = states
        self.log = []

    def windowHandle(self):
        return self.handle

    def windowState(self):
        return self.handle.states

    def _set(self, states):
        self.handle.states = states
        self.handle.windowStateChanged.emit(states)

    def setWindowState(self, states):
        self.log.append("state")
        self._set(states)

    def showFullScreen(self):
        self.log.append("full screen")
        self._set(Qt.WindowFullScreen)

    def showNormal(self):
        self.log.append("normal")
        self._set(Qt.WindowNoState)


@pytest.fixture
def wayland(monkeypatch):
    """Native Wayland; timers run at once; redraw() only counts (and succeeds unless told otherwise)."""
    monkeypatch.setattr(fullscreen, "_platform_name", lambda: "wayland")
    monkeypatch.setattr(fullscreen, "_later", lambda fn, ms=0: fn())
    redraws = {"count": 0, "result": True}

    def redraw(view):
        redraws["count"] += 1
        return redraws["result"]

    monkeypatch.setattr(fullscreen, "redraw", redraw)
    return redraws


def test_in_full_screen_the_window_is_drawn_into_itself_again(wayland):
    view = View()
    assert fullscreen.install(view) is True
    view.showFullScreen()
    assert view.log == ["state"]
    assert wayland["count"] == 1  # once the window reports full screen
    view.handle.send(QEvent.Resize)  # the new size, the bar gone
    view.handle.send(QEvent.Expose)
    assert wayland["count"] == 3


def test_nothing_is_redrawn_outside_full_screen(wayland):
    view = View()
    fullscreen.install(view)
    view.showFullScreen()
    view.showNormal()  # the bar is back: Qt draws as it should
    count = wayland["count"]
    view.handle.send(QEvent.Resize)
    view.handle.send(QEvent.Expose)
    view.handle.send(QEvent.MouseMove)
    assert wayland["count"] == count


def test_followed_once_however_often_full_screen_is_switched(wayland):
    view = View()
    fullscreen.install(view)
    for _ in range(3):
        view.showFullScreen()
        view.showNormal()
    assert len(view.handle.filters) == 1
    assert len(view.handle.windowStateChanged.slots) == 1


def test_tried_again_a_little_later_while_the_window_cannot_be_drawn_yet(wayland):
    wayland["result"] = False
    view = View()
    fullscreen.install(view)
    view.showFullScreen()
    assert wayland["count"] == fullscreen.RETRIES  # then it gives up until the next change
    wayland["result"] = True
    view.handle.send(QEvent.Resize)
    assert wayland["count"] == fullscreen.RETRIES + 1


def test_on_x11_and_xwayland_nothing_changes(monkeypatch, wayland):
    monkeypatch.setattr(fullscreen, "_platform_name", lambda: "xcb")
    view = View()
    fullscreen.install(view)
    view.showFullScreen()
    view.handle.send(QEvent.Resize)
    view.showNormal()
    assert view.log == ["full screen", "normal"]  # pywebview's own switch, as before
    assert view.handle.filters == [] and view.handle.windowStateChanged.slots == []
    assert wayland["count"] == 0


def test_installed_only_once_and_not_without_a_qt_window(wayland):
    view = View()
    assert fullscreen.install(view) is True
    assert fullscreen.install(view) is False  # a second F11 doesn't wrap it twice
    assert fullscreen.install(None) is False  # another pywebview backend: no Qt window
    view.showFullScreen()
    assert view.log == ["state"]


def test_a_failing_native_window_still_goes_full_screen(wayland):
    class Broken(View):
        def windowHandle(self):
            raise RuntimeError("no native window")

    view = Broken()
    fullscreen.install(view)
    view.showFullScreen()
    assert view.log == ["state"]
    assert view.windowState() == Qt.WindowFullScreen


def test_a_failing_redraw_is_not_repeated(monkeypatch, wayland):
    def broken(view):
        wayland["count"] += 1
        raise RuntimeError("no OpenGL")

    monkeypatch.setattr(fullscreen, "redraw", broken)
    view = View()
    fullscreen.install(view)
    view.showFullScreen()
    assert view.windowState() == Qt.WindowFullScreen
    assert wayland["count"] == 1


def test_the_context_surface_is_recognised_as_the_native_window(monkeypatch):
    """QWindow is a QObject and a QSurface: the same window has another address as a QSurface."""
    QtGui = pytest.importorskip("qtpy.QtGui")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from qtpy import sip

    app = QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])  # noqa: F841
    window, other = QtGui.QWindow(), QtGui.QWindow()
    surface = sip.cast(window, QtGui.QSurface)
    assert fullscreen._is_window_surface(surface, window)
    assert not fullscreen._is_window_surface(surface, other)
    assert not fullscreen._is_window_surface(None, window)


MAXIMIZED_FULL_SCREEN = Qt.WindowMaximized | Qt.WindowFullScreen


def test_a_maximized_window_stays_maximized_through_full_screen(wayland):
    """GNOME gets only "full screen" and "no longer full screen", not "unmaximize" with it."""
    view = View(Qt.WindowMaximized)
    fullscreen.install(view)
    view.showFullScreen()
    assert view.windowState() == MAXIMIZED_FULL_SCREEN
    view.showNormal()
    assert view.windowState() == Qt.WindowMaximized
    assert view.log == ["state", "state"]  # never Qt's showFullScreen()/showNormal(), which unmaximize


def test_a_normal_window_is_normal_again_after_full_screen(wayland):
    view = View()
    fullscreen.install(view)
    view.showFullScreen()
    assert view.windowState() == Qt.WindowFullScreen
    view.showNormal()
    assert view.windowState() == Qt.WindowNoState


def test_show_normal_outside_full_screen_is_left_alone(wayland):
    """pywebview also calls showNormal() for other things: there it does what it did."""
    view = View(Qt.WindowMinimized)
    fullscreen.install(view)
    view.showNormal()
    assert view.log == ["normal"]
    assert view.windowState() == Qt.WindowNoState


def test_without_the_title_bar_the_state_is_kept_but_nothing_redrawn(wayland):
    view = View(Qt.WindowMaximized)
    fullscreen.install(view, redraw_in_full_screen=False)
    view.showFullScreen()
    view.handle.send(QEvent.Resize)
    assert view.windowState() == MAXIMIZED_FULL_SCREEN
    assert view.handle.filters == [] and view.handle.windowStateChanged.slots == []
    assert wayland["count"] == 0
    view.showNormal()
    assert view.windowState() == Qt.WindowMaximized


def test_a_failing_state_change_falls_back_to_qts_own_switch(wayland):
    class Stubborn(View):
        def setWindowState(self, states):
            raise RuntimeError("no state change")

    view = Stubborn(Qt.WindowMaximized)
    fullscreen.install(view)
    view.showFullScreen()
    view.showNormal()
    assert view.log == ["full screen", "normal"]

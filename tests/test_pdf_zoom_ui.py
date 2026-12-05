import pytest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QKeySequence, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from sabl_pdf.ui.window import MainWindow


def test_ctrl_plus_and_minus_zoom_the_active_pdf(sample_pdf) -> None:
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    window.open_path(sample_pdf)
    window.canvas.setFocus()
    application.processEvents()

    QTest.keyClick(
        window.canvas.viewport(), Qt.Key.Key_Equal, Qt.KeyboardModifier.ControlModifier
    )

    assert window.zoom == pytest.approx(1.25)
    assert window.navigation_actions[3].shortcuts() == [
        QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")
    ]

    QTest.keyClick(
        window.canvas.viewport(), Qt.Key.Key_Minus, Qt.KeyboardModifier.ControlModifier
    )

    assert window.zoom == pytest.approx(1.0)
    assert window.navigation_actions[2].shortcuts() == [QKeySequence("Ctrl+-")]
    window.close()


@pytest.mark.parametrize(
    ("initial", "factor", "expected"),
    [(1.9, 1.25, 2.0), (0.26, 0.8, 0.25)],
)
def test_zoom_stops_at_25_and_200_percent(sample_pdf, initial, factor, expected) -> None:
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.open_path(sample_pdf)
    window.zoom = initial

    window.change_zoom(factor)

    assert application is not None
    assert window.zoom == expected
    assert window.status.text().endswith(f"{round(expected * 100)}%")
    window.close()


@pytest.fixture
def wheel_window(sample_pdf):
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(800, 400)
    window.show()
    window.open_path(sample_pdf)
    window.canvas.setFocus()
    application.processEvents()
    yield window
    window.close()


@pytest.mark.parametrize(
    ("initial", "delta", "expected"),
    [(1.0, 120, 1.25), (1.0, -120, 0.8), (1.9, 120, 2.0),
     (0.26, -120, 0.25), (1.0, 0, 1.0), (1.0, 240, 1.5625)],
)
def test_control_wheel_zooms_pdf_within_limits(wheel_window, initial, delta, expected):
    window = wheel_window
    window.zoom = initial
    window._refresh()
    viewport = window.canvas.viewport()
    event = QWheelEvent(
        QPointF(100, 100), QPointF(100, 100), QPoint(), QPoint(0, delta),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.ControlModifier,
        Qt.ScrollPhase.NoScrollPhase, False,
    )

    QApplication.sendEvent(viewport, event)

    assert window.zoom == pytest.approx(expected)


def test_wheel_without_control_scrolls_without_zoom(wheel_window):
    window = wheel_window
    window.zoom = 2.0
    window._refresh()
    scrollbar = window.canvas.verticalScrollBar()
    scrollbar.setValue(0)
    viewport = window.canvas.viewport()
    event = QWheelEvent(
        QPointF(100, 100), QPointF(100, 100), QPoint(), QPoint(0, -120),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase, False,
    )

    QApplication.sendEvent(viewport, event)

    assert window.zoom == 2.0
    assert scrollbar.value() > 0

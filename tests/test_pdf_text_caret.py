import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_pdf_text_uses_ibeam_cursor_only_over_glyphs(sample_pdf) -> None:
    pytest.importorskip("PySide6")
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from sabl_pdf.ui.window import MainWindow

    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    window.open_path(sample_pdf)
    application.processEvents()
    page = window.canvas._page_rects[0]
    text_point = window.canvas.mapFromScene(page.left() + 52, page.top() + 45)
    blank_point = window.canvas.mapFromScene(page.left() + 200, page.top() + 250)

    QTest.mouseMove(window.canvas.viewport(), text_point)

    assert window.canvas.cursor().shape() == Qt.CursorShape.IBeamCursor

    QTest.mouseMove(window.canvas.viewport(), blank_point)

    assert window.canvas.cursor().shape() == Qt.CursorShape.ArrowCursor
    window.close()


def test_selected_pdf_text_copies_with_ctrl_c(sample_pdf) -> None:
    pytest.importorskip("PySide6")
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from sabl_pdf.ui.window import MainWindow

    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    window.open_path(sample_pdf)
    application.processEvents()
    page = window.canvas._page_rects[0]
    glyphs = window.session.document[0].get_text("rawdict")["blocks"][0]["lines"][0]["spans"][0]["chars"]
    first = glyphs[0]["bbox"]
    last = glyphs[4]["bbox"]
    origin = window.canvas.mapFromScene(page.left() + first[0], page.top() + first[1] + 2)
    target = window.canvas.mapFromScene(page.left() + last[2], page.top() + last[1] + 2)
    QApplication.clipboard().clear()

    QTest.mousePress(window.canvas.viewport(), Qt.MouseButton.LeftButton, pos=origin)
    QTest.mouseMove(window.canvas.viewport(), target)
    QTest.mouseRelease(window.canvas.viewport(), Qt.MouseButton.LeftButton, pos=target)
    QTest.keyClick(window.canvas.viewport(), Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)

    assert window.canvas.selected_text() == "Hello"
    assert QApplication.clipboard().text() == "Hello"
    window.close()

from PyQt6.QtCore import Qt

from shiguang.preview import PreviewWindow


def test_navigation(qtbot):
    window = PreviewWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.mouseClick(window.buttons[2], Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 2
    qtbot.mouseClick(window.buttons[0], Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 0

"""Design tokens (docs/design-v0.2.md) and the Qt style sheet built from them."""
import sys
from pathlib import Path

from PyQt6.QtGui import QColor, QFont, QPalette

C = {
    'bg.window': '#1F1F1F', 'bg.panel': '#262626', 'bg.viewer': '#181818', 'bg.control': '#323232',
    'bg.hover': '#3A3A3A', 'line': '#3A3A3A', 'label': '#F2F2F2', 'label2': '#B3B3B3', 'label3': '#8F8F8F',
    'accent': '#9AA8FF', 'accent.fill': '#4A58C8', 'accent.fill.hover': '#5563D2', 'ok': '#6CD49A',
    'warn': '#E8B84A', 'err': '#FF8A80', 'track': '#555555',
}
FONT, MONO = {'win32': ('Segoe UI Variable Text', 'Cascadia Mono'), 'darwin': ('.AppleSystemUIFont', 'Menlo')}.get(
    sys.platform, ('Sans Serif', 'Monospace'))
ART = Path(__file__).parent.as_posix()        # small arrow and check pictures


def font(px=13, weight=QFont.Weight.Normal, family=FONT):
    f = QFont(family)
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def apply(app):
    app.setStyle('Fusion')
    pal = QPalette()
    for role, key in [(QPalette.ColorRole.Window, 'bg.window'), (QPalette.ColorRole.Base, 'bg.control'),
                      (QPalette.ColorRole.AlternateBase, 'bg.panel'), (QPalette.ColorRole.Button, 'bg.control'),
                      (QPalette.ColorRole.Text, 'label'), (QPalette.ColorRole.WindowText, 'label'),
                      (QPalette.ColorRole.ButtonText, 'label'), (QPalette.ColorRole.Highlight, 'accent.fill'),
                      (QPalette.ColorRole.HighlightedText, 'label'), (QPalette.ColorRole.ToolTipBase, 'bg.control'),
                      (QPalette.ColorRole.ToolTipText, 'label'), (QPalette.ColorRole.PlaceholderText, 'label2')]:
        pal.setColor(role, QColor(C[key]))
    app.setPalette(pal)
    app.setFont(font(13))
    app.setStyleSheet(QSS)


QSS = f"""
QWidget {{ color: {C['label']}; }}
QMainWindow, #stepRail, #pane {{ background: {C['bg.window']}; }}
#panel, #logPanel {{ background: {C['bg.panel']}; }}
#header {{ background: {C['bg.window']}; border-bottom: 1px solid {C['line']}; }}
#title {{ font-size: 20px; font-weight: 600; }}
#aboutHead {{ font-size: 15px; font-weight: 600; }}
#headline2 {{ font-weight: 600; }}
#headline {{ font-size: 13px; font-weight: 600; padding-top: 8px; }}
#secondary {{ color: {C['label2']}; }}
#caption {{ color: {C['label3']}; font-size: 11px; }}
#note {{ color: {C['label2']}; font-size: 12px; }}
#warnNote {{ color: {C['warn']}; font-size: 12px; }}
#warnText {{ color: {C['warn']}; }}
#errText {{ color: {C['err']}; }}
#okText {{ color: {C['ok']}; font-size: 16px; font-weight: 600; }}
#entry, #entry QScrollArea, #entry QScrollArea > QWidget > QWidget {{ background: {C['bg.viewer']}; }}
#runBar {{ background: {C['bg.window']}; border-top: 1px solid {C['line']}; }}
#value {{ color: {C['label2']}; font-size: 12px; }}
#probe {{ color: {C['label2']}; font-size: 11px; }}
#banner {{ background: #3A2624; border: 1px solid {C['err']}; border-radius: 8px; padding: 8px 12px; }}
#bannerText {{ color: {C['err']}; }}
#banner[mild="true"] {{ background: #332D1E; border-color: {C['warn']}; }}
#bannerText[mild="true"] {{ color: {C['warn']}; }}
#notice {{ background: {C['bg.window']}; border: 1px solid #4A4A4A; border-radius: 8px; }}
#noticeError {{ color: {C['err']}; }}
QPushButton {{ background: {C['bg.control']}; border: 1px solid #4A4A4A; border-radius: 4px;
              min-height: 26px; padding: 0 12px; }}
QPushButton:hover {{ background: {C['bg.hover']}; }}
QPushButton:pressed {{ background: #2A2A2A; }}
QPushButton:checked {{ background: {C['bg.hover']}; border-color: {C['accent']}; }}
QPushButton:disabled {{ color: {C['label3']}; border-color: {C['line']}; }}
QPushButton:focus {{ border: 1px solid {C['accent']}; }}
QPushButton#primary {{ background: {C['accent.fill']}; border: 1px solid {C['accent.fill']}; color: #FFFFFF;
                      font-weight: 600; }}
QPushButton#primary:hover {{ background: {C['accent.fill.hover']}; }}
QPushButton#primary:disabled {{ background: #34385A; color: {C['label2']}; border-color: #34385A; }}
QPushButton#link {{ background: transparent; border: 1px solid transparent; color: {C['accent']}; padding: 0 2px; text-align: left; }}
QPushButton#link:hover {{ text-decoration: underline; }}
QPushButton#link:focus {{ border-color: {C['accent']}; }}
QPushButton#link:disabled {{ color: {C['label3']}; }}
QPushButton#fold {{ background: transparent; border: 1px solid transparent; font-weight: 600; text-align: left; padding: 0; }}
QPushButton#fold:hover {{ color: {C['accent']}; }}
QPushButton#fold:focus {{ border-color: {C['accent']}; }}
QPushButton#fold {{ background: transparent; border: 1px solid transparent; padding: 0; min-height: 26px; font-weight: 600; text-align: left; }}
QPushButton#fold:hover {{ color: {C['accent']}; }}
QPushButton#fold:focus {{ border-color: {C['accent']}; }}
QPushButton#auto, QPushButton#small {{ background: transparent; min-height: 26px; padding: 0 10px; color: {C['label2']}; font-size: 12px; }}
QPushButton#auto:hover, QPushButton#small:hover {{ background: {C['bg.hover']}; color: {C['label']}; }}
QPushButton#auto:pressed, QPushButton#small:pressed {{ background: #2A2A2A; }}
QPushButton#auto:focus, QPushButton#small:focus {{ border-color: {C['accent']}; }}
QPushButton#auto:disabled, QPushButton#small:disabled {{ color: {C['label3']}; }}
QPushButton#donate {{ background: transparent; border: 1px solid transparent; border-radius: 8px; text-align: left;
                      padding: 0 10px; color: {C['label2']}; font-size: 13px; }}
QPushButton#donate[compact="true"] {{ text-align: center; padding: 0; font-size: 15px; }}
QPushButton#donate:hover {{ background: {C['bg.hover']}; color: {C['label']}; }}
QPushButton#donate:focus {{ border-color: {C['accent']}; }}
#donateCard {{ background: {C['bg.panel']}; border: 1px solid #4A4A4A; border-radius: 8px; }}
#donateTitle {{ font-size: 15px; font-weight: 600; }}
#segTrack {{ background: {C['bg.viewer']}; border: 1px solid {C['line']}; border-radius: 7px; }}
QPushButton#seg {{ background: transparent; border: 1px solid transparent; border-radius: 5px;
                   min-height: 26px; min-width: 0px; padding: 0 8px; color: {C['label2']}; }}
QPushButton#seg:hover:!checked {{ background: #2A2A2A; color: {C['label']}; }}
QPushButton#seg:checked {{ background: {C['bg.hover']}; border-color: {C['accent']};
                           color: {C['label']}; font-weight: 600; }}
QPushButton#seg:focus {{ border-color: {C['accent']}; }}
QPushButton#seg:disabled {{ color: {C['label3']}; border-color: transparent; }}
QPushButton#seg:checked:disabled {{ background: {C['bg.control']}; color: {C['label3']}; border-color: transparent; }}
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {{ background: {C['bg.control']}; border: 1px solid #4A4A4A;
              border-radius: 4px; min-height: 26px; padding: 0 6px; selection-background-color: {C['accent.fill']}; }}
QLineEdit[bad="true"] {{ border-color: {C['err']}; }}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {{ border: 1px solid {C['accent']}; }}
QDoubleSpinBox[changed="true"] {{ color: {C['accent']}; }}
QDoubleSpinBox[changed="false"] {{ color: {C['label2']}; }}
QLineEdit:disabled, QDoubleSpinBox:disabled, QSpinBox:disabled, QComboBox:disabled, QLabel:disabled, QCheckBox:disabled
              {{ color: {C['label3']}; }}
QAbstractSpinBox::up-button {{ subcontrol-position: top right; width: 22px; border: none; margin: 2px 2px 0 0; }}
QAbstractSpinBox::down-button {{ subcontrol-position: bottom right; width: 22px; border: none; margin: 0 2px 2px 0; }}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{ background: #4A4A4A; border-radius: 2px; }}
QAbstractSpinBox::up-arrow {{ image: url("{ART}/arrow_up.png"); width: 9px; height: 9px; }}
QAbstractSpinBox::down-arrow, QComboBox::down-arrow {{ image: url("{ART}/arrow_down.png"); width: 9px; height: 9px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: {C['bg.control']}; border: 1px solid #4A4A4A; selection-background-color: {C['accent.fill']}; }}
QCheckBox {{ spacing: 8px; min-height: 24px; }}
QCheckBox::indicator, QListWidget::indicator {{ width: 16px; height: 16px; border: 1px solid #7A7A7A; border-radius: 3px; background: {C['bg.control']}; }}
QCheckBox::indicator:hover, QCheckBox::indicator:focus {{ border-color: {C['accent']}; }}
QCheckBox::indicator:checked, QListWidget::indicator:checked {{ background: {C['accent.fill']}; border-color: {C['accent.fill']}; image: url("{ART}/check.png"); }}
QCheckBox::indicator:disabled {{ border-color: #4A4A4A; }}
QRadioButton {{ spacing: 8px; min-height: 24px; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid #7A7A7A; border-radius: 8px; background: {C['bg.control']}; }}
QRadioButton::indicator:hover, QRadioButton::indicator:focus {{ border-color: {C['accent']}; }}
QRadioButton::indicator:checked {{ width: 6px; height: 6px; border: 5px solid {C['accent.fill']}; border-radius: 8px; background: #FFFFFF; }}
QRadioButton::indicator:checked:focus {{ border-color: {C['accent.fill.hover']}; }}
#footer {{ background: {C['bg.window']}; border-top: 1px solid {C['line']}; }}
#histBar {{ background: {C['bg.viewer']}; border-top: 1px solid {C['line']}; }}
QListWidget::item {{ padding: 6px 8px; border-radius: 4px; }}
QListWidget::item:hover, QListWidget::item:selected {{ background: {C['bg.hover']}; color: {C['label']}; }}
QTableWidget, QListWidget, QPlainTextEdit {{ background: {C['bg.panel']}; border: none; }}
QHeaderView::section {{ background: {C['bg.panel']}; color: {C['label2']}; border: none;
              border-bottom: 1px solid {C['line']}; padding: 4px 6px; font-weight: 600; }}
QTableWidget {{ gridline-color: {C['line']}; }}
QTableWidget::item:selected {{ background: {C['bg.hover']}; color: {C['label']}; }}
QProgressBar {{ background: {C['bg.control']}; border: none; border-radius: 3px; height: 6px; text-align: right; }}
QProgressBar::chunk {{ background: {C['accent']}; border-radius: 3px; }}
QSplitter::handle {{ background: {C['line']}; }}
QMenuBar {{ background: {C['bg.window']}; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {C['bg.hover']}; }}
QMenu {{ background: {C['bg.panel']}; border: 1px solid {C['line']}; }}
QMenu::separator {{ height: 1px; background: {C['line']}; margin: 4px 8px; }}
QToolTip {{ background: {C['bg.control']}; color: {C['label']}; border: 1px solid {C['line']}; padding: 4px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #4A4A4A; border-radius: 4px; min-height: 24px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle:horizontal {{ background: #4A4A4A; border-radius: 4px; min-width: 24px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollArea {{ border: none; background: transparent; }}
"""

"""Design tokens (docs/design-v0.2.md) and the Qt style sheet built from them."""
from PyQt6.QtGui import QColor, QFont, QPalette

C = {
    'bg.window': '#1F1F1F', 'bg.panel': '#262626', 'bg.viewer': '#181818', 'bg.control': '#323232',
    'bg.hover': '#3A3A3A', 'line': '#3A3A3A', 'label': '#F2F2F2', 'label2': '#B3B3B3', 'label3': '#8F8F8F',
    'accent': '#9AA8FF', 'accent.fill': '#4A58C8', 'accent.fill.hover': '#5563D2', 'ok': '#6CD49A',
    'warn': '#E8B84A', 'err': '#FF8A80', 'track': '#555555',
}
FONT = 'Segoe UI Variable Text'
MONO = 'Cascadia Mono'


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
QMainWindow, #stepRail {{ background: {C['bg.window']}; }}
#panel, #logPanel {{ background: {C['bg.panel']}; }}
#header {{ background: {C['bg.window']}; border-bottom: 1px solid {C['line']}; }}
#title {{ font-size: 20px; font-weight: 600; }}
#headline {{ font-size: 13px; font-weight: 600; padding-top: 8px; }}
#secondary {{ color: {C['label2']}; }}
#caption {{ color: {C['label3']}; font-size: 11px; }}
#value {{ color: {C['label2']}; font-size: 12px; }}
#banner {{ background: #3A2624; border: 1px solid {C['err']}; border-radius: 8px; padding: 8px 12px; }}
#bannerText {{ color: {C['err']}; }}
#banner[mild="true"] {{ background: #332D1E; border-color: {C['warn']}; }}
#bannerText[mild="true"] {{ color: {C['warn']}; }}
QPushButton {{ background: {C['bg.control']}; border: 1px solid #4A4A4A; border-radius: 4px;
              min-height: 26px; padding: 0 12px; }}
QPushButton:hover {{ background: {C['bg.hover']}; }}
QPushButton:pressed {{ background: #2A2A2A; }}
QPushButton:disabled {{ color: {C['label3']}; border-color: {C['line']}; }}
QPushButton:focus {{ border: 1px solid {C['accent']}; }}
QPushButton#primary {{ background: {C['accent.fill']}; border: 1px solid {C['accent.fill']}; color: #FFFFFF;
                      font-weight: 600; }}
QPushButton#primary:hover {{ background: {C['accent.fill.hover']}; }}
QPushButton#primary:disabled {{ background: #34385A; color: {C['label2']}; }}
QPushButton#seg {{ border-radius: 0; min-width: 72px; }}
QPushButton#seg:checked {{ background: {C['bg.hover']}; border-color: {C['accent']}; color: {C['label']}; }}
QPushButton#seg:!checked {{ color: {C['label2']}; }}
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {{ background: {C['bg.control']}; border: 1px solid #4A4A4A;
              border-radius: 4px; min-height: 26px; padding: 0 6px; selection-background-color: {C['accent.fill']}; }}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {{ border: 1px solid {C['accent']}; }}
QDoubleSpinBox {{ font-size: 12px; }}
QSlider {{ background: transparent; border: none; }}
QSlider::groove:horizontal {{ height: 4px; background: {C['track']}; border: none; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ height: 4px; background: {C['accent']}; border: none; border-radius: 2px; }}
QSlider::add-page:horizontal {{ height: 4px; background: {C['track']}; border: none; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {C['label']}; width: 12px; height: 16px; margin: -6px 0; border-radius: 4px; }}
QSlider::handle:horizontal:hover {{ background: #FFFFFF; }}
QSlider::handle:horizontal:focus {{ border: 2px solid {C['accent']}; }}
QCheckBox {{ spacing: 8px; }}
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
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollArea {{ border: none; background: transparent; }}
"""

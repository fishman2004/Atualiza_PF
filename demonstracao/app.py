"""Janela da edição pública. O único dado de aplicação persistido é o tema."""
import json
import os
from pathlib import Path
import tempfile
import webview

THEMES = ('Sistema', 'Claro', 'Escuro', 'Grafite', 'Alto contraste')
PREF = Path(os.environ.get('LOCALAPPDATA',tempfile.gettempdir()))/'AtualizaPF-Demo'/'tema.txt'

class Preferences:
    def save_theme(self, theme):
        if theme not in THEMES:
            return False
        try:
            PREF.parent.mkdir(exist_ok=True, parents=True)
            PREF.write_text(theme, encoding='utf8')
            return True
        except OSError:
            return False

def create():
    try:
        theme = PREF.read_text(encoding='utf8')
    except (OSError, UnicodeError):
        theme = None
    html = (Path(__file__).parent/'dist/index.html').read_text(encoding='utf8')
    if theme in THEMES:
        html = html.replace('data-pref="Sistema"', 'data-pref='+json.dumps(theme,ensure_ascii=False),1)
    webview.settings.update(ALLOW_FILE_URLS=False,ALLOW_DOWNLOADS=False,SHOW_DEFAULT_MENUS=False)
    # WebView2 NavigateToString aceita até 2 MB. O conteúdo é totalmente embarcado.
    return webview.create_window('AtualizaPF Demo',html=html,js_api=Preferences(),width=1180,
        height=790,min_size=(720,520),background_color='#F6F8F8',text_select=True)

if __name__ == '__main__':
    create()
    webview.start(gui='edgechromium',private_mode=True)

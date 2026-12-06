import json
import os
import re
from datetime import datetime
from urllib.parse import quote_plus

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView

ANDROID = False
try:
    from jnius import autoclass, PythonJavaClass, java_method
    from android.runnable import run_on_ui_thread
    ANDROID = True
except Exception:
    autoclass = None
    PythonJavaClass = object
    def java_method(*args, **kwargs):
        def deco(fn): return fn
        return deco
    def run_on_ui_thread(fn): return fn

HOME_HTML = r"""
<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;padding:22px 16px 35px;font-family:Arial,sans-serif;color:#fff;
background:radial-gradient(circle at 15% 15%,#7c3aed 0,transparent 35%),
radial-gradient(circle at 90% 20%,#0891b2 0,transparent 35%),
linear-gradient(145deg,#10152e,#251044 60%,#071a36);min-height:100vh}
.brand{text-align:center;margin:10px 0 24px}.logo{font-size:56px;font-weight:900;letter-spacing:-5px;
background:linear-gradient(100deg,#e879f9,#60a5fa,#22d3ee);-webkit-background-clip:text;color:transparent}
h2{margin:0;font-size:23px}.tag{color:#cbd5e1;font-size:13px;margin-top:6px}
.search{display:flex;background:#fff;border-radius:28px;padding:6px;margin:20px 0 28px;box-shadow:0 8px 30px #0005}
input{border:0;outline:0;flex:1;min-width:0;font-size:16px;padding:10px;color:#111;background:transparent}
.go{border:0;border-radius:22px;background:#2563eb;color:white;padding:0 17px;font-weight:bold}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:18px 8px}
a{color:white;text-decoration:none;text-align:center;font-size:12px}
.ico{width:54px;height:54px;border-radius:18px;margin:0 auto 8px;display:flex;align-items:center;
justify-content:center;font-size:24px;font-weight:bold;box-shadow:0 5px 14px #0005}
.note{text-align:center;color:#cbd5e1;font-size:12px;margin-top:34px}
</style></head><body>
<div class="brand"><div class="logo">MS</div><h2>MS Browser</h2><div class="tag">Your internet. Your style.</div></div>
<form class="search" action="https://www.google.com/search" method="get">
<input name="q" placeholder="Search Google or enter a website"><button class="go">Search</button></form>
<div class="grid">
<a href="https://www.youtube.com"><div class="ico" style="background:#ef4444">▶</div>YouTube</a>
<a href="https://www.instagram.com"><div class="ico" style="background:linear-gradient(45deg,#f59e0b,#ec4899,#8b5cf6)">◎</div>Instagram</a>
<a href="https://www.facebook.com"><div class="ico" style="background:#1877f2">f</div>Facebook</a>
<a href="https://www.whatsapp.com"><div class="ico" style="background:#16a34a">◉</div>WhatsApp</a>
<a href="https://www.google.com"><div class="ico" style="background:#fff;color:#4285f4">G</div>Google</a>
<a href="https://www.wikipedia.org"><div class="ico" style="background:#334155">W</div>Wikipedia</a>
<a href="https://www.amazon.in"><div class="ico" style="background:#f59e0b;color:#111">a</div>Amazon</a>
<a href="https://chatgpt.com"><div class="ico" style="background:#111">✳</div>ChatGPT</a>
</div><div class="note">Tap a shortcut or search with Google</div>
</body></html>
"""

if ANDROID:
    class DownloadListener(PythonJavaClass):
        __javainterfaces__ = ['android/webkit/DownloadListener']
        __javacontext__ = 'app'
        def __init__(self, app):
            super().__init__()
            self.app = app
        @java_method('(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;J)V')
        def onDownloadStart(self, url, user_agent, content_disposition, mimetype, content_length):
            try:
                URLUtil = autoclass('android.webkit.URLUtil')
                Uri = autoclass('android.net.Uri')
                DownloadManager = autoclass('android.app.DownloadManager')
                Environment = autoclass('android.os.Environment')
                Context = autoclass('android.content.Context')
                filename = str(URLUtil.guessFileName(url, content_disposition, mimetype))
                request = DownloadManager.Request(Uri.parse(url))
                request.setTitle(filename)
                request.setDescription('Downloading with MS Browser')
                request.setNotificationVisibility(1)
                request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, filename)
                manager = self.app.activity.getSystemService(Context.DOWNLOAD_SERVICE)
                manager.enqueue(request)
                self.app.downloads.insert(0, {'name': filename, 'url': str(url), 'time': datetime.now().strftime('%d %b %Y %H:%M')})
                self.app.save_data()
                Clock.schedule_once(lambda dt: self.app.toast('Download started: ' + filename), 0)
            except Exception as e:
                Clock.schedule_once(lambda dt: self.app.toast('Download error: ' + str(e)), 0)


class MSBrowser(App):
    def build(self):
        self.title = 'MS Browser'
        self.storage = self.user_data_dir
        self.data_file = os.path.join(self.storage, 'browser_data.json')
        self.bookmarks, self.history, self.downloads = [], [], []
        self.dark = True
        self.tabs = []
        self.active_index = -1
        self.webview_margin_top = 112
        self.webview_margin_bottom = 72
        self.load_data()

        Window.clearcolor = (0.035, 0.045, 0.09, 1)
        self.root = BoxLayout(orientation='vertical', spacing=0)
        self.header = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(112), padding=[dp(10), dp(7), dp(10), dp(5)], spacing=dp(5))
        self.header.add_widget(Label(text='[b]MS Browser[/b]  [color=55c8ff]●[/color]', markup=True, font_size='20sp', size_hint_y=None, height=dp(30), halign='left'))
        searchrow = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(5))
        self.address = TextInput(hint_text='Search Google or enter URL', multiline=False, size_hint_x=1, font_size='15sp',
                                 background_normal='', background_active='', background_color=(0.15,0.17,0.25,1),
                                 foreground_color=(1,1,1,1), hint_text_color=(0.7,0.72,0.8,1), padding=[dp(12),dp(10)])
        self.address.bind(on_text_validate=lambda *_: self.navigate(self.address.text))
        go = self.make_button('GO', self.submit_address, width=dp(54))
        searchrow.add_widget(self.address); searchrow.add_widget(go)
        self.header.add_widget(searchrow)
        self.root.add_widget(self.header)

        self.web_placeholder = BoxLayout()
        self.root.add_widget(self.web_placeholder)

        footer = BoxLayout(size_hint_y=None, height=dp(72), padding=[dp(5),dp(7)], spacing=dp(4))
        footer.add_widget(self.make_button('‹', self.go_back))
        footer.add_widget(self.make_button('›', self.go_forward))
        footer.add_widget(self.make_button('⌂', self.go_home))
        footer.add_widget(self.make_button('☆', self.add_bookmark))
        footer.add_widget(self.make_button('Tabs', self.show_tabs))
        footer.add_widget(self.make_button('☰', self.show_menu))
        self.root.add_widget(footer)

        Clock.schedule_once(self.create_first_tab, 0.5)
        Window.bind(on_resize=lambda *_: Clock.schedule_once(self.position_webviews, 0.2))
        return self.root

    def make_button(self, text, callback, width=None):
        b = Button(text=text, size_hint_x=None if width else 1, width=width or 0,
                   background_normal='', background_down='', background_color=(0.18,0.22,0.36,1),
                   color=(1,1,1,1), font_size='14sp')
        b.bind(on_release=lambda *_: callback())
        return b

    def load_data(self):
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                d = json.load(f)
                self.bookmarks = d.get('bookmarks', [])
                self.history = d.get('history', [])
                self.downloads = d.get('downloads', [])
                self.dark = d.get('dark', True)
        except Exception:
            pass

    def save_data(self):
        try:
            os.makedirs(self.storage, exist_ok=True)
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump({'bookmarks': self.bookmarks, 'history': self.history,
                           'downloads': self.downloads, 'dark': self.dark}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def toast(self, message):
        p = Popup(title='MS Browser', content=Label(text=message), size_hint=(.85,.25))
        p.open()
        Clock.schedule_once(lambda dt: p.dismiss(), 2.2)

    def create_first_tab(self, *_):
        self.new_tab(False, None)

    def new_tab(self, incognito=False, url=None):
        tab = {'view': None, 'incognito': incognito, 'label': 'Incognito' if incognito else 'New tab'}
        if ANDROID:
            try:
                WebView = autoclass('android.webkit.WebView')
                WebViewClient = autoclass('android.webkit.WebViewClient')
                WebSettings = autoclass('android.webkit.WebSettings')
                self.activity = autoclass('org.kivy.android.PythonActivity').mActivity
                view = WebView(self.activity)
                settings = view.getSettings()
                settings.setJavaScriptEnabled(True)
                settings.setDomStorageEnabled(True)
                settings.setLoadsImagesAutomatically(True)
                settings.setSupportZoom(True)
                settings.setBuiltInZoomControls(True)
                settings.setDisplayZoomControls(False)
                if incognito:
                    settings.setCacheMode(2)
                    settings.setSaveFormData(False)
                    view.clearCache(True)
                    view.clearHistory()
                if hasattr(settings, 'setForceDark'):
                    settings.setForceDark(2 if self.dark else 0)
                view.setWebViewClient(WebViewClient())
                self.download_listener = DownloadListener(self)
                view.setDownloadListener(self.download_listener)
                tab['view'] = view
                self.activity.addContentView(view, self.make_layout_params())
                view.setVisibility(8)
                if url:
                    view.loadUrl(url)
                else:
                    view.loadDataWithBaseURL('https://msbrowser.local/', HOME_HTML, 'text/html', 'UTF-8', None)
            except Exception as e:
                self.toast('WebView setup failed: ' + str(e))
        self.tabs.append(tab)
        self.switch_tab(len(self.tabs)-1)
        self.update_address(url or '')
        return tab

    def make_layout_params(self):
        FrameLayout = autoclass('android.widget.FrameLayout')
        LayoutParams = FrameLayout.LayoutParams
        params = LayoutParams(-1, -1)
        density = float(self.activity.getResources().getDisplayMetrics().density)
        params.topMargin = int(self.webview_margin_top * density)
        params.bottomMargin = int(self.webview_margin_bottom * density)
        return params

    @run_on_ui_thread
    def position_webviews(self, *_):
        if not ANDROID or not self.tabs:
            return
        try:
            for tab in self.tabs:
                v = tab.get('view')
                if v:
                    v.setLayoutParams(self.make_layout_params())
        except Exception:
            pass

    def switch_tab(self, index):
        if not self.tabs:
            return
        index = max(0, min(index, len(self.tabs)-1))
        self.active_index = index
        for i, tab in enumerate(self.tabs):
            if tab.get('view'):
                tab['view'].setVisibility(0 if i == index else 8)
        tab = self.tabs[index]
        self.address.text = self.current_url() or ''
        self.toast(('Incognito' if tab['incognito'] else 'Normal') + ' tab ' + str(index+1))

    def active_view(self):
        if 0 <= self.active_index < len(self.tabs):
            return self.tabs[self.active_index].get('view')
        return None

    def current_url(self):
        v = self.active_view()
        try:
            return str(v.getUrl()) if v and v.getUrl() else ''
        except Exception:
            return ''

    def update_address(self, value):
        self.address.text = value

    def normalize(self, value):
        value = value.strip()
        if not value:
            return None
        if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*://', value):
            return value
        if re.match(r'^[\w.-]+\.[a-zA-Z]{2,}([/:?#].*)?$', value):
            return 'https://' + value
        return 'https://www.google.com/search?q=' + quote_plus(value)

    def submit_address(self):
        self.navigate(self.address.text)

    def navigate(self, value):
        url = self.normalize(value)
        if not url:
            return
        if not self.active_view():
            self.new_tab(False, url)
            return
        try:
            self.active_view().loadUrl(url)
            self.address.text = url
            tab = self.tabs[self.active_index]
            if not tab['incognito']:
                self.history.insert(0, {'url': url, 'time': datetime.now().strftime('%d %b %Y %H:%M')})
                self.history = self.history[:300]
                self.save_data()
        except Exception as e:
            self.toast('Could not open page: ' + str(e))

    def go_back(self):
        v = self.active_view()
        if v and v.canGoBack(): v.goBack()
        else: self.go_home()

    def go_forward(self):
        v = self.active_view()
        if v and v.canGoForward(): v.goForward()

    def go_home(self):
        v = self.active_view()
        if v:
            v.loadDataWithBaseURL('https://msbrowser.local/', HOME_HTML, 'text/html', 'UTF-8', None)
            self.address.text = ''

    def refresh(self):
        v = self.active_view()
        if v: v.reload()

    def add_bookmark(self):
        url = self.current_url()
        if not url or url.startswith('about:'):
            self.toast('Open a website first')
            return
        if not any(b.get('url') == url for b in self.bookmarks):
            self.bookmarks.insert(0, {'url': url, 'title': url})
            self.save_data()
            self.toast('Bookmark saved')
        else:
            self.toast('Already bookmarked')

    def open_saved(self, url):
        self.navigate(url)

    def list_popup(self, title, items, key):
        layout = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(8))
        scroll = ScrollView()
        listing = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        listing.bind(minimum_height=listing.setter('height'))
        if not items:
            listing.add_widget(Label(text='Nothing here yet', size_hint_y=None, height=dp(45)))
        for item in items[:100]:
            url = item.get('url', '')
            row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(5))
            b = Button(text=(item.get('title') or url)[:45] + '\\n' + url[:65], halign='left',
                       background_normal='', background_color=(.16,.19,.29,1))
            b.bind(on_release=lambda _, u=url: (popup.dismiss(), self.open_saved(u)))
            row.add_widget(b)
            listing.add_widget(row)
        scroll.add_widget(listing); layout.add_widget(scroll)
        close = self.make_button('Close', lambda: popup.dismiss(), width=dp(100))
        layout.add_widget(close)
        popup = Popup(title=title, content=layout, size_hint=(.94,.78))
        popup.open()

    def show_bookmarks(self):
        self.list_popup('Bookmarks', self.bookmarks, 'bookmarks')

    def show_history(self):
        self.list_popup('History', self.history, 'history')

    def show_downloads(self):
        self.list_popup('Downloads started', self.downloads, 'downloads')

    def show_tabs(self):
        layout = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(8))
        for i, tab in enumerate(self.tabs):
            label = ('Incognito' if tab['incognito'] else 'Tab') + ' ' + str(i+1)
            b = self.make_button(label + ('  ✓' if i == self.active_index else ''), lambda n=i: (p.dismiss(), self.switch_tab(n)))
            layout.add_widget(b)
        layout.add_widget(self.make_button('+ New tab', lambda: (p.dismiss(), self.new_tab(False, None))))
        layout.add_widget(self.make_button('+ Incognito tab', lambda: (p.dismiss(), self.new_tab(True, None))))
        layout.add_widget(self.make_button('Close current tab', lambda: (p.dismiss(), self.close_tab())))
        p = Popup(title='Tabs (' + str(len(self.tabs)) + ')', content=layout, size_hint=(.85,.65))
        p.open()

    def close_tab(self):
        if not self.tabs: return
        tab = self.tabs.pop(self.active_index)
        try:
            if tab.get('view'):
                tab['view'].stopLoading()
                tab['view'].removeAllViews()
                tab['view'].setVisibility(8)
                tab['view'].destroy()
        except Exception:
            pass
        if not self.tabs:
            self.new_tab(False, None)
        else:
            self.switch_tab(min(self.active_index, len(self.tabs)-1))

    def toggle_dark(self):
        self.dark = not self.dark
        self.save_data()
        try:
            if ANDROID:
                for tab in self.tabs:
                    settings = tab['view'].getSettings()
                    if hasattr(settings, 'setForceDark'):
                        settings.setForceDark(2 if self.dark else 0)
        except Exception:
            pass
        Window.clearcolor = (0.035,0.045,0.09,1) if self.dark else (.92,.94,.98,1)
        self.toast('Dark mode ' + ('on' if self.dark else 'off'))

    def show_menu(self):
        layout = GridLayout(cols=2, spacing=dp(7), padding=dp(9), size_hint_y=None)
        layout.bind(minimum_height=layout.setter('height'))
        actions = [
            ('Bookmarks', self.show_bookmarks), ('History', self.show_history),
            ('Downloads', self.show_downloads), ('New tab', lambda: self.new_tab(False, None)),
            ('Incognito', lambda: self.new_tab(True, None)), ('Dark / Light', self.toggle_dark),
            ('Refresh', self.refresh), ('Home', self.go_home),
        ]
        p = Popup(title='MS Browser menu', content=layout, size_hint=(.9,.62))
        for label, action in actions:
            b = self.make_button(label, lambda fn=action: (p.dismiss(), fn()))
            b.size_hint_y = None; b.height = dp(48)
            layout.add_widget(b)
        p.open()

    def on_pause(self):
        return True

    def on_stop(self):
        self.save_data()
        try:
            for tab in self.tabs:
                if tab.get('view'):
                    tab['view'].onPause()
        except Exception:
            pass


if __name__ == '__main__':
    MSBrowser().run()

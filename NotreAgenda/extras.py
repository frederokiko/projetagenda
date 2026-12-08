import calendar
import webbrowser
from datetime import date, datetime
from urllib.parse import quote

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.utils import platform


MOIS = ("Janvier Février Mars Avril Mai Juin Juillet Août "
        "Septembre Octobre Novembre Décembre").split()


def message(title, text):
    label = Label(text=text, halign="center", valign="middle")
    label.bind(size=lambda w, v: setattr(w, "text_size", v))
    Popup(title=title, content=label, size_hint=(.9, .5)).open()


def start_android(action, uri, extras=None):
    from jnius import autoclass  # type: ignore
    Intent = autoclass("android.content.Intent")
    Uri = autoclass("android.net.Uri")
    intent = Intent(action, Uri.parse(uri))
    if extras:
        bundle = autoclass("android.os.Bundle")()
        for key, value in extras.items():
            if isinstance(value, int):
                bundle.putLong(key, value)
            else:
                bundle.putString(key, value)
        intent.putExtras(bundle)
    try:
        autoclass("org.kivy.android.PythonActivity").mActivity.startActivity(intent)
    except Exception:
        message("Erreur", "Aucune application ne peut ouvrir cette demande.")


def add_reminder(event):
    if platform != "android":
        message("Rappel", "Disponible uniquement sur le téléphone Android.")
        return
    start = datetime.strptime(f"{event['event_date']} {event['event_time']}", "%Y-%m-%d %H:%M")
    ms = int(start.timestamp() * 1000)
    start_android("android.intent.action.INSERT", "content://com.android.calendar/events", {
        "title": event["title"], "eventLocation": event["place"] or "",
        "description": event["notes"] or "", "beginTime": ms, "endTime": ms + 3600000})


def open_route(event):
    place = (event["place"] or "").strip()
    if not place:
        message("Itinéraire", "Aucun lieu indiqué.")
    elif platform == "android":
        start_android("android.intent.action.VIEW", "geo:0,0?q=" + quote(place))
    else:
        webbrowser.open("https://www.google.com/maps/search/?api=1&query=" + quote(place))


def show_calendar(events):
    root = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(6))
    current = [date.today().year, date.today().month]

    def show_day(iso):
        lines = [f"{e['event_time']}  {e['title']} ({e['person']})"
                 for e in events if e["event_date"] == iso]
        message(datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y"),
                "\n".join(lines) or "Rien de prévu.")

    def draw(step=0):
        year, month = divmod(current[0] * 12 + current[1] - 1 + step, 12)
        current[:] = year, month + 1
        root.clear_widgets()
        header = BoxLayout(size_hint_y=None, height=dp(42))
        header.add_widget(Button(text="<", on_release=lambda *_: draw(-1)))
        header.add_widget(Label(text=f"{MOIS[month]} {year}"))
        header.add_widget(Button(text=">", on_release=lambda *_: draw(1)))
        root.add_widget(header)
        grid = GridLayout(cols=7, spacing=dp(2))
        for name in "Lu Ma Me Je Ve Sa Di".split():
            grid.add_widget(Label(text=name))
        busy = {e["event_date"] for e in events}
        for week in calendar.monthcalendar(year, month + 1):
            for day in week:
                if not day:
                    grid.add_widget(Label())
                    continue
                iso = date(year, month + 1, day).isoformat()
                button = Button(text=str(day), background_normal="",
                                background_color=(.55, .3, .8, 1) if iso in busy else (.25, .25, .3, 1))
                button.bind(on_release=lambda _b, d=iso: show_day(d))
                grid.add_widget(button)
        root.add_widget(grid)

    draw()
    Popup(title="Calendrier", content=root, size_hint=(.96, .8)).open()
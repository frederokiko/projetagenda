from datetime import datetime, date, timedelta
import calendar
from pathlib import Path
import json
import sqlite3

from kivy.app import App
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from database import Database
from extras import add_reminder, open_route, show_calendar
from backup import export_backup, import_backup
from pdf_export import export_pdf
KV = r"""
#:import dp kivy.metrics.dp
<AgendaRoot>:
    orientation: "vertical"
    spacing: dp(8)
    padding: dp(12)
    canvas.before:
        Color:
            rgba: (0.965, 0.95, 1, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        size_hint_y: None
        height: dp(58)
        Label:
            text: "Notre Agenda"
            color: (0.25, 0.12, 0.42, 1)
            bold: True
            font_size: "24sp"
            halign: "left"
            valign: "middle"
            text_size: self.size
        Button:
            text: "+ Ajouter"
            size_hint_x: None
            width: dp(112)
            background_normal: ""
            background_color: (0.42, 0.25, 0.68, 1)
            on_release: app.open_event_form()
    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(6)
        Spinner:
            id: view_filter
            text: "À venir"
            values: ["À venir", "Aujourd'hui", "Passés", "Tous"]
            background_normal: ""
            background_color: (0.86, 0.81, 0.94, 1)
            color: (0.2, 0.12, 0.3, 1)
            on_text: app.refresh_events()
        Spinner:
            id: person_filter
            text: "Toutes les personnes"
            values: ["Toutes les personnes"]
            background_normal: ""
            background_color: (0.86, 0.81, 0.94, 1)
            color: (0.2, 0.12, 0.3, 1)
            on_text: app.refresh_events()
    BoxLayout:
        size_hint_y: None
        height: dp(42)
        spacing: dp(6)
        TextInput:
            id: search
            hint_text: "Rechercher..."
            multiline: False
            on_text: app.refresh_events()
        Button:
            text: "Calendrier"
            size_hint_x: None
            width: dp(112)
            on_release: app.open_calendar()
    Label:
        id: summary
        text: "Vos rendez-vous et tâches"
        size_hint_y: None
        height: dp(28)
        color: (0.35, 0.28, 0.42, 1)
        halign: "left"
        text_size: self.size
    ScrollView:
        do_scroll_x: False
        GridLayout:
            id: event_list
            cols: 1
            spacing: dp(8)
            size_hint_y: None
            height: self.minimum_height
    BoxLayout:
        size_hint_y: None
        height: dp(46)
        spacing: dp(6)
        Button:
            text: "Personnes"
            background_normal: ""
            background_color: (0.78, 0.7, 0.9, 1)
            color: (0.2, 0.12, 0.3, 1)
            on_release: app.open_people()
        Button:
            text: "Sauvegarder"
            background_normal: ""
            background_color: (0.78, 0.7, 0.9, 1)
            color: (0.2, 0.12, 0.3, 1)
            on_release: app.backup_data()
        Button:
            text: "Restaurer"
            background_normal: ""
            background_color: (0.78, 0.7, 0.9, 1)
            color: (0.2, 0.12, 0.3, 1)
            on_release: app.restore_data()
        Button:
            text: "Exporter PDF"
            background_normal: ""
            background_color: (0.78, 0.7, 0.9, 1)
            color: (0.2, 0.12, 0.3, 1)
            on_release: app.make_pdf()
"""

def nice_date(iso):
    try:
        d = datetime.strptime(iso, "%Y-%m-%d").date()
    except ValueError:
        return iso
    delta = (d - date.today()).days
    if delta in (0, 1):
        return ("Aujourd'hui", "Demain")[delta]
    days = "lun. mar. mer. jeu. ven. sam. dim.".split()
    return f"{days[d.weekday()]} {d:%d/%m/%Y}"

def next_date(iso, recurrence):
    d = datetime.strptime(iso, "%Y-%m-%d").date()
    if recurrence == "Quotidienne":
        return (d + timedelta(days=1)).isoformat()
    if recurrence == "Hebdomadaire":
        return (d + timedelta(weeks=1)).isoformat()
    months = {"Mensuelle": 1, "Annuelle": 12}.get(recurrence)
    if not months:
        return None
    year, month = divmod(d.year * 12 + d.month - 1 + months, 12)
    day = min(d.day, calendar.monthrange(year, month + 1)[1])
    return date(year, month + 1, day).isoformat()

class AgendaRoot(BoxLayout):
    pass

class NotreAgendaApp(App):
    def build(self):
        self.title = "Notre Agenda"
        self.db = Database(self.user_data_dir)
        self.db.seed_categories()
        self.db.seed_people()
        Builder.load_string(KV)
        root = AgendaRoot()
        self.root_widget = root
        self.refresh_people_filter()
        self.refresh_events()
        return root

    def popup_message(self, title, message):
        Popup(title=title, content=Label(text=message), size_hint=(.88, .35)).open()

    def refresh_people_filter(self):
        people = self.db.people()
        spinner = self.root_widget.ids.person_filter
        spinner.values = ["Toutes les personnes"] + [p["name"] for p in people]

    def refresh_events(self, *_):
        if not hasattr(self, "root_widget"):
            return
        box = self.root_widget.ids.event_list
        box.clear_widgets()
        view = self.root_widget.ids.view_filter.text
        person = self.root_widget.ids.person_filter.text
        rows = self.db.events()
        today = date.today().isoformat()
        if view == "À venir":
            rows = [r for r in rows if r["event_date"] >= today and r["status"] not in ("Annulé", "Terminé")]
        elif view == "Aujourd'hui":
            rows = [r for r in rows if r["event_date"] == today]
        elif view == "Passés":
            rows = [r for r in rows if r["event_date"] < today]
        if person != "Toutes les personnes":
            rows = [r for r in rows if r["person"] == person]
        query = self.root_widget.ids.search.text.strip().lower()
        if query:
            rows = [r for r in rows if query in
                    f"{r['title']} {r['place']} {r['notes']} {r['category']}".lower()]
        self.root_widget.ids.summary.text = f"{len(rows)} élément(s) affiché(s)"
        if not rows:
            box.add_widget(Label(text="Aucun rendez-vous dans cette vue.", color=(.35,.28,.42,1),
                                 size_hint_y=None, height=dp(60)))
        for event in rows:
            card = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(4),
                             size_hint_y=None, height=dp(132))
            card.canvas.before.clear()
            from kivy.graphics import Color, RoundedRectangle
            with card.canvas.before:
                Color(.91, .87, .97, 1)
                card.bg = RoundedRectangle(pos=card.pos, size=card.size, radius=[12])
            card.bind(pos=lambda inst, val: setattr(inst.bg, "pos", val),
                      size=lambda inst, val: setattr(inst.bg, "size", val))
            title = Label(text=f"{event['category']} : {event['title']}",
                          bold=True, color=(.23,.12,.37,1), halign="left",
                          size_hint_y=None, height=dp(28), shorten=True)
            title.bind(size=lambda w, v: setattr(w, "text_size", v))
            details = Label(text=f"{nice_date(event['event_date'])}  •  {event['event_time']}   |   {event['person'] or 'Personne non précisée'}\n"
                                 f"{event['place'] or 'Lieu non précisé'}   •   Priorité : {event['priority']}\n"
                                 f"{event['notes'][:90]}",
                            color=(.28,.23,.34,1), halign="left", valign="middle")
            details.bind(size=lambda w, v: setattr(w, "text_size", v))
            actions = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
            edit = Button(text="Modifier", background_normal="", background_color=(.55,.4,.75,1))
            done = Button(text="Terminer", background_normal="", background_color=(.25,.58,.42,1))
            delete = Button(text="Supprimer", background_normal="", background_color=(.72,.3,.38,1))
            edit.bind(on_release=lambda _b, e=event: self.open_event_form(e))
            done.bind(on_release=lambda _b, e=event: self.mark_done(e["id"]))
            delete.bind(on_release=lambda _b, e=event: self.delete_event(e["id"]))
            for text, action in (("Rappel", add_reminder), ("Trajet", open_route)):
                button = Button(text=text)
                button.bind(on_release=lambda _b, e=event, f=action: f(e))
                actions.add_widget(button)
            actions.add_widget(edit); actions.add_widget(done); actions.add_widget(delete)
            card.add_widget(title); card.add_widget(details); card.add_widget(actions)
            box.add_widget(card)

    def open_calendar(self):
        show_calendar(self.db.events())

    def mark_done(self, event_id):
        event = next((e for e in self.db.events() if e["id"] == event_id), None)
        if event is None or event["status"] == "Terminé":
            return
        self.db.update_status(event_id, "Terminé")
        following = next_date(event["event_date"], event["recurrence"])
        if following:
            self.db.add_event(dict(event, event_date=following))
        self.refresh_events()

    def delete_event(self, event_id):
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        content.add_widget(Label(text="Supprimer définitivement cet élément ?"))
        buttons = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        pop = Popup(title="Confirmation", content=content, size_hint=(.85,.3))
        yes = Button(text="Supprimer", background_color=(.72,.3,.38,1))
        no = Button(text="Annuler")
        yes.bind(on_release=lambda *_: (self.db.delete_event(event_id), pop.dismiss(), self.refresh_events()))
        no.bind(on_release=pop.dismiss)
        buttons.add_widget(yes); buttons.add_widget(no); content.add_widget(buttons)
        pop.open()

    def open_event_form(self, event=None):
        editing = event is not None
        form = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(10), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(form)
        fields = {}
        def add_field(key, hint, default=""):
            widget = TextInput(text=str(default or ""), hint_text=hint, multiline=False,
                               size_hint_y=None, height=dp(40))
            fields[key] = widget
            form.add_widget(widget)
        add_field("title", "Intitulé *", event["title"] if editing else "")
        add_field("event_date", "Date AAAA-MM-JJ", event["event_date"] if editing else date.today().isoformat())
        add_field("event_time", "Heure HH:MM", event["event_time"] if editing else "09:00")
        add_field("place", "Lieu / adresse", event["place"] if editing else "")
        add_field("notes", "Notes", event["notes"] if editing else "")
        people = [p["name"] for p in self.db.people()] or ["Moi"]
        person_spinner = Spinner(text=(event["person"] if editing and event["person"] else people[0]),
                                 values=people, size_hint_y=None, height=dp(40))
        category_rows = self.db.categories()
        categories = [c["name"] for c in category_rows]
        category_spinner = Spinner(text=(event["category"] if editing else (categories[0] if categories else "Personnel")),
                                   values=categories, size_hint_y=None, height=dp(40))
        priority_spinner = Spinner(text=(event["priority"] if editing else "Normale"),
                                   values=["Basse", "Normale", "Haute", "Urgente"],
                                   size_hint_y=None, height=dp(40))
        recurrence_spinner = Spinner(text=(event["recurrence"] if editing else "Aucune"),
                                     values=["Aucune", "Quotidienne", "Hebdomadaire", "Mensuelle", "Annuelle"],
                                     size_hint_y=None, height=dp(40))
        checklist = TextInput(text=(event["checklist"] if editing else ""),
                              hint_text="Liste de tâches (une ligne par tâche)", multiline=True,
                              size_hint_y=None, height=dp(70))
        for label, widget in [("Personne", person_spinner), ("Catégorie", category_spinner),
                              ("Priorité", priority_spinner), ("Récurrence", recurrence_spinner),
                              ("Checklist", checklist)]:
            form.add_widget(Label(text=label, size_hint_y=None, height=dp(20)))
            form.add_widget(widget)
        buttons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        save = Button(text="Enregistrer", background_normal="", background_color=(.42,.25,.68,1))
        cancel = Button(text="Annuler")
        buttons.add_widget(save); buttons.add_widget(cancel); form.add_widget(buttons)
        popup = Popup(title="Modifier le rendez-vous" if editing else "Nouveau rendez-vous",
                      content=scroll, size_hint=(.94,.92), auto_dismiss=False)
        def do_save(*_):
            try:
                try:
                    day = datetime.strptime(fields["event_date"].text.strip(), "%Y-%m-%d")
                    hour = datetime.strptime(fields["event_time"].text.strip(), "%H:%M")
                except ValueError:
                    raise ValueError("Date : AAAA-MM-JJ, heure : HH:MM.")
                if not fields["title"].text.strip():
                    raise ValueError("L'intitulé est obligatoire.")
                payload = {k: v.text.strip() for k,v in fields.items()}
                payload.update(event_date=day.strftime("%Y-%m-%d"),
                               event_time=hour.strftime("%H:%M"))
                payload.update(person=person_spinner.text, category=category_spinner.text,
                               priority=priority_spinner.text, recurrence=recurrence_spinner.text,
                               checklist=checklist.text.strip())
                if editing:
                    self.db.update_event(event["id"], payload)
                else:
                    self.db.add_event(payload)
                popup.dismiss()
                self.refresh_events()
            except ValueError as exc:
                self.popup_message("Vérification", str(exc) or "Vérifie le format de la date et de l'heure.")
        save.bind(on_release=do_save); cancel.bind(on_release=popup.dismiss)
        popup.open()

    def open_people(self):
        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        listing = Label(text="Personnes enregistrées : " + ", ".join(p["name"] for p in self.db.people()),
                        size_hint_y=None, height=dp(55), color=(.25,.15,.35,1))
        inp = TextInput(hint_text="Nom de la nouvelle personne", multiline=False,
                        size_hint_y=None, height=dp(42))
        buttons = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        pop = Popup(title="Gestion des personnes", content=content, size_hint=(.9,.4))
        add = Button(text="Ajouter")
        close = Button(text="Fermer")
        def add_person(*_):
            name = inp.text.strip()
            if name:
                self.db.add_person(name)
                inp.text = ""
                listing.text = "Personnes enregistrées : " + ", ".join(p["name"] for p in self.db.people())
                self.refresh_people_filter()
        add.bind(on_release=add_person); close.bind(on_release=pop.dismiss)
        content.add_widget(listing); content.add_widget(inp)
        buttons.add_widget(add); buttons.add_widget(close); content.add_widget(buttons)
        pop.open()

    def backup_data(self):
        path = str(Path(self.user_data_dir) / "notre_agenda_backup.json")
        export_backup(self.db, path)
        self.popup_message("Sauvegarde créée", f"Fichier :\n{path}\n\nCopie ce fichier dans un endroit sûr.")

    def restore_data(self):
        path = Path(self.user_data_dir) / "notre_agenda_backup.json"
        if not path.exists():
            self.popup_message("Restauration", "Aucune sauvegarde trouvée.")
            return
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        content.add_widget(Label(text="Remplacer toutes les données\npar la dernière sauvegarde ?"))
        pop = Popup(title="Confirmation", content=content, size_hint=(.88, .35))
        buttons = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        yes = Button(text="Restaurer")
        no = Button(text="Annuler")

        def restore(*_):
            pop.dismiss()
            try:
                import_backup(self.db, str(path))
            except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
                self.popup_message("Restauration impossible", str(exc))
                return
            self.refresh_people_filter()
            self.refresh_events()

        yes.bind(on_release=restore)
        no.bind(on_release=pop.dismiss)
        buttons.add_widget(yes)
        buttons.add_widget(no)
        content.add_widget(buttons)
        pop.open()

    def make_pdf(self):
        path = str(Path(self.user_data_dir) / "planning_notre_agenda.pdf")
        try:
            export_pdf(self.db.events(), path)
            self.popup_message("PDF créé", f"Fichier :\n{path}")
        except RuntimeError as exc:
            self.popup_message("Export PDF", str(exc))

if __name__ == "__main__":
    NotreAgendaApp().run()

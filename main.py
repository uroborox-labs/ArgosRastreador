import re
import argparse
from rich import style
from textual.app import App, ComposeResult
from textual.containers import Vertical, Horizontal
from textual.widgets import DataTable, Input, SelectionList, Static, Header, Footer, TextArea
from textual.binding import Binding
from rich.text import Text
import maxminddb
from pathlib import Path
from datetime import datetime

PROJECT_NAME = "ArgosRastreador"
LICENSE = "GPL-3.0-or-later"
COPYRIGHT = "© 2026 Uroborox Labs"
__version__ = "1.1.1"
__author__ = "Uroborox"
__description__ = "Visor interactivo de logs basado en expresiones regulares, filtros dinámicos y georreferenciación de IPs"

# TODO Patrón modificable
# TODO Comando para probar regex y logs
pattern = re.compile(
    r'^(?P<ip>\S+)\s+'
    r'(?P<ident>\S+)\s+'
    r'(?P<user>\S+)\s+'
    r'\[(?P<datetime>[^\]]+)\]\s+'
    r'"(?P<request>[^"]*)"\s+'
    r'(?P<status>\d{3})\s+'
    r'(?P<size>\S+)\s*'
    r'"(?P<referer>[^"]*)"\s*'
    r'"(?P<agent>[^"]*)"$'
)

NOTES_DIR = Path.home() / ".argos/rastreador/"
NOTES_DIR.mkdir(parents=True, exist_ok=True)

def get_args():
    parser = argparse.ArgumentParser(
        description=__description__,
        add_help=False
    )

    parser.add_argument("--info", action="store_true")
    parser.add_argument("--version", action="store_true")

    known_args, remaining = parser.parse_known_args()

    if known_args.info:
        print(f"""
{PROJECT_NAME}
Version: {__version__}
Autor: {__author__}
Descripción: {__description__}

Licencia: {LICENSE}

{COPYRIGHT})
""")
        raise SystemExit

    # segundo parser para los obligatorios
    parser = argparse.ArgumentParser(description=__description__)

    parser.add_argument("log_file")
    parser.add_argument("geo_ip_file")

    parser.add_argument("--note", default=None)

    return parser.parse_args(remaining)

class LogViewApp(App):

    CSS = """
            Screen {
                layout: vertical;
            }

            Header {
                height: 1;
            }

            Horizontal {

                width: 100%;
            }

            #filters_bar {
                height: auto;
            }

            .filter-group {
                width: 1fr;
                margin: 1;
                height: auto;
            }

            .filter-title {
                text-style: bold;
                height: 1;
                text-align: center;
            }

            #body {
                height: 1fr
            }

            #main_area {
                height: 1fr;
            }

            #table {
                width: 2fr;
            }

            #notes_panel {
                width: 1fr;
            }

            #notes_editor {
                height: 1fr;
            }

            .hidden {
                display: none;
            }

        """
    BINDINGS = [
         ("ctrl+n", "toggle_notes", "Alternar Notas"),
         ("ctrl+s", "save_note", "Guardar Notas"),
         Binding("q", "quit", "Salir"),
     ]
     
    def __init__(self, log_file, geo_ip_file, note_file=None):
        super().__init__()

        self.log_file = log_file
        self.geo_ip_file = geo_ip_file

        # Si no se pasa --note usa la fecha actual
        if note_file:
            self.note_path = Path(note_file)
        else:
            today = datetime.now().strftime("%d%m%Y")
            self.note_path = NOTES_DIR / f"{today}.md"

    def compose(self) -> ComposeResult:

        yield Header()

        yield Vertical(
            # TODO creación de filtros de manera dinamica
            Horizontal(
                Vertical(
                    Static("Fecha", classes="filter-title"),
                    SelectionList(id="date_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("País", classes="filter-title"),
                    Input(placeholder="Country", id="country_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("IP", classes="filter-title"),
                    Input(placeholder="IP", id="ip_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("Estado", classes="filter-title"),
                    Input(placeholder="Status", id="status_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("Request", classes="filter-title"),
                    Input(placeholder="Request filters", id="request_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("Referer", classes="filter-title"),
                    Input(placeholder="Referer filters", id="referer_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("Agent", classes="filter-title"),
                    Input(placeholder="Agent filters", id="agent_filter"),
                    classes="filter-group",
                ),
                Vertical(
                    Static("Size", classes="filter-title"),
                    Input(placeholder="Size filters", id="size_filter"),
                    classes="filter-group",
                ),
                id="filters_bar",
            ),
            Horizontal(

                DataTable(id="table"),

                Vertical(
                    Static(f"Notes: {self.note_path.name}", id="notes_title"),
                    TextArea(id="notes_editor"),
                    id="notes_panel",
                ),

                id="main_area",
            ),
        )

        yield Footer()

    def on_mount(self) -> None:
        self.logs = []
        self.day_filter = []
        self.ip_filter = ""
        self.status_filter = ""
        self.size_filter = 0
        self.table = self.query_one("#table", DataTable)
        self.selection_dates = self.query_one("#date_filter", SelectionList)
        self.request_filters = []
        self.referer_filters = []
        self.agent_filters = []
        self.ip_filters = []
        self.country_filters = []
        self.enable_country = False
        editor = self.query_one("#notes_editor", TextArea)

        if self.note_path.exists():
            editor.text = self.note_path.read_text(encoding="utf-8")
            # TODO creación de tablas de manera dinamica
        self.table.add_columns(
            "Country",
            "IP",
            "Fecha",
            "Request",
            "Status",
            "Size",
            "Referer",
            "Agent"
        )

        # TODO: Pantalla de carga
        self.load_logs()
        self.load_dates()


        self.populate_table()

    def load_logs(self):
        with open(self.log_file, "r") as log:
            for line in log:
                line = line.strip()

                m = pattern.match(line)

                if m:
                    data = m.groupdict()
                    self.logs.append(data)

    def load_dates(self):
        unique_dates = set()

        for data in self.logs:
            day = data["datetime"].split(":")[0]
            unique_dates.add(day)

        sort_dates = sorted(unique_dates)


        for day in sort_dates:
            self.selection_dates.add_option((day,day))

    def parse_filters(self, value: str):

        filters = []

        if not value.strip():
            return filters

        parts = value.split(",")

        for part in parts:

            part = part.strip()

            if not part:
                continue

            if part.startswith("-"):
                filters.append(("exclude", part[1:].lower()))

            else:
                if part.startswith("+"):
                    part = part[1:]

                filters.append(("include", part.lower()))

        return filters

    def match_filters(self, value, filters, exact=False):

        if not filters:
            return True

        value = str(value).lower()

        includes = []
        excludes = []

        for mode, pattern in filters:

            if mode == "include":
                includes.append(pattern)

            elif mode == "exclude":
                excludes.append(pattern)

        if exact:
            if includes and value not in includes:
                return False

            if value in excludes:
                return False

        else:
            if includes and not any(p in value for p in includes):
                return False

            if any(p in value for p in excludes):
                return False

        return True

    def populate_table(self):
        self.table.clear()

        reader = maxminddb.open_database(self.geo_ip_file)

        country_cache = {}

        for data in self.logs:

            day = data["datetime"].split(":")[0]

            if self.day_filter and day not in self.day_filter:
                continue

            ip = data["ip"]

            if ip not in country_cache:
                result = reader.get(ip) or {}

                country_cache[ip] = (result.get("country", {}).get("iso_code", "--")

                )
            if not self.match_filters(country_cache[ip], self.country_filters):
                continue
            if not self.match_filters(data["ip"], self.ip_filters):
                continue

            if not self.match_filters(data["status"], self.status_filter):
                continue

            if not self.match_filters(data["request"], self.request_filters):
                continue

            if not self.match_filters(data["referer"], self.referer_filters):
                continue

            if not self.match_filters(data["agent"], self.agent_filters):
                continue

            if data["size"] != "-":
                if self.size_filter >= int(data["size"]):
                    continue

            status = data["status"]

            if status.startswith("2"):
                color = "green"
            elif status.startswith("1"):
                color = "blue"
            elif status.startswith("3"):
                color = "yellow1"
            elif status.startswith("4"):
                color = "orange1"
            elif status.startswith("5"):
                color = "red"
            else:
                color = "white"


            self.table.add_row(
                country_cache[ip],
                data["ip"],
                data["datetime"],
                Text(data["request"], style=color),
                Text(status, style=color),
                data["size"],
                data["referer"],
                data["agent"],
            )

    def on_selection_list_selection_toggled(
            self,
            event: SelectionList.SelectionToggled
    ) -> None:

        self.day_filter = list(event.selection_list.selected)

        if not self.day_filter:
            self.populate_table()
            return

        self.populate_table()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        input_id = event.input.id
        
        if input_id == "ip_filter":
            #            self.ip_filter = event.value
            self.ip_filters = self.parse_filters(event.value)
        elif input_id == "country_filter":
            self.country_filters = self.parse_filters(event.value)

        elif input_id == "status_filter":
            #self.status_filter = event.value
            self.status_filter = self.parse_filters(event.value)

        elif input_id == "request_filter":
            self.request_filters = self.parse_filters(event.value)

        elif input_id == "referer_filter":
            self.referer_filters = self.parse_filters(event.value)

        elif input_id == "agent_filter":
            self.agent_filters = self.parse_filters(event.value)
        elif input_id == "size_filter":
            self.size_filter = int(event.value)

        self.populate_table()
        
    def action_toggle_notes(self):

        panel = self.query_one("#notes_panel")

        if panel.styles.display == "none":
            panel.styles.display = "block"
        else:
            panel.styles.display = "none"

    def action_save_note(self):

        editor = self.query_one("#notes_editor", TextArea)

        self.note_path.write_text(
            editor.text,
            encoding="utf-8"
        )

        self.notify(
            f"Nota guardada: {self.note_path}",
            timeout=2
        )


if __name__ == "__main__":
    args = get_args()
    app = LogViewApp(
        args.log_file,
        args.geo_ip_file,
        args.note
    )

    app.run()

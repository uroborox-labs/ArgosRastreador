import re
import argparse
from rich import style
from textual.app import App, ComposeResult
from textual.containers import Vertical, Horizontal
from textual.widgets import DataTable, Input, SelectionList, Static, Header, Footer
from textual.binding import Binding
from rich.text import Text
import maxminddb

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

def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("log_file", help="Ruta del archivo de log")
    parser.add_argument("geo_ip_file", help="Ruta del archivo de GeoIP")
    return parser.parse_args()


class LogViewApp(App):

    CSS = """
            Screen {
                layout: vertical;
            }

            Header {
                height: 1;
            }

            Horizontal {
                height: auto;
                width: 100%;
            }

            #date_filter {
                width: 1fr;
                margin: 1;
            }

            #country_filter {
                width: 1fr;
                margin: 1;
            }

            #ip_filter {
                width: 1fr;
                margin: 1;
            }

            #status_filter {
                width: 1fr;
                margin: 1;
            }

            #request_filter {
                width: 1fr;
                margin: 1;
            }

            #referer_filter {
                width: 1fr;
                margin: 1;
            }

            #agent_filter {
                width: 1fr;
                margin: 1;
            }

            #table {
                height: 1fr;
                width: 100%;
            }

        """
    BINDINGS = [
        Binding("q", "quit", "Salir"),
        Binding("d", "enable_country", "Habilitar País de origen"),
    ]

    def compose(self) -> ComposeResult:

        yield Header()

        yield Horizontal(
            SelectionList(id="date_filter"),
            #Input(placeholder="IP",id="ip_search"),
            Input(placeholder="Country", id="country_filter"),
            Input(placeholder="IP", id="ip_filter"),
            Input(placeholder="Status",id="status_filter"),
            Input(placeholder="Request filters", id="request_filter"),
            Input(placeholder="Referer filters", id="referer_filter"),
            Input(placeholder="Agent filters", id="agent_filter"),
        )

        yield DataTable(id="table")
        yield Footer()

    def on_mount(self) -> None:
        self.logs = []
        self.day_filter = []
        self.ip_filter = ""
        self.status_filter = ""
        self.table = self.query_one("#table", DataTable)
        self.selection_dates = self.query_one("#date_filter", SelectionList)
        self.request_filters = []
        self.referer_filters = []
        self.agent_filters = []
        self.ip_filters = []
        self.country_filters = []
        self.enable_country = False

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

                country_cache[ip] = (
                    result.get("country", {})
                        .get("iso_code", "--")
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

            
            if not self.match_filters(data["agent"], self.agent_filters):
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
        
        self.populate_table()

    def action_enable_country(self):
        self.enable_country = not self.enable_country
        self.populate_table()


if __name__ == "__main__":
    args = get_args()

    app = LogViewApp()
    app.log_file = args.log_file
    app.geo_ip_file = args.geo_ip_file

    app.run()
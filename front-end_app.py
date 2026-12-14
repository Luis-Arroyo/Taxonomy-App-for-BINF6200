# Luis Arroyo
# final_app.py  -- Dash frontend for the NCBI Taxonomy project
# Run the API first:   uvicorn api:app --reload
# Then run this app:   python3 front-end_app.py
import math
import urllib.parse

import dash
import requests
from dash import Input, Output, State, dcc, html

# Base URL of your FastAPI server
API_BASE = "http://127.0.0.1:8000"
PER_PAGE = 10

app = dash.Dash(__name__, suppress_callback_exceptions=True)
server = app.server  # for deployment if needed

app.layout = html.Div(
    [dcc.Location(id="url", refresh=False), html.Div(id="page-content")],
    style={"backgroundColor": "#eef1f5", "minHeight": "100vh", "padding": "20px 0"},
)

# -----------------------
# Styling constants
# -----------------------
container_style = {
    "maxWidth": "900px",
    "margin": "auto",
    "padding": "20px 30px 30px 30px",
    "backgroundColor": "#ffffff",
    "borderRadius": "10px",
    "fontFamily": "Arial, sans-serif",
    "boxShadow": "0px 0px 10px rgba(0,0,0,0.1)",
}
header_style = {"color": "#333", "textAlign": "center", "marginBottom": "20px"}
subheader_style = {"color": "#333", "textAlign": "center", "marginTop": "30px"}
text_style = {"fontSize": "18px", "color": "#333"}
link_style = {"textDecoration": "none", "color": "#007BFF", "fontWeight": "bold"}
button_style = {
    "padding": "10px 20px",
    "fontSize": "16px",
    "marginTop": "10px",
    "backgroundColor": "#007BFF",
    "color": "#fff",
    "border": "none",
    "borderRadius": "5px",
    "cursor": "pointer",
}
input_style = {
    "width": "100%",
    "padding": "10px",
    "fontSize": "16px",
    "marginBottom": "10px",
    "boxSizing": "border-box",
}
cell_style = {"border": "1px solid #ccc", "padding": "8px"}
head_style = {**cell_style, "backgroundColor": "#f0f0f0", "textAlign": "left"}
table_style = {"width": "100%", "borderCollapse": "collapse", "marginBottom": "20px"}


# ---------------------------
# Helpers
# ---------------------------
def search_href(keyword, mode, page):
    return (
        f"/search?keyword={urllib.parse.quote(str(keyword))}"
        f"&mode={urllib.parse.quote(str(mode))}&page={page}"
    )


def taxon_href(tax_id, search_params=None):
    """Link to a taxon page, carrying along the original search so that
    'Back to Search Results' still works after navigating parent/child links."""
    href = f"/taxon?tax_id={tax_id}"
    if search_params and all(k in search_params for k in ("keyword", "mode", "page")):
        href += (
            f"&keyword={urllib.parse.quote(str(search_params['keyword']))}"
            f"&mode={urllib.parse.quote(str(search_params['mode']))}"
            f"&page={search_params['page']}"
        )
    return href


def error_box(message):
    return html.Div(
        [render_home_link(), html.P(message, style={"color": "#b00020", "fontSize": "16px"})],
        style=container_style,
    )


# ---------------------------
# Page renderer functions
# ---------------------------
def render_home_link():
    return html.Div(dcc.Link("Home", href="/", style=link_style), style={"marginBottom": "20px"})


def render_landing_page():
    return html.Div(
        [
            render_home_link(),
            html.H1("NCBI Taxonomy Search", style=header_style),
            dcc.Input(
                id="search-keyword",
                type="text",
                placeholder="Enter search keyword",
                style=input_style,
                value="",
                debounce=False,
            ),
            dcc.Dropdown(
                id="search-mode",
                options=[
                    {"label": "Contains", "value": "contains"},
                    {"label": "Starts With", "value": "starts with"},
                    {"label": "Ends With", "value": "ends with"},
                ],
                value="contains",
                clearable=False,
                style={"marginBottom": "10px"},
            ),
            html.Button("Search", id="search-button", n_clicks=0, style=button_style),
            html.Div(id="landing-message", style={"color": "#b00020", "marginTop": "10px"}),
        ],
        style=container_style,
    )


def render_search_results_page(keyword, mode, page):
    params = {"keyword": keyword, "mode": mode, "page": page, "per_page": PER_PAGE}
    try:
        response = requests.get(f"{API_BASE}/search", params=params, timeout=30)
        if response.status_code != 200:
            return error_box(f"Error fetching search results: {response.status_code}: {response.text}")
        data = response.json()
    except Exception as e:
        return error_box(f"Error fetching search results: {e}")

    results = data.get("results", [])
    total_count = data.get("total_count", 0)
    prev_page = data.get("prev_page", False)
    next_page = data.get("next_page", False)
    total_pages = max(1, math.ceil(total_count / PER_PAGE))

    table_rows = []
    for item in results:
        tax_id = item.get("tax_id")
        link = dcc.Link(
            str(tax_id),
            href=taxon_href(tax_id, {"keyword": keyword, "mode": mode, "page": page}),
            style=link_style,
        )
        table_rows.append(
            html.Tr(
                [
                    html.Td(link, style=cell_style),
                    html.Td(item.get("name_txt"), style=cell_style),
                    html.Td(item.get("name_class"), style=cell_style),
                ]
            )
        )

    if table_rows:
        table = html.Table(
            [
                html.Thead(
                    html.Tr(
                        [
                            html.Th("Taxonomy ID", style=head_style),
                            html.Th("Name", style=head_style),
                            html.Th("Class", style=head_style),
                        ]
                    )
                ),
                html.Tbody(table_rows),
            ],
            style=table_style,
        )
    else:
        table = html.P("No results found.", style={"textAlign": "center", "color": "#555"})

    # Previous / Next controls (always occupy their slot so layout doesn't jump)
    prev_control = (
        dcc.Link("« Previous", href=search_href(keyword, mode, page - 1), style=link_style)
        if prev_page
        else html.Span("« Previous", style={"color": "#aaa"})
    )
    next_control = (
        dcc.Link("Next »", href=search_href(keyword, mode, page + 1), style=link_style)
        if next_page
        else html.Span("Next »", style={"color": "#aaa"})
    )

    counter_info = html.Div(
        f"Total results: {total_count} | Page: {page} of {total_pages}",
        style={"textAlign": "center", "marginTop": "20px", "color": "#555"},
    )

    return html.Div(
        [
            render_home_link(),
            html.H1(f"Search Results for '{keyword}' ({mode})", style=header_style),
            table,
            html.Div(
                [prev_control, next_control],
                style={"display": "flex", "justifyContent": "space-between", "marginBottom": "20px"},
            ),
            counter_info,
        ],
        style=container_style,
    )


def render_taxon_detail_page(tax_id, search_params=None):
    try:
        response = requests.get(f"{API_BASE}/taxa", params={"tax_id": tax_id}, timeout=30)
        if response.status_code == 404:
            return error_box(f"Taxon {tax_id} was not found.")
        if response.status_code != 200:
            return error_box(f"Error fetching taxon details: {response.status_code}: {response.text}")
        data = response.json()
    except Exception as e:
        return error_box(f"Error fetching taxon details: {e}")

    sci_name = data.get("scientific_name")
    title = f"Taxon Details: {data.get('tax_id')}"
    if sci_name:
        title += f" ({sci_name})"

    details = [
        render_home_link(),
        html.H1(title, style=header_style),
        html.P(f"Taxon ID: {data.get('tax_id')}", style=text_style),
        html.P(f"Rank: {data.get('rank')}", style=text_style),
    ]

    # ---- Parent ----
    parent = data.get("parent")
    if parent:
        parent_label = (
            f"{parent['scientific_name']} ({parent['tax_id']})"
            if parent.get("scientific_name")
            else str(parent["tax_id"])
        )
        details.append(
            html.P(
                ["Parent: ", dcc.Link(parent_label, href=taxon_href(parent["tax_id"], search_params), style=link_style)],
                style=text_style,
            )
        )
    else:
        details.append(html.P("No Parent", style=text_style))

    # ---- Children ----
    children = data.get("children", [])
    details.append(html.H2("Children", style=subheader_style))
    if children:
        child_rows = []
        for child in children:
            child_id = child.get("tax_id")
            child_name = child.get("scientific_name") or f"Taxon {child_id}"
            child_rows.append(
                html.Tr(
                    [
                        html.Td(child_name, style=cell_style),
                        html.Td(child.get("rank", "N/A"), style=cell_style),
                        html.Td(
                            dcc.Link(str(child_id), href=taxon_href(child_id, search_params), style=link_style),
                            style=cell_style,
                        ),
                    ]
                )
            )
        details.append(
            html.Table(
                [
                    html.Thead(
                        html.Tr(
                            [
                                html.Th("Scientific Name", style=head_style),
                                html.Th("Rank", style=head_style),
                                html.Th("Taxon ID", style=head_style),
                            ]
                        )
                    ),
                    html.Tbody(child_rows),
                ],
                style=table_style,
            )
        )
    else:
        details.append(html.P("No Children", style={"textAlign": "center", "color": "#555"}))

    # ---- Names ----
    names = data.get("names", [])
    details.append(html.H2("Names", style=subheader_style))
    if names:
        name_rows = []
        for n in names:
            row_style = {**cell_style}
            if n.get("is_scientific"):
                row_style["fontWeight"] = "bold"
                row_style["backgroundColor"] = "#eaf4ff"
            name_rows.append(
                html.Tr(
                    [
                        html.Td(n.get("name_txt"), style=row_style),
                        html.Td(n.get("name_class"), style=row_style),
                    ]
                )
            )
        details.append(
            html.Table(
                [
                    html.Thead(
                        html.Tr([html.Th("Name", style=head_style), html.Th("Class", style=head_style)])
                    ),
                    html.Tbody(name_rows),
                ],
                style=table_style,
            )
        )
    else:
        details.append(html.P("No names available", style={"textAlign": "center", "color": "#555"}))

    # ---- Back to search results ----
    if search_params and all(k in search_params for k in ("keyword", "mode", "page")):
        details.append(
            dcc.Link(
                "Back to Search Results",
                href=search_href(search_params["keyword"], search_params["mode"], search_params["page"]),
                style={**link_style, "marginTop": "20px", "display": "block", "textAlign": "center"},
            )
        )

    return html.Div(details, style=container_style)


# -----------------------
# Callbacks
# -----------------------
@app.callback(
    Output("page-content", "children"),
    [Input("url", "pathname"), Input("url", "search")],
)
def display_page(pathname, search):
    query = {}
    if search:
        query = dict(urllib.parse.parse_qsl(search.lstrip("?")))

    if pathname in ["/", "/landing", None]:
        return render_landing_page()
    elif pathname == "/search":
        keyword = query.get("keyword", "")
        mode = query.get("mode", "contains")
        try:
            page = max(1, int(query.get("page", "1")))
        except ValueError:
            page = 1
        return render_search_results_page(keyword, mode, page)
    elif pathname == "/taxon":
        tax_id = query.get("tax_id")
        if tax_id is None:
            return error_box("No tax_id provided.")
        try:
            tax_id = int(tax_id)
        except ValueError:
            return error_box("Invalid tax_id.")
        return render_taxon_detail_page(tax_id, search_params=query)
    else:
        return error_box("404 Page Not Found")


@app.callback(
    [
        Output("url", "pathname"),
        Output("url", "search"),
        Output("landing-message", "children"),
    ],
    [Input("search-button", "n_clicks")],
    [State("search-keyword", "value"), State("search-mode", "value")],
    prevent_initial_call=True,
)
def redirect_to_search(n_clicks, keyword, mode):
    if n_clicks and keyword and keyword.strip():
        new_search = f"?keyword={urllib.parse.quote(keyword.strip())}&mode={urllib.parse.quote(mode)}&page=1"
        return "/search", new_search, ""
    return dash.no_update, dash.no_update, "Please enter a search keyword."


if __name__ == "__main__":
    app.run(debug=True, port=8050)

from ttkbootstrap.style.theme import Colors, ThemeDefinition

THEME_NAME = "cafetlu-warm"

PALETTE = {
    "primary": "#A9502F",
    "secondary": "#7A5B45",
    "success": "#5F7A4A",
    "info": "#4C7C8A",
    "warning": "#C98A2E",
    "danger": "#A33A31",
    "light": "#F3E6D6",
    "dark": "#4A3427",
    "bg": "#FBF4EA",
    "fg": "#3B2A20",
    "selectbg": "#EAD3BA",
    "selectfg": "#2F2118",
    "border": "#DDC9B2",
    "inputfg": "#3B2A20",
    "inputbg": "#FFFBF6",
    "active": "#E9D5BF",
}


def install(style):
    if THEME_NAME not in style.theme_names():
        style.register_theme(
            ThemeDefinition(THEME_NAME, Colors(**PALETTE), mode="light")
        )
    style.theme_use(THEME_NAME)
    try:
        style.configure(
            "Treeview",
            background="#FFF9F1",
            fieldbackground="#FFF9F1",
            foreground="#3B2A20",
            borderwidth=0,
            rowheight=30,
        )
        style.map(
            "Treeview",
            background=[("selected", "#EAD3BA")],
            foreground=[("selected", "#2F2118")],
        )
        style.configure(
            "Treeview.Heading",
            background="#EAD3BA",
            foreground="#4A3427",
            relief="flat",
            padding=(8, 6),
        )
        style.map("Treeview.Heading", background=[("active", "#E4D2C0")])
        style.configure("TNotebook.Tab", padding=(14, 8))
        style.configure("TLabelframe", background="#FBF4EA")
        style.configure("TLabelframe.Label", foreground="#4A3427")
    except Exception:
        pass
    return style

import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import numpy as np
from Option_Pricer import BSParams, price_with_position, bs_greeks, OptionKind, PositionKind

# -- CONFIGURATION --
app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.CYBORG,  # Dark premium theme
        dbc.icons.FONT_AWESOME,
        "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap"
    ],
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}]
)
app.title = "Option Pricer | Investment Fund"

# Colors
GOLD = "#f59e0b"
GOLD_LIGHT = "#fbbf24"
BG_DARK = "#060606"
CARD_BG = "#0d0d0d"
CARD_BORDER = "#1a1a1a"

# Custom dark Plotly template
CHART_TEMPLATE = {
    "layout": {
        "paper_bgcolor": CARD_BG,
        "plot_bgcolor": "rgba(13, 13, 13, 0.9)",
        "font": {"family": "Inter, sans-serif", "color": "#e5e5e5", "size": 12},
        "title": {"font": {"size": 14, "color": "#ffffff"}},
        "xaxis": {
            "gridcolor": "rgba(255, 255, 255, 0.05)",
            "linecolor": "rgba(255, 255, 255, 0.1)",
            "tickfont": {"color": "#a3a3a3"},
            "title": {"font": {"color": "#a3a3a3"}}
        },
        "yaxis": {
            "gridcolor": "rgba(255, 255, 255, 0.05)",
            "linecolor": "rgba(255, 255, 255, 0.1)",
            "tickfont": {"color": "#a3a3a3"},
            "title": {"font": {"color": "#a3a3a3"}}
        }
    }
}

# Options
KIND_OPTIONS = [
    {"label": "Call", "value": "call"},
    {"label": "Put", "value": "put"},
]

KIND_POSITIONS = [
    {"label": "Long", "value": "long"},
    {"label": "Short", "value": "short"},
]

DEFAULT_KIND = "call"
DEFAULT_POSITION = "long"


def _empty_fig(title: str = "") -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        template=CHART_TEMPLATE,
        title=dict(text=title, x=0.5),
        margin=dict(l=50, r=30, t=60, b=50),
        height=320
    )
    return fig


def _greeks_table(g: dict[str, float]) -> html.Div:
    order = [
        ("Δ Delta", "delta"),
        ("Γ Gamma", "gamma"),
        ("ν Vega", "vega"),
        ("Θ Theta", "theta"),
        ("ρ Rho", "rho")
    ]
    items = []
    for label, key in order:
        val = g.get(key, np.nan)
        items.append(
            dbc.Col([
                html.Div(label, className="text-muted", style={"fontSize": "0.75rem"}),
                html.Div(f"{val:+.4f}", className="font-monospace fw-bold", 
                        style={"fontSize": "1rem", "color": GOLD})
            ], className="text-center", xs=4, md=True)
        )
    return dbc.Row(items, className="g-3")


# --- INPUT CARD COMPONENT ---
def input_card(label, input_id, value, suffix=""):
    input_group_children = [
        dbc.Input(
            id=input_id,
            type="text",
            value=str(value),
            debounce=True,  # Wait for user to finish typing
            style={
                "backgroundColor": "#171717",
                "border": "1px solid #262626",
                "color": "#ffffff",
                "borderRadius": "8px"
            }
        )
    ]
    if suffix:
        input_group_children.append(
            dbc.InputGroupText(suffix, style={
                "backgroundColor": "#262626",
                "border": "1px solid #262626",
                "color": "#a3a3a3",
                "borderRadius": "0 8px 8px 0"
            })
        )
    
    return dbc.Card([
        dbc.CardBody([
            html.Label(label, style={"color": "#a3a3a3", "fontSize": "0.75rem", "marginBottom": "0.5rem"}),
            dbc.InputGroup(input_group_children, size="sm")
        ], className="py-2 px-3")
    ], style={
        "backgroundColor": CARD_BG,
        "border": f"1px solid {CARD_BORDER}",
        "borderRadius": "12px"
    }, className="h-100")


# --- APP LAYOUT ---
app.layout = html.Div([
    dbc.Container([
        # Header
        html.Div([
            html.Div([
                html.I(className="fas fa-chart-line", 
                      style={"fontSize": "2.5rem", "color": GOLD, "marginRight": "1rem"}),
                html.Div([
                    html.H1("Black-Scholes Option Pricer", 
                            style={
                                "fontSize": "1.75rem", 
                                "fontWeight": "700",
                                "letterSpacing": "-0.02em",
                                "marginBottom": "0",
                                "color": "#ffffff"
                            }),
                    html.P("Quantitative Derivatives Pricing Engine", 
                           style={"color": "#737373", "marginBottom": "0", "fontSize": "0.875rem"})
                ])
            ], style={"display": "flex", "alignItems": "center", "justifyContent": "center"})
        ], style={"padding": "2rem 0", "borderBottom": f"1px solid {CARD_BORDER}", "marginBottom": "2rem"}),

        # Parameters Section
        dbc.Card([
            dbc.CardHeader([
                html.I(className="fas fa-sliders-h me-2", style={"color": GOLD}),
                html.Span("Market Parameters", style={"fontWeight": "600"})
            ], style={
                "backgroundColor": CARD_BG,
                "borderBottom": f"1px solid {CARD_BORDER}",
                "padding": "1rem 1.25rem"
            }),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col(input_card("Spot Price", "S", 100, "$"), lg=True, className="mb-3 mb-lg-0"),
                    dbc.Col(input_card("Strike Price", "K", 100, "$"), lg=True, className="mb-3 mb-lg-0"),
                    dbc.Col(input_card("Days to Expiry", "T", 365, "d"), lg=True, className="mb-3 mb-lg-0"),
                    dbc.Col(input_card("Risk-Free Rate", "r", 2, "%"), lg=True, className="mb-3 mb-lg-0"),
                    dbc.Col(input_card("Volatility σ", "sigma", 20, "%"), lg=True),
                    dbc.Col(input_card("Dividend Yield q", "q", 0, "%"), lg=True, className="mb-3 mb-lg-0"),
                ], className="g-3"),
                
                html.Hr(style={"borderColor": CARD_BORDER, "margin": "1.5rem 0"}),
                
                dbc.Row([
                    dbc.Col([
                        html.Label("Option Type", style={"color": "#a3a3a3", "fontSize": "0.75rem", "marginBottom": "0.5rem"}),
                        dbc.Select(
                            id="kind",
                            options=KIND_OPTIONS,
                            value=DEFAULT_KIND,
                            style={
                                "backgroundColor": "#171717",
                                "border": "1px solid #262626",
                                "color": "#ffffff",
                                "borderRadius": "8px"
                            }
                        )
                    ], md=6, className="mb-3 mb-md-0"),
                    dbc.Col([
                        html.Label("Position", style={"color": "#a3a3a3", "fontSize": "0.75rem", "marginBottom": "0.5rem"}),
                        dbc.Select(
                            id="pos",
                            options=KIND_POSITIONS,
                            value=DEFAULT_POSITION,
                            style={
                                "backgroundColor": "#171717",
                                "border": "1px solid #262626",
                                "color": "#ffffff",
                                "borderRadius": "8px"
                            }
                        )
                    ], md=6)
                ])
            ], style={"backgroundColor": CARD_BG, "padding": "1.25rem"})
        ], style={
            "backgroundColor": CARD_BG,
            "border": f"1px solid {CARD_BORDER}",
            "borderRadius": "16px",
            "marginBottom": "1.5rem"
        }),

        # Price & Greeks Output
        dbc.Card([
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.Div([
                            html.Span("OPTION PREMIUM", style={
                                "color": "#737373", 
                                "fontSize": "0.7rem", 
                                "letterSpacing": "0.1em",
                                "display": "block",
                                "marginBottom": "0.5rem"
                            }),
                            dcc.Loading(
                                id="loading-price",
                                type="circle",
                                color=GOLD,
                                children=html.Div(id="price_out", style={
                                    "fontSize": "2.5rem",
                                    "fontWeight": "700",
                                    "color": GOLD,
                                    "fontFamily": "Inter, sans-serif",
                                    "minHeight": "60px"
                                })
                            )
                        ], className="text-center", style={"padding": "1rem 0"})
                    ], lg=4, className="d-flex align-items-center justify-content-center"),
                    dbc.Col([
                        html.Div([
                            html.Span("GREEKS", style={
                                "color": "#737373", 
                                "fontSize": "0.7rem", 
                                "letterSpacing": "0.1em",
                                "display": "block",
                                "marginBottom": "1rem"
                            }),
                            dcc.Loading(
                                id="loading-greeks",
                                type="circle",
                                color=GOLD,
                                children=html.Div(id="greeks_table_out", style={"minHeight": "50px"})
                            )
                        ], className="text-center")
                    ], lg=8)
                ], className="align-items-center")
            ], style={"backgroundColor": CARD_BG, "padding": "1.5rem"})
        ], style={
            "backgroundColor": CARD_BG,
            "border": f"1px solid {CARD_BORDER}",
            "borderRadius": "16px",
            "marginBottom": "1.5rem"
        }),

        # Payoff Chart
        dbc.Card([
            dbc.CardHeader([
                html.I(className="fas fa-chart-area me-2", style={"color": GOLD}),
                html.Span("Payoff at Maturity", style={"fontWeight": "600"})
            ], style={
                "backgroundColor": CARD_BG,
                "borderBottom": f"1px solid {CARD_BORDER}",
                "padding": "1rem 1.25rem"
            }),
            dbc.CardBody([
                dcc.Loading(
                    id="loading-payoff",
                    type="circle",
                    color=GOLD,
                    children=dcc.Graph(id="payoff_graph", config={"displayModeBar": False})
                )
            ], style={"backgroundColor": CARD_BG, "padding": "0.5rem"})
        ], style={
            "backgroundColor": CARD_BG,
            "border": f"1px solid {CARD_BORDER}",
            "borderRadius": "16px",
            "marginBottom": "1.5rem"
        }),

        # Greeks Charts
        dbc.Card([
            dbc.CardHeader([
                html.I(className="fas fa-chart-line me-2", style={"color": GOLD}),
                html.Span("Greeks Sensitivity Analysis", style={"fontWeight": "600"})
            ], style={
                "backgroundColor": CARD_BG,
                "borderBottom": f"1px solid {CARD_BORDER}",
                "padding": "1rem 1.25rem"
            }),
            dbc.CardBody([
                dcc.Loading(
                    id="loading-greeks-charts",
                    type="circle",
                    color=GOLD,
                    children=[
                        dbc.Row([
                            dbc.Col([dcc.Graph(id="delta_graph", config={"displayModeBar": False})], lg=6),
                            dbc.Col([dcc.Graph(id="gamma_graph", config={"displayModeBar": False})], lg=6),
                        ], className="mb-2"),
                        dbc.Row([
                            dbc.Col([dcc.Graph(id="vega_graph", config={"displayModeBar": False})], lg=6),
                            dbc.Col([dcc.Graph(id="theta_graph", config={"displayModeBar": False})], lg=6),
                        ], className="mb-2"),
                        dbc.Row([
                            dbc.Col([dcc.Graph(id="rho_graph", config={"displayModeBar": False})], lg=6, className="mx-auto"),
                        ])
                    ]
                )
            ], style={"backgroundColor": CARD_BG, "padding": "0.5rem"})
        ], style={
            "backgroundColor": CARD_BG,
            "border": f"1px solid {CARD_BORDER}",
            "borderRadius": "16px",
            "marginBottom": "1.5rem"
        }),

        # Footer
        html.Footer([
            html.P([
                html.I(className="fas fa-shield-alt me-2"),
                "Black-Scholes Model • Investment Fund Analytics"
            ], style={"color": "#525252", "textAlign": "center", "fontSize": "0.8rem", "padding": "1.5rem 0"})
        ]),

        # Error output
        html.Div(id="err_out", style={"color": "#ef4444", "textAlign": "center"})

    ], fluid=True, style={"maxWidth": "1400px"})
], style={
    "backgroundColor": BG_DARK,
    "minHeight": "100vh",
    "fontFamily": "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
})


# --- CALLBACK ---
@app.callback(
    Output("price_out", "children"),
    Output("greeks_table_out", "children"),
    Output("payoff_graph", "figure"),
    Output("delta_graph", "figure"),
    Output("gamma_graph", "figure"),
    Output("vega_graph", "figure"),
    Output("theta_graph", "figure"),
    Output("rho_graph", "figure"),
    Output("err_out", "children"),
    Input("S", "value"),
    Input("K", "value"),
    Input("T", "value"),
    Input("r", "value"),
    Input("sigma", "value"),
    Input("q", "value"),
    Input("kind", "value"),
    Input("pos", "value"),
)
def update_outputs(S, K, T, r, sigma, q, kind, pos):
    # Helper to parse numeric input (handles both . and , as decimal separators)
    def parse_num(val):
        if val is None or val == "":
            return None
        try:
            # Replace comma with dot for decimal parsing
            return float(str(val).replace(",", "."))
        except (ValueError, TypeError):
            return None
    
    S = parse_num(S)
    K = parse_num(K)
    T = parse_num(T)
    r = parse_num(r)
    sigma = parse_num(sigma)
    q = parse_num(q)
    
    if None in (S, K, T, r, sigma, q, kind, pos):
        empty = _empty_fig()
        return "—", "", empty, empty, empty, empty, empty, empty, ""
    
    # Validate positive values
    if S <= 0 or K <= 0 or T <= 0 or sigma < 0 or q < 0:
        empty = _empty_fig()
        return "—", "", empty, empty, empty, empty, empty, empty, "Invalid input: values must be positive"

    days_to_year = T / 365

    try:
        p0 = BSParams(
            S=float(S),
            K=float(K),
            T=float(days_to_year),
            r=float(r) / 100,
            sigma=float(sigma) / 100,
            q=float(q) / 100,
        )

        # Price
        price = price_with_position(p0, kind, pos)

        # Greeks table
        g0 = bs_greeks(p0, kind, pos)
        g0["vega"] /= 100.0
        g0["rho"] /= 100.0
        g0["theta"] /= 365.0
        table = _greeks_table(g0)

        # Payoff calculation
        K_ = float(K)
        S_grid = np.linspace(0.5 * K_, 1.5 * K_, 300)

        k = str(kind).lower()
        if k == "call":
            payoff = np.maximum(S_grid - K_, 0)
        elif k == "put":
            payoff = np.maximum(K_ - S_grid, 0)
        else:
            raise ValueError(f"Unknown kind: {kind}")

        if str(pos).lower() == "short":
            payoff = -payoff

        # Payoff figure
        payoff_fig = go.Figure()
        payoff_fig.add_trace(go.Scatter(
            x=S_grid, y=payoff,
            mode="lines",
            name="Payoff",
            line=dict(color=GOLD, width=2.5),
            fill="tozeroy",
            fillcolor="rgba(245, 158, 11, 0.1)"
        ))
        payoff_fig.add_hline(y=0, line_dash="dash", line_color="rgba(255, 255, 255, 0.2)")
        payoff_fig.add_vline(x=K_, line_dash="dot", line_color="rgba(245, 158, 11, 0.5)",
                             annotation_text="K", annotation_position="top",
                             annotation_font_color="#a3a3a3")
        payoff_fig.update_layout(
            template=CHART_TEMPLATE,
            xaxis_title="Spot Price (S)",
            yaxis_title="Payoff ($)",
            margin=dict(l=50, r=30, t=30, b=50),
            height=320,
            showlegend=False
        )

        # Greeks computation
        delta_vals = np.empty_like(S_grid, dtype=float)
        gamma_vals = np.empty_like(S_grid, dtype=float)
        vega_vals = np.empty_like(S_grid, dtype=float)
        theta_vals = np.empty_like(S_grid, dtype=float)
        rho_vals = np.empty_like(S_grid, dtype=float)

        for i, s_val in enumerate(S_grid):
            pi = BSParams(
                S=float(s_val),
                K=p0.K,
                T=p0.T,
                r=p0.r,
                sigma=p0.sigma,
                q=p0.q,
            )
            gi = bs_greeks(pi, kind, pos)
            delta_vals[i] = gi["delta"]
            gamma_vals[i] = gi["gamma"]
            vega_vals[i] = gi["vega"]
            theta_vals[i] = gi["theta"]
            rho_vals[i] = gi["rho"]

        def greek_fig(title: str, y, color: str) -> go.Figure:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=S_grid, y=y,
                mode="lines",
                name=title,
                line=dict(color=color, width=2)
            ))
            fig.add_vline(x=float(S), line_width=1, line_dash="dot",
                          line_color="rgba(99, 102, 241, 0.6)",
                          annotation_text="S₀", annotation_position="top",
                          annotation_font_color="#a3a3a3")
            fig.update_layout(
                template=CHART_TEMPLATE,
                title=dict(text=title, x=0.5, font=dict(size=13)),
                xaxis_title="Spot Price (S)",
                margin=dict(l=50, r=30, t=50, b=50),
                height=280,
                showlegend=False
            )
            return fig

        delta_fig = greek_fig("Delta (Δ)", delta_vals, "#22c55e")
        gamma_fig = greek_fig("Gamma (Γ)", gamma_vals, "#3b82f6")
        vega_fig = greek_fig("Vega (ν)", vega_vals, "#a855f7")
        theta_fig = greek_fig("Theta (Θ)", theta_vals, "#ef4444")
        rho_fig = greek_fig("Rho (ρ)", rho_vals, "#06b6d4")

        return (
            f"${price:.4f}",
            table,
            payoff_fig,
            delta_fig,
            gamma_fig,
            vega_fig,
            theta_fig,
            rho_fig,
            "",
        )

    except Exception as e:
        empty = _empty_fig()
        return "—", "", empty, empty, empty, empty, empty, empty, str(e)


if __name__ == "__main__":
    print("Starting Option Pricer Server...")
    app.run(debug=True, use_reloader=False)

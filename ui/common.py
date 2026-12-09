"""Shared UI helpers: DB session, colour styling, matrix chart."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from risk_engine.db import init_db, make_engine
from risk_engine.models import Base
from risk_engine.scoring import IMPACT_LABELS, LEVEL_COLOURS, LIKELIHOOD_LABELS, risk_level
from risk_engine.seed import ORGANISATION, seed

ORG = ORGANISATION


@st.cache_resource
def _factory():
    engine = make_engine()
    factory = init_db(engine)
    with factory() as s:
        seed(s)
    return engine, factory


def bootstrap() -> None:
    _factory()


def session():
    """A new ORM session (use as a context manager)."""
    return _factory()[1]()


def reset_demo() -> None:
    engine, _ = _factory()
    Base.metadata.drop_all(engine)
    _factory.clear()
    _factory()


def colour_level(val: str) -> str:
    colour = LEVEL_COLOURS.get(val)
    return f"background-color: {colour}; color: white; font-weight: 600" if colour else ""


def style_register(df: pd.DataFrame):
    return df.style.map(colour_level, subset=[c for c in df.columns if "level" in c.lower()])


def matrix_figure(grid: pd.DataFrame, title: str) -> go.Figure:
    """5x5 heatmap: cell colour = risk band of L x I, cell text = number of risks."""
    impacts = list(grid.index)            # 5..1
    likelihoods = list(grid.columns)      # 1..5
    band = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}
    z = [[band[risk_level(lik * imp)] for lik in likelihoods] for imp in impacts]
    text = [[str(grid.loc[imp, lik]) if grid.loc[imp, lik] else "" for lik in likelihoods]
            for imp in impacts]
    colours = [LEVEL_COLOURS[k] for k in band]
    scale = [[i / 3, c] for i, c in enumerate(colours)]
    fig = go.Figure(go.Heatmap(
        z=z, x=[f"{lik} · {LIKELIHOOD_LABELS[lik]}" for lik in likelihoods],
        y=[f"{imp} · {IMPACT_LABELS[imp]}" for imp in impacts],
        text=text, texttemplate="<b>%{text}</b>", textfont={"size": 20, "color": "white"},
        colorscale=scale, zmin=0, zmax=3, showscale=False, xgap=3, ygap=3,
        hovertemplate="Likelihood %{x}<br>Impact %{y}<br>Risks: %{text}<extra></extra>",
    ))
    fig.update_layout(title=title, height=380, margin={"l": 10, "r": 10, "t": 40, "b": 10},
                      xaxis_title="Likelihood", yaxis_title="Impact",
                      yaxis={"autorange": "reversed"})
    return fig

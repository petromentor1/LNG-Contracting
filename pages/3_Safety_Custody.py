import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(layout="wide", page_title="LNG Safety & Custody Transfer")

st.title("🛡️ Day 5: LNG Safety & Custody Simulator")

# ==========================================
# 1. SIDEBAR CONTROLS
# ==========================================
st.sidebar.header("🚨 Scenario Selector")
case_study = st.sidebar.selectbox("Load a Scenario", ["Normal Operations", "Case 1: Custody Dispute", "Case 2: Turbine Flashback", "Case 3: Skikda Disaster", "Case 4: Methane Slip"])

st.sidebar.header("📦 Custody Transfer")
ship_volume = st.sidebar.number_input("Ship Volume (m³)", 100000, 200000, 150000)
gc_error = st.sidebar.slider("GC Error (%)", -5.0, 5.0, 0.0, 0.1)
shore_meter_error = st.sidebar.slider("Shore Meter Error (%)", -2.0, 2.0, 0.0, 0.1)

st.sidebar.header("⚗️ Quality")
c3_percent = st.sidebar.slider("C3+ (%)", 1.0, 20.0, 8.0)
n2_injection = st.sidebar.slider("N2 Injection (%)", 0.0, 10.0, 0.0)

st.sidebar.header("🔥 Safety")
esd_status = st.sidebar.radio("ESD Valve", ["Normal (SIL-3)", "Failed Open (Stuck)"])
foam_system = st.sidebar.checkbox("Foam System Ready", value=True)
methane_slip = st.sidebar.slider("Methane Slip (%)", 0.0, 3.0, 0.5)

if "Custody Dispute" in case_study: gc_error, shore_meter_error = 3.5, -1.0
elif "Turbine Flashback" in case_study: c3_percent, n2_injection = 18.0, 0.0
elif "Skikda" in case_study: esd_status, foam_system = "Failed Open (Stuck)", False
elif "Methane Slip" in case_study: methane_slip = 2.5

# ==========================================
# 2. LOGIC
# ==========================================
density_base = 450
ghv_base = 52.0

ship_mass = (ship_volume * density_base) / 1000
ship_ghv = ghv_base * (1 + (c3_percent - 8)/100)
ship_energy = ship_mass * ship_ghv * (1 + gc_error/100)
shore_mass = ship_mass * (1 + shore_meter_error/100)
shore_energy = shore_mass * ship_ghv

energy_dispute = (ship_energy - shore_energy) / 1000
financial_dispute = energy_dispute * 10

wobbe_index = (ghv_base / np.sqrt(0.6 + (c3_percent*0.01))) + (c3_percent * 0.5) - (n2_injection * 1.5)
turbine_flashback = wobbe_index > 50.0

thermal_radiation = 0.0
spill_radius = 0.0
if esd_status == "Failed Open (Stuck)":
    if not foam_system: thermal_radiation = 45.0
    else: thermal_radiation = 5.0

methane_emitted = (ship_mass * 0.8) * (methane_slip / 100)
co2_equivalent = methane_emitted * 80

# ==========================================
# 3. GEOMETRY (All helpers defined here!)
# ==========================================
def draw_pipe(x0, x1, y, z, color='#4B5563'):
    return go.Scatter3d(x=[x0, x1], y=[y, y], z=[z, z], mode='lines', line=dict(color=color, width=8), showlegend=False)

def draw_cylinder(x, y, z_base, height, radius, color, opacity=1.0):
    z = np.linspace(z_base, z_base + height, 20)
    theta = np.linspace(0, 2*np.pi, 40)
    theta_grid, z_grid = np.meshgrid(theta, z)
    x_grid = x + radius * np.cos(theta_grid)
    y_grid = y + radius * np.sin(theta_grid)
    return go.Surface(x=x_grid, y=y_grid, z=z_grid, colorscale=[[0, color], [1, color]], showscale=False, opacity=opacity, hoverinfo="skip")

def draw_box(x, y, z_base, height, width, depth, color, opacity=0.8):
    vertices = [(x, y, z_base), (x+width, y, z_base), (x+width, y+depth, z_base), (x, y+depth, z_base), (x, y, z_base+height), (x+width, y, z_base+height), (x+width, y+depth, z_base+height), (x, y+depth, z_base+height)]
    i = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6]; j = [1, 2, 2, 5, 3, 6, 0, 7, 5, 6, 6, 7]; k = [2, 3, 5, 6, 6, 7, 7, 4, 6, 7, 1, 2]
    return go.Mesh3d(x=[v[0] for v in vertices], y=[v[1] for v in vertices], z=[v[2] for v in vertices], i=i, j=j, k=k, color=color, opacity=opacity, hoverinfo="skip")

def add_label(x, y, z, text):
    return go.Scatter3d(x=[x], y=[y], z=[z], mode='text', text=[text], textfont=dict(size=14, color='black', family='Arial'), showlegend=False)

static_traces = []
static_traces.extend([draw_box(-15, -3, 0, 4, 8, 6, '#4B5563'), add_label(-11, 0, 5, "LNG Carrier")])
static_traces.extend([draw_cylinder(-13, 0, 4, 2, 1.5, '#F3F4F6'), draw_cylinder(-10, 0, 4, 2, 1.5, '#F3F4F6')])
static_traces.extend([draw_pipe(-5, -2, 0, 0), draw_box(-7, -1, 0, 6, 1, 2, '#F59E0B'), add_label(-6.5, 0, 7, "Loading Arm")])

esd_color = '#10B981' if esd_status == "Normal (SIL-3)" else '#EF4444'
static_traces.extend([draw_cylinder(-4, 0, 0, 1, 0.5, esd_color), add_label(-4, 0, 2, "ESD Valve")])
static_traces.extend([draw_pipe(-1, 6, 0, 0), draw_box(2, -1, 0, 2, 2, 2, '#3B82F6'), add_label(3, 0, 3, "Meter & GC")])
static_traces.extend([draw_cylinder(10, 0, 0, 6, 3, '#F3F4F6'), add_label(10, 0, 7, "LNG Tank")])
static_traces.extend([draw_cylinder(10, -6, 0, 10, 0.3, '#EF4444' if turbine_flashback else '#9CA3AF'), add_label(10, -6, 11, "Flare Stack")])

if thermal_radiation > 10:
    static_traces.extend([go.Mesh3d(x=[-7, -4, -4, -7], y=[-4, -4, -1, -1], z=[0, 0, 0, 0], color='orange', opacity=0.9), add_label(-5.5, -2.5, 2, "🔥 POOL FIRE")])

# ANIMATION
frames = []
for i in range(30):
    frame_traces = static_traces.copy()
    t = i / 30.0
    if thermal_radiation > 10:
        x_pos, y_pos, z_pos = -15 + (t * 8), -3 + (t * 2), 2 - (t * 2)
        p_color = '#EF4444'
    elif turbine_flashback:
        if t < 0.7: x_pos, y_pos, z_pos = -15 + ((t/0.7) * 21), 0, 0.5
        else: x_pos, y_pos, z_pos = 10 - (((t-0.7)/0.3) * 2), -6 * ((t-0.7)/0.3), 0.5 + (((t-0.7)/0.3) * 11)
        p_color = '#F59E0B'
    else:
        x_pos, y_pos, z_pos = -15 + (t * 25), 0, 0.5
        p_color = '#1E3A8A'
        
    frame_traces.append(go.Scatter3d(x=[x_pos], y=[y_pos], z=[z_pos], mode='markers', marker=dict(size=12, color=p_color), showlegend=False))
    frames.append(go.Frame(data=frame_traces, name=str(i)))

fig = go.Figure(data=frames[0].data, frames=frames)
fig.update_layout(
    scene=dict(xaxis=dict(visible=False, range=[-18, 15]), yaxis=dict(visible=False, range=[-8, 5]), zaxis=dict(visible=False, range=[0, 12]), camera=dict(eye=dict(x=0.5, y=-2.5, z=0.8))),
    updatemenus=[dict(type="buttons", showactive=False, x=0.1, y=0, buttons=[dict(label="▶️ Play Flow", method="animate", args=[None, dict(frame=dict(duration=80, redraw=True), fromcurrent=True)]), dict(label="⏸️ Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])])],
    margin=dict(l=0, r=0, b=0, t=0), height=500, paper_bgcolor="#F8FAFC"
)

# ==========================================
# 4. DASHBOARD
# ==========================================
st.subheader("📊 Financial & Safety Dashboard")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Custody Dispute", f"${financial_dispute:,.0f}", "Mismatch" if abs(financial_dispute)>0 else "Balanced")
c2.metric("Wobbe Index", f"{wobbe_index:.1f}", "Flashback" if turbine_flashback else "Safe")
c3.metric("Thermal Radiation", f"{thermal_radiation:.1f} kW/m²", "Lethal" if thermal_radiation>10 else "Safe")
c4.metric("CO2 Equivalent", f"{co2_equivalent:,.0f} t")

if thermal_radiation > 10: st.error("🚨 **CATASTROPHIC FAILURE (Skikda):** ESD failed. Massive LNG spill ignited. Lethal pool fire.")
elif turbine_flashback: st.warning("⚠️ **OFF-SPEC CARGO:** Wobbe Index too high. Flow diverted to Flare Stack.")
elif abs(financial_dispute) > 100000: st.info(f"⚖️ **CUSTODY DISPUTE:** Ship measured {ship_energy/1000:,.0f} GJ, Shore measured {shore_energy/1000:,.0f} GJ. Contested: ${financial_dispute:,.0f}.")
else: st.success("✅ **SAFE & COMPLIANT:** Custody accurate, quality within limits.")

st.plotly_chart(fig, use_container_width=True)

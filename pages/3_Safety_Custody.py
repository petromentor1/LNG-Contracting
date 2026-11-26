import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(layout="wide", page_title="LNG Safety & Custody Transfer Simulator")

st.title("🛡️ Day 5: LNG Safety, Custody Transfer & Quality Simulator")
st.markdown("This simulator models the financial and physical consequences of measurement errors, off-spec gas, and ESD (Emergency Shutdown) failures.")

# ==========================================
# 1. SIDEBAR CONTROLS & CASE STUDIES
# ==========================================
st.sidebar.header("🚨 Scenario Selector")
case_study = st.sidebar.selectbox(
    "Load a Scenario",
    [
        "Normal Operations (Perfect Specs)",
        "Case 1: The Custody Dispute (GC Error)",
        "Case 2: Turbine Flashback (Rich LNG)",
        "Case 3: The Skikda Disaster (ESD Failure)",
        "Case 4: The Cleveland Sewer Spill",
        "Case 5: Environmental Breach (Methane Slip)"
    ]
)

st.sidebar.header("📦 Custody Transfer Variables")
ship_volume = st.sidebar.number_input("Ship Discharge Volume (m³)", 100000, 200000, 150000)
gc_error = st.sidebar.slider("Gas Chromatograph (GC) Error (%)", -5.0, 5.0, 0.0, 0.1, 
    help="If the ship's GC is miscalibrated, it changes the calculated energy content.")
shore_meter_error = st.sidebar.slider("Shore Mass Flow Meter Error (%)", -2.0, 2.0, 0.0, 0.1)

st.sidebar.header("⚗️ Quality & Composition")
c3_percent = st.sidebar.slider("C3+ (Propane/Butane) %", 1.0, 20.0, 8.0)
n2_injection = st.sidebar.slider("Nitrogen (N2) Injection %", 0.0, 10.0, 0.0)
turbine_wobbe_limit = st.sidebar.slider("Turbine Wobbe Index Limit", 45.0, 55.0, 50.0)

st.sidebar.header("🔥 Safety & Emergency Response")
esd_status = st.sidebar.radio("ESD (Emergency Shutdown) Valve", ["Normal (SIL-3)", "Failed Closed", "Failed Open (Stuck)"])
foam_system = st.sidebar.checkbox("High-Expansion Foam System Ready", value=True)
methane_slip = st.sidebar.slider("Methane Slip (CCGT Stack) %", 0.0, 3.0, 0.5)

# Pre-load variables based on Case Study
if "Custody Dispute" in case_study:
    gc_error, shore_meter_error = 3.5, -1.0
elif "Turbine Flashback" in case_study:
    c3_percent, n2_injection = 18.0, 0.0
elif "Skikda" in case_study:
    esd_status, foam_system = "Failed Open (Stuck)", False
elif "Cleveland" in case_study:
    esd_status, foam_system = "Failed Open (Stuck)", False
elif "Methane Slip" in case_study:
    methane_slip = 2.5

# ==========================================
# 2. THERMODYNAMIC & FINANCIAL LOGIC
# ==========================================
# Base LNG properties
density_base = 450 # kg/m3
ghv_base = 52.0 # MJ/kg

# Custody Transfer Math
ship_mass_tonnes = (ship_volume * density_base) / 1000
ship_ghv = ghv_base * (1 + (c3_percent - 8)/100)
ship_energy_mj = ship_mass_tonnes * ship_ghv * (1 + gc_error/100)

shore_mass_tonnes = ship_mass_tonnes * (1 + shore_meter_error/100)
shore_energy_mj = shore_mass_tonnes * ship_ghv

energy_dispute_gj = (ship_energy_mj - shore_energy_mj) / 1000
financial_dispute = energy_dispute_gj * 10 # Assume $10/GJ

# Quality Math
wobbe_index = (ghv_base / np.sqrt(0.6 + (c3_percent*0.01))) + (c3_percent * 0.5) - (n2_injection * 1.5)
turbine_flashback = wobbe_index > turbine_wobbe_limit

# Safety Math
thermal_radiation = 0.0 # kW/m2
spill_radius = 0.0
if esd_status == "Failed Open (Stuck)":
    spill_radius = 50.0 # meters (e.g., jetty rupture)
    if not foam_system:
        thermal_radiation = 45.0 # Lethal pool fire (12.5 is threshold, 37.5 is equipment damage)
    else:
        thermal_radiation = 5.0 # Foam blanket suppresses fire

# Methane Slip Math
methane_emitted_tonnes = (ship_mass_tonnes * 0.8) * (methane_slip / 100)
co2_equivalent = methane_emitted_tonnes * 80 # GWP of methane is 80x CO2

# ==========================================
# 3. 3D PLANT GEOMETRY
# ==========================================
def draw_cylinder(x, y, z_base, height, radius, color, opacity=1.0):
    z = np.linspace(z_base, z_base + height, 20)
    theta = np.linspace(0, 2*np.pi, 40)
    theta_grid, z_grid = np.meshgrid(theta, z)
    x_grid = x + radius * np.cos(theta_grid)
    y_grid = y + radius * np.sin(theta_grid)
    return go.Surface(x=x_grid, y=y_grid, z=z_grid, colorscale=[[0, color], [1, color]], showscale=False, opacity=opacity, hoverinfo="skip")

def draw_box(x, y, z_base, height, width, depth, color, opacity=0.8):
    vertices = [(x, y, z_base), (x+width, y, z_base), (x+width, y+depth, z_base), (x, y+depth, z_base),
                (x, y, z_base+height), (x+width, y, z_base+height), (x+width, y+depth, z_base+height), (x, y+depth, z_base+height)]
    i = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6]; j = [1, 2, 2, 5, 3, 6, 0, 7, 5, 6, 6, 7]; k = [2, 3, 5, 6, 6, 7, 7, 4, 6, 7, 1, 2]
    return go.Mesh3d(x=[v[0] for v in vertices], y=[v[1] for v in vertices], z=[v[2] for v in vertices], i=i, j=j, k=k, color=color, opacity=opacity, hoverinfo="skip")

def add_label(x, y, z, text):
    return go.Scatter3d(x=[x], y=[y], z=[z], mode='text', text=[text], textfont=dict(size=14, color='black', family='Arial'), showlegend=False)

static_traces = []

# 1. The LNG Ship
static_traces.append(draw_box(-15, -3, 0, 4, 8, 6, '#4B5563'))
static_traces.append(add_label(-11, 0, 5, "LNG Carrier"))
# Ship Tanks
static_traces.append(draw_cylinder(-13, 0, 4, 2, 1.5, '#F3F4F6'))
static_traces.append(draw_cylinder(-10, 0, 4, 2, 1.5, '#F3F4F6'))

# 2. The Loading Arms (Jetty)
static_traces.append(draw_pipe(-5, -2, 0, 0))
static_traces.append(draw_box(-7, -1, 0, 6, 1, 2, '#F59E0B'))
static_traces.append(add_label(-6.5, 0, 7, "Loading Arm"))
# ESD Valve on the Jetty
esd_color = '#10B981' if esd_status == "Normal (SIL-3)" else '#EF4444'
static_traces.append(draw_cylinder(-4, 0, 0, 1, 0.5, esd_color))
static_traces.append(add_label(-4, 0, 2, "ESD Valve"))

# 3. Shore Pipeline & Metering
static_traces.append(draw_pipe(-1, 6, 0, 0))
static_traces.append(draw_box(2, -1, 0, 2, 2, 2, '#3B82F6'))
static_traces.append(add_label(3, 0, 3, "Coriolis Meter & GC"))

# 4. LNG Storage Tank
static_traces.append(draw_cylinder(10, 0, 0, 6, 3, '#F3F4F6'))
static_traces.append(add_label(10, 0, 7, "LNG Storage Tank"))

# 5. Flare Stack (For off-spec gas)
static_traces.append(draw_cylinder(10, -6, 0, 10, 0.3, '#EF4444' if turbine_flashback else '#9CA3AF'))
static_traces.append(add_label(10, -6, 11, "Flare Stack"))

# 6. Spill / Fire Zone
if thermal_radiation > 10:
    # Add a fire visual
    static_traces.append(go.Mesh3d(x=[-7, -4, -4, -7], y=[-4, -4, -1, -1], z=[0, 0, 0, 0], color='orange', opacity=0.9))
    static_traces.append(add_label(-5.5, -2.5, 2, "🔥 POOL FIRE"))

# ==========================================
# 4. ANIMATION FRAMES (Routing Logic)
# ==========================================
frames = []
num_frames = 30

for i in range(num_frames):
    frame_traces = static_traces.copy()
    t = (i / num_frames)
    
    # Determine routing based on status
    if thermal_radiation > 10:
        # Catastrophic Spill: Ship -> Jetty -> Spill
        x_pos = -15 + (t * 8)
        y_pos = -3 + (t * 2)
        z_pos = 2 - (t * 2)
        p_color = '#EF4444' # Red (Spill)
    elif turbine_flashback:
        # Off-spec: Ship -> Pipeline -> Flare
        if t < 0.7:
            x_pos = -15 + ((t/0.7) * 21)
            y_pos = 0
            z_pos = 0.5
        else:
            x_pos = 10 - (((t-0.7)/0.3) * 2)
            y_pos = -6 * ((t-0.7)/0.3)
            z_pos = 0.5 + (((t-0.7)/0.3) * 11)
        p_color = '#F59E0B' # Orange (Off-spec gas)
    else:
        # Normal: Ship -> Pipeline -> Tank
        x_pos = -15 + (t * 25)
        y_pos = 0
        z_pos = 0.5
        p_color = '#1E3A8A' # Blue (LNG)
        
    frame_traces.append(go.Scatter3d(
        x=[x_pos], y=[y_pos], z=[z_pos], mode='markers', 
        marker=dict(size=12, color=p_color, symbol='circle'), name='Flow'
    ))
    
    # Add Fire Particles if spilling
    if thermal_radiation > 10:
        fire_x = np.random.uniform(-7, -4, 20)
        fire_y = np.random.uniform(-4, -1, 20)
        fire_z = np.random.uniform(0, 3, 20)
        frame_traces.append(go.Scatter3d(x=fire_x, y=fire_y, z=fire_z, mode='markers', marker=dict(size=8, color='red', opacity=0.8), showlegend=False))
        
    frames.append(go.Frame(data=frame_traces, name=str(i)))

# ==========================================
# 5. BUILD FIGURE
# ==========================================
fig = go.Figure(data=frames[0].data, frames=frames)
fig.update_layout(
    scene=dict(
        xaxis=dict(visible=False, range=[-18, 15]), yaxis=dict(visible=False, range=[-8, 5]), zaxis=dict(visible=False, range=[0, 12]),
        camera=dict(eye=dict(x=0.5, y=-2.5, z=0.8)), aspectmode='manual', aspectratio=dict(x=1.5, y=1, z=0.8)
    ),
    updatemenus=[dict(type="buttons", showactive=False, x=0.1, y=0,
        buttons=[
            dict(label="▶️ Play Flow", method="animate", args=[None, dict(frame=dict(duration=80, redraw=True), fromcurrent=True)]),
            dict(label="⏸️ Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])
        ])],
    margin=dict(l=0, r=0, b=0, t=0), height=500, paper_bgcolor="#F8FAFC"
)

# ==========================================
# 6. DASHBOARD METRICS
# ==========================================
st.subheader("📊 Financial & Safety Dashboard")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Custody Dispute", f"${financial_dispute:,.0f}", "Mismatch" if abs(financial_dispute)>0 else "Balanced", delta_color="inverse")
c2.metric("Wobbe Index", f"{wobbe_index:.1f} MJ/m³", "Flashback Risk" if turbine_flashback else "Safe", delta_color="inverse")
c3.metric("Thermal Radiation", f"{thermal_radiation:.1f} kW/m²", "Lethal" if thermal_radiation>10 else "Safe", delta_color="inverse")
c4.metric("Methane Slip", f"{methane_slip:.1f} %", f"{methane_emitted_tonnes:.1f} t/day", delta_color="inverse")
c5.metric("CO2 Equivalent", f"{co2_equivalent:,.0f} t", "GWP 80x", delta_color="inverse")

if thermal_radiation > 10:
    st.error("🚨 **CATASTROPHIC FAILURE (Skikda/Cleveland):** The ESD valve failed to close during a loading arm rupture. A massive LNG spill occurred. Because the foam system was not ready, it ignited into a lethal pool fire. Thermal radiation exceeds 37.5 kW/m² (equipment destruction).")
elif turbine_flashback:
    st.warning("⚠️ **OFF-SPEC CARGO:** The Wobbe Index is too high. The LNG would cause a turbine flashback. Flow has been diverted to the Flare Stack. The Buyer will reject the cargo and demand a massive discount.")
elif abs(financial_dispute) > 100000:
    st.info(f"⚖️ **CUSTODY DISPUTE:** The Ship's Gas Chromatograph (GC) measured {ship_energy_mj/1000:,.0f} GJ, but the Shore Meter measured {shore_energy_mj/1000:,.0f} GJ. A difference of ${financial_dispute:,.0f} is being contested.")
else:
    st.success("✅ **SAFE & COMPLIANT:** Custody transfer is accurate. Quality is within turbine limits. ESD systems are operational.")

st.plotly_chart(fig, use_container_width=True)

# ==========================================
# 7. CASE STUDY CONTEXT
# ==========================================
with st.expander("📖 Global Case Studies & Risk Management (QRA/HAZOP)"):
    if "Custody Dispute" in case_study:
        st.markdown("**The Custody Dispute:** In real LNG trades, a 0.5% error in the Gas Chromatograph (GC) or the Coriolis mass flow meter translates to millions of dollars. Disputes are resolved using ISO 6976 and GPA 2172 standards. If a ship's GC is out of calibration, the Buyer will reject the cargo.")
    elif "Turbine Flashback" in case_study:
        st.markdown("**Turbine Flashback (Wobbe Index):** In the 1990s, the US exported lean gas and Qatar exported rich gas. When Europe tried to run lean turbines on rich gas, the flame temperature spiked, causing flashback (the flame moved upstream into the fuel nozzle) and massive NOx emissions. Nitrogen injection is used to dilute the gas.")
    elif "Skikda" in case_study:
        st.markdown("**Skikda Disaster (Algeria, 2004):** A steam boiler exploded, rupturing a cryogenic pipe. The ESD (Emergency Shutdown) valve failed to isolate the inventory. A massive vapor cloud formed, found an ignition source, and caused a BLEVE (Boiling Liquid Expanding Vapor Explosion). 27 people died. This disaster resulted in the strict **SIL-3** (Safety Integrity Level) standard for LNG valves.")
    elif "Cleveland" in case_study:
        st.markdown("**Cleveland Disaster (USA, 1944):** An LNG tank failed in the middle of a city. The liquid spilled into the storm sewers, vaporized (expanding 1:600), and ignited. It destroyed a square mile and killed 128 people. This created the modern standard of **Containment Dikes (Bund Walls)** and QRA (Quantitative Risk Assessment) thermal exclusion zones.")
    elif "Methane Slip" in case_study:
        st.markdown("**Methane Slip:** Methane is a greenhouse gas 80x more potent than CO2. Regulators (like the Zimbabwean delegate) demand strict limits on slip from CCGT stacks. Carbon taxes can bankrupt a plant if slip exceeds 1.0%.")

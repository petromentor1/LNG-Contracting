import streamlit as st
import numpy as np
import plotly.graph_objects as go

st.set_page_config(layout="wide", page_title="Jetty Safety & Hazards")

st.title("🚢 Module 1: Jetty Safety, Spills & Exclusion Zones")
st.markdown("Simulate a catastrophic failure at the LNG loading jetty. **Scale: 1 unit = 100 meters.** Watch the ship, vapor cloud, and SIGTTO/NFPA 59A regulatory exclusion zones.")

# ==========================================
# 1. SIDEBAR CONTROLS
# ==========================================
st.sidebar.header("🚨 Incident Scenario")
scenario = st.sidebar.selectbox("Select Scenario", [
    "Normal Operations (No Spill)",
    "Loading Arm Rupture (ESD Fails)",
    "Loading Arm Rupture (ESD Activates)",
    "Tanker Drift (ERC Shears)"
])

st.sidebar.header("🌬️ Environmental Conditions")
wind_speed = st.sidebar.slider("Wind Speed (m/s)", 1.0, 20.0, 5.0, 0.5)
wind_direction = st.sidebar.slider("Wind Direction (Degrees)", 0, 360, 90, 10, help="0 is North (up), 90 is East (right).")
ignition_source = st.sidebar.radio("Ignition Source Present?", ["No", "Yes (Vapor Cloud Ignites)", "Yes (Pool Fire)"], index=0)
foam_system = st.sidebar.checkbox("High-Expansion Foam System Active", value=False)

st.sidebar.header("🛡️ Mitigation & Physics")
bund_walls = st.sidebar.checkbox("Containment Bund Walls (Dikes) Present", value=True)
spill_volume = st.sidebar.slider("Spill Volume (m³)", 100, 10000, 2000, 100)

# ==========================================
# 2. PHYSICS & LOGIC ENGINE
# ==========================================
is_spill = "Normal" not in scenario
spill_location = "None"
rpt_triggered = False
fire_active = False
vapor_cloud_active = False

if is_spill:
    if "ERC Shears" in scenario:
        spill_volume = min(spill_volume, 500) # ERC limits spill
        spill_location = "Jetty"
    else:
        spill_location = "Shore" if bund_walls else "Water"

    if spill_location == "Water":
        rpt_triggered = True
        vapor_cloud_active = True 
    
    if ignition_source == "Yes (Vapor Cloud Ignites)":
        fire_active = True
        vapor_cloud_active = False 
    elif ignition_source == "Yes (Pool Fire)":
        if not vapor_cloud_active: 
            fire_active = True

# Regulatory Zones (Radius in units where 1 unit = 100m)
lethal_radius = 5.0     # 500 meters
injury_radius = 10.0    # 1000 meters
evac_radius = 16.0      # 1600 meters

# ==========================================
# 3. 3D GEOMETRY (Helper Functions)
# ==========================================
def draw_box(x, y, z_base, height, width, depth, color, opacity=0.8):
    vertices = [(x, y, z_base), (x+width, y, z_base), (x+width, y+depth, z_base), (x, y+depth, z_base),
                (x, y, z_base+height), (x+width, y, z_base+height), (x+width, y+depth, z_base+height), (x, y+depth, z_base+height)]
    i = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6]; j = [1, 2, 2, 5, 3, 6, 0, 7, 5, 6, 6, 7]; k = [2, 3, 5, 6, 6, 7, 7, 4, 6, 7, 1, 2]
    return go.Mesh3d(x=[v[0] for v in vertices], y=[v[1] for v in vertices], z=[v[2] for v in vertices], i=i, j=j, k=k, color=color, opacity=opacity, hoverinfo="skip")

def draw_cylinder(x, y, z_base, height, radius, color, opacity=1.0):
    z = np.linspace(z_base, z_base + height, 20)
    theta = np.linspace(0, 2*np.pi, 40)
    theta_grid, z_grid = np.meshgrid(theta, z)
    x_grid = x + radius * np.cos(theta_grid)
    y_grid = y + radius * np.sin(theta_grid)
    return go.Surface(x=x_grid, y=y_grid, z=z_grid, colorscale=[[0, color], [1, color]], showscale=False, opacity=opacity, hoverinfo="skip")

def draw_flat_circle(x, y, z, radius, color, opacity, line_color):
    """Draws a perfect flat circle with a thick border on the ground."""
    theta = np.linspace(0, 2*np.pi, 100)
    x_circle = x + radius * np.cos(theta)
    y_circle = y + radius * np.sin(theta)
    z_circle = np.full_like(theta, z)
    
    # Fill
    fill_trace = go.Scatter3d(x=x_circle, y=y_circle, z=z_circle, mode='lines', 
                              fill='toself', fillcolor=color, line=dict(width=0), 
                              opacity=opacity, showlegend=False, hoverinfo="skip")
    # Border
    line_trace = go.Scatter3d(x=x_circle, y=y_circle, z=z_circle, mode='lines', 
                              line=dict(color=line_color, width=4), showlegend=False, hoverinfo="skip")
    return [fill_trace, line_trace]

def add_label(x, y, z, text, color='black', size=12):
    return go.Scatter3d(x=[x], y=[y], z=[z], mode='text', text=[text], 
                        textfont=dict(size=size, color=color, family='Arial Black'), showlegend=False)

# ==========================================
# 4. STATIC ENVIRONMENT (1 unit = 100m)
# ==========================================
static_traces = []

# Ocean (Water)
static_traces.append(draw_box(-40, -25, -0.5, 0.5, 30, 50, '#1E90FF', opacity=0.6))
# Shore (Land)
static_traces.append(draw_box(-10, -25, -0.5, 0.5, 50, 50, '#8B4513', opacity=0.8))

# THE SHIP (Massive LNG Carrier)
# Hull
static_traces.append(draw_box(-25, -3, 0, 3, 12, 6, '#2F4F4F')) 
# Superstructure / Bridge
static_traces.append(draw_box(-14, -2, 3, 3, 2, 4, '#F3F4F6'))
# Cargo Tanks (Deck)
static_traces.append(draw_cylinder(-23, 0, 3, 2, 2.5, '#E5E7EB'))
static_traces.append(draw_cylinder(-19, 0, 3, 2, 2.5, '#E5E7EB'))
static_traces.append(add_label(-20, 0, 6, "LNG Carrier (300m)", 'black'))

# THE JETTY & LOADING ARMS
static_traces.append(draw_box(-12, -1.5, 0, 1.5, 4, 3, '#A9A9A9')) # Jetty Platform
# Loading Arms
static_traces.append(draw_cylinder(-12, -0.5, 1.5, 2.5, 0.3, '#FF8C00'))
static_traces.append(draw_cylinder(-12, 0.5, 1.5, 2.5, 0.3, '#FF8C00'))
static_traces.append(add_label(-11, 0, 4.5, "Loading Arms"))

# SHORE TERMINAL (Tanks & Bund Walls)
if bund_walls:
    # Bund Walls (Dikes) 500m from jetty (x=5)
    static_traces.append(draw_box(1, -4, 0, 1, 8, 0.5, '#696969')) 
    static_traces.append(draw_box(1, 3.5, 0, 1, 8, 0.5, '#696969')) 
    static_traces.append(draw_box(0.5, -4, 0, 1, 0.5, 8, '#696969')) 
    static_traces.append(draw_box(8.5, -4, 0, 1, 0.5, 8, '#696969'))

static_traces.append(draw_cylinder(4, -2, 0, 4, 1.5, '#F3F4F6')) # Tank 1
static_traces.append(draw_cylinder(4, 2, 0, 4, 1.5, '#F3F4F6'))  # Tank 2
static_traces.append(add_label(4, 0, 5, "LNG Tanks"))

# ==========================================
# 5. REGULATORY EXCLUSION ZONES
# ==========================================
# Center of the exclusion zones is the Jetty (x=-11, y=0)
zone_x, zone_y = -11, 0

# 1600m Evacuation Zone (NFPA 59A / SIGTTO)
static_traces.extend(draw_flat_circle(zone_x, zone_y, -0.1, evac_radius, 'rgba(255, 255, 0, 0.1)', 0.1, 'yellow'))
static_traces.append(add_label(zone_x + evac_radius, 0, 0, "1600m Public Evacuation Zone", 'goldenrod'))

# 1000m Injury Zone (12.5 kW/m² Thermal Radiation)
static_traces.extend(draw_flat_circle(zone_x, zone_y, -0.05, injury_radius, 'rgba(255, 165, 0, 0.2)', 0.2, 'orange'))
static_traces.append(add_label(zone_x + injury_radius, 0, 0, "1000m Injury Zone", 'darkorange'))

# 500m Lethal Zone (37.5 kW/m² Thermal Radiation)
static_traces.extend(draw_flat_circle(zone_x, zone_y, 0.0, lethal_radius, 'rgba(255, 0, 0, 0.3)', 0.3, 'red'))
static_traces.append(add_label(zone_x + lethal_radius, 0, 0, "500m Lethal Zone", 'red'))

# ==========================================
# 6. DYNAMIC HAZARDS (Spills, Clouds, Fire)
# ==========================================
if is_spill:
    if spill_location == "Water":
        static_traces.append(draw_cylinder(-15, 0, -0.1, 0.2, 2, '#FFD700', opacity=0.8)) 
        if rpt_triggered:
            static_traces.append(add_label(-15, 0, 1, "🌊 RAPID PHASE TRANSITION", 'red'))
    elif spill_location == "Shore":
        static_traces.append(draw_cylinder(-8, 0, 0, 0.2, 2, '#FFD700', opacity=0.8)) 

# ==========================================
# 7. ANIMATION FRAMES
# ==========================================
frames = []
num_frames = 40

for i in range(num_frames):
    frame_traces = static_traces.copy()
    t = i / num_frames
    
    # Vapor Cloud Dispersion
    if vapor_cloud_active:
        rad = np.radians(wind_direction)
        dist = t * wind_speed * 1.5
        cloud_x = zone_x + dist * np.cos(rad)
        cloud_y = zone_y + dist * np.sin(rad)
        
        cloud_size = 3 + (t * 5) 
        frame_traces.append(go.Mesh3d(
            x=[cloud_x-cloud_size, cloud_x+cloud_size, cloud_x+cloud_size, cloud_x-cloud_size, cloud_x-cloud_size, cloud_x+cloud_size, cloud_x+cloud_size, cloud_x-cloud_size],
            y=[cloud_y-cloud_size, cloud_y-cloud_size, cloud_y+cloud_size, cloud_y+cloud_size, cloud_y-cloud_size, cloud_y-cloud_size, cloud_y+cloud_size, cloud_y+cloud_size],
            z=[0, 0, 0, 0, cloud_size, cloud_size, cloud_size, cloud_size],
            color='#D3D3D3', opacity=0.5, hoverinfo="skip"
        ))
        frame_traces.append(add_label(cloud_x, cloud_y, cloud_size+1, "☁️ FLAMMABLE VAPOR CLOUD", 'black'))
        
    # Fire / Explosion
    if fire_active:
        np.random.seed(i) 
        num_fire = 150
        fire_x = np.random.uniform(zone_x-4, zone_x+4, num_fire)
        fire_y = np.random.uniform(zone_y-4, zone_y+4, num_fire)
        fire_z = np.random.uniform(0, 5, num_fire)
        
        if "Vapor Cloud" in ignition_source:
            fire_x = np.random.uniform(zone_x-8, zone_x+8, num_fire)
            fire_y = np.random.uniform(zone_y-8, zone_y+8, num_fire)
            fire_z = np.random.uniform(0, 10, num_fire)
            
        frame_traces.append(go.Scatter3d(
            x=fire_x, y=fire_y, z=fire_z, mode='markers',
            marker=dict(size=8, color=np.random.choice(['red', 'orange', 'yellow'], num_fire), opacity=0.8),
            showlegend=False
        ))
        frame_traces.append(add_label(zone_x, zone_y, 10, "🔥 THERMAL RADIATION (FIRE)", 'red'))

    frames.append(go.Frame(data=frame_traces, name=str(i)))

# ==========================================
# 8. BUILD THE FIGURE
# ==========================================
fig = go.Figure(data=frames[0].data, frames=frames)
fig.update_layout(
    scene=dict(
        xaxis=dict(visible=False, range=[-30, 25]),
        yaxis=dict(visible=False, range=[-20, 20]),
        zaxis=dict(visible=False, range=[0, 15]),
        camera=dict(eye=dict(x=0.2, y=-2.8, z=1.5)), # Drone view
        aspectmode='manual', aspectratio=dict(x=1.5, y=1, z=0.5)
    ),
    updatemenus=[dict(type="buttons", showactive=False, x=0.05, y=0,
        buttons=[
            dict(label="▶️ Play Simulation", method="animate", args=[None, dict(frame=dict(duration=100, redraw=True), fromcurrent=True)]),
            dict(label="⏸️ Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])
        ])],
    margin=dict(l=0, r=0, b=0, t=0), height=650, paper_bgcolor="#F8FAFC"
)

# ==========================================
# 9. DASHBOARD METRICS
# ==========================================
st.subheader("📊 Hazard Assessment Dashboard")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Spill Volume", f"{spill_volume} m³" if is_spill else "0 m³")
c2.metric("Spill Location", spill_location, delta_color="inverse")
c3.metric("Vapor Cloud Drift", f"{wind_speed * 3.6:.0f} km/h" if vapor_cloud_active else "N/A")
c4.metric("RPT Hazard", "TRIGGERED" if rpt_triggered else "N/A", delta_color="inverse")

if rpt_triggered:
    st.error("🌊 **RAPID PHASE TRANSITION (RPT):** The LNG has spilled directly onto the warm ocean water. The water has flashed instantly to steam, causing a physical explosion (overpressure) with no ignition source required.")
elif fire_active:
    st.error("🔥 **CATASTROPHIC FIRE:** The vapor cloud or liquid pool has found an ignition source. Thermal radiation exceeds 37.5 kW/m² within the red 500m lethal zone. Immediate evacuation of the yellow 1600m zone is required.")
elif is_spill and not bund_walls:
    st.warning("⚠️ **HAZARD:** ESD failed and Bund Walls are OFF. LNG is spreading freely, increasing the vaporization rate and the size of the exclusion zone.")
elif is_spill and bund_walls:
    st.success("✅ **MITIGATION:** ESD failed, but the liquid is contained within the Bund Walls. The exclusion zone is strictly limited to the dike area.")
else:
    st.success("✅ **NORMAL OPERATIONS:** No spills detected. Ship is securely moored.")

st.plotly_chart(fig, use_container_width=True)

# ==========================================
# 10. TEACHING CONTEXT
# ==========================================
with st.expander("📖 Module 1 Teaching Context: SIGTTO & NFPA 59A Regulations"):
    st.markdown("""
    **The Regulatory Zones (NFPA 59A & SIGTTO):**
    *   **🔴 500m Lethal Zone (Red Circle):** Represents the area where thermal radiation would exceed 37.5 kW/m² in a worst-case pool fire. This is 100% fatality and total equipment destruction.
    *   **🟠 1000m Injury Zone (Orange Circle):** Represents 12.5 kW/m². This is the threshold for severe pain after 20 seconds and the ignition point for wood/cellulose.
    *   **🟡 1600m Evacuation Zone (Yellow Circle):** This is roughly 1 mile. Under SIGTTO guidelines, this is the public safety exclusion zone. If a flammable vapor cloud drifts beyond this point, the surrounding civilian population must be evacuated.
    
    **The Physics of the Spill:**
    *   **Bund Walls (Dikes):** If the LNG is contained on land within the dikes (Shore spill), it forms a small pool. The heat transfer from the ground is slow, and the vapor cloud is manageable.
    *   **Water Spill (RPT):** If the ship drifts, the loading arm snaps, and LNG pours into the ocean. Because the water is vastly warmer than the LNG, it flashes violently into steam. This steam expansion physically throws unvaporized LNG into the air, forming a massive, drifting flammable cloud.
    """)

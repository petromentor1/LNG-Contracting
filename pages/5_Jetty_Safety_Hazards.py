import streamlit as st
import numpy as np
import plotly.graph_objects as go

st.set_page_config(layout="wide", page_title="Jetty Safety & Hazards")

st.title("🚢 Module 1: Jetty Safety, Spills & Exclusion Zones")
st.markdown("Simulate a catastrophic failure at the LNG loading jetty. Watch the 3D ship, vapor cloud drift, thermal radiation zones, and RPT (Rapid Phase Transition).")

# ==========================================
# 1. SIDEBAR CONTROLS
# ==========================================
st.sidebar.header("🚨 Incident Scenario")
scenario = st.sidebar.selectbox("Select Scenario", [
    "Normal Operations (No Spill)",
    "Jetty Rupture (ESD Fails, ERC Fails)",
    "Jetty Rupture (ERC Activates)",
    "Tanker Drift (Mooring Failure)"
])

st.sidebar.header("🌬️ Environmental Conditions")
wind_speed = st.sidebar.slider("Wind Speed (m/s)", 1.0, 20.0, 5.0, 0.5)
wind_direction = st.sidebar.slider("Wind Direction (Degrees)", 0, 360, 90, 10, help="0 is North (up), 90 is East (right).")
ignition_source = st.sidebar.radio("Ignition Source Present?", ["No", "Yes (Vapor Cloud Ignites)", "Yes (Pool Fire)"], index=0)
foam_system = st.sidebar.checkbox("High-Expansion Foam System Active", value=False)

st.sidebar.header("🛡️ Mitigation & Physics")
bund_walls = st.sidebar.checkbox("Containment Bund Walls (Dikes) Present", value=True, help="If checked, liquid stays on land. If unchecked, it flows into the ocean causing RPT.")
spill_volume = st.sidebar.slider("Spill Volume (m³)", 100, 5000, 1000, 100)

# ==========================================
# 2. PHYSICS & LOGIC ENGINE
# ==========================================
is_spill = "Normal" not in scenario
spill_location = "None"
rpt_triggered = False
fire_active = False
vapor_cloud_active = False

# Determine Spill Location
if is_spill:
    if "ERC Activates" in scenario:
        spill_volume = spill_volume * 0.1 # ERC limits spill
        spill_location = "Jetty"
    else:
        spill_location = "Shore" if bund_walls else "Water"

    # RPT Logic (Rapid Phase Transition)
    if spill_location == "Water":
        rpt_triggered = True
        vapor_cloud_active = True # RPT creates massive vapor
    
    # Cloud & Fire Logic
    if ignition_source == "Yes (Vapor Cloud Ignites)":
        fire_active = True
        vapor_cloud_active = False # Cloud consumed by fire
    elif ignition_source == "Yes (Pool Fire)":
        if not vapor_cloud_active: # Ignites liquid directly
            fire_active = True

# Exclusion Zones (Meters) based on spill volume and wind
lethal_radius = (spill_volume ** 0.5) * 1.5
injury_radius = lethal_radius * 2.0
safe_radius = lethal_radius * 3.5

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

def add_label(x, y, z, text, color='black'):
    return go.Scatter3d(x=[x], y=[y], z=[z], mode='text', text=[text], textfont=dict(size=14, color=color), showlegend=False)

# ==========================================
# 4. STATIC ENVIRONMENT
# ==========================================
static_traces = []

# Ocean (Water)
static_traces.append(draw_box(-30, -15, -0.5, 0.5, 20, 30, '#1E90FF', opacity=0.6))
# Shore (Land)
static_traces.append(draw_box(-10, -15, -0.5, 0.5, 40, 30, '#8B4513', opacity=0.8))

# The Ship (LNG Carrier)
static_traces.append(draw_box(-25, -4, 0, 5, 12, 8, '#2F4F4F')) # Hull
static_traces.append(add_label(-19, 0, 6, "LNG Carrier", 'white'))
# Ship Tanks (Spheres/Cylinders on deck)
static_traces.append(draw_cylinder(-23, 0, 5, 2, 2, '#F3F4F6'))
static_traces.append(draw_cylinder(-19, 0, 5, 2, 2, '#F3F4F6'))
static_traces.append(draw_cylinder(-15, 0, 5, 2, 2, '#F3F4F6'))

# The Jetty / Loading Arms
static_traces.append(draw_box(-13, -2, 0, 2, 6, 4, '#A9A9A9')) # Jetty Platform
static_traces.append(add_label(-10, 0, 3, "Loading Arms"))
# Loading Arms (Pipes)
static_traces.append(draw_cylinder(-13, -1, 2, 3, 0.3, '#FF8C00')) # Arm 1
static_traces.append(draw_cylinder(-13, 1, 2, 3, 0.3, '#FF8C00'))  # Arm 2

# Shore Terminal & Tanks
static_traces.append(draw_cylinder(10, -5, 0, 6, 4, '#F3F4F6')) # Tank 1
static_traces.append(draw_cylinder(10, 5, 0, 6, 4, '#F3F4F6'))  # Tank 2
static_traces.append(add_label(10, -5, 7, "LNG Tank 1"))
static_traces.append(add_label(10, 5, 7, "LNG Tank 2"))

# Bund Walls (Containment)
if bund_walls:
    # Draw a square wall around the tanks
    static_traces.append(draw_box(4, -11, 0, 1.5, 12, 0.5, '#696969')) # South wall
    static_traces.append(draw_box(4, 10.5, 0, 1.5, 12, 0.5, '#696969')) # North wall
    static_traces.append(draw_box(3.5, -11, 0, 1.5, 0.5, 21.5, '#696969')) # West wall
    static_traces.append(draw_box(16, -11, 0, 1.5, 0.5, 21.5, '#696969')) # East wall
    static_traces.append(add_label(10, 12, 2, "Bund Walls (Active)"))

# ==========================================
# 5. DYNAMIC HAZARDS (Exclusion Zones & Hazards)
# ==========================================
if is_spill:
    # Spill Liquid Pool
    if spill_location == "Water":
        static_traces.append(draw_cylinder(-20, 0, -0.1, 0.2, 3, '#FFD700', opacity=0.8)) # Spreading on water
        if rpt_triggered:
            static_traces.append(add_label(-20, 0, 3, "🌊 RAPID PHASE TRANSITION", 'red'))
    elif spill_location == "Shore":
        static_traces.append(draw_cylinder(-2, 0, 0, 0.2, 2, '#FFD700', opacity=0.8)) # Spreading on land
        
    # Thermal Radiation / Exclusion Zones
    # We draw flat circles on the ground
    # Safe Zone (Yellow)
    static_traces.append(draw_cylinder(0, 0, -0.1, 0.1, safe_radius/10, '#F1C40F', opacity=0.2))
    # Injury Zone (Orange)
    static_traces.append(draw_cylinder(0, 0, -0.1, 0.1, injury_radius/10, '#E67E22', opacity=0.3))
    # Lethal Zone (Red)
    static_traces.append(draw_cylinder(0, 0, -0.1, 0.1, lethal_radius/10, '#E74C3C', opacity=0.5))
    
    static_traces.append(add_label(0, 0, 1, f"Lethal Zone\n< {lethal_radius:.0f}m", 'white'))

# ==========================================
# 6. ANIMATION FRAMES (Cloud Dispersion & Fire)
# ==========================================
frames = []
num_frames = 40

for i in range(num_frames):
    frame_traces = static_traces.copy()
    t = i / num_frames
    
    # 1. Vapor Cloud Dispersion
    if vapor_cloud_active:
        # Cloud drifts based on wind direction and speed
        rad = np.radians(wind_direction)
        dist = t * wind_speed * 2
        cloud_x = 0 + dist * np.cos(rad)
        cloud_y = 0 + dist * np.sin(rad)
        
        # Create a giant vapor cloud
        # Using a semi-transparent large sphere or cluster of scatter points
        cloud_size = 20 + (t * 30) # Expands as it drifts
        frame_traces.append(go.Mesh3d(
            x=[cloud_x-2, cloud_x+2, cloud_x+2, cloud_x-2, cloud_x-2, cloud_x+2, cloud_x+2, cloud_x-2],
            y=[cloud_y-2, cloud_y-2, cloud_y+2, cloud_y+2, cloud_y-2, cloud_y-2, cloud_y+2, cloud_y+2],
            z=[0, 0, 0, 0, 3, 3, 3, 3],
            color='#D3D3D3', opacity=0.4, hoverinfo="skip"
        ))
        frame_traces.append(add_label(cloud_x, cloud_y, 4, "⚠️ FLAMMABLE VAPOR CLOUD", 'black'))
        
    # 2. Fire / Explosion
    if fire_active:
        # Generate random fire particles
        np.random.seed(i) # Changes every frame for flickering effect
        num_fire_particles = 100
        fire_x = np.random.uniform(-5, 5, num_fire_particles)
        fire_y = np.random.uniform(-5, 5, num_fire_particles)
        fire_z = np.random.uniform(0, 8, num_fire_particles)
        
        # If vapor cloud ignites, the fire is massive and covers the cloud area
        if "Vapor Cloud" in ignition_source:
            fire_x = np.random.uniform(-10, 10, num_fire_particles)
            fire_y = np.random.uniform(-10, 10, num_fire_particles)
            fire_z = np.random.uniform(0, 15, num_fire_particles)
        
        frame_traces.append(go.Scatter3d(
            x=fire_x, y=fire_y, z=fire_z, mode='markers',
            marker=dict(size=10, color=np.random.choice(['red', 'orange', 'yellow'], num_fire_particles), opacity=0.8),
            showlegend=False
        ))
        frame_traces.append(add_label(0, 0, 10, "🔥 THERMAL RADIATION (FIRE)", 'red'))

    frames.append(go.Frame(data=frame_traces, name=str(i)))

# ==========================================
# 7. BUILD THE FIGURE
# ==========================================
fig = go.Figure(data=frames[0].data, frames=frames)
fig.update_layout(
    scene=dict(
        xaxis=dict(visible=False, range=[-25, 20]),
        yaxis=dict(visible=False, range=[-15, 15]),
        zaxis=dict(visible=False, range=[0, 15]),
        camera=dict(eye=dict(x=0.5, y=-2.5, z=1.0)),
        aspectmode='manual', aspectratio=dict(x=1.5, y=1, z=0.8)
    ),
    updatemenus=[dict(type="buttons", showactive=False, x=0.05, y=0,
        buttons=[
            dict(label="▶️ Play Simulation", method="animate", args=[None, dict(frame=dict(duration=100, redraw=True), fromcurrent=True)]),
            dict(label="⏸️ Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])
        ])],
    margin=dict(l=0, r=0, b=0, t=0), height=650, paper_bgcolor="#F8FAFC"
)

# ==========================================
# 8. DASHBOARD METRICS
# ==========================================
st.subheader("📊 Hazard Assessment Dashboard")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Spill Volume", f"{spill_volume} m³" if is_spill else "0 m³")
c2.metric("Spill Location", spill_location, delta_color="inverse")
c3.metric("Vapor Cloud Drift", f"{wind_speed * 10:.0f} km/h" if vapor_cloud_active else "N/A")
c4.metric("RPT Hazard", "TRIGGERED" if rpt_triggered else "N/A", delta_color="inverse")

if rpt_triggered:
    st.error("🌊 **RAPID PHASE TRANSITION (RPT):** The LNG has spilled directly onto the warm ocean water. The water has flashed instantly to steam, causing a physical explosion (overpressure) with no ignition source required. The vapor cloud is now drifting.")
elif fire_active:
    st.error("🔥 **CATASTROPHIC FIRE:** The vapor cloud or liquid pool has found an ignition source. Thermal radiation exceeds 37.5 kW/m² within the lethal zone. Immediate evacuation is required.")
elif is_spill and not bund_walls:
    st.warning("⚠️ **HAZARD:** ESD failed and Bund Walls are OFF. LNG is spreading freely, increasing the vaporization rate and the size of the exclusion zone.")
elif is_spill and bund_walls:
    st.success("✅ **MITIGATION:** ESD failed, but the liquid is contained within the Bund Walls. The exclusion zone is strictly limited to the dike area.")
else:
    st.success("✅ **NORMAL OPERATIONS:** No spills detected.")

st.plotly_chart(fig, use_container_width=True)

# ==========================================
# 9. TEACHING CONTEXT
# ==========================================
with st.expander("📖 Module 1 Teaching Context: Exclusion Zones & Hazards"):
    st.markdown("""
    *   **Thermal Radiation Zones (QRA):**
        *   **< 4.7 kW/m² (Yellow):** Safe for humans, but you cannot stay indefinitely.
        *   **12.5 kW/m² (Orange):** Pain after 20 seconds, wood ignites.
        *   **37.5 kW/m² (Red):** 100% fatality, equipment destruction. This is your "Lethal Zone".
    *   **Why Bund Walls (Dikes) Matter:** If LNG spills in a bund wall, it forms a pool of limited surface area. If it spills into the ocean (or outside a bund), the surface area is infinite, causing a massive increase in boil-off rate and vapor cloud size.
    *   **The Emergency Release Coupling (ERC):** When the ship drifts (e.g., mooring failure), the ERC physically shears in half, closing both valves instantly. In the "ERC Activates" scenario, the spill is limited to 10% of the pipe inventory. If it fails (like in the Skikda incident), the entire ship's inventory can drain.
    """)

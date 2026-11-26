import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(layout="wide", page_title="LNG Custody Transfer & Uncertainty")

st.title("⚖️ LNG Custody Transfer: Uncertainty, Contracts & Financial Risk")
st.markdown("Custody transfer is the legal handshake. Explore how microscopic errors in temperature, volume, or GC calibration translate into millions of dollars in financial disputes.")

# ==========================================
# 1. SIDEBAR CONTROLS (Physical & Legal Variables)
# ==========================================
st.sidebar.header("🚢 Cargo Details")
cargo_volume = st.sidebar.number_input("Base Cargo Volume (m³)", 140000, 180000, 160000)
base_temp = st.sidebar.number_input("LNG Transfer Temperature (°C)", -165.0, -155.0, -162.0)
gc_heating_value = st.sidebar.number_input("True GCV (MJ/kg)", 50.0, 55.0, 52.0)
lng_price_mmbtu = st.sidebar.number_input("LNG Contract Price ($/MMBtu)", 5.0, 20.0, 12.0)

st.sidebar.header("📏 Measurement Uncertainty (% Relative)")
# Base uncertainties
u_vol = st.sidebar.slider("Tank Gauging Volume Uncertainty (%)", 0.10, 1.0, 0.30, 0.05)
u_den = st.sidebar.slider("Density Estimation Uncertainty (%)", 0.05, 1.0, 0.20, 0.05)
u_gcv = st.sidebar.slider("Gas Chromatograph (GCV) Uncertainty (%)", 0.01, 0.5, 0.05, 0.01)
u_corr = st.sidebar.slider("Density-GCV Correlation Error (%)", 0.05, 1.0, 0.15, 0.05)

st.sidebar.header("🔥 The Photogrammetry Upgrade")
photogrammetry = st.sidebar.checkbox("Upgrade to Laser/Photogrammetry Tank Gauging", value=False, 
    help="Reduces Volume Uncertainty to 0.1% and Temperature Uncertainty to 0.2 K.")

if photogrammetry:
    u_vol = 0.10 # Forced to 0.1%
    temp_uncertainty_k = 0.2
    st.sidebar.success("📡 **UPGRADED:** Laser scanning active. Volume uncertainty now 0.1%.")
else:
    temp_uncertainty_k = 0.5
    st.sidebar.warning(f"⚠️ **STANDARD:** Manual gauging. Temperature uncertainty is ±{temp_uncertainty_k} K.")

st.sidebar.header("📜 Contractual Terms")
contract_type = st.sidebar.radio("Contract Type", ["FOB (Free on Board - Buyer pays at Ship)", "DES (Delivered Ex-Ship - Seller pays at Shore)"])
deadband = st.sidebar.slider("Contractual Tolerance / Deadband (%)", 0.0, 1.0, 0.5, 0.1, 
    help="If the difference between Ship and Shore is within this %, no dispute is allowed.")
ship_bias = st.sidebar.slider("Ship Meter Calibration Bias (%)", -1.0, 1.0, 0.0, 0.1, 
    help="An intentional or accidental bias in the ship's measurement system.")
shore_bias = st.sidebar.slider("Shore Meter Calibration Bias (%)", -1.0, 1.0, 0.0, 0.1)

# ==========================================
# 2. THERMODYNAMIC & UNCERTAINTY MATH
# ==========================================
# Base Thermodynamics (Approximate)
# Temp effect on density: ~ -1.5 kg/m3 per K
base_density = 450.0
temp_density_effect = (base_temp - (-162.0)) * 1.5
actual_density = base_density + temp_density_effect

# Base mass and energy
base_mass_tonnes = (cargo_volume * actual_density) / 1000
base_energy_mj = base_mass_tonnes * gc_heating_value
base_energy_mmbtu = base_energy_mj / 1055.06
base_value_usd = base_energy_mmbtu * lng_price_mmbtu

# UNCERTAINTY PROPAGATION (Relative Uncertainties)
# The prompt provided specific weights: Vol 28.5%, Den 40%, GCV 4.6%, Corr 27%
# We use these as weighting factors for the variance.
w_vol, w_den, w_gcv, w_corr = 0.285, 0.400, 0.046, 0.270

# Combined Standard Uncertainty (k=1)
u_combined_std = np.sqrt(
    (u_vol * w_vol)**2 + 
    (u_den * w_den)**2 + 
    (u_gcv * w_gcv)**2 + 
    (u_corr * w_corr)**2
)

# Expanded Uncertainty (k=2) for 95% confidence
u_expanded_pct = u_combined_std * 2.0
u_expanded_energy = (base_energy_mmbtu * u_expanded_pct) / 100
u_expanded_value = u_expanded_energy * lng_price_mmbtu

# ==========================================
# 3. COMMERCIAL & LEGAL DISPUTE LOGIC
# ==========================================
# Calculate what Ship and Shore actually measure
ship_measured_energy = base_energy_mmbtu * (1 + (ship_bias/100))
shore_measured_energy = base_energy_mmbtu * (1 + (shore_bias/100))

difference_energy = ship_measured_energy - shore_measured_energy
difference_pct = (difference_energy / base_energy_mmbtu) * 100
difference_value = difference_energy * lng_price_mmbtu

# Legal outcome logic
is_disputed = abs(difference_pct) > deadband
who_pays = ""
winner = ""

if contract_type.startswith("FOB"):
    billable_energy = ship_measured_energy
    if is_disputed:
        winner = "Ship Owner (Seller)"
        who_pays = "Buyer pays based on Ship's figures. Buyer must absorb the loss."
    else:
        winner = "Tie"
        who_pays = "Within deadband. Ship figures used. No litigation."
else: # DES
    billable_energy = shore_measured_energy
    if is_disputed:
        winner = "Shore Terminal (Buyer)"
        who_pays = "Seller pays based on Shore's figures. Seller must absorb the loss."
    else:
        winner = "Tie"
        who_pays = "Within deadband. Shore figures used. No litigation."

billable_value = billable_energy * lng_price_mmbtu

# ==========================================
# 4. DASHBOARD DISPLAY
# ==========================================
st.subheader("📊 Financial Exposure Dashboard")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Base Cargo Value", f"${base_value_usd:,.0f}")
c2.metric("Expanded Uncertainty (k=2)", f"±{u_expanded_pct:.3f} %", f"±${u_expanded_value:,.0f}", delta_color="inverse")
c3.metric("Ship vs Shore Difference", f"{difference_pct:+.3f} %", f"${difference_value:+,.0f}", delta_color="inverse")
c4.metric("Billable Value", f"${billable_value:,.0f}", f"Winner: {winner}")

if is_disputed:
    st.error(f"🚨 **DISPUTE TRIGGERED:** The difference ({difference_pct:+.3f}%) exceeds the deadband ({deadband}%). Under {contract_type.split(' ')[0]} terms, the {winner} wins the dispute. {who_pays}")
else:
    st.success(f"✅ **NO DISPUTE:** The difference ({difference_pct:+.3f}%) is within the deadband ({deadband}%). Contract proceeds without litigation.")

# ==========================================
# 5. UNCERTAINTY BREAKDOWN CHART
# ==========================================
st.subheader("📉 Uncertainty Contribution Breakdown (Variance)")

# Recreate the exact breakdown from the prompt
labels = ['Volume (Tank Gauging)', 'Density Estimation', 'GCV (SCV in mass)', 'Density-GCV Correlation']
# We use the weights provided in the prompt for the visual, but scaled by actual sliders
contributions = [u_vol * w_vol, u_den * w_den, u_gcv * w_gcv, u_corr * w_corr]

fig = go.Figure(go.Bar(
    x=contributions,
    y=labels,
    orientation='h',
    marker_color=['#3B82F6', '#EF4444', '#10B981', '#F59E0B'],
    text=[f"{val:.3f}%" for val in contributions],
    textposition='auto'
))
fig.update_layout(
    title="Sources of Uncertainty (Absolute % Contribution)",
    xaxis_title="Uncertainty Contribution (%)",
    height=300,
    margin=dict(l=0, r=0, t=40, b=0)
)
st.plotly_chart(fig, use_container_width=True)

# ==========================================
# 6. REAL-WORLD LEGAL & COMMERCIAL SCENARIOS
# ==========================================
with st.expander("⚖️ Real-World Legal Twists & Commercial Risks"):
    st.markdown(f"""
    **1. The FOB vs. DES Trap**
    *   **Current Contract:** {contract_type}
    *   **The Twist:** In FOB, the Buyer takes ownership at the ship's manifold. The Buyer relies on the Ship's GC and tank gauges. If the Ship has a **+0.5% bias** in its measurement, the Buyer overpays by **${base_energy_mmbtu * 0.005 * lng_price_mmbtu:,.0f}**. In DES, the Seller carries this risk to the shore.
    
    **2. The Temperature Bias (The 0.5K Killer)**
    *   Currently, your temperature uncertainty is **±{temp_uncertainty_k} K**. 
    *   LNG density changes by ~1.5 kg/m³ per Kelvin. A mere 0.5 K error changes the calculated mass by ~0.15%. On a 160,000 m³ cargo, this equals **{160000 * 1.5 * 0.5 / 1000:,.0f} tonnes of LNG**, worth roughly **${160000 * 1.5 * 0.5 * 52 * 0.0009478 * lng_price_mmbtu:,.0f}**.
    *   *Legal Twist:* If the ship's RTD (Resistance Temperature Detector) sensors are not calibrated to ISO 17025 standards, a 0.5K dispute can freeze the entire cargo transfer.

    **3. The Gas Chromatograph (GC) Slip**
    *   The GC determines the Heating Value (GCV) and Density. If the carrier gas (Helium) runs out, or the calibration gas expires, the GC defaults to a "last known" composition. 
    *   If that composition is wrong, the Buyer pays for energy that isn't there. 

    **4. The Photogrammetry Upgrade Business Case**
    *   By installing Laser/Photogrammetry tank gauging, you reduced the expanded uncertainty to **{u_expanded_pct:.3f}%**.
    *   The financial exposure of your uncertainty dropped to **±${u_expanded_value:,.0f}** per cargo. Over 100 cargoes a year, this saves the party at risk **${u_expanded_value * 100:,.0f}** in potential litigation and overpayment.
    """)

# ==========================================
# 7. CONTRACT LEGALITY SCENARIOS
# ==========================================
st.subheader("🎭 Interactive Legal Scenarios")
col1, col2, col3 = st.columns(3)

with col1:
    st.info("**Scenario A: The Ghost Cargo**\n\nThe Ship's GC reads 52.5 MJ/kg, but the Shore GC reads 51.8 MJ/kg. If the contract is **DES** with a **0.2% deadband**, the Seller loses the dispute and must accept the lower shore value.")
with col2:
    st.warning("**Scenario B: The Temperature Spike**\n\nDuring unloading, the ship's tanks warm up by 2 Kelvin due to slow pumping. The LNG expands, but the mass is the same. If the Buyer only looks at volume (m³), they will overpay for the thermal expansion.")
with col3:
    st.error("**Scenario C: The Force Majeure**\n\nThe Shore Meter fails completely. Under standard GIIGNL (International Group of Liquefied Natural Gas Importers) rules, the Ship's figures become the binding reference, leaving the Buyer entirely at the mercy of the Ship's calibration.")

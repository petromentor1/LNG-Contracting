import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(layout="wide", page_title="Wobbe Index & Gas Conditioning")

st.title("⚗️ Wobbe Index Optimization & Gas Conditioning")
st.markdown("""
The **Wobbe Index (WI)** is the critical parameter for gas interchangeability. If the WI is too high (rich gas), it causes turbine flashback and high NOx. If it is too low (lean gas), it causes flameout. 
Use this tool to calculate conditioning costs (Nitrogen ballasting, LPG enrichment, or Cargo Blending) to hit your target Wobbe Index.
""")

# ==========================================
# 1. COMPONENT LIBRARY (ISO 6976)
# ==========================================
COMPONENTS = {
    'methane':  (16.04, 55.50),
    'ethane':   (30.07, 51.90),
    'propane':  (44.10, 50.35),
    'butane':   (58.12, 49.50),
    'pentane':  (72.15, 49.10),
    'nitrogen': (28.01,  0.00),
}
M_AIR   = 28.96     # kg/kmol
V_MOLAR = 22.414    # m³/kmol at 0 °C, 1 atm

GASES = {
    'Mozambique': {'methane':0.950,'ethane':0.030,'propane':0.005,'butane':0.002,'nitrogen':0.013},
    'Qatar':      {'methane':0.895,'ethane':0.053,'propane':0.020,'butane':0.008,'pentane':0.0003,'nitrogen':0.018},
    'USGC':       {'methane':0.949,'ethane':0.025,'propane':0.002,'butane':0.0006,'pentane':0.0004,'nitrogen':0.016},
    'Angola':     {'methane':0.930,'ethane':0.045,'propane':0.015,'butane':0.005,'nitrogen':0.005},
}

# ==========================================
# 2. MATH & CORE LOGIC
# ==========================================
def props(comp):
    M   = sum(x * COMPONENTS[c][0] for c, x in comp.items())
    SG  = M / M_AIR
    GHV = sum(x * COMPONENTS[c][0] * COMPONENTS[c][1] for c, x in comp.items()) / V_MOLAR
    WI  = GHV / np.sqrt(SG)
    return dict(M=M, SG=SG, GHV=GHV, WI=WI)

def inject(comp, sp, y):
    m = {k: v * (1 - y) for k, v in comp.items()}
    m[sp] = m.get(sp, 0.0) + y
    return m

def bisect(f, lo, hi, tol=1e-9, n=200):
    flo = f(lo)
    if flo * f(hi) > 0:
        return None
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        fm  = f(mid)
        if abs(fm) < tol or (hi - lo) < tol:
            return mid
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return 0.5 * (lo + hi)

def solve_n2(comp, target):
    if target >= props(comp)['WI']:
        return 0.0
    def f(y): return props(inject(comp, 'nitrogen', y))['WI'] - target
    return bisect(f, 0.0, 0.30)

def solve_lpg(comp, target, sp='propane'):
    if target <= props(comp)['WI']:
        return 0.0
    def f(y): return props(inject(comp, sp, y))['WI'] - target
    return bisect(f, 0.0, 0.30)

def solve_blend(ca, cb, target):
    wa, wb = props(ca)['WI'], props(cb)['WI']
    if wa < wb:
        ca, cb, wa, wb = cb, ca, wb, wa
    if not (wb <= target <= wa):
        return None
    def f(fa):
        keys = set(ca) | set(cb)
        mix  = {k: fa * ca.get(k, 0) + (1 - fa) * cb.get(k, 0) for k in keys}
        return props(mix)['WI'] - target
    return bisect(f, 0.0, 1.0)

MMSCFD_PER_MTPA = 130.5
def mtpa_to_mmscfd(mtpa): return mtpa * MMSCFD_PER_MTPA

def duty_tpd(mmscfd, y, sp):
    total_kmol_day = mmscfd * 1e6 * 0.0283168 / V_MOLAR
    kg_per_day     = y * total_kmol_day * COMPONENTS[sp][0]
    return kg_per_day / 1000.0

# ==========================================
# 3. SIDEBAR CONTROLS
# ==========================================
st.sidebar.header("🛢️ Gas Properties")
base_gas_name = st.sidebar.selectbox("Base Gas", list(GASES.keys()), index=3)
target_wi = st.sidebar.slider("Target WI (MJ/m³)", 47.0, 56.0, 53.20, 0.05)
send_out = st.sidebar.slider("Send-out (Mtpa)", 0.5, 10.0, 3.0, 0.1)
inert_cap = st.sidebar.slider("Inert Cap (mol% N2)", 0.5, 5.0, 3.0, 0.1)

st.sidebar.header("💰 Economics")
n2_price = st.sidebar.slider("N2 Price ($/t)", 50, 300, 100, 10)
lpg_price = st.sidebar.slider("LPG Price ($/t)", 300, 1000, 600, 10)
blend_gas_name = st.sidebar.selectbox("Blend Gas", [g for g in GASES.keys() if g != base_gas_name])

# ==========================================
# 4. CALCULATIONS
# ==========================================
base = GASES[base_gas_name]
p_base = props(base)
mmscfd = mtpa_to_mmscfd(send_out)

y_n2  = solve_n2(base, target_wi)
y_lpg = solve_lpg(base, target_wi)
blend_gas = GASES[blend_gas_name]
f_blend = solve_blend(base, blend_gas, target_wi)

routes = []
if y_n2 is not None and y_n2 > 0:
    routes.append({'Route': 'N₂ Ballast', 'Mol Frac': y_n2, 'Species': 'nitrogen'})
if y_lpg is not None and y_lpg > 0:
    routes.append({'Route': 'LPG (C₃) Enrich', 'Mol Frac': y_lpg, 'Species': 'propane'})

if f_blend is not None and 0 < f_blend < 1:
    keys  = set(base) | set(blend_gas)
    mix = {k: f_blend * base.get(k, 0) + (1 - f_blend) * blend_gas.get(k, 0) for k in keys}
    y_blend_n2 = solve_n2(mix, target_wi) or 0.0
    routes.append({'Route': f'Blend {f_blend*100:.0f}% {base_gas_name}', 'Mol Frac': y_blend_n2, 'Species': 'nitrogen'})

# Build Data Table
table_data = []
for r in routes:
    tpd = duty_tpd(mmscfd, r['Mol Frac'], r['Species']) if r['Mol Frac'] > 0 else 0.0
    price = n2_price if r['Species'] == 'nitrogen' else lpg_price
    cost_m = (tpd * 365 * price) / 1e6
    ok = "✅ OK" if (r['Species'] != 'nitrogen' or r['Mol Frac']*100 <= inert_cap) else "❌ EXCEEDS CAP"
    
    table_data.append({
        'Conditioning Route': r['Route'],
        'Injection (mol%)': f"{r['Mol Frac']*100:.2f}%",
        'Flowrate (t/day)': f"{tpd:.1f}",
        'Annual Cost ($M)': f"${cost_m:.2f}M",
        'Inert Cap Check': ok
    })

# ==========================================
# 5. DASHBOARD DISPLAY
# ==========================================
col1, col2, col3, col4 = st.columns(4)
col1.metric(f"{base_gas_name} Base WI", f"{p_base['WI']:.2f} MJ/m³")
col2.metric("Target WI", f"{target_wi:.2f} MJ/m³")
col3.metric("Send-Out Rate", f"{mmscfd:.0f} MMSCFD", f"{send_out} Mtpa")
col4.metric("Blend Gas", blend_gas_name)

st.subheader("🧪 Conditioning Options & Economics")
if not routes:
    st.success("No conditioning needed. Base gas already matches target Wobbe Index.")
else:
    st.table(pd.DataFrame(table_data))

# ==========================================
# 6. INTERACTIVE PLOTLY CHARTS
# ==========================================
st.subheader("📈 Thermodynamic Curves")

fig = make_subplots(rows=1, cols=3, subplot_titles=("WI vs N₂ Injection (All Gases)", f"N₂ Demand to Hit Target ({base_gas_name})", f"Cargo Blend: N₂ required vs {blend_gas_name} Share"))

# Plot 1: WI vs N2
ys = np.linspace(0, 0.06, 200) * 100
colors = {'Mozambique':'green', 'Qatar':'red', 'USGC':'blue', 'Angola':'orange'}
for name, comp in GASES.items():
    wis = [props(inject(comp, 'nitrogen', y/100))['WI'] for y in ys]
    fig.add_trace(go.Scatter(x=ys, y=wis, name=name, line=dict(color=colors[name], width=2)), row=1, col=1)
fig.add_hline(y=target_wi, line_dash="dash", line_color="black", row=1, col=1)
fig.add_vrect(x0=0, x1=inert_cap, fillcolor="grey", opacity=0.15, layer="below", line_width=0, row=1, col=1)
fig.update_xaxes(title_text="N₂ Injection (mol%)", row=1, col=1)
fig.update_yaxes(title_text="Wobbe Index (MJ/m³)", row=1, col=1)

# Plot 2: N2 Demand vs Target
targets = np.linspace(48.0, 55.5, 150)
n2_req = [(solve_n2(base, t) or 0.0) * 100 for t in targets]
fig.add_trace(go.Scatter(x=targets, y=n2_req, name="N2 Demand", line=dict(color='blue', width=3), fill='tozeroy', fillcolor='rgba(0,0,255,0.1)'), row=1, col=2)
fig.add_hline(y=inert_cap, line_dash="dash", line_color="red", row=1, col=2)
fig.add_vline(x=target_wi, line_dash="dot", line_color="green", row=1, col=2)
fig.update_xaxes(title_text="Target WI (MJ/m³)", row=1, col=2)
fig.update_yaxes(title_text="N₂ Required (mol%)", row=1, col=2)

# Plot 3: Blend Curve
shares = np.linspace(0, 1, 101) * 100
n2_mix = []
for s in shares:
    keys = set(base) | set(blend_gas)
    mix = {k: (s/100) * base.get(k, 0) + (1-(s/100)) * blend_gas.get(k, 0) for k in keys}
    n2_mix.append((solve_n2(mix, target_wi) or 0.0) * 100)
fig.add_trace(go.Scatter(x=shares, y=n2_mix, name="Blend N2 Req", line=dict(color='purple', width=3)), row=1, col=3)
fig.add_hline(y=inert_cap, line_dash="dash", line_color="red", row=1, col=3)
fig.update_xaxes(title_text=f"{blend_gas_name} Share in Blend (%)", row=1, col=3)
fig.update_yaxes(title_text="N₂ Required (mol%)", row=1, col=3)

fig.update_layout(height=450, margin=dict(l=0, r=0, b=0, t=40), showlegend=True)
st.plotly_chart(fig, use_container_width=True)

st.info("""
**Engineering Context:**
*   **N₂ Ballast:** Injects Nitrogen to lower the Wobbe Index. This is cheap but limited by the turbine's inert gas tolerance (usually ~3%).
*   **LPG Enrichment:** Injects Propane to raise the Wobbe Index (for lean gases like USGC). Highly dependent on global LPG prices.
*   **Cargo Blending:** Mixes a rich cargo (e.g., Angola) with a lean cargo (e.g., USGC) in the storage tank to create a perfectly balanced "cocktail" that hits the target WI without needing chemical injection.
""")

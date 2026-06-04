import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import re
from matplotlib.lines import Line2D

# ===================== 核心工具函数 =====================
def clean_text(text):
    if pd.isna(text): return ""
    text = str(text).replace("\xa0", " ")
    return re.sub(r"\s+", "", text)

def parse_slip_rate(s):
    """严格遵循你的误差规则：区间取均值±半区间 | ±值直接用误差"""
    s = clean_text(s)
    if not s: return np.nan, np.nan, np.nan
    if "±" in s:
        mean, err = s.split("±")
        return float(mean), float(err), float(err)
    if "-" in s and not s.startswith("-"):
        low, high = map(float, s.split("-"))
        mean = (low+high)/2
        err = (high-low)/2
        return mean, err, err
    try: return float(s), 0, 0
    except: return np.nan, np.nan, np.nan

# ===================== 1. 读取&解析所有数据 =====================
# ---------- 1.1 地球经典走滑断层（Excel）----------
excel_path = r"H:\Mars_research\数据统计\地球火星走滑断层\地球经典走滑断层.xlsx"
df_earth_classic = pd.read_excel(excel_path)

col_rate, col_scale = None, None
for c in df_earth_classic.columns:
    c_clean = clean_text(c)
    if "滑移" in c_clean or "slip" in c_clean.lower(): col_rate = c
    if "规模" in c_clean or "scale" in c_clean.lower(): col_scale = c

df_earth_classic[["rate_mean", "err_low", "err_high"]] = df_earth_classic[col_rate].apply(lambda x: pd.Series(parse_slip_rate(x)))
df_earth_classic["fault_scale"] = pd.to_numeric(df_earth_classic[col_scale], errors="coerce")
df_earth_classic = df_earth_classic.dropna(subset=["fault_scale", "rate_mean"])

earth_max_rate = df_earth_classic["rate_mean"].max()

# ---------- 1.2 火星走滑断层（固定数据）----------
mars_raw = ["0.026-0.044", "0.051", "0.057-0.081", "0.065-0.076"]
mars_length = [210, 30, 150, 300]
mars_data = []
for idx, s in enumerate(mars_raw):
    mean, el, eh = parse_slip_rate(s)
    mars_data.append([mars_length[idx], mean, el, eh])
df_mars = pd.DataFrame(mars_data, columns=["fault_scale", "rate_mean", "err_low", "err_high"])

# 最大数据点（index=2）：速率取 0.081，误差 ±0.02
df_mars.loc[2, "rate_mean"] = 0.081
df_mars.loc[2, "err_low"] = 0.01
df_mars.loc[2, "err_high"] = 0.023

# 无误差的数据点赋予 ±20% 相对误差
for i in df_mars.index:
    if df_mars.loc[i, "err_low"] == 0 and df_mars.loc[i, "err_high"] == 0:
        df_mars.loc[i, "err_low"] = df_mars.loc[i, "rate_mean"] * 0.20
        df_mars.loc[i, "err_high"] = df_mars.loc[i, "rate_mean"] * 0.20

# ---------- 1.3 PB2002地球断层 ----------
COL_NAMES = ["seq_num","boundary_id","start_lat","start_lon","end_lat","end_lon",
             "step_length_km","step_azimuth","slip_rate_mm_yr","velocity_azimuth",
             "normal_component","dextral_component","elevation_m","seafloor_age_Ma","boundary_class"]
df_pb2002 = pd.read_csv(
    r"C:\Users\25479\Desktop\01_Research\火星构造\火星上的走滑同步位错\原始资料\gem-global-active-faults-master\pb2002_steps.dat",
    sep="\s+", names=COL_NAMES, skip_blank_lines=True, comment="#"
)

df_pb2002["slip_rate_mm_yr"] = pd.to_numeric(df_pb2002["slip_rate_mm_yr"], errors="coerce")
df_pb2002["step_length_km"] = pd.to_numeric(df_pb2002["step_length_km"], errors="coerce")

df_earth_pb = df_pb2002[
    (df_pb2002["boundary_class"] == "CTF") &
    (df_pb2002["slip_rate_mm_yr"] < earth_max_rate)
].dropna(subset=["step_length_km", "slip_rate_mm_yr"]).copy()

# ===================== 2. 绘图配置 =====================
plt.rcParams.update({
    "font.family": "Arial", "font.size": 16,
    "axes.linewidth": 1.2, "figure.dpi": 600, "grid.alpha": 0.3
})

fig, ax = plt.subplots(figsize=(8, 8))

# ===================== 3. 参考虚线 =====================
TERR_MAX, TERR_MIN = 22.0, 1.290
MARS_MAX, MARS_Min = 0.081, 0.035
ax.axhline(y=TERR_MAX, color="#E53935", linestyle="--", linewidth=2)
ax.axhline(y=TERR_MIN, color="#43A047", linestyle="--", linewidth=2)
ax.axhline(y=MARS_MAX, color="#8D4E39", linestyle="--", linewidth=2)
ax.axhline(y=MARS_Min, color="#FF80AB", linestyle="--", linewidth=2)

# ===================== 4. 绘制数据 =====================
# --- 4.1 PB2002断层 ---
ax.scatter(
    df_earth_pb["step_length_km"], df_earth_pb["slip_rate_mm_yr"],
    c="#F5CBA7", s=40, alpha=0.8, edgecolors="black", linewidth=0.8, zorder=2
)

# --- 4.2 地球经典断层 ---
ax.errorbar(
    df_earth_classic["fault_scale"], df_earth_classic["rate_mean"],
    yerr=[df_earth_classic["err_low"], df_earth_classic["err_high"]],
    fmt="o", c="#1E5799", capsize=3, capthick=1.2, elinewidth=1.2, markersize=8,
    markeredgecolor="black", markeredgewidth=0.8,
    ecolor="#666666", zorder=3
)

# --- 4.3 火星断层 ---
ax.errorbar(
    df_mars["fault_scale"], df_mars["rate_mean"],
    yerr=[df_mars["err_low"], df_mars["err_high"]],
    fmt="s", c="#FF8A2B", capsize=4, capthick=1.5, elinewidth=1.5, markersize=10,
    markeredgecolor="black", markeredgewidth=1.0,
    ecolor="#D84315", zorder=4
)

# ===================== 5. 标注所有火星数据点 =====================
# 标注文本和偏移量（逐个调整避免重叠）
labels = {
    0: ("0.035",  10, -18),   # 210km, mean=0.035
    1: ("0.051",  10, 10),    # 30km,  mean=0.051
    2: ("0.081",  10, 12),    # 150km, rate=0.081 (最大点)
    3: ("0.071",  10, -18),   # 300km, mean=0.0705
}

mars_max_idx = 2
for i, row in df_mars.iterrows():
    label_text, ox, oy = labels[i]
    is_max = (i == mars_max_idx)
    ax.annotate(
        label_text,
        (row["fault_scale"], row["rate_mean"]),
        textcoords="offset points", xytext=(ox, oy),
        fontsize=12 if is_max else 10,
        color="#BF360C",
        fontweight="bold",
    )

# ===================== 6. 坐标轴&样式 =====================
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(10, 2500)
ax.set_ylim(1e-3, 40)
ax.set_xlabel("Fault Scale (km)", fontsize=18, labelpad=10)
ax.set_ylabel("Strike-slip Rate (mm/yr)", fontsize=18, labelpad=10)
ax.tick_params(axis="both", which="major", length=6, width=1.2, labelsize=14)
ax.tick_params(axis="both", which="minor", length=3, width=0.8)
ax.grid(True, which="both", linestyle="-")

# ===================== 7. 图例 =====================
legend_elements = [
    Line2D([0], [0], marker='o', color='w', markerfacecolor='#F5CBA7',
           markeredgecolor='k', markersize=10, label='Terrestrial Faults (GEM)'),
    Line2D([0], [0], marker='o', color='w', markerfacecolor='#1E5799',
           markeredgecolor='k', markersize=10, label='Terrestrial Faults (Filter)'),
    Line2D([0], [0], marker='s', color='w', markerfacecolor='#FF8A2B',
           markeredgecolor='k', markersize=10, label='Martian Faults'),
    Line2D([0], [0], color='#E53935', linestyle='--', linewidth=2,
           label=f'Terr. Max: {TERR_MAX:.3f} mm/yr'),
    Line2D([0], [0], color='#43A047', linestyle='--', linewidth=2,
           label=f'Terr. Min: {TERR_MIN:.3f} mm/yr'),
    Line2D([0], [0], color='#8D4E39', linestyle='--', linewidth=2,
           label=f'Mars Max: {MARS_MAX:.3f} mm/yr'),
    Line2D([0], [0], color='#FF80AB', linestyle='--', linewidth=2,
           label=f'Mars Min: {MARS_Min:.3f} mm/yr'),
]
ax.legend(handles=legend_elements, loc="lower left", fontsize=10, framealpha=0.95,
          edgecolor="gray", fancybox=True)

# ===================== 8. 保存&输出统计 =====================
plt.tight_layout()
plt.savefig("Earth_Mars_StrikeSlip_Final_1to2.png", dpi=600, bbox_inches="tight")
plt.show()

print("=" * 60)
print(f"✅ 火星最大点：rate=0.081 ± 0.02 | 其余点正常误差棒")
print(f"✅ PB2002过滤后：{len(df_earth_pb)} 条")
print(f"✅ 地球经典断层：{len(df_earth_classic)} 条 | 火星断层：{len(df_mars)} 条")
for i, row in df_mars.iterrows():
    print(f"   火星点 {i}: scale={row['fault_scale']}km, rate={row['rate_mean']:.3f} +{row['err_high']:.3f}/-{row['err_low']:.3f}")
print("=" * 60)


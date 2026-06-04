import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import re

# ===================== 工具函数 =====================
def clean_text(text):
    if pd.isna(text): return ""
    return re.sub(r"\s+", "", str(text).replace("\xa0", " "))

def parse_val(s):
    s = clean_text(s)
    if not s: return np.nan
    if "-" in s and not s.startswith("-"):
        low, high = map(float, s.split("-"))
        return (low + high) / 2
    try: return float(s)
    except: return np.nan

def parse_slip_rate(s):
    s = clean_text(s)
    if not s: return np.nan, np.nan, np.nan
    if "±" in s:
        mean, err = s.split("±")
        return float(mean), float(err), float(err)
    if "-" in s and not s.startswith("-"):
        low, high = map(float, s.split("-"))
        mean = (low + high) / 2
        err = (high - low) / 2
        return mean, err, err
    try: return float(s), 0, 0
    except: return np.nan, np.nan, np.nan

def parse_time_range(s):
    s = clean_text(s)
    if not s: return np.nan, np.nan, np.nan
    if "-" in s:
        low, high = map(float, s.split("-"))
        mean = (low + high) / 2
        return mean, mean - low, high - mean
    try: return float(s), 0, 0
    except: return np.nan, np.nan, np.nan

# ===================== 1. 地球数据 =====================
DISP_LENGTH_RATIO = 5.0
df_earth = pd.read_excel(r"H:\Mars_research\数据统计\地球火星走滑断层\地球经典走滑断层.xlsx")
col_rate = next(c for c in df_earth.columns if any(k in clean_text(c).lower() for k in ["滑移", "slip"]))
col_length = next(c for c in df_earth.columns if any(k in clean_text(c).lower() for k in ["长度", "规模", "length"]))

df_earth[["rate_mean", "rate_err_low", "rate_err_high"]] = df_earth[col_rate].apply(lambda x: pd.Series(parse_slip_rate(x)))
df_earth["fault_length_km"] = pd.to_numeric(df_earth[col_length], errors="coerce")
df_earth = df_earth.dropna(subset=["fault_length_km", "rate_mean"]).reset_index(drop=True)

df_earth["displacement_m"] = DISP_LENGTH_RATIO * df_earth["fault_length_km"]
df_earth["cumulative_time_ka"] = df_earth["displacement_m"] / df_earth["rate_mean"]
# y 误差（位移）
df_earth["disp_err_low"] = df_earth["displacement_m"] * (df_earth["rate_err_low"] / df_earth["rate_mean"])
df_earth["disp_err_high"] = df_earth["displacement_m"] * (df_earth["rate_err_high"] / df_earth["rate_mean"])
# x 误差（时间）：Δt = D/r² × Δr
df_earth["xerr_low"] = df_earth["displacement_m"] / df_earth["rate_mean"]**2 * df_earth["rate_err_low"]
df_earth["xerr_high"] = df_earth["displacement_m"] / df_earth["rate_mean"]**2 * df_earth["rate_err_high"]

# ===================== 2. 火星数据 =====================
mars_slip_rates = ["0.026-0.044", "0.051", "0.057-0.081", "0.065-0.076"]
mars_displacement_km = ["2.1", "1.5", "3.5", "4.2"]
mars_time_Ma = ["52-70", "30", "43-61", "54-64"]
mars_lengths_km = [210, 30, 150, 300]

mars_rows = []
for rate_s, disp_s, time_s in zip(mars_slip_rates, mars_displacement_km, mars_time_Ma):
    rate_m, rate_el, rate_eh = parse_slip_rate(rate_s)
    disp_m = parse_val(disp_s) * 1000
    time_m, time_el, time_eh = parse_time_range(time_s)
    time_ka = time_m * 1000
    v = rate_m / 1000  # mm/yr -> m/ka
    mars_rows.append([
        time_ka, disp_m,
        v * time_el * 1000, v * time_eh * 1000,
        time_el * 1000, time_eh * 1000,
    ])

df_mars = pd.DataFrame(mars_rows, columns=["cumulative_time_ka", "displacement_m", "disp_err_low", "disp_err_high", "xerr_low", "xerr_high"])

# ===================== 3. 计算斜率极值 =====================
earth_slopes = df_earth["displacement_m"] / df_earth["cumulative_time_ka"]
mars_slopes = df_mars["displacement_m"] / df_mars["cumulative_time_ka"]

e_max, e_min = earth_slopes.max(), earth_slopes.min()
m_max = 0.081  # 火星最大速率
m_min = 0.035  # 火星最小速率

print(f"🌍 地球斜率（速率）：{e_min:.3f} - {e_max:.3f} mm/yr")
print(f"🪐 火星斜率（速率）：{m_min:.3f} - {m_max:.3f} mm/yr")

# ===================== 4. 自动计算坐标范围 =====================
all_x = np.concatenate([df_earth["cumulative_time_ka"], df_mars["cumulative_time_ka"]])
all_y = np.concatenate([df_earth["displacement_m"], df_mars["displacement_m"]])
x_lo, x_hi = all_x.min() * 0.3, all_x.max() * 3
y_lo, y_hi = all_y.min() * 0.3, all_y.max() * 3
# 取整到对数刻度
x_lo = max(10, 10**np.floor(np.log10(x_lo)))
x_hi = 10**np.ceil(np.log10(x_hi))
y_lo = max(10, 10**np.floor(np.log10(y_lo)))
y_hi = 10**np.ceil(np.log10(y_hi))

# ===================== 5. 绘图 =====================
plt.rcParams.update({
    "font.family": "Arial", "font.size": 16,
    "axes.linewidth": 1.2, "figure.dpi": 600, "grid.alpha": 0.3
})
fig, ax = plt.subplots(figsize=(8, 8))
x_ref = np.logspace(np.log10(x_lo), np.log10(x_hi), 100)

# 地球拟合线
ax.plot(x_ref, e_max * x_ref, color="#E53935", linestyle="--", linewidth=2,
        label=f'Terr. Max: {e_max:.3f} mm/yr')
ax.plot(x_ref, e_min * x_ref, color="#43A047", linestyle="--", linewidth=2,
        label=f'Terr. Min: {e_min:.3f} mm/yr')

# 火星拟合线
ax.plot(x_ref, m_max * x_ref, color="#8D4E39", linestyle="--", linewidth=2,
        label=f'Mars Max: {m_max:.3f} mm/yr')
ax.plot(x_ref, m_min * x_ref, color="#FF80AB", linestyle="--", linewidth=2,
        label=f'Mars Min: {m_min:.3f} mm/yr')

# 地球数据点（双向误差棒）
ax.errorbar(df_earth["cumulative_time_ka"], df_earth["displacement_m"],
            xerr=[df_earth["xerr_low"], df_earth["xerr_high"]],
            yerr=[df_earth["disp_err_low"], df_earth["disp_err_high"]],
            fmt="o", c="#1E5799", capsize=2, elinewidth=1, markersize=8,
            markeredgecolor="black", markeredgewidth=0.8, ecolor="#888888",
            label='Terrestrial Faults')

# 火星数据点（双向误差棒）
ax.errorbar(df_mars["cumulative_time_ka"], df_mars["displacement_m"],
            xerr=[df_mars["xerr_low"], df_mars["xerr_high"]],
            yerr=[df_mars["disp_err_low"], df_mars["disp_err_high"]],
            fmt="s", c="#FF8A2B", capsize=2, elinewidth=1, markersize=8,
            markeredgecolor="black", markeredgewidth=0.8, ecolor="#888888",
            label='Martian Faults')

# ===================== 6. 坐标轴与图例 =====================
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlim(x_lo, x_hi); ax.set_ylim(y_lo, y_hi)
ax.set_xlabel("Cumulative Time (ka)", fontsize=18, labelpad=10)
ax.set_ylabel("Displacement (m)", fontsize=18, labelpad=10)
ax.tick_params(axis="both", which="major", length=6, width=1.2, labelsize=14)
ax.tick_params(axis="both", which="minor", length=3, width=0.8)
ax.grid(True, which="both", linestyle="-")
ax.legend(loc="lower right", fontsize=11, framealpha=1)

plt.tight_layout()
plt.savefig("Earth_Mars_Displacement_Time_Final.png", dpi=600, bbox_inches="tight")
plt.show()

print("="*60)
print(f"✅ 地球断层：{len(df_earth)} 条  |  火星断层：{len(df_mars)} 条")
print(f"✅ 坐标范围：x [{x_lo}, {x_hi}]  y [{y_lo}, {y_hi}]")
print(f"✅ 拟合线：地球 max/min（数据点极值）+ 火星 0.051/0.081（手动设定）")
print("="*60)

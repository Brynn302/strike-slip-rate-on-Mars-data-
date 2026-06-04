"""
全球断层分布图绘制脚本 v4
- 浅色地形图底图
- Robinson 投影
- 从 CSV 读取数据点（深蓝色散点）
- 使用 GEM Shapefile 实际数据绘制活动断层
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import geopandas as gpd
import numpy as np
import pandas as pd
import warnings

# 忽略警告
warnings.filterwarnings('ignore')

# 设置图形尺寸
fig = plt.figure(figsize=(14, 8), dpi=150)

# 使用 Robinson 投影
ax = plt.axes(projection=ccrs.Robinson())
ax.set_global()

# 添加浅色地形底图
ax.set_facecolor('#E8F4F8')

# 添加陆地特征（浅色）
land = cfeature.NaturalEarthFeature(
    category='physical',
    name='land',
    scale='110m',
    facecolor='#F5F5DC',
    edgecolor='none'
)
ax.add_feature(land, alpha=0.7)

# 添加海岸线
ax.coastlines(resolution='110m', linewidth=0.5, color='#666666')

# 添加经纬度网格
gl = ax.gridlines(
    draw_labels=True,
    linewidth=0.3,
    color='gray',
    alpha=0.5,
    linestyle='--',
    xlabel_style={'size': 14},   # ← 添加这行：设置经度标签字体大小
    ylabel_style={'size': 14},
    xlocs=np.arange(-180, 181, 30),
    ylocs=np.arange(-90, 91, 30)
)
gl.top_labels = False
gl.right_labels = False

# ========== 读取 CSV 数据点 ==========
csv_path = r"C:\Users\25479\Desktop\01_Research\火星构造\火星上的走滑同步位错\原始图表\data.csv"
df = pd.read_csv(csv_path, encoding='utf-8-sig')
lons = df['Longitude'].values
lats = df['Latitude'].values

# 绘制数据点（深蓝色散点）
ax.scatter(lons, lats, transform=ccrs.PlateCarree(),
           s=50, c='#1E5799', alpha=0.9, zorder=8,
           label='Strike-slip fault data points',
           edgecolors='white', linewidths=0.5)

# ========== 读取 GEM Shapefile 数据 ==========
shp_path = r"C:\Users\25479\Desktop\01_Research\火星构造\火星上的走滑同步位错\原始资料\gem-global-active-faults-master\gem-global-active-faults-master\shapefile\gem_active_faults_harmonized.shp"

print(f"正在读取 Shapefile: {shp_path}")
gdf = gpd.read_file(shp_path)
print(f"  读取了 {len(gdf)} 条断层记录")

# 转换到 WGS84 坐标系（如果还不是）
if gdf.crs is not None and gdf.crs.to_string() != 'EPSG:4326':
    gdf = gdf.to_crs('EPSG:4326')

# 绘制断层线（使用实际数据）
# 由于断层数量很多，我们分批绘制以提高性能
print("  正在绘制断层线...")

# 绘制所有断层线（浅棕色）
for idx, geom in enumerate(gdf.geometry):
    try:
        if geom.geom_type == 'LineString':
            coords = list(geom.coords)
            lons, lats = zip(*coords)
            ax.plot(lons, lats, transform=ccrs.PlateCarree(),
                    color='#8B4513', linewidth=0.6, alpha=0.8)
        elif geom.geom_type == 'MultiLineString':
            for line in geom.geoms:
                coords = list(line.coords)
                lons, lats = zip(*coords)
                ax.plot(lons, lats, transform=ccrs.PlateCarree(),
                        color='#8B4513', linewidth=0.6, alpha=0.8)
    except Exception as e:
        continue

print(f"  断层线绘制完成")

# ========== 图例 ==========
from matplotlib.lines import Line2D

legend_elements = [
    Line2D([0], [0], marker='o', color='w', markerfacecolor='#1E5799',
           markersize=8, markeredgecolor='white', markeredgewidth=0.5,
           label='Strike-slip fault data points'),
    Line2D([0], [0], color='#8B4513', linewidth=1.5, alpha=0.9,
           label='GEM Global Active Faults (harmonized)'),
]

ax.legend(handles=legend_elements, loc='lower right',
          frameon=True, framealpha=0.9, fontsize=15)



# 保存图形
plt.tight_layout()
plt.savefig('global_faults_map_v4.png', dpi=600, bbox_inches='tight',
            facecolor='white', edgecolor='none')

print("\n✓ 地图已生成：global_faults_map_v4.png")
print(f"  数据点数量：{len(df)}")
print(f"  GEM 断层记录数：{len(gdf)}")
print(f"  尺寸：14x8 英寸，600 DPI")

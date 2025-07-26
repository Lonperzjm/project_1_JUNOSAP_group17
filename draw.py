"""
绘制 Probe 的强度边缘分布与若干位置的 PE 时间分布
"""
import h5py as h5
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LogNorm
from simulate import LIQUID_SCINT_RADIUS
from tqdm import tqdm

# 该类在测试时会用到，请不要私自修改函数签名，后果自负
class Drawer:
    """Put class description here"""
    def __init__(self, sim_data, sim_geo):
        """Read in simulation truth and geometry"""
        self.simtruth = sim_data["ParticleTruth"]
        self.petruth = sim_data["PETruth"]
        self.geo = sim_geo["Geometry"]

    def draw_vertices_density(self, fig, ax):
        """绘制顶点数体积密度关于半径的分布"""
        # 计算每个顶点到球心的距离
        x = self.simtruth['x']
        y = self.simtruth['y']
        z = self.simtruth['z']

        radii = np.sqrt(x**2 + y**2 + z**2)
        max_radius = 17700  # mm
        n_bins = 40
        bin_r = np.linspace(0, 1, n_bins + 1)**(1/3) * max_radius
        volume = (4/3) * np.pi * (bin_r[1]**3 - bin_r[0]**3)
        counts = np.histogram(radii, bins=bin_r)[0]
        densities = counts / volume
        bin_r = (bin_r[1:] + bin_r[:-1]) / 2

        # 绘图
        ax.plot(bin_r, densities, 'b-', linewidth=2, marker='o', markersize=4)
        ax.set_xlabel('Radius (mm)')
        ax.set_ylabel('Number Volume Density (1/mm³)')
        ax.set_title('Vertex Number Volume Density vs Radius')
        ax.grid(True, alpha=0.3)

        # 统计信息
        mean_density = np.mean(densities)
        std = np.std(densities)
        ax.text(0.7, 0.8, f'Bins: {len(bin_r)}\nBin Volume: {volume:.2e}\n'
                f'Avg Density: {mean_density:.2e}\nDensity Std: {std:.2e}',
                transform=ax.transAxes,
                bbox=dict(boxstyle="round", facecolor='white', alpha=0.7))

    def draw_pe_hit_time(self, fig, ax):
        """绘制PE击中时间的直方图"""
        # 获取所有PE的击中时间
        pe_times = self.petruth['PETime']

        if len(pe_times) == 0:
            ax.text(0.5, 0.5, 'No PE data available',
                   transform=ax.transAxes, ha='center', va='center')
            ax.set_title('PE Hit Time Distribution')
            return

        # 绘制直方图
        n_bins = 80
        ax.hist(pe_times, bins=n_bins, alpha=0.7, color='red', density=True)

        ax.set_xlabel('Hit Time (ns)')
        ax.set_ylabel('Probability Density')
        ax.set_title('PE Hit Time Distribution')
        ax.grid(True, alpha=0.3)

        # 添加统计信息
        mean_time = np.mean(pe_times)
        std_time = np.std(pe_times)
        ax.text(0.7, 0.8, f'Mean: {mean_time:.2f} ns\nStd: {std_time:.2f} ns',
                transform=ax.transAxes, bbox=dict(boxstyle="round", facecolor='white', alpha=0.8))

    def draw_probe(self, fig, ax):
        """绘制Probe函数R(r,theta)的极坐标图"""
        PMT_NUM = 200
        # 读取数据
        PMT_positions = self.geo
        PE_data = self.petruth
        Vertices_pos = self.simtruth
        # 转化坐标
        PMTs = PMT_positions[:PMT_NUM]
        vertices_transformed = []
        for pos in tqdm(PMTs, desc="Transforming PMT positions"):
            channel = pos['ChannelID']
            theta, phi = np.radians(pos['theta']), np.radians(pos['phi'])
            x0 = LIQUID_SCINT_RADIUS * np.sin(theta) * np.cos(phi)
            y0 = LIQUID_SCINT_RADIUS * np.sin(theta) * np.sin(phi)
            z0 = LIQUID_SCINT_RADIUS * np.cos(theta)
            PE_seleced = PE_data[PE_data['ChannelID'] == channel]
            for v in Vertices_pos:
                v_pe_num = np.sum(PE_seleced['EventID'] == v['EventID'])
                if v_pe_num == 0:
                    continue
                x, y, z = v['x'], v['y'], v['z']
                radius = np.sqrt(x**2 + y**2 + z**2)
                theta = np.arccos((x0 * x + y0 * y + z0 * z) / (LIQUID_SCINT_RADIUS * radius))
                vertices_transformed.append((radius, theta, v_pe_num))
        n_bins = 50

        r_values = np.linspace(0, 1, n_bins)**(1/2) * LIQUID_SCINT_RADIUS
        theta_values = np.linspace(0, 2 * np.pi, n_bins)
        R_grid, Theta_grid = np.meshgrid(r_values, theta_values, indexing='xy')
        pe_expect = np.zeros_like(R_grid)
        pe_expect_count = np.zeros_like(R_grid)
        # 计算每个点的平均PE数
        for r, theta, pe_num in vertices_transformed:
            # 将r和theta转换为网格索引
            r_idx = np.digitize(r, r_values) - 1
            theta_idx = np.digitize(theta, theta_values) - 1
            pe_expect[theta_idx, r_idx] += pe_num
            pe_expect[n_bins - theta_idx - 1, r_idx] += pe_num
            pe_expect_count[theta_idx, r_idx] += 1
            pe_expect_count[n_bins - theta_idx - 1, r_idx] += 1
        # 计算平均值
        pe_expect_count[pe_expect_count == 0] = 1
        pe_expect /= pe_expect_count
        # 为0值设置一个特殊的小值，用于在图中显示
        nonzero_mask = pe_expect > 0
        min_nonzero = np.min(pe_expect[nonzero_mask])
        pe_expect[pe_expect == 0] = min_nonzero / 10

        # 绘制极坐标图
        ax.set_title('Probe Function R(r, θ)', pad=7)
        ax.set_rgrids([])
        ax.grid(False)

        im = ax.pcolormesh(Theta_grid, R_grid, pe_expect,
                        cmap='rainbow', norm=LogNorm(), shading='gouraud')
        cbar = plt.colorbar(im, ax=ax, label='Average PE Count (log scale)',
                            shrink=0.8, pad=0.1)
        cbar.ax.set_yscale('log')
        # 添加说明：最暗的颜色表示0或极小值
        ax.text(0.95, 1, 'Purple: zero or very low PE',
               transform=ax.transAxes, fontsize=8, va='top',
               bbox=dict(boxstyle="round,pad=0.3", facecolor='white', alpha=0.8))

        # 添加半圆虚线
        theta_semicircle = np.linspace(0, np.pi, 100)  # 半圆角度
        r_semicircle = np.full_like(theta_semicircle, LIQUID_SCINT_RADIUS * 0.4)
        ax.plot(theta_semicircle, r_semicircle, 'k--', linewidth=2, alpha=0.7)

        # 添加径向线
        theta_radial = np.pi * 3 / 4  # 135度角
        r_radial = np.linspace(0, LIQUID_SCINT_RADIUS, 100)
        theta_radial_array = np.full_like(r_radial, theta_radial)
        ax.plot(theta_radial_array, r_radial, 'k:', linewidth=2, alpha=0.7)

if __name__ == "__main__":
    import argparse

    # 处理命令行
    parser = argparse.ArgumentParser()
    parser.add_argument("ipt", type=str, help="Input simulation data")
    parser.add_argument("-g", "--geo", dest="geo", type=str, help="Geometry file")
    parser.add_argument("-o", "--output", dest="opt", type=str, help="Output file")
    args = parser.parse_args()

    # 读入模拟数据
    data = h5.File(args.ipt, "r")
    geo = h5.File(args.geo, "r")
    drawer = Drawer(data, geo)

    # 画出分页的 PDF
    with PdfPages(args.opt) as pp:
        fig_density = plt.figure()
        ax_density = fig_density.add_subplot(1, 1, 1)
        drawer.draw_vertices_density(fig_density, ax_density)
        pp.savefig(figure=fig_density)

        fig_petime = plt.figure()
        ax_petime = fig_petime.add_subplot(1, 1, 1)
        drawer.draw_pe_hit_time(fig_petime, ax_petime)
        pp.savefig(figure=fig_petime)

        # Probe 函数图像使用极坐标绘制，注意 x 轴是 theta，y 轴是 r
        fig_probe = plt.figure()
        ax_pobe = fig_probe.add_subplot(1, 1, 1, projection="polar", theta_offset=np.pi / 2)
        drawer.draw_probe(fig_probe, ax_pobe)
        pp.savefig(figure=fig_probe)

    print(f"PLots saved to {args.opt}")

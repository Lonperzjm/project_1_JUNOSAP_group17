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

    def draw_probe(self, fig, ax, pmt_num=1000, n_bins=50):
        """绘制Probe函数R(r,theta)的极坐标图
        
        Args:
            fig: matplotlib figure对象
            ax: matplotlib axis对象（应为极坐标）
            pmt_num: 使用的PMT数量
            n_bins: 网格分辨率
        """
        # 数据验证
        if len(self.geo) == 0 or len(self.petruth) == 0 or len(self.simtruth) == 0:
            ax.text(0.5, 0.5, 'No data available', transform=ax.transAxes, 
                    ha='center', va='center')
            return
        
        # 读取数据
        PMT_positions = self.geo[:pmt_num]  # 限制PMT数量
        PE_data = self.petruth
        Vertices_pos = self.simtruth
        
        # 预分配数组以提高效率
        vertices_transformed = []
        
        for pos in tqdm(PMT_positions, desc="Processing PMT data"):
            channel = pos['ChannelID']
            theta, phi = np.radians(pos['theta']), np.radians(pos['phi'])
            
            # PMT位置（球面坐标转直角坐标）
            x0 = LIQUID_SCINT_RADIUS * np.sin(theta) * np.cos(phi)
            y0 = LIQUID_SCINT_RADIUS * np.sin(theta) * np.sin(phi)
            z0 = LIQUID_SCINT_RADIUS * np.cos(theta)
            pmt_pos = np.array([x0, y0, z0])
            
            # 获取该PMT的PE数据
            PE_selected = PE_data[PE_data['ChannelID'] == channel]
            
            if len(PE_selected) == 0:
                continue
                
            for v in Vertices_pos:
                # 检查该顶点在该PMT上是否有PE
                v_pe_num = np.sum(PE_selected['EventID'] == v['EventID'])
                if v_pe_num == 0:
                    continue
                    
                # 顶点位置
                vertex_pos = np.array([v['x'], v['y'], v['z']])
                radius = np.linalg.norm(vertex_pos)
                
                if radius == 0:  # 避免除零错误
                    continue
                    
                # 计算顶点相对于PMT的角度（这需要重新定义）
                # 这里可能需要根据具体的物理模型来定义角度
                cos_angle = np.dot(pmt_pos, vertex_pos) / (LIQUID_SCINT_RADIUS * radius)
                cos_angle = np.clip(cos_angle, -1, 1)  # 防止数值误差
                angle = np.arccos(cos_angle)
                
                vertices_transformed.append((radius, angle, v_pe_num))
        
        if not vertices_transformed:
            ax.text(0.5, 0.5, 'No valid data points', transform=ax.transAxes, 
                    ha='center', va='center')
            return
        
        # 创建网格，r 方向的格点按照面积相等划分
        r_edges = np.sqrt(np.linspace(0, LIQUID_SCINT_RADIUS**2, n_bins + 1))
        theta_edges = np.linspace(0, np.pi, n_bins + 1)  # 角度范围是 [0, pi]
        
        pe_sum = np.zeros((n_bins, n_bins))
        pe_count = np.zeros((n_bins, n_bins))
        
        # 填充网格
        for r, theta, pe_num in vertices_transformed:
            # 安全的索引计算
            r_idx = np.digitize(r, r_edges) - 1
            theta_idx = np.digitize(theta, theta_edges) - 1
            
            # 边界检查
            if not (0 <= r_idx < n_bins and 0 <= theta_idx < n_bins):
                continue

            pe_sum[r_idx, theta_idx] += pe_num
            pe_count[r_idx, theta_idx] += 1
        
        # 计算每个网格的体积
        # V = integral(r^2 * sin(theta) * dr * dtheta * dphi)
        # dphi = 2*pi (由于对称性)
        # V_ij = 2*pi * integral_{r_i}^{r_{i+1}}(r^2 dr) * integral_{theta_j}^{theta_{j+1}}(sin(theta) dtheta)
        # V_ij = 2*pi * [1/3 * r^3]_{r_i}^{r_{i+1}} * [-cos(theta)]_{theta_j}^{theta_{j+1}}
        r_i_cubed = r_edges[:-1]**3
        r_i1_cubed = r_edges[1:]**3
        cos_theta_j = np.cos(theta_edges[:-1])
        cos_theta_j1 = np.cos(theta_edges[1:])
        
        # 使用广播计算体积矩阵
        volume = (2/3) * np.pi * (r_i1_cubed - r_i_cubed)[:, np.newaxis] * (cos_theta_j - cos_theta_j1)
        
        # 计算 PE 体密度
        pe_density = np.zeros_like(pe_sum)
        mask = volume > 0
        pe_density[mask] = pe_sum[mask] / volume[mask]
        
        # 处理零值用于对数显示
        if np.any(pe_density > 0):
            min_positive = np.min(pe_density[pe_density > 0])
            pe_density[pe_density == 0] = min_positive / 100
        else:
            pe_density.fill(1e-9)  # 如果没有正值，设置一个默认值
        
        # 创建用于绘图的网格
        # 为了对称显示，我们将 theta 扩展到 [0, 2*pi]
        theta_plot = np.concatenate([theta_edges, 2 * np.pi - theta_edges[::-1][1:]])
        pe_density_plot = np.hstack([pe_density, pe_density[:, ::-1]])
        
        Theta_grid, R_grid = np.meshgrid(theta_plot, r_edges)
        
        # 绘制
        ax.set_title('Probe Function - PE Volume Density ρ(r, θ)', pad=7)
        ax.set_rgrids([])
        ax.grid(False)
        
        try:
            im = ax.pcolormesh(Theta_grid, R_grid, pe_density_plot,
                              cmap='rainbow', norm=LogNorm(), shading='flat')
            cbar = plt.colorbar(im, ax=ax, label='PE Volume Density (mm⁻³)',
                               shrink=0.8, pad=0.1)
        except ValueError as e:
            ax.text(0.5, 0.5, f'Plotting error: {str(e)}', transform=ax.transAxes, 
                    ha='center', va='center')
            return
        
        # 添加参考线和说明
        ax.text(0.95, 1, f'PMTs: {len(PMT_positions)}\nBins: {n_bins}×{n_bins}',
               transform=ax.transAxes, fontsize=8, va='top',
               bbox=dict(boxstyle="round,pad=0.3", facecolor='white', alpha=0.8))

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

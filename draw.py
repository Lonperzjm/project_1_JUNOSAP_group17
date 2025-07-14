"""
绘制 Probe 的强度边缘分布与若干位置的 PE 时间分布
"""
import h5py as h5
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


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
        
        # 使用log2分布创建等体积bins
        def create_log2_equal_volume_bins(max_radius, n_bins):
            """使用log2分布创建等体积bins"""
            total_volume = (4/3) * np.pi * max_radius**3
            target_volume = total_volume / n_bins
            
            bins = [0]
            
            # 第一个bin：球体
            r1 = (3 * target_volume / (4 * np.pi)) ** (1/3)
            bins.append(r1)
            
            # 后续bins：使用log2分布
            log2_start = np.log2(r1)
            log2_end = np.log2(max_radius)
            
            # 计算log2空间中的step，使得体积相等
            remaining_volume = total_volume - target_volume
            remaining_bins = n_bins - 1
            
            current_r = r1
            for i in range(remaining_bins):
                # 计算下一个半径，使得球壳体积等于target_volume
                next_r_cubed = current_r**3 + 3 * target_volume / (4 * np.pi)
                next_r = next_r_cubed ** (1/3)
                
                if next_r > max_radius:
                    next_r = max_radius
                
                bins.append(next_r)
                current_r = next_r
                
                if next_r >= max_radius:
                    break
            
            return np.array(bins)
        
        n_bins = 40
        bin_edges = create_log2_equal_volume_bins(max_radius, n_bins)
        
        # 计算bin中心和体积
        bin_centers = []
        volumes = []
        
        for i in range(len(bin_edges) - 1):
            r1, r2 = bin_edges[i], bin_edges[i + 1]
            
            if r1 == 0:
                # 球体
                center = r2 * 0.75  # 球体的体积加权平均半径
                volume = (4/3) * np.pi * r2**3
            else:
                # 球壳的体积加权平均半径
                center = ((r2**4 - r1**4) / (r2**3 - r1**3) * 3/4)
                volume = (4/3) * np.pi * (r2**3 - r1**3)
            
            bin_centers.append(center)
            volumes.append(volume)
        
        bin_centers = np.array(bin_centers)
        volumes = np.array(volumes)
        
        # 统计和绘图
        counts, _ = np.histogram(radii, bins=bin_edges)
        densities = counts / volumes
        
        # 绘图，使用log尺度以更好显示
        ax.plot(bin_centers, densities, 'b-', linewidth=2, marker='o', markersize=4)
        ax.set_xlabel('Radius (mm)')
        ax.set_ylabel('Number Volume Density (1/mm³)')
        ax.set_title('Vertex Number Volume Density vs Radius')
        ax.grid(True, alpha=0.3)
        
        # 统计信息
        avg_volume = np.mean(volumes)
        volume_std = np.std(volumes)
        ax.text(0.7, 0.8, f'Bins: {len(bin_centers)}\nAvg volume: {avg_volume:.2e}\nStd: {volume_std:.2e}',
                transform=ax.transAxes, 
                bbox=dict(boxstyle="round", facecolor='white', alpha=0.8))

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
        n_bins = 100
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
        # 计算每个顶点相对于第一个PMT的位置
        # 获取第一个PMT的位置
        first_pmt = self.geo[0]
        pmt_theta_deg = first_pmt['theta']
        pmt_phi_deg = first_pmt['phi']
        
        # 将PMT球坐标转换为笛卡尔坐标
        pmt_theta_rad = np.radians(pmt_theta_deg)
        pmt_phi_rad = np.radians(pmt_phi_deg)
        pmt_radius = 19500  # mm
        
        pmt_x = pmt_radius * np.sin(pmt_theta_rad) * np.cos(pmt_phi_rad)
        pmt_y = pmt_radius * np.sin(pmt_theta_rad) * np.sin(pmt_phi_rad)
        pmt_z = pmt_radius * np.cos(pmt_theta_rad)
        pmt_pos = np.array([pmt_x, pmt_y, pmt_z])
        
        # 获取所有顶点位置
        vertices_x = self.simtruth['x']
        vertices_y = self.simtruth['y']
        vertices_z = self.simtruth['z']
        
        # 计算相对位置参数
        r_values = []
        theta_values = []
        pe_counts = []
        
        liquid_radius = 17700  # mm
        
        for i in range(len(vertices_x)):
            vertex_pos = np.array([vertices_x[i], vertices_y[i], vertices_z[i]])
            
            # 计算r：顶点到球心的归一化距离
            r = np.linalg.norm(vertex_pos) / liquid_radius
            
            # 计算theta：顶点与PMT相对球心的夹角
            # 顶点向量
            vertex_norm = np.linalg.norm(vertex_pos)
            if vertex_norm > 0:
                vertex_vec = vertex_pos / vertex_norm
                # PMT向量
                pmt_vec = pmt_pos / np.linalg.norm(pmt_pos)
                # 夹角
                cos_angle = np.dot(vertex_vec, pmt_vec)
                cos_angle = np.clip(cos_angle, -1, 1)  # 防止数值误差
                theta = np.arccos(cos_angle)
                
                r_values.append(r)
                theta_values.append(theta)
                
                # 计算这个事件对应的PE数量（针对第一个PMT）
                event_id = i
                pe_count = np.sum((self.petruth['EventID'] == event_id) & 
                                (self.petruth['ChannelID'] == first_pmt['ChannelID']))
                pe_counts.append(pe_count)
        
        r_values = np.array(r_values)
        theta_values = np.array(theta_values)
        pe_counts = np.array(pe_counts)
        
        if len(r_values) == 0:
            ax.text(0.5, 0.5, 'No data available for probe function', 
                   transform=ax.transAxes, ha='center', va='center')
            ax.set_title('Probe Function R(r, θ)')
            return
        
        # 创建2D网格用于插值
        n_r = 30
        n_theta = 120  # 增加角度分辨率
        r_grid = np.linspace(0, 1, n_r)
        theta_grid = np.linspace(0, 2*np.pi, n_theta)  # 扩展到360度
        
        R_grid, Theta_grid = np.meshgrid(r_grid, theta_grid)
        
        # 使用网格化方法计算Probe函数
        probe_function = np.zeros((n_theta, n_r))
        
        dr = 1.0 / n_r
        dtheta = 2*np.pi / n_theta  # 调整角度步长
        
        for i in range(n_r):
            for j in range(n_theta):
                # 找到在这个(r, theta)区域内的顶点
                r_center = r_grid[i]
                theta_center = theta_grid[j]
                
                r_min = r_center - dr/2
                r_max = r_center + dr/2
                theta_min = theta_center - dtheta/2
                theta_max = theta_center + dtheta/2
                
                # 对于θ > π的部分，通过对称性填充数据
                if theta_center > np.pi:
                    # 使用对称点的数据 (2π - θ 对应 π - (θ - π) = 2π - θ)
                    symmetric_theta = 2*np.pi - theta_center
                    mask = ((r_values >= r_min) & (r_values < r_max) & 
                           (np.abs(theta_values - symmetric_theta) < dtheta/2))
                else:
                    mask = ((r_values >= r_min) & (r_values < r_max) & 
                           (theta_values >= theta_min) & (theta_values < theta_max))
                
                if np.sum(mask) > 0:
                    probe_function[j, i] = np.mean(pe_counts[mask])
        
        # 极坐标绘图
        if np.max(probe_function) > 0:
            # 处理大量0值的情况
            # 只对非零值使用对数分布，0值用特殊颜色表示
            nonzero_mask = probe_function > 0
            
            if np.sum(nonzero_mask) > 0:
                # 为0值设置一个特殊的小值，用于在图中显示
                probe_function_vis = probe_function.copy()
                min_nonzero = np.min(probe_function[nonzero_mask])
                probe_function_vis[probe_function == 0] = min_nonzero / 10
                
                # 计算对数刻度的levels
                min_val = min_nonzero / 10
                max_val = np.max(probe_function)
                
                # 创建对数空间的levels
                levels = np.logspace(np.log10(min_val), np.log10(max_val), 20)
                
                from matplotlib.colors import LogNorm
                im = ax.contourf(Theta_grid, R_grid, probe_function_vis, 
                               levels=levels, cmap='viridis', norm=LogNorm(), extend='min')
            else:
                # 如果全是0，使用线性映射
                im = ax.contourf(Theta_grid, R_grid, probe_function, levels=20, cmap='viridis')
        else:
            # 如果没有数据，创建一个简单的图
            im = ax.contourf(Theta_grid, R_grid, probe_function, levels=20, cmap='viridis')
        
        # 设置坐标轴
        ax.set_ylim(0, 1)
        ax.set_title('Probe Function R(r, θ)', pad=20)
        
        # 添加颜色条
        try:
            cbar = plt.colorbar(im, ax=ax, label='Average PE Count (log scale)', shrink=0.8)
            # 设置颜色条为对数刻度
            if np.max(probe_function) > 0 and np.sum(probe_function > 0) > 0:
                cbar.ax.set_yscale('log')
                # 添加说明：最暗的颜色表示0或极小值
                ax.text(0.02, 0.98, 'Dark blue: zero or very low PE', 
                       transform=ax.transAxes, fontsize=8, va='top',
                       bbox=dict(boxstyle="round,pad=0.3", facecolor='white', alpha=0.8))
        except:
            pass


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

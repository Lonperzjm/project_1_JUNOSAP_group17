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
        """Put description here"""
        print("TODO: Draw vertices density by radius")

    def draw_pe_hit_time(self, fig, ax):
        """Put description here"""
        print("TODO: Draw histogram of PE hit time")

    def draw_probe(self, fig, ax):
        """Put description here"""
        print("TODO: Draw probe R(r, theta)")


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

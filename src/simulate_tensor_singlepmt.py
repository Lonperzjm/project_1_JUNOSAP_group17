import argparse
import numpy as np
import h5py as h5
from tqdm import tqdm

# 处理命令行
parser = argparse.ArgumentParser()
parser.add_argument("-n", dest="n", type=int, help="Number of events")
parser.add_argument("-g", "--geo", dest="geo", type=str, help="Geometry file")
parser.add_argument("-o", "--output", dest="opt", type=str, help="Output file")
args = parser.parse_args()

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm, 液闪球半径
PMT_RADIUS = 19500  # mm, PMT到球心距离
WATER_REFRACTIVE_INDEX = 1.33
LS_REFRACTIVE_INDEX = 1.48
LIGHT_SPEED = 2.998e2  # mm/ns, 光速
PHOTONS_PER_VERTEX = 10000  # 每个顶点产生的光子数（按题目要求）
PMT_DIAMETER = 508  # mm, PMT直径
PMT_CHANNEL_ID = 0 # PMT通道ID

# 双指数函数参数
TAU_D = 10.0  # ns, 衰减时间常数
TAU_R = 5.0   # ns, 上升时间常数

def sample_emission_times(phothon_count):
    """
    光子发射时间采样，服从双指数分布：
    P(t) ∝ exp(-t/τ_d) * (1 - exp(-t/τ_r))
    一共产生phothon_count个光子的发射时间，返回一个长度为phothon_count的数组
    """
    #TODO: 实现高效的双指数分布采样
    return np.ones(phothon_count) * TAU_D

def generate_vertices(events_count):
    """
    在液闪球内生成数体积密度均匀的顶点
    产生events_count个顶点位置(x,y,z)，返回一个形状为(evnets_count, 3)的数组
    """
    # TODO: 实现高效的球内均匀采样
    return np.ones((events_count, 3)) * LIQUID_SCINT_RADIUS

def frame_transform(vertex_d_pos):
    """
    将顶点的坐标从笛卡尔坐标系转化为球坐标，方便光学计算
    输入：顶点位置(x, y, z)的列表，形状为(N, 3)
    输出：顶点位置(r, theta, phi)的列表，形状为(N, 3)
    """
    #TODO: 实现笛卡尔坐标到球坐标的转换
    return np.zeros_like(vertex_d_pos)

def optical_transmission(vertex_pos, pmt_pos, photon_gen=PHOTONS_PER_VERTEX, pmt_radius=PMT_RADIUS):
    """
    计算从顶点到PMT的光学过程，
    需要考虑顶点与PMT的几何关系、液闪和水的折射等
    输入：顶点位置(r, theta, phi)的列表，形状为(N, 3); PMT位置(theta, phi)
    输出：光子从顶点位置到PMT的时长(ns)，以及顶点产生的光子到达PMT的期望数(个)，形状为(N, 2)
    """
    # TODO: 实现对单个PMT光学过程的计算
    return np.ones((len(vertex_pos), 2)) * (TAU_D, photon_gen)

# 读入几何文件
pmt_positions = []
channel_ids = []

with h5.File(args.geo, "r") as geo:
    geometry = geo["Geometry"]
    print(f"Loading {len(geometry)} PMTs...")

    pmt_position = np.array(geometry[PMT_CHANNEL_ID][1:2])

# 初始化数据存储
pe_data = []

# 输出
with h5.File(args.opt, "w") as opt:
    print(f"Starting simulation of {args.n} events...")

    vertex_d_positions = generate_vertices(args.n)
    events_indices = np.arange(args.n).reshape(args.n, 1)
    particle_data = np.concatenate((events_indices, vertex_d_positions), axis=1)

    vertex_s_positions = frame_transform(vertex_d_positions)
    optical_results = optical_transmission(vertex_s_positions, pmt_position)
    geo_time, photon_exppected = optical_results[:, 0], optical_results[:, 1]
    photon_received = np.random.poisson(photon_exppected)
    photon_gen_times = sample_emission_times(photon_received.sum())
    events_id_arr = events_indices.repeat(photon_received)
    pe_time_arr = geo_time.repeat(photon_received) + photon_gen_times
    channel_id_arr = np.full_like(events_id_arr, PMT_CHANNEL_ID)
    pe_data = np.stack((events_id_arr, channel_id_arr, pe_time_arr), axis=1)

    print("Simulation completed. Writing output file...")

    # 创建ParticleTruth数据集
    particle_array = np.array(particle_data, dtype=[
        ("EventID", "<i4"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("p", "<f8")
    ])
    opt.create_dataset("ParticleTruth", data=particle_array)

    # 创建PETruth数据集
    if pe_data:
        pe_array = np.array(pe_data, dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ])
        opt.create_dataset("PETruth", data=pe_array)
    else:
        # 创建空数据集
        empty_pe = np.array([], dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ])
        opt.create_dataset("PETruth", data=empty_pe)

    print(f"Wrote {len(particle_data)} particle events and {len(pe_data)} PE hits")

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

def sample_emission_times(photon_count):
    """
    光子发射时间采样，服从双指数分布：
    P(t) ∝ exp(-t/τ_d) * (1 - exp(-t/τ_r))
    一共产生phothon_count个光子的发射时间，返回一个长度为phothon_count的数组
    这里使用接受-拒绝采样方法，sigma是一个参数，用于控制采样池的大小，通常取3
    这个方法在photon_count大于e7的时候效率不如逆变换采样法，详情查看how_to_calc.ipynb
    """
    sigma = 3
    rng = np.random.default_rng()
    accept_prob = TAU_D / (TAU_D + TAU_R)  # 接受概率，计算过程在下一个代码框
    t_values = np.array([])
    while len(t_values) < photon_count:
        need_size = photon_count - len(t_values)
        pool_size = int((need_size + sigma * (need_size * (1 - accept_prob)) ** 0.5) / accept_prob) + 1
        # 从指数分布中采样
        t_samples = rng.exponential(TAU_D, pool_size)
        # 接受-拒绝采样
        u_samples = rng.uniform(0, 1, pool_size)
        accept_prob_arr = np.exp(-t_samples / TAU_R)
        accepted_samples = t_samples[u_samples < accept_prob_arr]
        if len(t_values) == 0:
            t_values = accepted_samples
        else:
            t_values = np.concatenate((t_values, accepted_samples))
    if len(t_values) > photon_count:
        t_values = t_values[:photon_count]
    return t_values
    return np.ones(phothon_count) * TAU_D

def generate_vertices(events_count):
    """
    在液闪球内生成数体积密度均匀的顶点
    产生events_count个顶点位置(x,y,z)，返回一个形状为(evnets_count, 3)的数组
    通过在立方体中均匀采样，然后筛选出位于液闪球内的顶点来实现
    sigma是一个参数，用于控制采样池的大小，通常取3
    """
    sigma = 3
    rng = np.random.default_rng()
    accept_prob = np.pi / 6 # 球体积与立方体体积的比值（生成的顶点在球内的概率）
    vertices = np.array([])
    while len(vertices) < events_count:
        need_size = events_count - len(vertices)
        pool_size = int((need_size + sigma * (need_size * (1 - accept_prob)) ** 0.5) / accept_prob) + 1
        x = rng.uniform(-LIQUID_SCINT_RADIUS, LIQUID_SCINT_RADIUS, pool_size)
        y = rng.uniform(-LIQUID_SCINT_RADIUS, LIQUID_SCINT_RADIUS, pool_size)
        z = rng.uniform(-LIQUID_SCINT_RADIUS, LIQUID_SCINT_RADIUS, pool_size)
        r = np.sqrt(x**2 + y**2 + z**2)
        mask = r <= LIQUID_SCINT_RADIUS
        acep_coord = np.column_stack((x[mask], y[mask], z[mask]))
        if len(vertices) == 0:
            vertices = acep_coord
        else:
            vertices = np.vstack((vertices, acep_coord))
    if len(vertices) > events_count:
        vertices = vertices[:events_count]
    return np.array(vertices)

def frame_transform(vertex_d_pos, pmt_pos):
    """
    将顶点的坐标从笛卡尔坐标系转化为以pmt为极轴的球坐标，方便光学计算
    输入：顶点位置(x, y, z)的列表，形状为(N, 3); pmt位置(theta, phi)或其列表，形状为(2,)或(M, 2)
    输出：顶点位置(r, theta, phi)的列表，形状为(N, 3)或(M, N, 3)
    """
    #TODO: 实现笛卡尔坐标到球坐标的转换
    if pmt_pos.ndim == 1:
        return np.zeros_like(vertex_d_pos)
    elif pmt_pos.ndim == 2:
        return np.zeros((pmt_pos.shape[0], vertex_d_pos.shape[0], 3))

def probe(vertex_pos, photon_gen=PHOTONS_PER_VERTEX, pmt_radius=PMT_RADIUS):
    """
    计算从顶点到PMT的光学过程，
    需要考虑顶点与PMT的几何关系、液闪和水的折射等
    输入：顶点位置(r, theta, phi)的列表，形状为(N, 3)或(M, N, 3)
    输出：光子从顶点位置到PMT的时长(ns)，以及顶点产生的光子到达PMT的期望数(个)，形状为(N, 2)或(M, N, 2)
    """
    # TODO: 实现对单个PMT光学过程的计算
    if vertex_pos.ndim == 2:
        # 单个PMT的情况
        return np.zeros((vertex_pos.shape[0], 2))
    else:
        # 多个PMT的情况
        return np.zeros((vertex_pos.shape[0], vertex_pos.shape[1], 2))

with h5.File(args.geo, "r") as geo:
    geometry = geo["Geometry"][PMT_CHANNEL_ID]
    pmt_position = np.array([geometry["theta"], geometry["phi"]])

# 输出
with h5.File(args.opt, "w") as opt:
    print(f"Starting simulation of {args.n} events...")

    vertex_d_positions = generate_vertices(args.n)
    events_indices = np.arange(args.n).reshape(args.n, 1)
    particle_data = np.concatenate((events_indices, vertex_d_positions), axis=1)

    vertex_s_positions = frame_transform(vertex_d_positions, pmt_position)
    optical_results = probe(vertex_s_positions)
    geo_time, photon_exppected = optical_results[..., 0], optical_results[..., 1]
    photon_received = np.random.poisson(photon_exppected)
    photon_gen_times = sample_emission_times(photon_received.sum())
    events_id_arr = events_indices.repeat(photon_received)
    pe_time_arr = geo_time.repeat(photon_received) + photon_gen_times
    channel_id_arr = np.full_like(events_id_arr, PMT_CHANNEL_ID)
    pe_data = np.stack((events_id_arr, channel_id_arr, pe_time_arr), axis=1)
    print("Simulation completed. Writing output file...")

    # 创建ParticleTruth数据集
    truth = np.array(particle_data, dtype=[
        ("EventID", "<i4"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("p", "<f8")
    ])
    opt.create_dataset("ParticleTruth", data=truth)

    # 创建PETruth数据集
    pe_truth = np.array(pe_data, dtype=[
        ("EventID", "<i4"),
        ("ChannelID", "<i4"),
        ("PETime", "<f8")
    ])
    opt.create_dataset("PETruth", data=pe_truth)

    print(f"Wrote {len(particle_data)} particle events and {len(pe_data)} PE hits")

import argparse
import numpy as np
import h5py as h5
from tqdm import tqdm

# 物理常数
LIQUID_SCINT_RADIUS = 17700  # mm, 液闪球半径
PMT_RADIUS = 19500  # mm, PMT到球心距离
WATER_REFRACTIVE_INDEX = 1.33
LS_REFRACTIVE_INDEX = 1.48
LIGHT_SPEED = 2.998e2  # mm/ns, 光速
PHOTONS_PER_VERTEX = 10000  # 每个顶点产生的光子数（按题目要求）
PMT_DIAMETER = 508  # mm, PMT直径
MOMENTUM_MEV = 1.0  # MeV, 顶点动量
PMT_CHANNEL_ID = np.arange(17612) # 考虑的PMT的通道ID的序列, 所有PMT：np.arange(17612)

# 双指数函数参数
TAU_D = 10.0  # ns, 衰减时间常数
TAU_R = 5.0   # ns, 上升时间常数

def sample_emission_times(photon_count):
    """
    光子发射时间采样，服从双指数分布：
    P(t) ∝ exp(-t/τ_d) * (1 - exp(-t/τ_r))
    一共产生phothon_count个光子的发射时间，返回一个长度为photon_count的数组
    使用逆变换采样法从双指数分布中采样光子发射时间
    通过符号计算得到双指数分布的CDF
    """
    rng = np.random.default_rng()
    def cdf(t, tau_d, tau_r):
        """
        双指数分布的累积分布函数（CDF）
        """
        return 1 - np.exp(-t/tau_d) + tau_r*np.exp(-t/tau_r - t/tau_d)/tau_d - tau_r*np.exp(-t/tau_d)/tau_d
    t_values = np.linspace(0, 15 * TAU_D, 10000)
    cdf_values = cdf(t_values, TAU_D, TAU_R)
    u_samples = np.random.uniform(0, 1, photon_count)
    return np.interp(u_samples, cdf_values, t_values)

def generate_events(events_count):
    """
    在液闪球内生成数体积密度均匀的顶点
    产生events_count个顶点位置(x,y,z)，返回一个形状为(evnets_count, 3)的数组
    产生events_count个顶点位置(x,y,z)，返回一个形状为(events_count, 3)的数组
    sigma是一个参数，用于控制采样池的大小，通常取3
    """
    sigma = 3
    rng = np.random.default_rng()
    accept_prob = np.pi / 6 # 球体积与立方体体积的比值（生成的顶点在球内的概率）
    particle_data = np.zeros(events_count, dtype=[
        ("EventID", "<i4"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("p", "<f8")
        ])
    size = 0
    particle_data["p"] = MOMENTUM_MEV
    while size < events_count:
        need_size = events_count - size
        # 计算采样池大小 pool_size，公式推导如下：
        # 期望采样 need_size 个顶点，考虑球体积与立方体体积的比值 accept_prob，
        # pool_size = (need_size + sigma * sqrt(need_size * (1 - accept_prob))) / accept_prob + 1
        # 其中 sigma 控制采样池的大小，通常取 3
        pool_size = int((need_size + sigma * (need_size * (1 - accept_prob)) ** 0.5) /
                        accept_prob) + 1
        x, y, z = rng.uniform(-LIQUID_SCINT_RADIUS, LIQUID_SCINT_RADIUS, (3, pool_size))
        r = np.sqrt(x**2 + y**2 + z**2)
        mask = r <= LIQUID_SCINT_RADIUS
        accept_size = np.sum(mask)
        if size + accept_size > events_count:
            particle_data["EventID"][size:] = np.arange(size, events_count)
            particle_data["x"][size:] = x[mask][:events_count - size]
            particle_data["y"][size:] = y[mask][:events_count - size]
            particle_data["z"][size:] = z[mask][:events_count - size]
            break
        else:
            particle_data["EventID"][size:size + accept_size] = np.arange(size, size + accept_size)
            particle_data["x"][size:size + accept_size] = x[mask]
            particle_data["y"][size:size + accept_size] = y[mask]
            particle_data["z"][size:size + accept_size] = z[mask]
            size += accept_size
    return particle_data

def generate_emission_from_vertices(vertices, photon_gen=PHOTONS_PER_VERTEX):
    """
    从顶点位置生成光子
    输入：顶点位置的列表，长度为顶点数，每个顶点的数据为(EventID:int, x:float, y:float, z:float, p:float)
    输出：
    光子数据列表，长度为光子数，
    每个光子的数据结构为(EventID:int, Time:float, x:float, y:float, z:float, xd:float, yd:float, zd:float)
    其中x, y, z为光子目前的位置（归一化到液闪球半径），xd, yd, zd为光子的方向向量。
    """
    emission_data = np.zeros(len(vertices) * photon_gen, dtype=[
        ("EventID", "<i4"),
        ("Time", "<f8"),
        ("x", "<f8"),
        ("y", "<f8"),
        ("z", "<f8"),
        ("xd", "<f8"),
        ("yd", "<f8"),
        ("zd", "<f8")
    ])
    rng = np.random.default_rng()
    emission_data["EventID"] = vertices["EventID"].repeat(photon_gen)
    emission_data["Time"] = sample_emission_times(len(emission_data))
    emission_data["x"] = vertices["x"].repeat(photon_gen) / LIQUID_SCINT_RADIUS
    emission_data["y"] = vertices["y"].repeat(photon_gen) / LIQUID_SCINT_RADIUS
    emission_data["z"] = vertices["z"].repeat(photon_gen) / LIQUID_SCINT_RADIUS
    theta = rng.uniform(0, 2 * np.pi, len(emission_data))
    phi = rng.uniform(0, np.pi, len(emission_data))
    emission_data["xd"] = np.sin(phi) * np.cos(theta)
    emission_data["yd"] = np.sin(phi) * np.sin(theta)
    emission_data["zd"] = np.cos(phi)
    return emission_data

def simulate(photon_data, pmt_positions, num_reflection):
    """
    模拟光子从顶点到PMT的过程
    输入：
    photon_data，光子数据，长度为顶点产生的光子总数，每个光子包含(EventID, Time, x, y, z, xd, yd, zd)
    pmt_positions，PMT位置数据，长度为PMT数，每个PMT包含(ChannelID, theta, phi)，单位为角度
    num_reflection，光子在液闪球内的最大反射次数
    输出：每个到达PMT的光子数据，包含(EventID, PMT_ID, Time)
    """
    def transfer(photon_arr):
        # 光子从当前位置传播到液闪球表面
        data_arr = np.column_stack((photon_arr["EventID"], photon_arr["Time"]))
        pos_vec = np.column_stack((photon_arr["x"], photon_arr["y"], photon_arr["z"]))
        dir_vec = np.column_stack((photon_arr["xd"], photon_arr["yd"], photon_arr["zd"]))
        dot_product = np.sum(dir_vec**2, axis=1)
        distance = - dot_product + np.sqrt(dot_product**2 - np.einsum("ij,ij->i", pos_vec, pos_vec) + 1)
        time_coefficient = LS_REFRACTIVE_INDEX * LIQUID_SCINT_RADIUS / LIGHT_SPEED
        times = distance * time_coefficient
        new_pos = pos_vec + distance[:, np.newaxis] * dir_vec
        new_photon_arr = np.zeros(len(photon_arr), dtype=[
            ("EventID", "<i4"),
            ("Time", "<f8"),
            ("x", "<f8"),
            ("y", "<f8"),
            ("z", "<f8"),
            ("xd", "<f8"),
            ("yd", "<f8"),
            ("zd", "<f8")
        ])
        new_photon_arr["EventID"] = data_arr[:,0]
        new_photon_arr["Time"] = data_arr[:,1] + times
        new_photon_arr["x"] = new_pos[:,0]
        new_photon_arr["y"] = new_pos[:,1]
        new_photon_arr["z"] = new_pos[:,2]
        new_photon_arr["xd"] = dir_vec[:,0]
        new_photon_arr["yd"] = dir_vec[:,1]
        new_photon_arr["zd"] = dir_vec[:,2]
        return new_photon_arr
    
    def boarder(photon_arr):
        data_arr = np.column_stack((photon_arr["EventID"], photon_arr["Time"]))
        pos_vec = np.column_stack((photon_arr["x"], photon_arr["y"], photon_arr["z"]))
        dir_vec = np.column_stack((photon_arr["xd"], photon_arr["yd"], photon_arr["zd"]))
        # 去除全反射数据
        dot_product = np.einsum("ij,ij->i", pos_vec, dir_vec)
        incidence_sin = np.sqrt(1 - dot_product**2)
        eta = LS_REFRACTIVE_INDEX / WATER_REFRACTIVE_INDEX
        total_reflect_sin = 1 / eta
        mask = np.where(incidence_sin <= total_reflect_sin)[0]  # 只保留不发生全反射的光子
        incidence_sin = incidence_sin[mask]
        pos_vec = pos_vec[mask]
        dir_vec = dir_vec[mask]
        data_arr = data_arr[mask]
        # 计算光子透射反射
        def refract_or_reflect(sin1, n1, n2):
            sin2 = n1 / n2 * sin1
            cos1 = np.sqrt(1 - sin1**2)
            cos2 = np.sqrt(1 - sin2**2)
            reflect_s = np.abs((n1 * cos1 - n2 * cos2) / (n1 * cos1 + n2 * cos2))**2
            reflect_p = np.abs((n2 * cos1 - n1 * cos2) / (n2 * cos1 + n1 * cos2))**2
            reflect_possibility = (reflect_p + reflect_s) / 2
            return reflect_possibility
        reflect_possibility = np.zeros(len(incidence_sin))
        for i in range(len(incidence_sin)):
            reflect_possibility[i] = refract_or_reflect(incidence_sin[i], LS_REFRACTIVE_INDEX, WATER_REFRACTIVE_INDEX)
        rand_arr = np.random.uniform(0, 1, len(incidence_sin))

        reflect_mask = np.where(rand_arr < reflect_possibility)[0]
        reflect_pos = pos_vec[reflect_mask]
        reflect_dir = dir_vec[reflect_mask] - 2 * np.einsum("ij,ij->i", dir_vec[reflect_mask], reflect_pos)[:, np.newaxis] * reflect_pos
        reflect_data = data_arr[reflect_mask]
        reflect_arr = np.zeros(len(reflect_mask), dtype=[
            ("EventID", "<i4"),
            ("Time", "<f8"),
            ("x", "<f8"),
            ("y", "<f8"),
            ("z", "<f8"),
            ("xd", "<f8"),
            ("yd", "<f8"),
            ("zd", "<f8")
        ])
        reflect_arr["EventID"] = reflect_data[:,0]
        reflect_arr["Time"] = reflect_data[:,1]
        reflect_arr["x"] = reflect_pos[:,0]
        reflect_arr["y"] = reflect_pos[:,1]
        reflect_arr["z"] = reflect_pos[:,2]
        reflect_arr["xd"] = reflect_dir[:,0]
        reflect_arr["yd"] = reflect_dir[:,1]
        reflect_arr["zd"] = reflect_dir[:,2]

        transmit_mask = np.where(rand_arr >= reflect_possibility)[0]
        transmit_pos = pos_vec[transmit_mask]
        if len(transmit_mask) > 0:
            transmit_cos1 = np.sqrt(1 - (incidence_sin[transmit_mask]**2))
            transmit_cos2 = np.sqrt(1 - eta**2 * (incidence_sin[transmit_mask]**2))
            transmit_dir = dir_vec[transmit_mask] * eta - (eta * transmit_cos1 - transmit_cos2)[:, np.newaxis] * transmit_pos
        else:
            transmit_dir = np.array([]).reshape(0, 3)
        transmit_data = data_arr[transmit_mask]
        transmit_arr = np.zeros(len(transmit_mask), dtype=[
            ("EventID", "<i4"),
            ("Time", "<f8"),
            ("x", "<f8"),
            ("y", "<f8"),
            ("z", "<f8"),
            ("xd", "<f8"),
            ("yd", "<f8"),
            ("zd", "<f8")
        ])
        transmit_arr["EventID"] = transmit_data[:,0]
        transmit_arr["Time"] = transmit_data[:,1]
        transmit_arr["x"] = transmit_pos[:,0]
        transmit_arr["y"] = transmit_pos[:,1]
        transmit_arr["z"] = transmit_pos[:,2]
        transmit_arr["xd"] = transmit_dir[:,0]
        transmit_arr["yd"] = transmit_dir[:,1]
        transmit_arr["zd"] = transmit_dir[:,2]

        return reflect_arr, transmit_arr

    def hit_pmt(photon_arr, pmt_positions):
        # 如果没有光子，直接返回空结果
        if len(photon_arr) == 0:
            return np.array([], dtype=[
                ("EventID", "<i4"),
                ("ChannelID", "<i4"),
                ("PETime", "<f8")
            ])
            
        # 数据预处理
        radius_of_pmt = PMT_RADIUS / LIQUID_SCINT_RADIUS  # PMT到球心的归一化距离
        pmt_detection_radius = PMT_DIAMETER / (2 * LIQUID_SCINT_RADIUS)  # PMT探测半径的归一化值
        pmt_pos = np.zeros((len(pmt_positions), 3))
        pmt_channels = pmt_positions['ChannelID']
        pmt_pos[:,0] = radius_of_pmt * np.sin(np.deg2rad(pmt_positions['theta'])) * np.cos(np.deg2rad(pmt_positions['phi']))
        pmt_pos[:,1] = radius_of_pmt * np.sin(np.deg2rad(pmt_positions['theta'])) * np.sin(np.deg2rad(pmt_positions['phi']))
        pmt_pos[:,2] = radius_of_pmt * np.cos(np.deg2rad(pmt_positions['theta']))

        pos_vec = np.column_stack((photon_arr["x"], photon_arr["y"], photon_arr["z"]))
        dir_vec = np.column_stack((photon_arr["xd"], photon_arr["yd"], photon_arr["zd"]))
        data_arr = np.column_stack((photon_arr["EventID"], photon_arr["Time"]))

        hit_arr = np.array([], dtype=[
            ("EventID", "<i4"),
            ("ChannelID", "<i4"),
            ("PETime", "<f8")
        ])

        for i, pmt in enumerate(tqdm(pmt_pos, desc="Detecting PMT hits:", unit="PMT")):
            pos_to_pmt = pmt - pos_vec
            cross_product = np.cross(pos_to_pmt, dir_vec)
            distances_arr = np.linalg.norm(cross_product, axis=1)
            hit_mask = np.where(distances_arr <= pmt_detection_radius)[0]
            if np.any(hit_mask):
                hit_data = data_arr[hit_mask]
                hit_times = hit_data[:, 1] + np.linalg.norm(pos_to_pmt[hit_mask], axis=1) * (WATER_REFRACTIVE_INDEX * LIQUID_SCINT_RADIUS / LIGHT_SPEED)
                pmt_ids = pmt_channels[i]
                new_hits = np.zeros(len(hit_mask), dtype=[
                    ("EventID", "<i4"),
                    ("ChannelID", "<i4"),
                    ("PETime", "<f8")
                ])
                new_hits["EventID"] = hit_data[:, 0]
                new_hits["ChannelID"] = pmt_ids
                new_hits["PETime"] = hit_times
                hit_arr = np.concatenate((hit_arr, new_hits), axis=0)
                # 光子最多别一个PMT探测到，探测到后从列表中删除
                pos_vec = np.delete(pos_vec, hit_mask, axis=0)
                dir_vec = np.delete(dir_vec, hit_mask, axis=0)
                data_arr = np.delete(data_arr, hit_mask, axis=0)
        return hit_arr

    transmitted_photons = np.array([], dtype=photon_data.dtype)
    print("Start optical simulation...")
    for i in range(num_reflection):
        print(f"Reflection round: {i+1}/{num_reflection}")
        transfered_photons_arr = transfer(photon_data)
        photon_data, transmit_arr = boarder(transfered_photons_arr)
        transmitted_photons = np.concatenate((transmitted_photons, transmit_arr), axis=0)
    results = hit_pmt(transmitted_photons, pmt_positions)
    return results

if __name__ == "__main__":
    # 处理命令行
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", dest="n", type=int, help="Number of events")
    parser.add_argument("-g", "--geo", dest="geo", type=str, help="Geometry file")
    parser.add_argument("-o", "--output", dest="opt", type=str, help="Output file")
    args = parser.parse_args()

    # 读取PMT位置数据
    with h5.File(args.geo, "r") as geo:
        pmt_positions = geo["Geometry"][PMT_CHANNEL_ID]

    # 输出
    with h5.File(args.opt, "w") as opt:
        events_data = generate_events(args.n)
        photons_data = generate_emission_from_vertices(events_data)
        results = simulate(photons_data, pmt_positions,num_reflection=3)
        print("Simulation completed. Writing output file...")

        # 创建ParticleTruth数据集
        opt.create_dataset("ParticleTruth", data=events_data)

        # 创建PETruth数据集
        opt.create_dataset("PETruth", data=results)

        print(f"Wrote {len(events_data)} particle events and {len(results)} PE hits")

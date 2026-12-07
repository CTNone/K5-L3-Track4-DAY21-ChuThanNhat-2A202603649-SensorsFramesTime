"""CP4 · Chẩn đoán lệch khi đứng yên (slide 37–39, 52).

Khi robot đứng yên, độ trễ thời gian không gây lệch, nên mọi lệch giữa LiDAR và camera ở đoạn S0 đều do
sai số lắp đặt. Từ dữ liệu chỉ đo được ᶜT_L, nên lab quy ước coi ᴮT_C là đúng và sửa ᴮT_L (docs/FRAMES.md):
    ᴮT_L_mới = make_T(rot_z(theta) @ R_cũ, t_cũ + (0, d, 0))
"""
from __future__ import annotations

import numpy as np

from lib.poles import scan_centers

from . import camera, frames


def pole_residuals(log, calib: dict, segment: str = "S0") -> dict:
    """Độ lệch pixel giữa tâm cọc từ LiDAR (đã chiếu lên ảnh) và vị trí cọc camera phát hiện, trung bình theo từng cọc.

    Các bước:
      1. Lấy tâm cọc trong {L} (lib.poles.scan_centers) ở các vòng quét có scan_stamp thuộc đoạn;
         lấy trung bình theo từng cọc.
      2. Lấy (u, v) của camera có t_meas thuộc đoạn; lấy trung bình theo từng cọc.
      3. Đưa tâm LiDAR sang {C} bằng frames.lidar_to_camera_T(calib["T_B_L"], calib["T_B_C"]).
      4. Chiếu lên ảnh bằng camera.project.
    Chỉ giữ các cọc có ở cả hai nguồn.

    Trả dict các mảng (theo pole_id tăng dần): pole_id, Z (độ sâu trong {C}, m), du, dv (px, LiDAR − camera),
    c_L (n, 3) tâm trung bình trong {L}, uv_cam (n, 2).
    """
    t0, t1 = log.segment(segment)

    centers = scan_centers(log.lidar, float(calib["pole_radius"]))
    lidar_mask = (
        (log.lidar["scan_stamp"][centers["scan_id"].astype(int)] >= t0)
        & (log.lidar["scan_stamp"][centers["scan_id"].astype(int)] <= t1)
    )

    lidar_poles = {}
    lidar_ids = centers["pole_id"][lidar_mask].astype(int)
    for pole_id in np.unique(lidar_ids):
        points = centers["c_L"][lidar_mask][lidar_ids == pole_id]
        lidar_poles[int(pole_id)] = np.mean(points, axis=0)

    camera_mask = (
        (log.camera["t_meas"] >= t0)
        & (log.camera["t_meas"] <= t1)
    )
    camera_poles = {}
    camera_ids = log.camera["pole_id"][camera_mask].astype(int)
    for pole_id in np.unique(camera_ids):
        uv = np.column_stack((
            log.camera["u"][camera_mask][camera_ids == pole_id],
            log.camera["v"][camera_mask][camera_ids == pole_id],
        ))
        camera_poles[int(pole_id)] = np.mean(uv, axis=0)

    pole_ids = sorted(set(lidar_poles) & set(camera_poles))
    c_L = np.asarray([lidar_poles[pole_id] for pole_id in pole_ids], dtype=float)
    uv_cam = np.asarray([camera_poles[pole_id] for pole_id in pole_ids], dtype=float)

    T_C_L = frames.lidar_to_camera_T(calib["T_B_L"], calib["T_B_C"])
    c_C = frames.transform(T_C_L, c_L)
    uv_lidar, valid = camera.project(calib["K"], c_C)

    valid_poles = valid & np.isfinite(uv_lidar).all(axis=1)
    pole_ids = np.asarray(pole_ids, dtype=int)[valid_poles]
    c_L = c_L[valid_poles]
    uv_cam = uv_cam[valid_poles]
    uv_lidar = uv_lidar[valid_poles]
    c_C = c_C[valid_poles]

    order = np.argsort(pole_ids)
    pole_ids = pole_ids[order]
    c_L = c_L[order]
    uv_cam = uv_cam[order]
    uv_lidar = uv_lidar[order]
    c_C = c_C[order]

    delta = uv_lidar - uv_cam
    return {
        "pole_id": pole_ids,
        "Z": c_C[:, 2],
        "du": delta[:, 0],
        "dv": delta[:, 1],
        "c_L": c_L,
        "uv_cam": uv_cam,
    }


def classify_offset(Z, du, f: float) -> dict:
    """Phép thử slide 38: fit du = a + b/Z (bình phương tối thiểu).

    Lệch xoay θ cho Δu ≈ f·tanθ không đổi theo khoảng cách (số hạng a); lệch tịnh tiến d cho Δu ≈ f·d/Z (số hạng b).
    Trả {"a_px", "b_px_m", "theta_deg" = degrees(atan(a/f)), "d_m" = b/f,
         "kind": "rotation" nếu |d| < 0,01 m, "translation" nếu |a| < 1 px, ngược lại "both"}.
    Cần ít nhất 2 khoảng cách khác nhau; ít hơn thì ném ValueError.
    """
    Z = np.asarray(Z, dtype=float).ravel()
    du = np.asarray(du, dtype=float).ravel()
    if Z.size != du.size or Z.size < 2:
        raise ValueError("classify_offset requires at least 2 measurements")
    if np.unique(Z).size < 2:
        raise ValueError("classify_offset requires at least 2 different distances")

    design = np.column_stack((np.ones(Z.size), 1.0 / Z))
    coefficients, *_ = np.linalg.lstsq(design, du, rcond=None)
    a_px = float(coefficients[0])
    b_px_m = float(coefficients[1])
    theta_deg = float(np.degrees(np.arctan(a_px / float(f))))
    d_m = float(b_px_m / float(f))

    if abs(d_m) < 0.01:
        kind = "rotation"
    elif abs(a_px) < 1.0:
        kind = "translation"
    else:
        kind = "both"
    return {
        "a_px": a_px,
        "b_px_m": b_px_m,
        "theta_deg": theta_deg,
        "d_m": d_m,
        "kind": kind,
    }


def refine_extrinsics(log, calib: dict, init: dict | None = None,
                      span_deg: float = 0.3, span_m: float = 0.03) -> tuple[dict, dict]:
    """Ước lượng (theta, d) bằng quét lưới, cực tiểu RMS pixel trên đoạn S0.

    init: kết quả classify_offset (dùng theta_deg, d_m làm tâm lưới); None thì tự gọi pole_residuals + classify_offset.
    Lưới thô: theta trong [theta_init − span_deg, theta_init + span_deg], d trong [d_init − span_m, d_init + span_m],
    mỗi chiều 31 điểm. Sau đó quét lưới mịn 31×31 quanh điểm tốt nhất, với bước bằng 1/10 bước của lưới thô.
    Trả (calib_mới, info) với calib_mới là bản sao calib có T_B_L đã sửa theo quy ước đầu tệp,
    info = {"theta_deg", "d_m", "rms_before_px", "rms_after_px"}.
    """
    if init is None:
        residuals = pole_residuals(log, calib)
        init = classify_offset(
            residuals["Z"],
            residuals["du"],
            float(calib["K"][0, 0]),
        )

    theta_init = float(init["theta_deg"])
    d_init = float(init["d_m"])

    before = pole_residuals(log, calib)
    rms_before = float(np.sqrt(np.mean(before["du"] ** 2 + before["dv"] ** 2)))

    def cost(theta_deg: float, d_m: float) -> float:
        theta = np.radians(theta_deg)
        old = np.asarray(calib["T_B_L"], dtype=float)
        translation = old[:3, 3].copy()
        translation[1] += d_m
        candidate = {
            **calib,
            "T_B_L": frames.make_T(
                frames.rot_z(theta) @ old[:3, :3],
                translation,
            ),
        }
        residuals = pole_residuals(log, candidate)
        if residuals["du"].size == 0:
            return float("inf")
        return float(np.sqrt(np.mean(
            residuals["du"] ** 2 + residuals["dv"] ** 2
        )))

    theta_coarse = np.linspace(theta_init - span_deg, theta_init + span_deg, 31)
    d_coarse = np.linspace(d_init - span_m, d_init + span_m, 31)
    coarse_theta, coarse_d, coarse_rms = theta_coarse[0], d_coarse[0], cost(theta_coarse[0], d_coarse[0])
    for theta in theta_coarse:
        for d in d_coarse:
            rms = cost(float(theta), float(d))
            if rms < coarse_rms:
                coarse_theta, coarse_d, coarse_rms = float(theta), float(d), rms

    theta_step = (2.0 * span_deg) / 30.0 / 10.0
    d_step = (2.0 * span_m) / 30.0 / 10.0
    theta_fine = np.linspace(coarse_theta - 5.0 * theta_step, coarse_theta + 5.0 * theta_step, 31)
    d_fine = np.linspace(coarse_d - 5.0 * d_step, coarse_d + 5.0 * d_step, 31)
    fine_theta, fine_d, rms_after = coarse_theta, coarse_d, coarse_rms
    for theta in theta_fine:
        for d in d_fine:
            rms = cost(float(theta), float(d))
            if rms < rms_after:
                fine_theta, fine_d, rms_after = float(theta), float(d), rms

    old = np.asarray(calib["T_B_L"], dtype=float)
    translation = old[:3, 3].copy()
    translation[1] += fine_d
    corrected = dict(calib)
    corrected["T_B_L"] = frames.make_T(
        frames.rot_z(np.radians(fine_theta)) @ old[:3, :3],
        translation,
    )

    info = {
        "theta_deg": fine_theta,
        "d_m": fine_d,
        "rms_before_px": rms_before,
        "rms_after_px": rms_after,
    }
    return corrected, info

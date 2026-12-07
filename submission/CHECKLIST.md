# Checklist hoàn thành Lab Day 21

- Họ tên: **Chu Thân Nhất**
- MSSV: **2A202603649**
- Repo: `K5-L3-Track4-DAY21-ChuThanNhat-2A202603649-SensorsFramesTime`
- Nền tảng: Windows PowerShell (dùng `.\.venv\Scripts\python.exe` thay cho `python`)

> Luật bắt buộc: chỉ sửa `starter/*.py`, `submission/*`, `stretch/*`, `MSHV.txt`; `results/` chỉ sinh bằng `run.py all`; không sửa tệp trong `FROZEN.sha256`; phải khai báo AI trong `REFLECTION.md`.

## A. Chuẩn bị và CP0

| Xong | Việc cần làm | Lệnh chạy | Kết quả mong đợi |
|---|---|---|---|
| [ ] | Tạo fork **Public** đúng tên quy định. | Fork trên GitHub rồi `git clone <URL-fork>` | Thư mục `K5-L3-Track4-DAY21-ChuThanNhat-2A202603649-SensorsFramesTime` |
| [ ] | Cài môi trường đúng phiên bản. | `uv sync --locked` | `.venv` cài xong, numpy 2.4.6 |
| [ ] | Sinh log riêng theo MSSV của bạn. | `.\.venv\Scripts\python.exe run.py gen-data --mshv 2A202603649` | `MSHV.txt` = `2A202603649`, có `data/my_log/` |
| [ ] | Kiểm tra môi trường. | `.\.venv\Scripts\python.exe run.py preflight` | Mọi dòng `ĐẠT`, có `results/preflight.json` |
| [ ] | Tạo hai tệp báo cáo từ mẫu. | `.\.venv\Scripts\python.exe run.py init-report` | Có `submission/REPORT.md`, `submission/REFLECTION.md` |
| [ ] | Điền 6 câu **Dự đoán** trước khi viết mã. | Sửa `submission/REPORT.md` mục 1 | 6 ô dự đoán không còn trống |
| [ ] | Tự kiểm tra CP0. | `.\.venv\Scripts\python.exe run.py check CP0` | Mọi dòng `ĐẠT` |
| [ ] | Commit mốc CP0. | `git add -- MSHV.txt submission/` rồi `git commit -m "CP0: setup and predictions"` | Có commit CP0 |

## B. Các checkpoint chính

| Xong | Việc cần làm | Lệnh chạy | Kết quả mong đợi |
|---|---|---|---|
| [ ] | Viết 4 TODO trong `starter/sensors.py`. | `.\.venv\Scripts\python.exe run.py check CP1` | 6/6 test CP1 qua |
| [ ] | Sinh bằng chứng CP1. | `.\.venv\Scripts\python.exe run.py all` | Có `cp1_sensors.json` và `fig_cp1_drift.png` |
| [ ] | Commit mốc CP1. | `git commit -am "CP1: sensor streams and drift"` | Có commit CP1 |
| [ ] | Viết 5 TODO và sửa lỗi **B1** trong `starter/camera.py`. | `.\.venv\Scripts\python.exe run.py check CP2` | 8/8 test CP2 qua |
| [ ] | Commit mốc CP2. | `git commit -am "CP2: pinhole camera"` | Có commit CP2 |
| [ ] | Viết 4 TODO và sửa lỗi **B2**, **B3** trong `starter/frames.py`. | `.\.venv\Scripts\python.exe run.py check CP3` | 8/8 test CP3 qua |
| [ ] | Commit mốc CP3. | `git commit -am "CP3: frames and chains"` | Có commit CP3 |
| [ ] | Viết 3 TODO trong `starter/extrinsics.py`. | `.\.venv\Scripts\python.exe run.py check CP4` | 5/5 test CP4 qua |
| [ ] | Sinh bằng chứng CP4. | `.\.venv\Scripts\python.exe run.py all` | `rms_after_px < 1`, có `calib_corrected.json`, `fig_cp4_du_vs_Z.png` |
| [ ] | Commit mốc CP4. | `git commit -am "CP4: extrinsics diagnosis"` | Có commit CP4 |
| [ ] | Viết 5 TODO và sửa lỗi **B4** trong `starter/timing.py`. | `.\.venv\Scripts\python.exe run.py check CP5` | 7/7 test CP5 qua |
| [ ] | Sinh bằng chứng CP5. | `.\.venv\Scripts\python.exe run.py all` | Có `cp5_time.json`, `cp5_deskew.json`, `fig_cp5_cost.png`, `fig_cp5_deskew.png` |
| [ ] | Commit mốc CP5. | `git commit -am "CP5: timing and deskew"` | Có commit CP5 |

## C. Báo cáo, kiểm và nộp (CP6)

| Xong | Việc cần làm | Lệnh chạy | Kết quả mong đợi |
|---|---|---|---|
| [ ] | Điền hết `submission/REPORT.md` (mục 1–8) bằng số từ `results/`. | Sửa `submission/REPORT.md` | Không còn ô `_(điền)_` |
| [ ] | Điền `submission/REFLECTION.md` và khai báo việc dùng AI. | Sửa `submission/REFLECTION.md` | Không còn ô `_(điền)_` |
| [ ] | Xem điểm máy chấm thử trên dữ liệu công khai. | `.\.venv\Scripts\python.exe evaluate.py` | Có `results/score_public.json` |
| [ ] | Kiểm tra hồ sơ nộp. | `.\.venv\Scripts\python.exe run.py submit-check` | In `SẴN SÀNG NỘP` |
| [ ] | Stage đúng các tệp cần nộp. | `git add -- MSHV.txt starter/ results/ submission/` | `git diff --cached --name-only` liệt kê đúng tệp |
| [ ] | Commit và push bài. | `git commit -m "CP6: report"` rồi `git push -u origin HEAD` | Fork Public có commit CP6 |
| [ ] | Lấy SHA đầy đủ. | `git rev-parse HEAD` | Chuỗi SHA 40 ký tự |
| [ ] | Nộp lên LMS mục Day 21 Track 4. | Dán URL fork và SHA vào LMS | LMS đã nhận bài |

## D. Kiểm tra sản phẩm nộp (định nghĩa "xong hoàn toàn")

- [ ] `MSHV.txt` chứa đúng `2A202603649`.
- [ ] `starter/*.py` hết 21 TODO và đã sửa 4 lỗi B1–B4.
- [ ] `results/` có đủ 8 JSON: `cp1_sensors`, `cp2_camera`, `cp3_frames`, `cp4_extrinsics`, `calib_corrected`, `cp5_time`, `cp5_deskew`, `run_status`.
- [ ] `results/` có đủ 4 hình: `fig_cp1_drift`, `fig_cp4_du_vs_Z`, `fig_cp5_cost`, `fig_cp5_deskew`.
- [ ] `results/` được sinh từ chính log MSHV `2A202603649`.
- [ ] `submission/REPORT.md` và `submission/REFLECTION.md` không còn `_(điền)_`.
- [ ] `python run.py submit-check` báo `SẴN SÀNG NỘP`.
- [ ] Đã push và dán URL fork cùng SHA lên LMS.

## E. Điều cấm (nếu vi phạm là trượt)

- [ ] Không sửa tệp có trong `FROZEN.sha256`.
- [ ] Không hard-code đáp án của fixture hoặc log.
- [ ] Số trong báo cáo phải khớp `results/`.
- [ ] Không nộp mã của người khác.

## F. Stretch (tùy chọn, tối đa +10)

- [ ] ST1 nuScenes-mini (+5): chiếu LiDAR lên ảnh cho 10 sample.
- [ ] ST2 cross-correlation (+5): ước lượng τ không dùng camera.
- [ ] ST3 độ phủ bàn cờ (+3): so RMS tái chiếu theo vùng phủ.
- [ ] Ghi kết quả vào `submission/STRETCH.md` và `results/stretch_<mã>.json`.

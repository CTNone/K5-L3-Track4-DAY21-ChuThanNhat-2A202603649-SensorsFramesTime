# Báo cáo Lab Day 21: Cảm biến, hệ toạ độ và thời gian

## 1. Dự đoán

Điền mục này **trước** khi viết mã, và không sửa lại sau đó. Bạn sẽ đối chiếu dự đoán với kết quả ở mục 6.

| # | Câu hỏi | Dự đoán và lý do |
|---|---|---|
| 1 | Robot đứng yên mà điểm LiDAR vẫn lệch khỏi cọc trong ảnh. Nguyên nhân là gì? |Robot đứng yên cho thấy hệ tọa độ của robot đang cố định, LiDAR vẫn lệch do hệ tọa độ của LiDAR có thể chưa chuẩn hóa đúng với hệ tọa độ robot |
| 2 | Khi robot chạy, điểm LiDAR lệch thêm theo hướng chạy. Nguyên nhân là gì? | Khi robot chạy, cho thấy nguyên nhân có thể do hệ tọa độ hoặc do hệ thời gian  |
| 3 | Loại lệch nào thay đổi theo khoảng cách tới vật, và thay đổi thế nào? | Lệch do di chuyển tịnh tiến hoặc sai số đo thời gian có thể làm thay đổi cách đo khoảng cách tới vật  |
| 4 | Loại lệch nào thay đổi theo vận tốc, và thay đổi thế nào? | Loại lệch do trễ thời gian sẽ làm thay đổi vận tốc, v = s/t. s là quảng đường đo được bằng encoder là cố định, vậy v sẽ tỉ lệ nghịch so với t |
| 5 | Đoạn nào (S0 đứng yên, S1 chạy 1,5 m/s, S2 chạy 0,75 m/s, S3 quay 90°/s) đo độ lệch thời gian rõ nhất? | v=1,5 m/s là lớn nhất sẽ làm độ lệch thời gian lớn nhất |
| 6 | Khi mất GNSS 30 s, nguồn nào đáng tin nhất: IMU, encoder hay giữ nguyên mẫu GNSS cuối? | Nguồn đáng tin nhất là IMU kết hợp với encoder  |

## 2. Cảm biến (CP1)

Lấy số từ `results/cp1_sensors.json`:

| Luồng | Tần số đo được (Hz) | Khoảng mất mẫu (thời điểm, độ dài) | Độ cũ p95 của mẫu khi có ảnh (ms) |
|---|---|---|---|
| camera | 30.0066 | (9.473775 s, 0.066802 s); (12.240047 s, 0.066907 s) | — |
| LiDAR | 10.0003 | không có gap | 73.114 ms |
| odom | 100.0000 | không có gap | 9.858 ms |
| GNSS | 10.0000 | (11.95 s, 3.100 s) | 2052.093 ms |

Sai số vị trí sau 30 s mất GNSS (m): IMU 26.2193, encoder 0.3350, giữ mẫu GNSS cuối 45.0000.

Vì sao sai số vị trí của IMU tăng theo t²: bias gia tốc được tích phân hai lần; sai gia tốc tạo sai vận tốc tuyến tính theo thời gian, rồi sai vận tốc này tạo sai vị trí tỷ lệ theo t².

## 3. Bảng chẩn đoán (CP4, CP5)

| Triệu chứng | Nguyên nhân | Phép thử để phân biệt | Số đo trên log của bạn | Cách sửa | Sửa ở đâu |
|---|---|---|---|---|---|
| Đứng yên: lệch độ lớn 10.742–15.469 px | Sai lệch extrinsics tương đối ᶜT_L: cả xoay lẫn tịnh tiến | Khớp du = a + b/Z; thành phần không đổi theo Z cho xoay, thành phần tỷ lệ 1/Z cho tịnh tiến | θ = -0.708328°, d = -3.427696 cm; RMS tái chiếu trước/sau khi sửa: 12.301226 / 0.063864 px | Hiệu chỉnh phép quay và véc tơ dịch của ᴮT_L, giữ ᴮT_C không đổi | `T_B_L` trong `calib_corrected.json` |
| Khi chạy: độ dịch tại τ = 0: S1 = 0.131422 m, S2 = 0.064267 m | Sai lệch thời gian τ/độ trễ vòng quét gây cặp pose LiDAR–camera sai; khi tàu chuyển động lỗi vị trí tỷ lệ vận tốc Δτ | So cost giữa các giá trị τ trên S1–S3, và xem độ dịch trung bình của cọc khi đưa LiDAR sang {W} | τ = 87.750 ms; độ dịch τ = 0 ở S1/S2 = 0.131422 / 0.064267 m; τ ước lượng làm độ dịch còn 0.000185 / -0.000930 m | Đặt mốc thời gian scan đúng bằng `scan_stamp - tau + t_rel`, dùng pose theo thời điểm camera đo | `results/cp5_time.json`, `starter/timing.py` |

Hình dẫn chứng: `results/fig_cp4_du_vs_Z.png`, `results/fig_cp5_cost.png`.

## 4. Đo được và không đo được

1. Vì sao từ dữ liệu này chỉ xác định được ᶜT_L, mà không tách được lỗi của ᴮT_L với lỗi của ᴮT_C? Quan sát pixel chỉ đo phép biến đổi tổng hợp từ {L} sang {C}; mọi sai số có thể nằm ở ᴮT_L, ᴮT_C hoặc cả hai nhưng tạo cùng residual. Không có tiêu chuẩn ngoại độc lập nên lab quy ước giữ ᴮT_C cố định và chỉ hiệu chỉnh ᴮT_L.
2. Vì sao đường cost theo τ phẳng ở S0, đáy thoải ở S2 và đáy nhọn ở S3? Dẫn đường `curves.S0`–`curves.S3` trong `results/cp5_time.json` và hình cost. S0 đứng yên nên dịch τ hầu như không làm thay đổi pose cọc; cost S0 dao động 0.861018–0.993311 px, không nhạy. S2 chạy chậm nên cost thoải hơn, đáy tại 116 ms (1.282236 px). S3 quay 90°/s nên sai thời gian làm pose quay sai nhanh; cost hẹp, đáy tại 88 ms với 1.162922 px và giá trị lớn nhất tới 283.092947 px.
3. Nếu chỉ có log đứng yên thì tìm được gì, không tìm được gì? Muốn hiệu chuẩn lại sau va chạm thì log cần có những đoạn chuyển động nào? Log đứng yên xác định được lệch quay/tịnh tiến extrinsics tương đối, nhưng không xác định được độ trễ τ vì mọi pose trong thời gian giống nhau. Sau va chạm cần đoạn robot chạy thẳng với vận tốc đã biết (S1/S2) để ước lượng τ qua độ dịch, và đoạn quay (S3) để τ xác định nhọn hơn và deskew.
4. Trong `results/cp5_time.json`, τ theo calib ban đầu (`tau_initial_calib_ms`) là 98.500 ms. Chênh lệch ban đầu trừ đã sửa (`tau_delta_initial_minus_corrected_ms`) là 10.750 ms. Giải thích kết quả: calib chưa sửa làm residual extrinsics còn ảnh hưởng quan hệ LiDAR–camera; sau khi sửa ᶜT_L, cost mới tìm được τ 87.750 ms, gần τ tổng hợp S1/S2 hơn.

## 5. Bốn lỗi cài sẵn

| Lỗi | Triệu chứng (thông báo của test trước khi sửa) | Nguyên nhân | Cách sửa |
|---|---|---|---|
| B1 `camera.normalize` | Test `normalize_b1`: `(720,400)` không cho `(0.1,0.05)` trên K 1280×720 | `normalize` lấy nhầm `cx`/`cy` từ các ô K bị hoán đổi | Đặt `x = (u-K[0,2])/K[0,0]` và `y = (v-K[1,2])/K[1,1]` |
| B2 `frames.chain` | Test `test_chain_order_b2`: kết quả không bằng `A @ B` | Vòng lặp nhân biến đổi mới ở bên trái: `T @ out` đảo thứ tự truyền vào | Dùng `out = out @ T`, để phép bên phải được áp trước |
| B3 `frames.R_B_from_C` | Test trục C→B cho kết quả sai và/hoặc định thức không bằng +1 | Ma trận đổi trục không tương ứng bảng `x_B=z_C`, `y_B=-x_C`, `z_B=-y_C` | Dùng hàng `[0,0,1]`, `[-1,0,0]`, `[0,-1,0]` |
| B4 `timing.camera_time` | Test `test_camera_time_b4`: nhận `[1.03,2.03]` thay vì `[1.0,2.0]` | Hàm dùng `t_recv`, tức thời điểm driver nhận ảnh thay vì thời điểm đo | Trả `cam["t_meas"]` |

## 6. Đối chiếu dự đoán

Với từng dự đoán ở mục 1:
1. **Đúng**: robot đứng yên vẫn có residual; CP4 đo `du` khoảng −15.469 đến −10.742 px và sau hiệu chỉnh RMS giảm từ 12.301226 xuống 0.063864 px, do extrinsics tương đối, không phải chuyển động.
2. **Đúng một phần**: khi chạy còn lệch do sai τ và pose; ở τ = 0 độ dịch S1/S2 lần lượt là 0.131422 m và 0.064267 m. Sau ước lượng τ 87.750 ms, độ dịch giảm gần 0; còn extrinsics đứng yên cũng gây residual ban đầu.
3. **Sai/sơ lược**: dự đoán không nêu hai loại chuẩn xác. Dữ liệu cho thấy lệch xoay gần không đổi theo Z, còn lệch tịnh tiến đổi theo 1/Z; đây là thành phần fit `a_px=-9.881316` và `b_px_m=-32.008237` với kiểu cả hai.
4. **Đúng**: τ sai làm độ dịch lớn hơn ở đoạn chạy nhanh. S1 (1.499879 m/s) dịch 0.131422 m, S2 (0.749540 m/s) dịch 0.064267 m; tỷ số khoảng 2.045, phù hợp tỷ số vận tốc.
5. **Sai**: S3 quay 90°/s xác định thời gian rõ nhất, cost của nó nhọn quanh 88 ms và RMS τ = 0 là 144.319360 px. S1/S2 cũng cho độ dịch theo vận tốc.
6. **Đúng một phần**: encoder đáng tin nhất trong ba sai số sau mất GNSS: encoder 0.335025 m, IMU 26.219319 m, giữ GNSS cuối 45 m. IMU vẫn hữu ích để ước lượng phiến động/cung nhưng không vượt encoder cho quãng đường tuyến tính.

## 7. Deskew

RMS khoảng cách từ điểm tường tới đường thẳng, trước/sau deskew: 0.140140 / 0.016528 m (`results/cp5_deskew.json`).

Deskew sửa được biến dạng do robot quay trong một vòng quét: dùng pose riêng cho từng điểm theo thời gian và đưa toàn bộ điểm về hệ {B} tại t0, làm tường thẳng hơn và RMS giảm hơn 8 lần. Nó không tự sửa lệch extrinsics, drift gia tốc, nhiễu điểm LiDAR hoặc sai thời gian ước lượng ngoài τ đã dùng.

## 8. Giới hạn

Log mô phỏng sạch hơn robot thật: odom được cho chính xác ở 100 Hz, camera/LiDAR có mức nhiễu có kiểm soát, calib cố định, bề mặt/tường và cọc có mô hình đơn giản. Trong thực tế có nhiễu gia tốc/gyro, trượt bánh, latency không cố định, biến dạng thấu kính, clock jitter, đồng bộ phần cứng và sai đặt cảm biến thay đổi theo rung/va chạm. Vì vậy các con số τ và RMS trong lab là bằng chứng định tính/ước lượng tốt cho quy trình, còn giá trị thực tế cần lặp lại hiệu chuẩn trên dữ liệu thực và kiểm chứng ngoài log mô phỏng.

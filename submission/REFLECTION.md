# Tự đánh giá (Reflection)

## Dùng AI

| Công cụ | Dùng cho việc gì | Chỗ AI gợi ý sai và cách bạn phát hiện |
|---|---|---|
| GitHub Copilot trong VS Code | Thảo luận cách dùng công thức numpy, hỗ trợ cài các hàm TODO CP1–CP5 và sửa lỗi B1–B4; hỗ trợ tổ chức lại nội dung báo cáo | Một gợi ý ban đầu không đúng thứ tự nhân biến đổi ma trận trong `frames.chain`; tôi phát hiện bằng test `test_chain_order_b2`, đối chiếu công thức `A @ B` và sửa thành `out @ T`. Ngoài ra tôi kiểm tra riêng từng hàm bằng pytest và các checkpoint, không dựa hoàn toàn vào gợi ý của AI |

Nếu không dùng AI, ghi "không dùng" trong bảng. Mô tả một kết quả bạn tự kiểm chứng và cách kiểm tra.

Tôi tự kiểm chứng phần CP4 và CP5 bằng test và bằng chính dữ liệu đầu ra. Tôi chạy 5 test CP4 và xác nhận RMS tái chiếu giảm từ 12.301226 px còn 0.063864 px trong `cp4_extrinsics.json`. Với CP5, tôi chạy 7 test rồi đối chiếu `tau_ms = 87.750` trong `cp5_time.json` với các đường cost S1–S3; sau deskew, RMS tường giảm từ 0.140140 m còn 0.016528 m trong `cp5_deskew.json`. Các con số này được tôi xem lại sau khi chạy `run.py all`, không chỉ đọc kết quả từ AI.

Trước khi viết mã, tôi đã tự điền đủ sáu câu dự đoán vào mục 1 của `submission/REPORT.md`. Tôi giữ nguyên những dự đoán đó và chỉ đối chiếu lại ở mục 6 sau khi có kết quả, nhờ đó phân biệt rõ phần dự đoán đúng, sai hoặc đúng một phần thay vì chỉnh lại lý luận sau để khớp số đo.

## Việc tốn nhiều thời gian nhất

Việc tốn nhiều thời gian nhất là CP5, đặc biệt phần chuyển tọa độ và đồng bộ thời gian. Khi debug, tôi phải lần lượt kiểm tra thời điểm đo camera, timestamp LiDAR, nội suy pose và thứ tự phép biến đổi {L} → {B} → {W} → {B}. Khoảng 30 phút để tôi lý giải vì sao ước lượng τ ban đầu chỉ đúng sau khi sửa extrinsics và vì sao cost S3 nhọn hơn S0. Việc tự kiểm tra bằng test 7/7 CP5, hình cost và RMS trước/sau deskew giúp tôi chắc phần kết quả không chỉ là may mắn.

## Một điều bạn sẽ kiểm tra ngay khi làm với robot thật

Tôi sẽ kiểm tra đồng bộ clock và độ trễ truyền giữa camera, LiDAR và odom. Khi test robot thật, tôi sẽ ghi cả timestamp đo lẫn timestamp nhận dữ liệu, chạy đoạn đứng yên để kiểm tra extrinsics, rồi chạy đoạn thẳng và quay để hiệu chỉnh τ. Cuối cùng tôi so residual trên đoạn dữ liệu mới, nằm ngoài dữ liệu dùng hiệu chuẩn, để phát hiện clock drift, trễ thay đổi và sai số pose thực tế.

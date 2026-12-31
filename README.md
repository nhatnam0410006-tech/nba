# NBA từng hiệp

App cá nhân xem điểm từng hiệp NBA. Chạy trên GitHub, không phụ thuộc Claude, không cần máy tính bật.

## Cài đặt (làm một lần)

1. Đăng nhập [github.com](https://github.com), bấm **+** > **New repository**. Đặt tên `nba`, chọn **Public**, bấm **Create repository**. (GitHub Pages miễn phí cần kho Public.)
2. Vào **Settings** > **Pages** > mục **Source**, chọn **GitHub Actions**.
3. Về trang chính của kho, bấm **uploading an existing file** (hoặc **Add file** > **Upload files**). Kéo thư mục `site`, thư mục `scripts` và file `README.md` vào, rồi bấm **Commit changes**.
4. Bấm **Add file** > **Create new file**. Ở ô tên, gõ đúng `.github/workflows/update.yml`. Mở file `update-yml-de-dan.txt` trong gói này, chép toàn bộ nội dung vào, rồi bấm **Commit changes**.
5. Mở thẻ **Actions**, chờ lượt chạy đầu tiên hiện dấu xanh. App ở địa chỉ `https://TEN-GITHUB-CUA-BAN.github.io/nba/`.

## Cài lên thiết bị

- **iPhone/iPad (Safari):** nút Chia sẻ > Thêm vào MH chính.
- **Android (Chrome):** menu ⋮ > Thêm vào màn hình chính hoặc Cài đặt ứng dụng.
- **Máy tính (Chrome/Edge):** biểu tượng cài đặt ở cuối thanh địa chỉ.

Mất mạng vẫn xem được dữ liệu của lần mở gần nhất.

## Cập nhật tự động

Lượt chính 14:47, lượt dự phòng 17:17 giờ Việt Nam; lượt dự phòng tự dừng sớm nếu dữ liệu đã đủ. GitHub có thể chạy trễ. Mỗi lượt bổ sung mọi trận còn thiếu và nạp lịch 7 ngày tới. Muốn cập nhật ngay: thẻ **Actions** > **Cập nhật NBA** > **Run workflow**.

Đổi giờ chạy: sửa các dòng `cron` trong `.github/workflows/update.yml` (giờ UTC, tức giờ Việt Nam trừ 7).

## Khi có lỗi

- App ghi "Dữ liệu đã cũ hơn 30 giờ" hoặc "Chưa có điểm của…": mở thẻ **Actions** xem lượt chạy gần nhất.
- Bước lưu dữ liệu báo lỗi 403: **Settings** > **Actions** > **General** > **Workflow permissions**, chọn **Read and write permissions**.
- GitHub tự tắt lịch của kho không có hoạt động trong 60 ngày. Nếu bị tắt, mở thẻ **Actions** và bấm **Enable workflow**.

## Dữ liệu

Thứ tự ưu tiên:

1. NBA.com qua thư viện [nba_api](https://github.com/swar/nba_api) (phần live). Đây không phải API được NBA hỗ trợ chính thức.
2. Bảng tỉ số ESPN (không có tài liệu chính thức), chỉ dùng khi nguồn 1 lỗi hoặc thiếu trận.
3. [SportsDataverse](https://github.com/sportsdataverse/hoopR-nba-data), giấy phép CC BY 4.0, dùng khi vẫn còn thiếu; cũng là nguồn của `history.json`.

- Trận có tổng các hiệp khác tỉ số chung cuộc sẽ bị bỏ qua, không ước tính.

Chỉ dùng cho cá nhân. Tên đội thuộc về các chủ sở hữu của chúng; app không dùng logo NBA.

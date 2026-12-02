# Macsara Creative Studio — Hướng dẫn sử dụng

Bản tích hợp dùng một app lưu trên máy làm nơi quản lý chung cho GitHub và skill. GitHub lưu mã nguồn; thư mục creative trên máy lưu video, nhóm và phân tích. Trang GitHub Pages chỉ hướng dẫn mở app.

## Mở và làm việc

Giải nén bộ công cụ, bấm **Open Studio.vbs**, chọn thư mục creative. Hoặc gửi Codex:

```text
$skill-ads-creators D:\Lên Ads
```

Mở app chỉ quét danh sách file. Để phân tích video mới, gửi: “Phân tích video mới, ghi nội dung, hook, sản phẩm, angle, điểm mạnh, đề xuất cải thiện và timestamp; dùng lại phân tích của video không đổi.” Codex cần xem hình/âm thanh thực tế trước khi ghi nhận nội dung.

Trong **Video pool**, chọn đúng ba video cùng loại tóc, nội dung và angle phù hợp rồi tạo nhóm. Không cần chờ mã màu, độ dài hoặc giá chính xác: nhóm nháp ghi Pending confirmation. Các thư mục **Đã lên Ads** và **Đã Upload** luôn được bỏ qua. Tạo nhóm sẽ chuyển file vào thư mục nhóm thật; bấm Open group folder để xem.

Trong **Groups**, đổi tên, chọn Ring, nhập trạng thái, ngày lên ads, Campaign và Adset. Đổi Ring sinh lại hai primary text và hai headline, giữ bản cũ trong lịch sử. Ring 3 cần testimonial thật có nguồn; thiếu thì app báo cần bổ sung, không tạo lời khách hàng giả.

**Edit this copy → Save new revision** để sửa chữ. Bản sửa có mã mới; sao và verdict của bản trước vẫn đi cùng nội dung trước. Chấm riêng primary text/headline, nhập số CTR/CPC/Conversions/ROAS/Spend thật nếu có. Chọn đúng khoảng ngày, tiền tệ, attribution và phạm vi số liệu. Số của cả nhóm Flexible không chứng minh một cặp chữ cụ thể thắng.

## Xem và xuất dữ liệu

- **Evidence & improvement ideas**: quan sát, timestamp, đề xuất test và phần chưa rõ của từng video.
- **Product matches**: sản phẩm đã đối chiếu hoặc ứng viên trong dự án, giá lần kiểm tra gần nhất và link shop/collection. Đây chưa phải catalog tự đồng bộ.
- **Download analysis TXT**: file `.txt` mang tên video đó. Mục chưa quan sát ghi Not recorded.
- **Download group TXT**: ba video, hai primary text và hai headline của nhóm.
- **Download TXT reports**: ZIP chứa báo cáo từng video và nội dung từng nhóm. Tên video trong ZIP có thêm mã ngắn để tránh trùng.
- **Project snapshot**: JSON thông tin dự án. File này không chứa video và thư viện đánh giá chung; chưa phải bộ sao lưu hoàn chỉnh hoặc file để nạp phân tích trực tiếp.

Xuất báo cáo dùng dữ liệu đã lưu, không tự phân tích lại video hay kiểm tra lại giá. Có thể tìm theo tên, hook, angle, loại tóc hoặc màu bằng ô tìm kiếm.

Dữ liệu chính ở `<thư mục creative>\.ads-creators\project.json`; video nhóm ở `Flexible Ads\<mã nhóm>`. Thư viện đánh giá dùng chung ở `C:\Users\<tên tài khoản>\Documents\Codex\AdsCreators\feedback.sqlite3`. Sao lưu cả ba phần để giữ đủ dữ liệu. Nhóm thiếu ba video sẽ rã và trả những file còn lại về vị trí gốc, tránh ghi đè file khác.

## Công cụ nên dùng theo thứ tự

| Công cụ | Dùng vào việc gì | Trạng thái bản này |
|---|---|---|
| FFmpeg | Trích ảnh theo timeline, đọc thông số, tạo bản xem nhẹ | Skill có lệnh trích ảnh; cần dùng bản FFmpeg có sẵn |
| faster-whisper | Chép lời nói kèm thời gian trên máy | Tùy chọn; chưa tự cài hoặc tự tải model |
| Shopify product CSV + trang sản phẩm | Nguồn tên, lựa chọn màu/độ dài và giá; kiểm tra SKU thật | Chưa có tự đồng bộ CSV; CSV tiêu chuẩn không chứa collection |
| Meta Ads Manager export | Số hiệu quả thật theo ad/nhóm để chấm và so sánh | Nhập số vào app; chưa có tự nhập CSV hoặc đo thắng từng asset |
| Gemini App / Gemini API | Hiểu cảnh hoặc nội dung khó khi cần | App dùng thủ công khi yêu cầu; chưa thêm API hay tự gửi video |
| GitHub Actions | Kiểm tra công cụ sau khi thay mã nguồn | Đã thêm cấu hình; chỉ chạy sau khi đưa mã lên GitHub |

Đề xuất dùng ngay: FFmpeg + lưu phân tích theo dấu vân tay file để không xem lại video không đổi. Thêm transcript local nếu clip có lời nói. Chỉ chuyển sang Gemini API khi muốn xử lý số lượng lớn và đã chấp nhận gửi media, thiết lập khóa và chi phí; việc dùng Gemini App thủ công không tạo thành luồng tự động.

Nguồn chính thức: [FFmpeg](https://ffmpeg.org/ffmpeg.html), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Shopify xuất CSV](https://help.shopify.com/en/manual/products/import-export/export-products), [Gemini phân tích video](https://ai.google.dev/gemini-api/docs/video-understanding).

## Giữ bản GitHub và skill đồng nhất

Mã app nằm trong `scripts/flexible_app.py` và `assets/flexible.*`; quy tắc skill ở `SKILL.md` và `references`. Khi cập nhật, kiểm tra thay đổi trước, sao lưu bản cũ rồi chép cùng bộ mã sang nơi cài skill. Không đưa video, phân tích riêng, database đánh giá hoặc khóa API vào repo.

Mã nguồn được chuẩn bị trên nhánh riêng và đưa lên Pull Request để xem trước. Bản app trên máy hoạt động độc lập; việc tạo PR không tự xuất bản quảng cáo hoặc thay ngân sách.

## Phân tích bằng ChatGPT hoặc Gemini App

Trong **AI analysis**, chọn ứng dụng bạn muốn dùng. Không bắt buộc dùng Gemini. Chọn tối đa 10 video hoặc để trống để lấy video mới/cần phân tích lại, rồi bấm **Prepare AI request**. Đính kèm đúng những video được liệt kê trong ứng dụng AI, sao chép prompt và yêu cầu trả JSON. Đường dẫn trong prompt không tự cho AI quyền đọc máy tính.

Dán kết quả vào ô JSON hoặc nạp file `.json`, bấm **Preview response** để xem trước, rồi **Import reviewed response** để lưu. App kiểm tra đúng dự án, yêu cầu, video, dấu vân tay file và bản phân tích mới hơn. Kết quả AI không tự xác nhận sản phẩm/giá hoặc testimonial. Video không đọc được vẫn là chưa xử lý. Không có API trả phí hay gửi video tự động.

## Tự nhóm và danh sách đã xử lý

Trong **Auto Group**, chọn Ring và bấm **Preview Auto Group**. App gom video đã phân tích theo loại tóc, nhóm angle và bối cảnh mùa. Video đã có nhóm được giữ nguyên; video trùng, chưa phân tích, đã thay đổi hoặc chưa đủ bộ ba ở lại pool kèm lý do. Chưa rõ mã màu/độ dài/giá vẫn tạo nhóm nháp được.

Bấm **Create groups & move videos** sau khi xem đề xuất. Mỗi nhóm được lưu riêng: nếu nhóm sau lỗi, nhóm trước vẫn giữ lại và video còn lại chưa bị chuyển. Xem trước lại trước khi tiếp tục.

Trong **Overview**, xem tổng số video, video đã phân tích cho bản file hiện tại, video cần xử lý và nhóm hiện có. Trạng thái sản phẩm chờ xác nhận và trạng thái đã lên ads là các cột riêng. Có lọc/tìm kiếm, tải danh sách video và nhóm ra CSV; ZIP báo cáo tổng cũng chứa hai danh sách.
